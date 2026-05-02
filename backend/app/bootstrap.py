from app.config import get_settings
from app.models.orm import (
    Categoria,
    CategoriaTipo,
    FormaPagamento,
    Loja,
    Unidade,
    UserRole,
    Usuario,
)
from app.auth.security import hash_password


def seed_if_empty() -> None:
    if Loja.select().count() == 0:
        Loja.create(nome="Principal")

    loja = Loja.get_by_id(1)

    lid = loja.id
    if FormaPagamento.select().where(FormaPagamento.loja_id == lid).count() == 0:
        FormaPagamento.insert_many(
            [
                {
                    "loja_id": lid,
                    "slug": "pix",
                    "nome": "Pix",
                    "taxa_percentual": 0,
                    "coluna_sheet": "B",
                },
                {
                    "loja_id": lid,
                    "slug": "ifood",
                    "nome": "iFood",
                    "taxa_percentual": 15,
                    "coluna_sheet": "C",
                },
                {
                    "loja_id": lid,
                    "slug": "cartao",
                    "nome": "Cartão",
                    "taxa_percentual": 0,
                    "coluna_sheet": "D",
                },
                {
                    "loja_id": lid,
                    "slug": "especie",
                    "nome": "Espécie",
                    "taxa_percentual": 0,
                    "coluna_sheet": "E",
                },
            ]
        ).execute()

    if Unidade.select().where(Unidade.loja_id == lid).count() == 0:
        Unidade.insert_many(
            [
                {"loja_id": lid, "sigla": "un", "nome": "Unidade"},
                {"loja_id": lid, "sigla": "kg", "nome": "Quilograma"},
                {"loja_id": lid, "sigla": "g", "nome": "Grama"},
                {"loja_id": lid, "sigla": "L", "nome": "Litro"},
                {"loja_id": lid, "sigla": "ml", "nome": "Mililitro"},
            ]
        ).execute()

    if Categoria.select().where(Categoria.loja_id == lid).count() == 0:
        Categoria.insert_many(
            [
                {"loja_id": lid, "nome": "Geral Insumos", "tipo": CategoriaTipo.insumo.value},
                {"loja_id": lid, "nome": "Cardápio", "tipo": CategoriaTipo.produto.value},
            ]
        ).execute()

    s = get_settings()
    if Usuario.select().count() == 0:
        Usuario.create(
            loja=loja,
            email=s.bootstrap_admin_email,
            nome="Administrador",
            senha_hash=hash_password(s.bootstrap_admin_password),
            role=UserRole.admin.value,
            ativo=True,
        )
