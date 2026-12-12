# 新宿决战：逐帧代码重绘

本仓库保存动画复刻项目的源码，不包含参考视频、成片、音频、预览帧或其他媒体素材。源码按输入视频逐帧提取颜色区域，将区域轮廓转为多边形，再由 OpenCV 绘制成新的帧并编码为视频；参考视频须由运行者自行提供。

## 文件结构

- `code/rebuild_from_reference.py`：逐帧分色、轮廓提取、多边形绘制和视频渲染。
- `code/make_audio.py`：程序合成一条原创配乐 WAV，不读取参考视频音轨。
- `code/attach_source_audio.ps1`：可选地把参考视频的完整音轨封装到重绘视频中；这不是单独分离配乐。
- `code/make_comparison.ps1`：生成原片与重绘片并排对比视频。
- `code/compare.html`、`code/index.html`：浏览器同步播放对照页。
- `code/audit_encoded.py`：逐秒画质抽样与全片解码检查。
- `code/test_player.cjs`：对照页元数据、跳转及播放同步检查。
- `code/shot-beats.md`：镜头节奏索引。

## 环境

- Windows PowerShell
- Python 3.10 或更新版本
- FFmpeg 与 FFprobe，且可从 `PATH` 找到
- 默认编码器使用 NVIDIA NVENC（`h264_nvenc`）；需支持 NVENC 的 FFmpeg 和 NVIDIA GPU
- Python 依赖：NumPy、OpenCV（见 `requirements.txt`）

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如果程序未能自动找到工具，可在运行前设置环境变量：

```powershell
$env:FFMPEG_EXE = 'ffmpeg'
$env:FFPROBE_EXE = 'ffprobe'
# 若 Python 不是 PATH 中默认的 python：
$env:CODEX_PYTHON = 'python'
```

## 生成重绘视频

把自己有权使用的参考视频放在仓库根目录，或通过 `--source` 指定路径。下面使用默认输出位置，以便其他 PowerShell 脚本找到成片：

```powershell
python .\code\make_audio.py
python .\code\rebuild_from_reference.py `
  --source '.\reference.mp4' `
  --clusters 40 `
  --out '.\output\新宿决战_矢量逐帧代码重绘.mp4'
```

先做小样可加 `--limit 60 --out '.\output\pilot.mp4'`；抽取若干帧检查可加 `--preview --frames 120 507 912 1275`。`render.cjs` 是可选的一键包装入口。

## 音轨与对比视频

`make_audio.py` 生成程序合成配乐。若希望成片使用参考视频的完整音轨，在原片和默认重绘视频都就位后运行：

```powershell
.\code\attach_source_audio.ps1
```

需要原片与重绘版并排对比时运行：

```powershell
.\code\make_comparison.ps1
```

这两个脚本默认从 `PATH` 调用 FFmpeg，也可以用 `FFMPEG_EXE` 指定可执行文件。对照页需要原片放在仓库根目录、重绘片放在 `output/` 中。

## 说明

这是针对输入视频进行的逐帧算法描摹/矢量化重绘，并非从零手工绘制的独立动画。颜色量化、工作分辨率与轮廓简化会损失发丝、运动模糊、颗粒和柔光等细节；输出仍是普通栅格视频。参考媒体及其权利不由本仓库提供或转让。
