# Exemplo: instalar como servico Windows com NSSM (https://nssm.cc/)
# 1) Baixe nssm.exe e coloque no PATH
# 2) Ajuste os caminhos abaixo
$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$Python = (Get-Command python).Source
$Uvicorn = "-m uvicorn app.main:app --host 0.0.0.0 --port 8000"

# Firewall (executar como Administrador)
New-NetFirewallRule -DisplayName "Deck API 8000" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow -ErrorAction SilentlyContinue

Write-Host "Instalando servico DeckApi (ajuste o nome se precisar)..."
nssm install DeckApi $Python $Uvicorn
nssm set DeckApi AppDirectory (Join-Path $RepoRoot "backend")
nssm set DeckApi DisplayName "Deck API"
nssm start DeckApi
Write-Host "Pronto. Acesse http://<IP-desta-maquina>:8000 na rede local."
