# Persistent spreadsheet controller for the demo recorder (the spreadsheet COM server on this PC is WPS Office, a
# shared single instance: it NEVER calls Quit; it only closes the read-only COPIES it opened).
#   OPEN <path>   ACTIVATE <file name>   SHEET <name>   ZOOM <pct>   SELECT <range>   SCROLL <row> <col>
#   FORMULABAR <0|1>   CLOSEALL
$xl = $null
function Out-Ok($t) { [Console]::Out.WriteLine("ok $t"); [Console]::Out.Flush() }
while (($line = [Console]::In.ReadLine()) -ne $null) {
  $a = $line.Trim().Split(' ', 2); $arg = if ($a.Length -gt 1) { $a[1] } else { '' }
  try {
    switch ($a[0]) {
      'OPEN' {
        if (-not $xl) { $xl = New-Object -ComObject Excel.Application; $xl.Visible = $true; $xl.DisplayAlerts = $false }
        $null = $xl.Workbooks.Open($arg, 0, $true)
        Out-Ok "opened $($xl.Workbooks.Count)"
      }
      'ACTIVATE' { $xl.Workbooks.Item($arg).Activate(); $xl.ActiveWindow.ScrollRow = 1; $xl.ActiveWindow.ScrollColumn = 1; Out-Ok 'activated' }
      'SHEET' { $xl.ActiveWorkbook.Worksheets.Item($arg).Activate(); $xl.ActiveWindow.ScrollRow = 1; $xl.ActiveWindow.ScrollColumn = 1; Out-Ok 'sheet' }
      'HIDECOLS' { $xl.ActiveSheet.Range($arg).EntireColumn.Hidden = $true; Out-Ok 'hidden' }
      'ZOOM' { $xl.ActiveWindow.Zoom = [int]$arg; Out-Ok 'zoom' }
      'SELECT' { $xl.ActiveSheet.Range($arg).Select() | Out-Null; $xl.ActiveWindow.ScrollColumn = 1; Out-Ok 'select' }
      'SCROLL' { $p = $arg.Split(' '); $xl.ActiveWindow.ScrollRow = [int]$p[0]; $xl.ActiveWindow.ScrollColumn = [int]$p[1]; Out-Ok 'scroll' }
      'FORMULABAR' { $xl.DisplayFormulaBar = ($arg -eq '1'); Out-Ok 'fb' }
      'CLOSEALL' { if ($xl) { foreach ($i in $xl.Workbooks.Count..1) { $xl.Workbooks.Item($i).Close($false) } }; Out-Ok 'closed'; break }
      default { Out-Ok 'unknown' }
    }
  } catch { [Console]::Out.WriteLine("err $($_.Exception.Message -replace '\s+',' ')"); [Console]::Out.Flush() }
}
