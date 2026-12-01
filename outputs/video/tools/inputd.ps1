# Persistent input helper for the demo recorder: smooth real cursor motion, clicks and wheel on the primary
# monitor (physical pixels). Reads one command per line on stdin, answers "ok ..." per line.
#   M x y ms   smooth move        C   left click        W n   wheel notches (+up/-down)
#   H x y      root window handle under a point        P   cursor position        Q   quit
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Diagnostics; using System.Threading;
public static class In {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, int data, UIntPtr extra);
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
  [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(POINT p);
  [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint f);
  [DllImport("winmm.dll")] public static extern uint timeBeginPeriod(uint ms);
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [StructLayout(LayoutKind.Sequential)] public struct RC { public int L, T, R, B; }
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc p, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RC r);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, System.Text.StringBuilder s, int n);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h, int a, out int v, int size);
  // Windows ABOVE `front` in z-order that are visible, not cloaked, and intersect the frame (0,0,fw,fh), excluding `allowed`.
  public static string Above(long front, string allowedCsv, string pidsCsv, int fw, int fh) {
    var pids = new System.Collections.Generic.HashSet<uint>();
    foreach (var a in pidsCsv.Split(',')) { uint v; if (uint.TryParse(a, out v)) pids.Add(v); }
    var allowed = new System.Collections.Generic.HashSet<long>();
    foreach (var a in allowedCsv.Split(',')) { long v; if (long.TryParse(a, out v)) allowed.Add(v); }
    var found = new System.Collections.Generic.List<string>(); bool reached = false;
    EnumWindows(delegate (IntPtr h, IntPtr l) {
      if (reached) return true;
      long id = h.ToInt64(); if (id == front) { reached = true; return true; }
      if (allowed.Contains(id) || !IsWindowVisible(h)) return true;
      int cloaked; DwmGetWindowAttribute(h, 14, out cloaked, 4); if (cloaked != 0) return true;
      RC r; GetWindowRect(h, out r); if (r.R <= 0 || r.B <= 0 || r.L >= fw || r.T >= fh || r.R - r.L < 2 || r.B - r.T < 2) return true;
      uint pid; GetWindowThreadProcessId(h, out pid); if (pids.Contains(pid)) return true;
      var cn = new System.Text.StringBuilder(80); GetClassName(h, cn, 80); string c = cn.ToString();
      if (c == "Progman" || c == "WorkerW") return true;
      found.Add(id + ":" + pid + ":" + c + ":" + r.L + "," + r.T + "," + r.R + "," + r.B); return true;
    }, IntPtr.Zero);
    return found.Count == 0 ? "none" : string.Join("|", found);
  }
  static int W, H;
  public static void Init() { SetProcessDPIAware(); timeBeginPeriod(1); W = GetSystemMetrics(0); H = GetSystemMetrics(1); }
  static void Abs(int x, int y) { mouse_event(0x8001, (int)Math.Round(x * 65535.0 / (W - 1)), (int)Math.Round(y * 65535.0 / (H - 1)), 0, UIntPtr.Zero); }
  public static string Pos() { POINT p; GetCursorPos(out p); return p.X + " " + p.Y; }
  public static void Move(int x, int y, int ms) {
    POINT s; GetCursorPos(out s); var sw = Stopwatch.StartNew();
    if (ms <= 0) { Abs(x, y); return; }
    while (true) {
      double t = Math.Min(1.0, sw.ElapsedMilliseconds / (double)ms);
      double e = t * t * t * (t * (t * 6 - 15) + 10);          // smootherstep: gentle start and stop
      Abs((int)Math.Round(s.X + (x - s.X) * e), (int)Math.Round(s.Y + (y - s.Y) * e));
      if (t >= 1.0) break; Thread.Sleep(7);
    }
  }
  public static void Click() { mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero); Thread.Sleep(70); mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero); }
  public static void Wheel(int notches) { int n = Math.Abs(notches); for (int i = 0; i < n; i++) { mouse_event(0x0800, 0, 0, notches > 0 ? 120 : -120, UIntPtr.Zero); Thread.Sleep(45); } }
  public static string Probe(int x, int y) { POINT p; p.X = x; p.Y = y; IntPtr h = WindowFromPoint(p); if (h == IntPtr.Zero) return "0:0:none"; IntPtr r = GetAncestor(h, 2); if (r == IntPtr.Zero) r = h; uint pid; GetWindowThreadProcessId(r, out pid); var cn = new System.Text.StringBuilder(80); GetClassName(r, cn, 80); return r.ToInt64() + ":" + pid + ":" + cn; }
  public static string PidOf(long hwnd) { uint pid; GetWindowThreadProcessId(new IntPtr(hwnd), out pid); return pid.ToString(); }
  public static string Under(int x, int y) { POINT p; p.X = x; p.Y = y; IntPtr h = WindowFromPoint(p); if (h == IntPtr.Zero) return "0"; return GetAncestor(h, 2).ToInt64().ToString(); }
}
"@
[In]::Init()
while (($line = [Console]::In.ReadLine()) -ne $null) {
  $a = $line.Trim().Split(' ')
  switch ($a[0]) {
    'M' { [In]::Move([int]$a[1], [int]$a[2], [int]$a[3]); "ok $([In]::Pos())" }
    'C' { [In]::Click(); 'ok' }
    'W' { [In]::Wheel([int]$a[1]); 'ok' }
    'H' { "ok $([In]::Under([int]$a[1], [int]$a[2]))" }
    'P' { "ok $([In]::Pos())" }
    'U' { "ok $([In]::Probe([int]$a[1], [int]$a[2]))" }
    'I' { "ok $([In]::PidOf([long]$a[1]))" }
    'L' { "ok $([In]::Above([long]$a[1], $a[2], $a[3], 1920, 1080))" }
    'Q' { 'ok'; break }
    default { "err unknown" }
  }
  [Console]::Out.Flush()
}
