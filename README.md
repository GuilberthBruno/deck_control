# Deck v2 — Faturamento, estoque e Google Sheets

Monorepo com **API FastAPI + Peewee (SQLite)** e **frontend React (Vite)**. Mantém sincronização com planilha no Google Sheets. App desktop legado em [`legacy/`](legacy/).

## Requisitos

- **Python 3.11+** (recomendado **64-bit** no Windows para melhor desempenho de criptografia).
- **Node.js 20+** (para o frontend).
- JSON de **service account** do Google com acesso à planilha (coloque em `secrets/planilha-deck.json` — não commite).

## Configuração rápida

1. Copie [`.env.example`](.env.example) para `backend/.env` (ou `.env` na raiz) e ajuste `DECK_SECRET_KEY`, `DECK_CREDENTIALS_PATH`, etc.

2. Backend:

```powershell
cd backend
python -m pip install -e ".[dev]"
```

3. Frontend:

```powershell
cd frontend
npm install
npm run build
```

4. Subir a API (com SPA estático servido na porta 8000):

```powershell
# Na raiz do repositório
.\scripts\start_server.ps1
```

Ou manualmente:

```powershell
cd backend
$env:DECK_STATIC_DIR = "..\frontend\dist"   # após npm run build
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

5. Acesse `http://localhost:8000` (ou `http://<IP-da-máquina>:8000` na LAN).

**Login inicial** (seed): e-mail `admin@deck.local` e senha `DECK_BOOTSTRAP_ADMIN_PASSWORD` do `.env` (padrão `admin123` — **altere em produção**).

## Desenvolvimento (hot reload frontend)

Terminal 1 — API:

```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Terminal 2 — Vite (proxy `/api` → backend):

```powershell
cd frontend
npm run dev
```

Abra `http://localhost:5173`.

## Rede local e firewall

- Reservar **IP fixo** no roteador para o PC que hospeda o serviço.
- Liberar porta **8000** no Firewall do Windows (exemplo em [`scripts/install_service.ps1`](scripts/install_service.ps1)).
- Opcional: **HTTPS local** com [mkcert](https://github.com/FiloSottile/mkcert) para acessos de celular sem aviso de certificado.

## Importação da planilha antiga

```powershell
python scripts/import_legacy.py --credentials secrets/planilha-deck.json --spreadsheet "Faturamento_Deck"
```

## App legado (Qt)

```powershell
cd legacy
python main.py
```

## Testes

```powershell
cd backend
pytest tests -q

cd ..\frontend
npm test
```

## Arquitetura (resumo)

- **SQLite** (`data/deck.db`): usuários, estoque, compras, `vendas_dia`, baixas de venda, auditoria.
- **Worker APScheduler**: sincroniza `vendas_dia` → Google Sheets a cada 60s; backup diário do `.db`; upload semanal opcional para Drive (`DECK_DRIVE_BACKUP_FOLDER_ID`).
- **Perfis**: `admin`, `gerente`, `garcom` (JWT access + refresh).

## Schema / migrações

O ORM é **Peewee**; tabelas são criadas com `create_tables()`. Ver [`backend/alembic/README.md`](backend/alembic/README.md).

## Problemas comuns

- **401 no Google Sheets**: compartilhe a planilha com o e-mail da service account.
- **CORS**: inclua a origem do Vite em `DECK_CORS_ORIGINS`.
- **Python 32-bit**: o projeto foi testado com **Peewee** (sem SQLAlchemy/greenlet) para evitar compilação nativa; ainda assim, prefira Python 64-bit.
