$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $projectRoot '无水印新宿决战_哔哩哔哩_bilibili(1).mp4'
$reconstruction = Join-Path $projectRoot 'output\新宿决战_矢量逐帧代码重绘.mp4'
$output = Join-Path $projectRoot 'output\新宿决战_原片与复刻并排对比.mp4'
$ffmpeg = if ($env:FFMPEG_EXE) { $env:FFMPEG_EXE } else { 'ffmpeg' }

foreach ($path in @($source, $reconstruction)) {
    if (-not (Test-Path -LiteralPath $path)) { throw "找不到输入视频：$path" }
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $output) | Out-Null

$filter = '[0:v]setpts=PTS-STARTPTS,pad=1930:1080:0:0:color=0x151821[original];[1:v]setpts=PTS-STARTPTS[rebuild];[original][rebuild]hstack=inputs=2:shortest=1[v]'
& $ffmpeg -hide_banner -y -i $source -i $reconstruction -filter_complex $filter -map '[v]' -map '0:a:0?' -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart $output
if ($LASTEXITCODE -ne 0) { throw "FFmpeg 渲染失败，退出代码：$LASTEXITCODE" }
Write-Host "已生成：$output"
