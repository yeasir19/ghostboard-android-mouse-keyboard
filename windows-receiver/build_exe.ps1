$ErrorActionPreference = "Stop"
$receiverDir = $PSScriptRoot
$repoDir = Split-Path $receiverDir -Parent
$releaseDir = Join-Path $repoDir "release"
$workDir = Join-Path $receiverDir ".build-work"
$venvDir = Join-Path $receiverDir ".build-venv"
New-Item -ItemType Directory -Force $releaseDir, $workDir | Out-Null
$pythonLauncher = Get-Command py -ErrorAction SilentlyContinue
if (-not $pythonLauncher) { throw "Python 3.13 is required to build the EXE. Install Python, then run this script again." }

if (-not (Test-Path (Join-Path $venvDir "Scripts\python.exe"))) {
    py -3.13 -m venv $venvDir
}
$python = Join-Path $venvDir "Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install pyinstaller==6.22.3 pystray==0.19.5 pillow==13.0.0
& $python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name GhostBoardReceiver `
    --collect-all pystray --collect-all PIL `
    --specpath $workDir `
    --distpath $releaseDir `
    --workpath $workDir `
    (Join-Path $receiverDir "tray_app.py")
Write-Host "Built: $(Join-Path $releaseDir 'GhostBoardReceiver.exe')"
