<#
Ghép lời đọc của bạn vào video im lặng AgentScope_Demo.mp4 (không mã hóa lại phần hình, chỉ thêm tiếng; nếu lời đọc ngắn hơn, phần cuối để im lặng, video vẫn đủ 8:40).
  powershell -File add-voiceover.ps1 -Audio "C:\duong\dan\loi-doc.wav"                # ra AgentScope_Demo_voice.mp4
  powershell -File add-voiceover.ps1 -Audio loi-doc.m4a -Delay 0.5 -Out ban-nop.mp4   # lời đọc bắt đầu trễ 0,5 giây
Tiếng được mã hóa AAC 96 kb/s, đơn kênh (mono) cho nhẹ; kết quả luôn được kiểm tra < 10 phút và < 100 MB.
#>
param(
  [Parameter(Mandatory = $true)][string]$Audio,
  [string]$Video = "",
  [string]$Out = "",
  [double]$Delay = 0,
  [int]$AudioKbps = 96
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Video) { $Video = Join-Path (Split-Path -Parent $here) 'AgentScope_Demo.mp4' }
if (-not $Out) { $Out = Join-Path (Split-Path -Parent $here) 'AgentScope_Demo_voice.mp4' }
$ffmpeg = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg_*\ffmpeg-*\bin\ffmpeg.exe" | Select-Object -First 1).FullName
$ffprobe = Join-Path (Split-Path $ffmpeg) 'ffprobe.exe'
if (-not (Test-Path $Audio)) { throw "Không thấy tệp âm thanh: $Audio" }
if (-not (Test-Path $Video)) { throw "Không thấy video: $Video" }
$vd = [double](& $ffprobe -v error -show_entries format=duration -of csv=p=0 $Video)
$ad = [double](& $ffprobe -v error -show_entries format=duration -of csv=p=0 $Audio)
"Video: {0:N1} s   Lời đọc: {1:N1} s   Trễ: {2} s" -f $vd, $ad, $Delay
if (($ad + $Delay) -gt ($vd + 0.5)) { Write-Warning ("Lời đọc dài hơn video {0:N1} s; phần thừa sẽ bị cắt. Hãy đọc nhanh hơn hoặc cắt bớt câu." -f (($ad + $Delay) - $vd)) }
$delayMs = [int]($Delay * 1000)
& $ffmpeg -hide_banner -loglevel error -y -i $Video -i $Audio `
  -filter_complex "[1:a]adelay=${delayMs}:all=1,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,pan=mono|c0=0.5*c0+0.5*c1,apad[a]" `
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a "${AudioKbps}k" -ac 1 -t $vd -movflags +faststart $Out
if ($LASTEXITCODE -ne 0) { throw "ffmpeg lỗi ($LASTEXITCODE)" }
$f = Get-Item $Out
$od = [double](& $ffprobe -v error -show_entries format=duration -of csv=p=0 $Out)
"{0}: {1:N1} s, {2:N1} MB" -f $f.FullName, $od, ($f.Length / 1MB)
if ($od -ge 600 -or $f.Length -ge 100MB) { Write-Warning "VƯỢT giới hạn (< 10 phút, < 100 MB)!" } else { "ĐẠT giới hạn: < 10 phút và < 100 MB" }
