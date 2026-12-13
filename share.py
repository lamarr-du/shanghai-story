"""A compact 1080p copy, preserving the original 48 kHz stereo track."""
from pathlib import Path
import os,subprocess as sp
os.chdir(Path(__file__).resolve().parent)
sp.run(['ffmpeg','-y','-v','error','-threads','6','-i','final/Shanghai-3840x2160.mp4','-vf','scale=1920:1080:flags=lanczos','-c:v','libx264','-threads','12','-preset','fast','-crf','18','-maxrate','18M','-bufsize','36M','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart','final/Shanghai-1920x1080.mp4'],check=True)

