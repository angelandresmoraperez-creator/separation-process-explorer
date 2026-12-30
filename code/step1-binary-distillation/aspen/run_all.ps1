# Runs every .inp file in this folder with the Aspen Plus V15 engine and keeps the reports.
$src = $PSScriptRoot
$w = "$env:TEMP\aspen-run"; New-Item -ItemType Directory -Force $w | Out-Null; Set-Location $w
$eng = 'C:\Program Files\AspenTech\Aspen Plus V15.0\Engine\Xeq\aspen.exe'
$list = Get-ChildItem $src -Filter *.inp
if ($only) { $list = $list | Where-Object { $only -contains $_.BaseName } }   # set $only first to run a subset
foreach ($f in $list) {
  Copy-Item $f.FullName $w -Force
  $t = (Measure-Command { & $eng $f.Name 2>&1 | Out-File "$($f.BaseName).log" }).TotalSeconds
  foreach ($e in 'rep','his','log') { if (Test-Path "$($f.BaseName).$e") { Copy-Item "$($f.BaseName).$e" $src -Force } }
  "{0}: {1:n0} s, report {2:n0} kB" -f $f.BaseName, $t, ((Get-Item "$($f.BaseName).rep" -EA 0).Length/1kb)
}
'ALL DONE'
