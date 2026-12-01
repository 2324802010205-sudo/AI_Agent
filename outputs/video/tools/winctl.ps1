<#
Đặt một cửa sổ sao cho VÙNG KHÁCH (client area) nằm đúng X,Y,W,H theo pixel vật lý, rồi đưa lên trước.
  winctl.ps1 -ProcId 1234 -X 0 -Y 0 -W 1920 -H 1080 [-Topmost] [-Release]
  winctl.ps1 -Title "Excel" ...
In ra "hwnd=… client=x,y,w,h". Chỉ thao tác cửa sổ; không đọc nội dung. Không gửi phím (phím Alt làm WebView2 treo).
#>
param([int64]$Hwnd = 0, [int]$ProcId = 0, [string]$Title = "", [int]$X = 0, [int]$Y = 0, [int]$W = 1920, [int]$H = 1080, [switch]$Topmost, [switch]$Release, [switch]$Minimize)
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W32 {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref PT p);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct PT { public int X, Y; }
}
"@
[W32]::SetProcessDPIAware() | Out-Null
$hw = if ($Hwnd -ne 0) { [IntPtr]$Hwnd } else { [IntPtr]::Zero }
for ($i = 0; $i -lt 60 -and $hw -eq [IntPtr]::Zero; $i++) {
  if ($ProcId -gt 0) { $p = Get-Process -Id $ProcId -ErrorAction SilentlyContinue; if ($p) { $p.Refresh(); $hw = $p.MainWindowHandle } }
  elseif ($Title) { $p = Get-Process | Where-Object { $_.MainWindowTitle -like "*$Title*" -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1; if ($p) { $hw = $p.MainWindowHandle } }
  if ($hw -eq [IntPtr]::Zero) { Start-Sleep -Milliseconds 250 }
}
if ($hw -eq [IntPtr]::Zero) { throw "Window not found" }
if ($Minimize) { [W32]::ShowWindow($hw, 6) | Out-Null; "hwnd=$hw minimized"; return }
[W32]::ShowWindow($hw, 9) | Out-Null
$after = if ($Topmost) { [IntPtr](-1) } elseif ($Release) { [IntPtr](-2) } else { [IntPtr]::Zero }
$flags = if ($after -eq [IntPtr]::Zero) { 0x0004 } else { 0x0000 }
function Client { $c = New-Object W32+RECT; [W32]::GetClientRect($hw, [ref]$c) | Out-Null; $pt = New-Object W32+PT; [W32]::ClientToScreen($hw, [ref]$pt) | Out-Null; return @($pt.X, $pt.Y, $c.R, $c.B) }
$wx = $X; $wy = $Y; $ww = $W; $wh = $H
for ($k = 0; $k -lt 3; $k++) {
  [W32]::SetWindowPos($hw, $after, $wx, $wy, $ww, $wh, $flags) | Out-Null
  Start-Sleep -Milliseconds 250
  $c = Client
  $dx = $X - $c[0]; $dy = $Y - $c[1]; $dw = $W - $c[2]; $dh = $H - $c[3]
  if ($dx -eq 0 -and $dy -eq 0 -and $dw -eq 0 -and $dh -eq 0) { break }
  $wx += $dx; $wy += $dy; $ww += $dw; $wh += $dh
}
[W32]::SetForegroundWindow($hw) | Out-Null
Start-Sleep -Milliseconds 300
$c = Client
"hwnd={0} client={1},{2},{3},{4}" -f $hw, $c[0], $c[1], $c[2], $c[3]
