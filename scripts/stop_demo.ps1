# Stops the NeuroLens demo started by run_demo.ps1 (server on port 8000 and the public tunnel).
Get-Process cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force -Confirm:$false
$c = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($c) { Stop-Process -Id $c.OwningProcess -Force -Confirm:$false -ErrorAction SilentlyContinue }
Write-Host "NeuroLens demo stopped."
