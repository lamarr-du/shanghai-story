"""Fast smoke tests for the edit, PNG ingress, subtitles, resume and review gate."""

from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from zipfile import ZipFile
import cv2 as cv
import numpy as np

from blender.core.timing import FPS, LENGTHS, TOTAL_FRAMES, shot_frame_count, shot_global_start_frame
from blender.core.png import valid_png
from post.composite import LABELS, frame_plan, read_png, process_frame, _title_layer
from review import reel_intervals, still, monitor
from verify import signature, motion, check_streams, MIN_MOTION
from pack import ROOT, pack


class StoryTests(TestCase):
    def test_cut(self):
        self.assertEqual((len(LENGTHS), FPS, TOTAL_FRAMES), (30, 30, 3600))
        self.assertEqual(
            [shot_global_start_frame(n) for n in (1, 6, 13, 19, 23, 29, 30)],
            [0, 600, 1440, 2160, 2640, 3360, 3450],
        )
        self.assertEqual(set(LABELS), {2, 4, 7, 12, 30})
        for n, (start, end, _, _) in LABELS.items():
            self.assertLessEqual(shot_global_start_frame(n), start * FPS)
            self.assertGreaterEqual(shot_global_start_frame(n) + shot_frame_count(n), end * FPS)

    def test_review(self):
        self.assertEqual(still(Path("tmp"), 4, 0.5).name, "shot04_f0076.png")
        self.assertEqual(still(Path("tmp"), 1, 0.5).name, "shot01_f0046.png")
        self.assertEqual(still(Path("tmp"), 7, 0.08).name, "shot07_f0013.png")
        for n, _, a, b in reel_intervals():
            self.assertTrue(1 <= a < b <= shot_frame_count(n))
            screen = monitor(n, b, np.zeros((216, 384, 3), np.uint8))
            self.assertEqual(screen.shape, (486, 768, 3))
            # Both text runs stay clear of the frame edge and the middle gutter.
            for band in (screen[:54, :10], screen[:54, 276:310], screen[:54, -10:]):
                self.assertTrue(np.all(band == (34, 26, 19)))
        self.assertEqual(sum(b - a + 1 for _, _, a, b in reel_intervals()), 246)

    def test_stale_or_missing_frames(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            with self.assertRaises(FileNotFoundError):
                frame_plan(folder, 3, True)
            paths = [folder / f"{i:04d}.png" for i in (1, 2, 3)]
            paths[0].touch()
            paths[2].touch()
            with self.assertRaisesRegex(FileNotFoundError, "0002.png"):
                frame_plan(folder, 3)
            self.assertEqual(frame_plan(folder, 3, True), [paths[0], paths[0], paths[2]])
            paths[1].touch()
            self.assertEqual(frame_plan(folder, 3), paths)
            with self.assertRaises(ValueError):
                read_png(paths[0])

    def test_png_precision_crc_and_decode(self):
        with TemporaryDirectory() as td:
            path = Path(td) / "验证.png"
            for bits in (8, 16):
                rgb = np.full((18, 32, 3), 2 ** (bits - 1), dtype="uint" + str(bits))
                raw = cv.imencode(".png", rgb)[1].tobytes()
                path.write_bytes(raw)
                self.assertTrue(valid_png(path, 32, 18, bits))
                self.assertFalse(valid_png(path, 32, 18, 24 - bits))
                self.assertFalse(valid_png(path, 64, 36, bits))
                np.testing.assert_array_equal(read_png(path), rgb)
                for damage in (raw[:-2], raw + b"X", raw[:42] + bytes([raw[42] ^ 1]) + raw[43:]):
                    path.write_bytes(damage)
                    self.assertFalse(valid_png(path, 32, 18, bits))
                    with self.assertRaises(ValueError):
                        read_png(path)

    def test_grain_is_not_action(self):
        image = np.full((180, 320, 3), 88, np.uint8)
        image[75:135, 70:210] = 196

        def track(speed):
            return [
                signature(process_frame(np.roll(image, i * speed, axis=1), 4, 370 + i, 320, 180))
                for i in range(30)
            ]

        self.assertLess(motion(track(0))[0], MIN_MOTION)
        self.assertGreater(motion(track(2))[0], MIN_MOTION)

    def test_titles_and_fades(self):
        image = np.full((180, 320, 3), 128, np.uint8)
        for n, (_, _, cn, en) in LABELS.items():
            layer = _title_layer(cn, en, n == 30, 960)
            self.assertGreater(np.max(layer[:, :, 3]), 100)
            self.assertFalse(layer[:, -1, 3].any())
        for n, f in ((1, 0), (30, TOTAL_FRAMES - 1)):
            self.assertFalse(process_frame(image, n, f, 320, 180).any())

    def test_timing_flag(self):
        v = dict(
            codec_type="video",
            codec_name="h264",
            width=384,
            height=216,
            duration="120",
            avg_frame_rate="30/1",
            r_frame_rate="30/1",
            nb_frames="3600",
        )
        a = dict(codec_type="audio", codec_name="aac", sample_rate="48000", channels=2, duration="120")
        m = dict(streams=[a, v], format=dict(tags=dict(comment="SPARSE TIMING PROOF")))
        with self.assertRaises(ValueError):
            check_streams(m, False)
        check_streams(m, True)
        m["format"]["tags"]["comment"] = "Full render"
        with self.assertRaises(ValueError):
            check_streams(m, True)
        check_streams(m, False)
        v["nb_frames"] = "3599"
        with self.assertRaises(ValueError):
            check_streams(m, False)

    def test_complete_sources(self):
        with TemporaryDirectory() as td:
            archive = pack(ROOT, Path(td))
            with ZipFile(archive) as z:
                for name in (
                    "blender/core/png.py",
                    "blender/core/timing.py",
                    "blender/shots/wukang.py",
                    "blender/assets/portrait.py",
                    "post/composite.py",
                    "review.py",
                    "check_story.py",
                    "score.py",
                    "requirements.txt",
                    "剧本.md",
                    "验收报告.md",
                ):
                    self.assertIn(name, z.namelist())
                self.assertFalse(
                    any(
                        name.endswith((".local.json", ".wav", ".mp4", ".png"))
                        or name.startswith(("work/", "final/", ".git/"))
                        for name in z.namelist()
                    )
                )


if __name__ == "__main__":
    main()
