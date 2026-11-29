$ErrorActionPreference = 'Stop'
$Skill = Split-Path -Parent $PSScriptRoot
Set-Location $Skill

Write-Host "Skill: $Skill"

Write-Host "`n[1/3] Node dependencies"
npm install --no-audit --no-fund

Write-Host "`n[2/3] Python dependencies"
python -c "import fitz; print('PyMuPDF OK')" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "PyMuPDF missing. Install with:"
  Write-Host "  python -m pip install pymupdf"
}
python -c "import requests, PIL; print('requests/Pillow OK')" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Missing requests/Pillow. Install with:"
  Write-Host "  python -m pip install requests pillow"
}

Write-Host "`n[3/3] Runtime checks"
if ($env:KIMI_API_KEY) { Write-Host "KIMI_API_KEY: set" } else { Write-Host "KIMI_API_KEY: NOT set" }
if ($env:SILICONFLOW_API_KEY) { Write-Host "SILICONFLOW_API_KEY: set" } else { Write-Host "SILICONFLOW_API_KEY: NOT set" }

$edges = @(
  'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
  'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
  'C:\Program Files\Google\Chrome\Application\chrome.exe'
)
$edge = $edges | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($edge) { Write-Host "Browser: $edge" } else { Write-Host "No Edge/Chrome found; pass --edge to measure_overflow.mjs" }

Write-Host "`nDone."
