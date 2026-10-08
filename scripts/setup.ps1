# One-time setup on a new Windows laptop: Python environment, packages, and the web build of the app.
# Requirements: Python 3.10, 3.11 or 3.12 (python.org) and Node.js 20+ (nodejs.org). Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1      (or double-click SETUP.bat)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo

function Find-Python {
    foreach ($v in "3.12", "3.11", "3.10") {
        try { $exe = & py "-$v" -c "import sys; print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and $exe) { return $exe.Trim() } } catch {}
    }
    try {
        $ver = & python -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($ver -in "3.10", "3.11", "3.12") { return (& python -c "import sys; print(sys.executable)").Trim() }
    } catch {}
    return $null
}

Write-Host "1/4  Looking for Python 3.10-3.12..." -ForegroundColor Cyan
$py = Find-Python
if (-not $py) { Write-Host "Python 3.10, 3.11 or 3.12 not found. Install it from https://www.python.org/downloads/ (tick 'Add to PATH') and run setup again." -ForegroundColor Red; exit 1 }
Write-Host "     using $py"

Write-Host "2/4  Creating the project environment (.venv)..." -ForegroundColor Cyan
if (-not (Test-Path "$Repo\.venv\Scripts\python.exe")) { & $py -m venv "$Repo\.venv" }
$vpy = "$Repo\.venv\Scripts\python.exe"
& $vpy -m pip install --upgrade pip --quiet

Write-Host "3/4  Installing Python packages (first time: 5-10 minutes)..." -ForegroundColor Cyan
& $vpy -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -r "$Repo\ml\requirements.txt"
if ($LASTEXITCODE -ne 0) { Write-Host "Installing the ML packages failed (see above)." -ForegroundColor Red; exit 1 }
& $vpy -m pip install -e "$Repo\ml" "fastapi>=0.115" "uvicorn>=0.30" "pydantic>=2" "httpx>=0.27" "pytest>=8" "pymongo>=4.8" "PyJWT>=2.9" "cryptography>=43" "mongomock>=4.2" "playwright>=1.45" "segno>=1.6"
if ($LASTEXITCODE -ne 0) { Write-Host "Installing the API packages failed (see above)." -ForegroundColor Red; exit 1 }

Write-Host "4/4  Installing the app and building its web version..." -ForegroundColor Cyan
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { Write-Host "Node.js not found. Install the LTS version from https://nodejs.org and run setup again." -ForegroundColor Red; exit 1 }
Push-Location "$Repo\mobile"
npm ci
if ($LASTEXITCODE -ne 0) { Pop-Location; Write-Host "npm install failed (see above)." -ForegroundColor Red; exit 1 }
npx expo export --platform web
Pop-Location

Write-Host ""
Write-Host "Setup complete. Double-click 'RUN DEMO.bat' (this laptop) or 'RUN PUBLIC DEMO.bat' (link for phones)." -ForegroundColor Green
