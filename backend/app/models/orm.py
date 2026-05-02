from __future__ import annotations

import enum
from datetime import datetime

from peewee import (
    BooleanField,
    CharField,
    DateField,
    DateTimeField,
    DoubleField,
    ForeignKeyField,
    IntegerField,
    TextField,
    Model,
)

from app.db import db


class UserRole(str, enum.Enum):
    admin = "admin"
    gerente = "gerente"
    garcom = "garcom"


class MovimentoTipo(str, enum.Enum):
    compra = "compra"
    venda = "venda"
    ajuste = "ajuste"
    perda = "perda"


class CategoriaTipo(str, enum.Enum):
    insumo = "insumo"
    produto = "produto"


class BaseModel(Model):
    class Meta:
        database = db


class Loja(BaseModel):
    nome = CharField(max_length=120, default="Principal")


class Usuario(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="usuarios", default=1)
    email = CharField(max_length=255, unique=True, index=True)
    nome = CharField(max_length=120)
    senha_hash = CharField(max_length=255)
    role = CharField(max_length=16, default=UserRole.garcom.value)
    ativo = BooleanField(default=True)
    created_at = DateTimeField(default=datetime.utcnow)


class Categoria(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="categorias", default=1)
    nome = CharField(max_length=120)
    tipo = CharField(max_length=16)


class Unidade(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="unidades", default=1)
    sigla = CharField(max_length=16)
    nome = CharField(max_length=64)


class FormaPagamento(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="formas", default=1)
    slug = CharField(max_length=32, index=True)
    nome = CharField(max_length=64)
    taxa_percentual = DoubleField(default=0.0)
    coluna_sheet = CharField(max_length=4, default="B")

    class Meta:
        indexes = ((("loja", "slug"), True),)


class Insumo(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="insumos", default=1)
    nome = CharField(max_length=200)
    categoria = ForeignKeyField(Categoria, null=True, backref="insumos_cat")
    unidade = ForeignKeyField(Unidade, null=True, backref="insumos_un")
    qtd_atual = DoubleField(default=0.0)
    qtd_minima = DoubleField(default=0.0)
    custo_medio = DoubleField(default=0.0)
    ativo = BooleanField(default=True)


class Fornecedor(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="fornecedores", default=1)
    nome = CharField(max_length=200)
    cnpj = CharField(max_length=32, null=True)
    contato = CharField(max_length=200, null=True)
    observacoes = TextField(null=True)


class Compra(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="compras", default=1)
    fornecedor = ForeignKeyField(Fornecedor, null=True, backref="compras")
    data = DateField()
    observacoes = TextField(null=True)
    criado_por = ForeignKeyField(Usuario, null=True, backref="compras_feitas")
    created_at = DateTimeField(default=datetime.utcnow)


class CompraItem(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="compra_itens", default=1)
    compra = ForeignKeyField(Compra, field="id", backref="itens")
    insumo = ForeignKeyField(Insumo, field="id", backref="como_item")
    qtd = DoubleField()
    preco_unitario = DoubleField()


class Produto(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="produtos", default=1)
    nome = CharField(max_length=200)
    categoria = ForeignKeyField(Categoria, null=True, backref="produtos_cat")
    preco_venda = DoubleField(default=0.0)
    ativo = BooleanField(default=True)


class FichaTecnica(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="fichas", default=1)
    produto = ForeignKeyField(Produto, field="id", backref="fichas")
    insumo = ForeignKeyField(Insumo, field="id", backref="fichas_in")
    qtd_consumida = DoubleField()

    class Meta:
        indexes = ((("produto", "insumo"), True),)


class VendaDia(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="vendas_dia", default=1)
    data = DateField(index=True)
    pix = DoubleField(default=0.0)
    ifood = DoubleField(default=0.0)
    cartao = DoubleField(default=0.0)
    especie = DoubleField(default=0.0)
    observacoes = TextField(null=True)
    sheets_synced_at = DateTimeField(null=True)
    updated_at = DateTimeField(default=datetime.utcnow)

    class Meta:
        indexes = ((("loja", "data"), True),)


class BaixaVenda(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="baixas", default=1)
    data = DateField(index=True)
    produto = ForeignKeyField(Produto, field="id", backref="baixas")
    qtd = DoubleField()
    criado_por = ForeignKeyField(Usuario, null=True, backref="baixas_feitas")
    created_at = DateTimeField(default=datetime.utcnow)


class MovimentoEstoque(BaseModel):
    loja = ForeignKeyField(Loja, field="id", backref="movimentos", default=1)
    insumo = ForeignKeyField(Insumo, field="id", backref="movimentos")
    tipo = CharField(max_length=16)
    qtd = DoubleField()
    custo_unit = DoubleField(default=0.0)
    origem = CharField(max_length=32)
    origem_id = IntegerField(null=True)
    usuario = ForeignKeyField(Usuario, null=True, backref="movimentos_user")
    created_at = DateTimeField(default=datetime.utcnow)


class Auditoria(BaseModel):
    usuario = ForeignKeyField(Usuario, null=True, backref="auditorias")
    acao = CharField(max_length=64)
    entidade = CharField(max_length=64)
    entidade_id = IntegerField(null=True)
    payload_json = TextField(null=True)
    created_at = DateTimeField(default=datetime.utcnow)


def create_tables() -> None:
    db.create_tables(
        [
            Loja,
            Usuario,
            Categoria,
            Unidade,
            FormaPagamento,
            Insumo,
            Fornecedor,
            Compra,
            CompraItem,
            Produto,
            FichaTecnica,
            VendaDia,
            BaixaVenda,
            MovimentoEstoque,
            Auditoria,
        ],
        safe=True,
    )
