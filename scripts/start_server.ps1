# Inicia API + serve frontend estático (opcional)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

$dist = Join-Path $PSScriptRoot "..\frontend\dist"
if (Test-Path $dist) {
    $env:DECK_STATIC_DIR = (Resolve-Path $dist).Path
} else {
    Write-Host "AVISO: frontend\dist nao encontrado. Rode: cd frontend; npm run build"
}

Set-Location backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
