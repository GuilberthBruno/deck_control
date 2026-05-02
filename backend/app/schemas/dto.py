from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.models.orm import UserRole


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    nome: str
    role: str
    loja_id: int

    model_config = {"from_attributes": True}


class UserCreate(BaseModel):
    email: EmailStr
    nome: str
    password: str = Field(min_length=6)
    role: UserRole = UserRole.garcom


class VendaDiaOut(BaseModel):
    id: int
    data: date
    pix: float
    ifood: float
    cartao: float
    especie: float
    observacoes: str | None
    sheets_synced_at: datetime | None

    model_config = {"from_attributes": True}


class LancamentoIn(BaseModel):
    data: date
    forma: Literal["pix", "ifood", "cartao", "especie"]
    modo: Literal["increment", "set_final"]
    valor: float = Field(ge=0)


class InsumoCreate(BaseModel):
    nome: str
    categoria_id: int | None = None
    unidade_id: int | None = None
    qtd_minima: float = 0


class InsumoOut(BaseModel):
    id: int
    nome: str
    qtd_atual: float
    qtd_minima: float
    custo_medio: float
    ativo: bool

    model_config = {"from_attributes": True}


class ProdutoCreate(BaseModel):
    nome: str
    preco_venda: float = 0
    categoria_id: int | None = None


class FichaTecnicaIn(BaseModel):
    insumo_id: int
    qtd_consumida: float = Field(gt=0)


class FornecedorCreate(BaseModel):
    nome: str
    cnpj: str | None = None
    contato: str | None = None
    observacoes: str | None = None


class CompraItemIn(BaseModel):
    insumo_id: int
    qtd: float = Field(gt=0)
    preco_unitario: float = Field(ge=0)


class CompraCreate(BaseModel):
    fornecedor_id: int | None = None
    data: date
    observacoes: str | None = None
    itens: list[CompraItemIn]


class BaixaLinhaIn(BaseModel):
    produto_id: int
    qtd: float = Field(gt=0)


class BaixaVendaIn(BaseModel):
    data: date
    linhas: list[BaixaLinhaIn]
