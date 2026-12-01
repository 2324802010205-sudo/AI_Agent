<#
Ghi màn hình + micro bằng FFmpeg (đã cài qua winget), mã hóa H.264/AAC đúng cấu hình nộp bài.
  .\record-demo.ps1 -ListDevices                       # liệt kê micro
  .\record-demo.ps1 -Mic "Microphone (…)" -Out demo.mp4 # bắt đầu ghi; nhấn Q trong cửa sổ này để dừng
  .\record-demo.ps1 -Verify demo.mp4                    # đo thời lượng, dung lượng, codec và so với giới hạn
Ghi toàn bộ màn hình chính ở 1920x1080, 30 fps, ~1200 kb/s hình + 96 kb/s tiếng.
#>
param([switch]$ListDevices, [string]$Mic, [string]$Out = "AgentScope_SkillGuard_demo.mp4", [string]$Verify, [int]$Seconds = 0)
$ff = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter ffmpeg.exe -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
$fp = Join-Path (Split-Path $ff) "ffprobe.exe"
if (-not $ff) { throw "Chưa thấy ffmpeg. Chạy: winget install Gyan.FFmpeg" }
if ($ListDevices) { & $ff -hide_banner -list_devices true -f dshow -i dummy 2>&1 | Select-String "audio|DirectShow"; return }
if ($Verify) {
  $j = & $fp -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height,r_frame_rate -of json $Verify | ConvertFrom-Json
  $dur = [double]$j.format.duration; $mb = [double]$j.format.size / 1MB
  "thời lượng : {0:N1} s ({1:N1} phút)  -> {2}" -f $dur, ($dur/60), $(if ($dur -lt 600) { "ĐẠT (< 10 phút)" } else { "KHÔNG ĐẠT" })
  "dung lượng : {0:N1} MB  -> {1}" -f $mb, $(if ($mb -lt 100) { "ĐẠT (< 100 MB)" } else { "KHÔNG ĐẠT" })
  "luồng      : " + (($j.streams | ForEach-Object { "$($_.codec_name) $($_.width)x$($_.height) $($_.r_frame_rate)" }) -join " | ")
  return
}
if (-not $Mic) { throw "Cần -Mic. Chạy -ListDevices để lấy tên." }
$args = @("-y", "-f", "gdigrab", "-framerate", "30", "-i", "desktop", "-f", "dshow", "-i", "audio=$Mic",
  "-c:v", "libx264", "-preset", "veryfast", "-b:v", "1200k", "-maxrate", "1500k", "-bufsize", "3000k", "-pix_fmt", "yuv420p", "-g", "60",
  "-vf", "scale=1920:1080:flags=lanczos", "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-movflags", "+faststart")
if ($Seconds -gt 0) { $args += @("-t", "$Seconds") }
& $ff @args $Out
