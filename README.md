# 上海·万象流转  /  Shanghai · A World in Motion

一声车铃，把夜晚江边和清晨弄堂接在一起。骑车人穿过石库门、武康大楼和外白渡桥，推车上渡轮。直到有人侧身让开，观众才看见完整的陆家嘴。最后，他收回撑地的脚，骑进下一片树影。

**这是可以重建全部 30 镜的 Blender 源工程，不是预渲染影片。** 第三轮以 e8b07bb 为对照深化夜景的建筑、两岸与人物近景，在保留 [六章剧本](剧本.md)、30 fps / 120 秒剪辑与原作配乐的前提下检查全部镜头。没有把照片、AI 图像、贴图包或旧版画面铺进场景。人物是风格化三维造型，城市按镜头取景建模，不是实景测绘。

[第三轮修改、实渲及复现](三轮精修.md) · [新版相机检查](validation/round3-camera-r3.json) · [新版逐帧几何](validation/round3-kinematics.json) · [新版渲染样本](validation/round3-images.json) · [二轮](二轮精修.md) · [首轮](验收报告.md)
- [四轮精修：首末外滩夜景](四轮精修.md)

## 1. 安装

在解压得到的工程根目录执行。使用独立的 **64 位 CPython 3.11** 虚拟环境。`requirements.txt` 固定了实测组合，含 `bpy 4.5.17 LTS`，不用在 Blender GUI 中打开脚本。另装带 `libx264`、AAC 的 FFmpeg 和 ffprobe，并放入 PATH。Linux 无桌面环境需确保系统有对应的 OpenGL、X11 和常用字体库。

Windows PowerShell：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果终端不允许激活，直接把以下命令中的 `python` 换为 `.\.venv\Scripts\python.exe` 即可。Linux：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

```text
python -c "import bpy; print(bpy.app.version_string)"
ffmpeg -version
ffprobe -version
```

**Linux 环境核对**：这次用全新虚拟环境按上面的 pip 命令安装，并实渲了 04、17。Linux x86-64 的 bpy 4.5.17 下载文件名为 `cp311-cp311-manylinux_2_28_x86_64`，`Requires-Python` 是 `==3.11.*`，但其包内 WHEEL 标签是 `cp39-cp39`；本机 `pip check` 会单独报 `bpy 4.5.17 is not supported on this platform`。没有修改上游包。不要因此切到 Python 3.9。若导入或样镜失败，请按实际的 Python 版本、平台与报错排查，不要忽略其他依赖问题。

**字幕字体**：中文优先 Noto Serif SC，英文优先 Newsreader。可在工程 `fonts/` 放 `NotoSerifSC-Medium.otf`、`Newsreader-Regular.ttf`，或把环境变量 `SH_FONT_CN`、`SH_FONT_EN` 设为已有字体文件的完整路径。支持 Noto CJK 字体合集的简体字面（TTC 索引 2）。后期会检测实际字形，不会默默输出空方块。未分发字体文件。本次 Linux 后期采用 Noto Serif CJK SC 和 Playfair Display。只跑三维渲染无需外部中文字库，04 路牌笔画由几何生成。

## 2. 先看武康大楼和张园

```text
python blender/render_shot.py 4 17 --profile draft --engine cycles --device cpu --samples 9 --stills 0.50
```

打开 `work/stills/draft/shot04_f0076.png` 和 `shot17_f0076.png`。这是 960×540、9 采样上限、未加字幕与颗粒的原始镜头。单镜局部帧从 **1** 起，`--stills` 输入相对进度，换算为 `round(1 + t × (N − 1))`；后期全片时间轴从 **0** 起。镜号要写在选项之前。省略镜号表示全部 30 镜。

想看带半帧快门的 1080p 版本或连看一段动作：

```text
python blender/render_shot.py 4 17 --profile preview --engine cycles --device cpu --samples 12 --stills 0.5
python blender/render_shot.py 17 --profile scout --engine cycles --device cpu --frame-start 48 --frame-end 67 --out-dir work/turn
ffmpeg -framerate 10 -start_number 48 -i work/turn/%04d.png -frames:v 20 -c:v libx264 -pix_fmt yuv420p work/turn-slow.mp4
```

最后一条按 10 fps 慢放原来 30 fps 的连续 20 帧，不做插帧。若写入 Windows 批处理文件，`%04d` 要写成 `%%04d`。

## 3. 复核或修改

```text
python -m unittest -v test_pipeline
python check_story.py
python review.py --render --device cpu
```

