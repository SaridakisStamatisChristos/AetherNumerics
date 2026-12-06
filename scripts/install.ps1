param([string]$Wheelhouse = "", [string]$Lockfile = "", [string]$Python = "python")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Venv = if ($env:AETHER_VENV) { $env:AETHER_VENV } else { Join-Path $Root ".venv" }
& $Python -c 'import sys; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) else "Use Python 3.11 or 3.12")'
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python -m venv $Venv
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$Exe = Join-Path $Venv "Scripts\python.exe"
if ($Wheelhouse -or $Lockfile) {
    if (!$Wheelhouse -or !$Lockfile) { throw "Both Wheelhouse and Lockfile are required." }
    & $Exe -m pip install --no-index --only-binary=:all: --find-links $Wheelhouse --require-hashes -r $Lockfile
} else { & $Exe -m pip install --only-binary=:all: "$Root[studio]" }
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Exe -m aethernumerics.cli doctor --json
exit $LASTEXITCODE
