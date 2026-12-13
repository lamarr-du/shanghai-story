# 上海·万象流转
### SHANGHAI · A WORLD IN MOTION

上海文旅原创动画　｜　120 秒　｜　30 镜　｜　16 区　｜　立体声

第一眼看到的外滩，只有一枚车铃那么大。沿着一根红线、一双鸟翼和一段爵士乐，从弄堂走到江边。等身前的乘客侧开半步，陆家嘴才在眼前展开。

## 直接播放

| 文件 | 用途 |
| --- | --- |
| final/Shanghai-3840x2160.mp4 | UHD 3840 × 2160 正片，建议本地大屏观看 |
| final/Shanghai-1920x1080.mp4 | 1920 × 1080 分享版，保留原音轨 |
| final/Cover.jpg | 3840 × 2160 横版封面，由 Blender Cycles 4K 英雄帧与衬线片名合成 |
| final/Music.wav | 原创配乐《叮，叮》，不含拟音 |
| final/Soundtrack.wav | 原创配乐与声音设计的完整混音 |
| final/Shanghai-source.zip | 本片生成脚本（含 Blender 3D 管线、后期合成、配乐）、依赖清单、剧本和说明 |

两版均为 30 fps 恒定帧率、3,600 帧、H.264 / BT.709 / 8 位 4:2:0。音频为 AAC 立体声，48 kHz，目标码率 320 kb/s。独立音频为 48 kHz、双声道、16 位 PCM。字幕随画面渲染，无需加载字幕文件。

## 观看线索

- **00:00–00:20**　车铃、里弄、早餐和梧桐街景。第 3 秒由夜转晨。
- **00:20–00:48**　法华塔、放生桥、天马射电望远镜与七宝皮影。第 37 秒从影偶切到白鹭，第 44 秒崇明东滩鸟群转向。
- **00:48–01:12**　吴淞口、杨浦滨江与 M50，棉线转入衣领，机针和鞋跟把节奏交给爵士乐。
- **01:12–01:28**　从外白渡桥走向渡口。第 87.5 秒抽掉配乐，仍保留江风。
- **01:28–01:52**　江上的陆家嘴、螺旋引桥、天文馆与夜景。城市的轮廓顺着四音主题展开。
- **01:52–02:00**　回到开场。第 114.5 秒听到远方的车铃，近处两声回答，片名随之出现。

## 制作方法与架构

依据剧本第二稿，全面升级为 **Python 驱动 Blender 4.5 LTS (`bpy`) 三维程序化动画管线**：

- **全程序化三维建景与材质**：不依赖任何实拍画面、网络图像、生成式图片或外部商业模型。所有场景建筑、地标（武康大楼、法华塔、放生桥、天马射电望远镜、外白渡桥、南浦螺旋引桥、陆家嘴三件套与东方明珠、上海天文馆、杨浦大桥）、自然生态（贝塞尔曲线白鹭、Geometry Nodes 420 只崇明东滩鸟群、水杉与芦苇）、文化道具（七宝半透皮影幕与联动鸟偶、缝纫机压脚微距、红线橱窗）均由 Python 脚本程序化生成，并在 `blender/core/materials.py` 中统一管理 PBR 材质节点。
- **统一电影色彩与混合渲染**：全片 30 镜统一采用 **AgX (`AgX - Medium High Contrast`)** 色彩管理与 180° 物理运动模糊；其中 9 个强反射/折射/微距/江面夜景英雄镜头（01、03、05、16、17、23、27、28、29）采用 **Cycles 路径追踪（支持 OptiX GPU 硬件光追与 AI 降噪）**，其余 21 镜采用 **EEVEE Next**，并保持 1 镜 1 子进程隔离以杜绝显存泄漏。
- **声学合成与后期精修**：`score.py` 通过 SciPy 合成全片配乐与拟音，具备包络联动动态低通滤波器、分幕三级物理空间混响（弄堂/爵士廊/江面）以及 01:20–01:27.5 蓄力低谷；`post/composite.py` 完成分幕调色、轻量 35mm 胶片质感、无底黑条衬线字幕叠加、起止黑场渐入渐出与 FFmpeg H.264 BT.709 封装。

