# 上海·万象流转
### SHANGHAI · A WORLD IN MOTION

上海文旅原创动画　｜　120 秒　｜　30 镜　｜　16 区　｜　立体声

第一眼看到的外滩，只有一枚车铃那么大。沿着一根红线、一双鸟翼和一段爵士乐，从弄堂走到江边。等身前的乘客侧开半步，陆家嘴才在眼前展开。

## 直接播放

| 文件 | 用途 |
| --- | --- |
| final/Shanghai-3840x2160.mp4 | 原生 UHD 3840 × 2160 正片，建议本地大屏观看 |
| final/Shanghai-1920x1080.mp4 | 1920 × 1080 分享版，由 UHD 版缩制 |
| final/Cover.jpg | 3840 × 2160 横版封面，使用成片中的程序化几何重新构图 |
| final/Music.wav | 原创配乐《叮，叮》，不含拟音 |
| final/Soundtrack.wav | 原创配乐与声音设计的完整混音 |
| final/Shanghai-source.zip | 本片生成脚本、依赖清单、剧本和说明，系统字体与库文件另备 |

两版均为 30 fps 恒定帧率、3,600 帧、H.264 / BT.709 / 8 位 4:2:0。音频为 AAC 立体声，48 kHz，目标码率 320 kb/s。独立音频为 48 kHz、双声道、16 位 PCM。字幕随画面渲染，无需加载字幕文件。

## 观看线索

- **00:00–00:20**　车铃、里弄、早餐和梧桐街景。第 3 秒由夜转晨。
- **00:20–00:48**　法华塔、放生桥、天马射电望远镜与七宝皮影。第 37 秒从影偶切到白鹭，第 44 秒崇明东滩鸟群转向。
- **00:48–01:12**　吴淞口、杨浦滨江与 M50，棉线转入衣领，机针和鞋跟把节奏交给爵士乐。
- **01:12–01:28**　从外白渡桥走向渡口。第 87.5 秒抽掉配乐，仍保留江风。
- **01:28–01:52**　江上的陆家嘴、螺旋引桥、天文馆与夜景。城市的轮廓顺着四音主题展开。
- **01:52–02:00**　回到开场。第 114.5 秒听到远方的车铃，近处两声回答，片名随之出现。

## 制作方法和边界

依据剧本第二稿制作。Python 生成图形、几何、材质、动效、镜头、光影、字幕、音乐与环境声，Skia / OpenGL 离屏渲染，NumPy、OpenCV 完成曲面倒影重映射与后期，SciPy 合成音轨，FFmpeg 编码。没有使用实拍画面、网络图像、生成式图片、外部三维模型、音乐片段或录制音效。

成片采用电影插画风。镜头主要依靠分层视差、透视投影、轮廓动画与部分三维曲面计算实现。水纹、运动与光照是视觉近似。场景顺序、楼宇间距、鸟群规模和地标相对高度按构图调整，不能作为地图、实测航拍或物理模拟数据。与文字方案相比，个别手势、人物细节及远景调度做了简化。未使用 Blender，字体由运行环境提供。

## 项目文件

- 剧本.md 保留获准制作的文字方案，所列技术设想与分镜是创作参考，实际实现以本说明和代码为准。
- ink.py、frame.py 处理绘制工具、渲染上下文、镜头时间与分发。
- street.py、bike.py、city.py、shanghai.py 处理街景、自行车、外滩、陆家嘴、过江和片尾。
- landscape.py 处理 06–12 镜，culture.py 处理 03、05、13–18 镜。future.py 处理 25–28 镜。
- score.py 合成两条音轨。make.py 输出分镜、标题与调色并拼接，share.py 缩制分享版，cover.py 输出封面。
- check.py 抽取指定时间点的画面，verify.py 通过 FFmpeg 全片解码并检查帧数、时长、画面变化与暗帧。
- `work/` 保存分镜视频、检查报告和过程文件，`preview/` 保存逐镜预览。根目录的 `music.wav` 和 `soundtrack.wav` 分别是配乐与完整混音，拼接时使用后者。
- `pack.py` 将两条音轨和说明复制到 `final/`，打包源码并生成 SHA-256 校验清单。

## 在本机重制