- `test_pipeline.py`：剪辑时钟、PNG 精度与 CRC、断帧拒绝、字幕字形、淡入淡出、颗粒误报以及源包完整性。需要字幕字体。
- `check_story.py`：在 bpy 中实际构建场景，依次求值 3,600 个整数帧，输出 `work/kinematics.json`。也可选镜，例如 `python check_story.py 4 7 16 17 21 24 25 30 --out work/focus.json`。这不是渲染，也不是所有网格的通用碰撞求解器。
- `review.py --render`：用原生渲染入口建立 `work/review/{proof,extrema,reels}`，生成全部 30 镜的三时点与 17 段连续样本。本轮中帧统一 960×540 / 9 spp 上限，两端与连续段统一 384×216 / 4 spp 上限。也可加 --baseline 指定基线中帧目录，得到同设置、同帧的前后对照。`work/review/report/` 包含联络表、分镜三联页、原图哈希和 `motion-x033.mp4`。慢放片为 384×216 原图放大 2 倍，加帧号，10 fps、无声。已有样本只重做检查，运行 `python review.py`。
- `check_cameras.py`：在两个独立源码树求值相机矩阵、镜头光学参数及对焦目标，比较全时间轴的签名。
- `post/pilot.py`：对真实连续区间做带原声的短样，依实际剪辑帧号处理原后期；缺帧拒绝，不外推空白。详见 [第三轮复现](三轮精修.md)。
- 另加 `--timing` 可在运行 `python score.py` 之后，把每镜一个静帧暂时延展到原时长，验证字幕、声音和编码。片内与元数据均标明 **TIMING PROOF**。检查器必须识别全部 30 镜为低运动，才算通过这项反例测试。不能把这份时钟测试当成动画。
- 静帧快速通览：`python blender/render_shot.py --profile draft --device cpu --samples 4 --stills .5` 后执行 `python post/composite.py --stills-contact work/stills/draft --out work/contact.jpg`。

## 4. 正片管线

先跑样镜并估算本机的渲染时间、磁盘空间，再决定档位。CPU 能运行，不代表适合跑满 4K。以下是 **生成命令**，不是本次已完成整片母版的声明。

| 档位 | 尺寸 | 默认 Cycles 采样上限 | 动态模糊 | 用途 |
| --- | --- | ---: | --- | --- |
| scout | 384×216 | 2 | 关 | 检查走位，降低间接光反弹次数 |
| draft | 960×540 | 20 | 关 | 构图、材质 |
| preview | 1920×1080 | 36 | 半帧 | 全片预览 |
| final | 3840×2160 | 64 | 半帧 | 最终输出 |

```text
python score.py
python blender/render_shot.py --profile preview --engine cycles --device auto --resume
python post/composite.py --profile preview --out final/Shanghai-1080p.mp4
python verify.py final/Shanghai-1080p.mp4
```

4K 时使用一套全新的目录；下例还把中间 PNG 设为 16 位，H.264 交付仍为 8 位：

```text
python blender/render_shot.py --profile final --color-depth 16 --engine cycles --device auto --resume
python post/composite.py --profile final --out final/Shanghai-4K.mp4
python verify.py final/Shanghai-4K.mp4
```

- `score.py` 独立合成纯配乐 `music.wav` 与含环境音、拟音的 `soundtrack.wav`。后期默认使用后者，输出 BT.709 H.264 + AAC。`verify.py` 逐帧解码、检查音轨时长与电平，并报告暗帧和低运动镜头。低运动是复看提示兼交付门槛，不等于自动判定审美或消除闪烁。
- 默认全部走 Cycles，`--device auto` 尝试 OptiX、CUDA，再回落 CPU。每个镜头独立进程释放资源。可指定 `--device cpu`。旧的 `--engine auto` 会把部分镜切到 EEVEE，不用于本次验收，尤其不建议替代车铃、玻璃、金属及江面的光线追踪。
- 连续输出走 `work/frames/<profile>/shot_NN/0001.png`，静帧另存。`--resume` 会核对结构、位深、尺寸及各段 CRC，**不会识别旧版布景或旧采样数**。修改代码、材质、设备或采样后，换目录或干净重渲。单镜使用 `--out-dir` 时按给定目录直接保存；多镜序列会自动建 `shot_NN` 子目录。合成器用 `--frames-dir` 指向存放这些子目录的上级。
- 正式合成缺一帧就失败，读到坏图也会停止，不会静默冻结前一帧。`--step` 跳帧、`--stills` 和 `--allow-sparse` 都只适合检查。`--allow-sparse` 使用最邻近的可用帧，带可见水印和元数据，普通 `verify.py` 拒绝把它当成成片。

## 5. 代码与打包

- `blender/shots/act1_*.py` 至 `act6_*.py`：原六章入口。具体镜头按地点或动作拆到同目录；04 看 `wukang.py`，17 看 `zhangyuan.py`。
- `blender/assets/portrait.py`、`people.py`、`rolling.py`：面部、表情、角色骨架、手脚约束、自行车及跳板。`garden.py`、`streets.py`、`puxi.py`、`pudong.py`：街树、窗套、江岸与天际线。
- `blender/core/craft.py`：合并几何、曲线路径和关键帧。`surfacing.py`：按米控制的程序化 PBR 材质。`timing.py`：镜长/档位共用表。`post/composite.py`：片名、地点、调色和编码。
- 原二维版 `make.py`、`frame.py` 等与可选的远端控制器仍随源码保留。**不要用 `make.py` 渲染本版。** 默认本机流程不连接远端。
- `python pack.py --source-only` 在 `final/` 生成 `Shanghai-source.zip` 和 SHA-256，不需要 WAV。`python pack.py` 还导出本机已生成的两条 WAV、说明与校验单。两种模式的源码包内容相同，均不包含账户信息、远程配置、缓存、图像或成片。
