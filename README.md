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

依据剧本第二稿制作。Python 生成图形、几何、材质、动效、镜头、光影、字幕、音乐与环境声，Skia / OpenGL 离屏渲染，NumPy、OpenCV 完成曲面倒影重映射与后期，SciPy 合成音轨，FFmpeg 编码。没有使用实拍画面、网络图像、生成式图片、外部三维模型、音乐片段或录制音效。画面文字使用 Windows 字体。

成片采用电影插画风。镜头主要依靠分层视差、透视投影、轮廓动画与部分三维曲面计算实现。水纹、运动与光照是视觉近似。场景顺序、楼宇间距、鸟群规模和地标相对高度按构图调整，不能作为地图、实测航拍或物理模拟数据。与文字方案相比，个别手势、人物细节及远景调度做了简化。未使用 Blender，也没有修改 py313 环境。

## 项目文件

- 剧本.md 保留获准制作的文字方案，所列技术设想与分镜是创作参考，实际实现以本说明和代码为准。
- ink.py、frame.py 处理绘制工具、渲染上下文、镜头时间与分发。
- street.py、bike.py、city.py、shanghai.py 处理街景、自行车、外滩、陆家嘴、过江和片尾。
- landscape.py 处理 06–12 镜，culture.py 处理 03、05、13–18 镜。future.py 处理 25–28 镜。
- score.py 合成两条音轨。make.py 输出分镜、标题与调色并拼接，share.py 缩制分享版，cover.py 输出封面。
- check.py 抽取指定时间点的画面，verify.py 通过 FFmpeg 全片解码并检查帧数、时长、画面变化与暗帧。
- lib 存放本机使用的项目内依赖。work 存放镜头视频、检查结果及过程文件，preview 存放逐镜抽帧。根目录 music.wav 与 soundtrack.wav 供重新拼接，final 中各有一份同内容副本。

## 在本机重制

在 Windows PowerShell 切换到本项目目录。实测使用 D 盘 Miniconda 主环境 Python 3.14、系统 FFmpeg 与 FFprobe、OpenGL、STZHONGS.TTF 和 BASKVILL.TTF。项目自带的本地 lib 针对本机 Windows x64、CPython 3.14。重制会覆盖同名生成结果。分镜时间变动时，需同步修改 frame.py 的 lengths、make.py 的 labels 和 score.py 的秒点。

```powershell
Set-Location -LiteralPath 'E:\work\misc\Shanghai'
$env:TEMP = $PWD.Path
$env:TMP = $PWD.Path
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B score.py
python -B make.py --jobs 4
python -B share.py
python -B cover.py
Copy-Item -LiteralPath music.wav -Destination final\Music.wav
Copy-Item -LiteralPath soundtrack.wav -Destination final\Soundtrack.wav
python -B verify.py
```

仅更改一镜时，例如渡船让位，可复用其余 29 段缓存。

```powershell
python -B make.py 22 --jobs 1
python -B make.py --assemble
python -B share.py
python -B verify.py
```

指定片中两个时刻，快速看构图。参数依次为镜号和镜内归一化时间。

```powershell
python -B check.py ferry 22 0.9 23 0.2
```

若另行解压源码，先设置上面的 TEMP 和 TMP，在干净的同版本 Python 环境执行以下命令。项目中的 ink.py 自动读取 lib。系统需要另外提供 FFmpeg、FFprobe 和上述字体。若显卡不支持 OpenGL，可先执行 `$env:SH_CPU='1'`，软件渲染耗时会增加。

```powershell
python -B -m pip install --target lib --no-cache-dir -r requirements.txt
```

固定的随机种子使主要画面与声音可以复现。显卡、字体、驱动及 FFmpeg 版本变化可能导致像素和编码结果有轻微差异。

