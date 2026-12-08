# Starts NeuroLens (app + server on one address) and opens it. With -Public, also opens a free public link
# (Cloudflare quick tunnel, no account) that works on any phone while this laptop is on.
#   powershell -ExecutionPolicy Bypass -File scripts\run_demo.ps1 [-Public]
param([switch]$Public)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$vpy = "$Repo\.venv\Scripts\python.exe"
$tools = "$Repo\tools"
if (-not (Test-Path $vpy)) { Write-Host "Run SETUP.bat first." -ForegroundColor Red; exit 1 }
if (-not (Test-Path "$Repo\mobile\dist\index.html")) { Write-Host "The web app is not built yet. Run SETUP.bat first." -ForegroundColor Red; exit 1 }
New-Item -ItemType Directory -Force $tools | Out-Null

& "$PSScriptRoot\stop_demo.ps1" | Out-Null

Write-Host "Starting NeuroLens (first start takes about 30 seconds)..." -ForegroundColor Cyan
$env:NEUROLENS_WEB_DIR = "$Repo\mobile\dist"
# Database: put a MongoDB Atlas connection string in database.txt (repo root, never committed) to store sessions there;
# without it, sessions are stored encrypted in api\storage_data on this laptop.
if (Test-Path "$Repo\database.txt") { $env:MONGODB_URI = (Get-Content "$Repo\database.txt" -Raw).Trim(); Write-Host "Database: MongoDB (from database.txt)" -ForegroundColor Cyan }
else { Remove-Item Env:MONGODB_URI -ErrorAction SilentlyContinue; Write-Host "Database: encrypted files in api\storage_data" -ForegroundColor Cyan }
Start-Process -FilePath $vpy -ArgumentList "-m", "uvicorn", "neurolens_api.main:app", "--host", "0.0.0.0", "--port", "8000" `
    -WorkingDirectory "$Repo\api" -WindowStyle Hidden -RedirectStandardOutput "$tools\server.log" -RedirectStandardError "$tools\server.err" | Out-Null
$ok = $false
for ($i = 0; $i -lt 90 -and -not $ok; $i++) {
    Start-Sleep -Seconds 2
    try { $ok = (Invoke-WebRequest "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch {}
}
if (-not $ok) { Write-Host "The server did not start. Details: $tools\server.err" -ForegroundColor Red; exit 1 }
Write-Host "NeuroLens is running on this laptop:  http://localhost:8000" -ForegroundColor Green

if (-not $Public) { Start-Process "http://localhost:8000"; exit 0 }

$cf = "$tools\cloudflared.exe"
if (-not (Test-Path $cf)) {
    Write-Host "Downloading Cloudflare's tunnel tool (one time, about 60 MB)..." -ForegroundColor Cyan
    $ProgressPreference = "SilentlyContinue"   # the progress bar makes Windows PowerShell 5 downloads ~50x slower
    Invoke-WebRequest "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -OutFile "$cf.part" -UseBasicParsing
    Move-Item "$cf.part" $cf -Force             # only a complete download gets the real name
}
Remove-Item "$tools\tunnel.log" -ErrorAction SilentlyContinue
Start-Process -FilePath $cf -ArgumentList "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:8000", "--logfile", "$tools\tunnel.log" -WindowStyle Hidden | Out-Null
$url = $null
for ($i = 0; $i -lt 45 -and -not $url; $i++) {
    Start-Sleep -Seconds 2
    if (Test-Path "$tools\tunnel.log") {
        $m = Select-String -Path "$tools\tunnel.log" -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
        if ($m) { $url = $m.Matches[0].Value }
    }
}
if (-not $url) { Write-Host "Could not open a public link. Details: $tools\tunnel.log" -ForegroundColor Red; exit 1 }
# Wait until the link actually answers before handing it out (new links take a few seconds to go live).
for ($i = 0; $i -lt 30; $i++) { try { if ((Invoke-WebRequest "$url/health" -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200) { break } } catch {}; Start-Sleep -Seconds 2 }
Set-Content -Path "$Repo\DEMO_LINK.txt" -Value $url
# QR code for the panel to scan with their phone cameras (shown full screen)
$qr = "$Repo\DEMO_QR.png"
& $vpy -c "import segno, sys; segno.make(sys.argv[1], error='m').save(sys.argv[2], scale=14, border=3)" $url $qr
Write-Host ""
Write-Host "Public link (phones and other computers):  $url" -ForegroundColor Green
Write-Host "Saved in DEMO_LINK.txt, QR code in DEMO_QR.png. It works while this laptop is on; each start gives a new link."
Start-Process $url
if (Test-Path $qr) { Start-Process $qr }
