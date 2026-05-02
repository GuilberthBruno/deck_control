O schema é gerenciado pelo **Peewee** (`create_tables()` em `app/models/orm.py`).

Não usamos migrações Alembic neste projeto para manter compatibilidade com ambientes Windows/Python 32-bit sem dependências nativas pesadas.

Para alterações de schema: edite os modelos em `app/models/orm.py` e use migração manual (export/import SQL) em produção se necessário.
