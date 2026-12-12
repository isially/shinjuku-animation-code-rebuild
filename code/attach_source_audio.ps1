$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $projectRoot '无水印新宿决战_哔哩哔哩_bilibili(1).mp4'
$reconstruction = Join-Path $projectRoot 'output\新宿决战_矢量逐帧代码重绘.mp4'
$output = Join-Path $projectRoot 'output\新宿决战_矢量逐帧代码重绘_原片音轨版.mp4'
$ffmpeg = if ($env:FFMPEG_EXE) { $env:FFMPEG_EXE } else { 'ffmpeg' }

foreach ($path in @($source, $reconstruction)) {
    if (-not (Test-Path -LiteralPath $path)) { throw "找不到输入视频：$path" }
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $output) | Out-Null

# Keep the rendered picture bit-for-bit; replace only its generated audio with
# the original clip's AAC soundtrack.
& $ffmpeg -hide_banner -y -i $reconstruction -i $source -map 0:v:0 -map 1:a:0 -map_metadata 0 -c:v copy -c:a copy -movflags +faststart $output
if ($LASTEXITCODE -ne 0) { throw "FFmpeg 封装失败，退出代码：$LASTEXITCODE" }
Write-Host "已生成：$output"
