$ErrorActionPreference = 'Stop'
$km = Split-Path -Parent $MyInvocation.MyCommand.Path
$files = 'analisis_A_thread.xlsx','analisis_B_data.xlsx','analisis_C_K.xlsx','analisis_D_run.xlsx'
$xl = New-Object -ComObject Excel.Application
$xl.Visible = $false
$xl.DisplayAlerts = $false
try {
  foreach ($f in $files) {
    $wb = $xl.Workbooks.Open((Join-Path $km $f))
    $xl.CalculateFull()
    $ws = $wb.Worksheets.Item('Analisis')
    $ur = $ws.UsedRange
    $nr = $ur.Rows.Count; $nc = $ur.Columns.Count
    $err = 0
    for ($r = 1; $r -le $nr; $r++) {
      for ($c = 1; $c -le $nc; $c++) {
        $t = $ws.Cells.Item($r, $c).Text
        if ($t -match '^#') { $err++; Write-Output "ERROR $f R${r}C${c}: $t" }
      }
    }
    Write-Output "$f : $nr baris x $nc kolom, error=$err, grafik=$($ws.ChartObjects().Count)"
    $wb.Save()
    $wb.Close($false)
  }
} finally {
  $xl.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($xl) | Out-Null
}
