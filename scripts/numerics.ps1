$Root = Split-Path -Parent $PSScriptRoot
$Venv = if ($env:AETHER_VENV) { $env:AETHER_VENV } else { Join-Path $Root ".venv" }
& (Join-Path $Venv "Scripts\python.exe") -m aethernumerics.cli @args
exit $LASTEXITCODE