从仓库克隆或解压源码包后，在包含 `requirements.txt` 的项目根目录打开终端。以下命令使用 Windows PowerShell，已在 Windows x64 和 CPython 3.14 上验证。重制会覆盖同名输出，请先备份需要保留的版本。

### 1. 准备环境

安装 64 位 Python 3.14 和包含 `libx264`、`aac` 编码器的 FFmpeg，将 `ffmpeg` 和 `ffprobe` 加入 PATH。建议在项目内创建虚拟环境，避免修改系统或 Conda 环境中的依赖。旧版项目若有 `lib/`，请先将它移出项目，`ink.py` 会优先加载其中的包。

```powershell
python --version
ffmpeg -version
ffprobe -version
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
& $py -m pip check
```

后续命令沿用同一终端。重新打开终端时，重新设置 `$py` 和下文用到的环境变量即可。

### 2. 检查字体和渲染方式

字幕和封面默认读取 Windows 字体目录中的 `STZHONGS.TTF`（中文）和 `BASKVILL.TTF`（英文）。源码包不附带字体。缺少哪种字体，就用对应变量指定有权使用、覆盖所需字符的字体文件。例如，系统已安装 Georgia 时，可以用它替换英文字体。

```powershell
$env:SH_FONT_EN = "$env:WINDIR\Fonts\georgia.ttf"
# 如需替换中文字体，将下面的路径改为实际文件并取消注释
# $env:SH_FONT_CN = 'C:\fonts\Chinese.ttf'
```

先抽取带地名和片名的两帧，打开 `work/shot02.jpg` 和 `work/shot30.jpg` 检查字体、间距和画面。

```powershell
& $py make.py 2 30 --still 0.6 --width 960
```

默认通过 GLFW 创建 OpenGL 上下文。如果初始化失败，在当前终端执行 `$env:SH_CPU = '1'` 后重试，后续分镜也会使用 CPU 渲染。切回 OpenGL 时执行 `Remove-Item Env:SH_CPU`。

### 3. 生成并校验交付件

按顺序执行，每一步成功后再继续。`--jobs` 控制同时渲染的镜头数，每个进程都需要内存和显存。如果出现 `Insufficient memory`，可降至 1，并按下一节的方法续做。

```powershell
& $py score.py
& $py make.py --jobs 2
& $py share.py
& $py cover.py
& $py verify.py
& $py pack.py
```

`make.py` 默认渲染全部 30 镜并合成 UHD 正片，`share.py` 从正片缩制 1080p 版。`verify.py` 对两版视频做全片解码，检查帧数、时长和音轨参数，在 `work/` 下输出 `qa-*.json` 和 `contact-*.jpg`，可用于复查暗帧、运动变化和逐镜构图。

最终文件见 `final/`。除上方「直接播放」列出的文件外，还包括 `README.md` 和 `SHA256SUMS.txt`。修改交付文件后应重新运行 `pack.py` 更新校验清单。随机种子固定，但字体、驱动、渲染方式和编码器版本可能影响画面或文件哈希。

### 4. 中断续做、预览与局部重做

如果默认规格的渲染中断，且源码、字体和渲染设置均未变化，可复用本次已完成的镜头。以下命令只补渲缺失的片段，忽略未完成的 `.part.mp4`。确认补渲成功后执行 `& $py make.py --assemble`，再从第 3 步的 `share.py` 继续。

```powershell
$missing = @(1..30 | Where-Object { -not (Test-Path ('work/3840_30_{0:d2}.mp4' -f $_)) })
if ($missing.Count) { & $py make.py @missing --jobs 1 }
```

快速比较两个时刻时，依次传入输出名和若干组「镜号、镜内进度（0–1）」。以下命令生成 `work/ferry.jpg`。

```powershell
& $py check.py ferry 22 0.9 23 0.2
```

若只改了第 22 镜，且 `work/` 中保留着相同分辨率、帧率的其余 29 段视频，根目录仍有完整混音，可单独渲染再拼接。

```powershell
& $py make.py 22 --jobs 1
& $py make.py --assemble
& $py share.py
& $py verify.py
& $py pack.py
```

若修改了封面所用的图形或字体，打包前也要重跑 `cover.py`。调整镜头时长时，请同步检查 `frame.py` 的 `lengths`、`make.py` 的 `labels` 和 `score.py` 的配乐时间点，再完整重制。