> 场景顺序、楼宇间距、鸟群规模与地标相对高度按电影构图与匹配剪辑节奏做了艺术化调整，不作为测绘或地理比例依据。仓库同时保留早期 Skia 2D 原型脚本供对照参考。

## 项目文件

- `剧本.md`：获准制作的完整文字分镜与音画设计方案。
- `blender/core/`：统一渲染底座，含 `scene.py`（时长表、AgX、Cycles/EEVEE 档位）、`camera.py`（镜头路径与真实景深）、`materials.py`（全片 PBR 材质库）、`lighting.py`（六幕时辰天光与体积雾）、`matchcut.py`（屏幕空间锚点追踪）。
- `blender/assets/`：可复用程序化三维资产，含 `bike_rider.py`、`landmarks.py`、`nature.py`、`props_culture.py`。
- `blender/shots/`：全片 6 幕 30 镜构建脚本（`act1_lane.py` 至 `act6_loop.py`）。
- `blender/render_shot.py`：单镜进程隔离渲染调度器，支持 `--profile`（`draft`/`preview`/`final`）、`--engine`、`--device`、`--stills`、`--step`、`--resume`。
- `blender/remote_render.py`：远程 Linux GPU 服务器同步、基准测试、隔离目录渲染与帧拉取控制器。
- `post/composite.py`：帧序列后期调色、字幕、封面生成（`--cover`）及 FFmpeg H.264 + AAC 封装。
- `score.py`：合成 `music.wav`（纯配乐）与 `soundtrack.wav`（完整混音）。
- `share.py`：由 4K 正片缩制 1080p 分享版。
- `verify.py`：通过 FFmpeg 全片解码核验帧数、时长、音轨参数、暗帧与镜内运动变化，并输出 `work/qa-*.json` 与 `work/contact-*.jpg`。
- `pack.py`：同步音轨与说明到 `final/`，打包全部源码并生成 `SHA256SUMS.txt`。

## 在本机重制

建议使用 **Python 3.11（64 位）** 与包含 `libx264`、`aac` 的 FFmpeg，在项目根目录创建独立虚拟环境：

```powershell
conda create -p .\.venv python=3.11 -y
$py = '.\.venv\python.exe'
& $py -m pip install bpy==4.5.17 numpy==1.26.4 scipy==1.17.1 opencv-python==4.11.0.86 skia-python==144.1
```

### 1. 合成音轨

```powershell
& $py score.py
```

### 2. 渲染三维帧序列

```powershell
# 快速抽帧检查关键构图（draft 960x540）
& $py blender/render_shot.py 1 22 23 29 --profile draft --stills 0.5

# 全片 30 镜完整渲染（支持中断续传 --resume）
& $py blender/render_shot.py --profile preview --engine auto --device auto --resume
```

若使用远程 NVIDIA RTX 服务器加速渲染，请先通过环境变量（`SH_REMOTE_HOST`、`SH_REMOTE_BASE`）或在项目根目录创建已被 `.gitignore` 忽略的 `remote_render.local.json`（包含 `host` 与 `remote_base` 字段）配置连接信息，再运行 `blender/remote_render.py`：

```powershell
& $py blender/remote_render.py sync
& $py blender/remote_render.py render --profile preview --engine auto --device optix --resume
& $py blender/remote_render.py pull --profile preview
```

### 3. 合成、封面、校验与打包

```powershell
& $py post/composite.py --profile preview --width 3840 --crf 16 --preset medium --out final/Shanghai-3840x2160.mp4
& $py post/composite.py --profile preview --width 1920 --crf 17 --preset medium --out final/Shanghai-1920x1080.mp4
& $py post/composite.py --cover work/stills/final/shot23_f0095.png --out final/Cover.jpg
& $py verify.py
& $py pack.py
```

`verify.py` 会对 `final/` 下两版视频做全片解码核验，并在 `work/` 下生成 `qa-3840.json`、`qa-1920.json` 与 30 镜缩略图总览 `contact-3840.jpg`、`contact-1920.jpg`。
