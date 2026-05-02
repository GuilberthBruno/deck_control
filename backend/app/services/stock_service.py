"""Regras de estoque: custo médio ponderado, compras e baixa por ficha técnica."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Sequence

from app.models.orm import (
    BaixaVenda,
    Compra,
    CompraItem,
    FichaTecnica,
    Insumo,
    MovimentoEstoque,
    MovimentoTipo,
    Usuario,
)
from app.services import audit


def custo_medio_ponderado(
    qtd_atual: float, custo_atual: float, qtd_compra: float, preco_unitario: float
) -> float:
    total = qtd_atual + qtd_compra
    if total <= 0:
        return 0.0
    return (qtd_atual * custo_atual + qtd_compra * preco_unitario) / total


def registrar_compra(
    *,
    usuario: Usuario,
    loja_id: int,
    fornecedor_id: int | None,
    data: date,
    observacoes: str | None,
    itens: Sequence[tuple[int, float, float]],
) -> Compra:
    compra = Compra.create(
        loja_id=loja_id,
        fornecedor_id=fornecedor_id,
        data=data,
        observacoes=observacoes,
        criado_por=usuario,
    )

    for insumo_id, qtd, preco in itens:
        if qtd <= 0:
            raise ValueError("Quantidade deve ser positiva")
        ins = Insumo.get_or_none((Insumo.id == insumo_id) & (Insumo.loja_id == loja_id))
        if not ins:
            raise ValueError(f"Insumo {insumo_id} não encontrado")

        antes_q = float(ins.qtd_atual)
        antes_cm = float(ins.custo_medio)
        novo_cm = custo_medio_ponderado(antes_q, antes_cm, qtd, preco)
        ins.qtd_atual = round(antes_q + qtd, 6)
        ins.custo_medio = round(novo_cm, 6)
        ins.save()

        CompraItem.create(
            loja_id=loja_id,
            compra=compra,
            insumo=ins,
            qtd=qtd,
            preco_unitario=preco,
        )
        MovimentoEstoque.create(
            loja_id=loja_id,
            insumo=ins,
            tipo=MovimentoTipo.compra.value,
            qtd=qtd,
            custo_unit=preco,
            origem="compra",
            origem_id=compra.id,
            usuario=usuario,
        )

    audit.log(
        usuario=usuario,
        acao="compra_registrada",
        entidade="compras",
        entidade_id=compra.id,
        payload={"itens": len(itens)},
    )
    return compra


def registrar_baixa_venda(
    *,
    usuario: Usuario,
    loja_id: int,
    data: date,
    linhas: Sequence[tuple[int, float]],
) -> list[BaixaVenda]:
    criadas: list[BaixaVenda] = []

    for produto_id, qtd in linhas:
        if qtd <= 0:
            continue
        fichas = list(
            FichaTecnica.select().where(
                (FichaTecnica.produto_id == produto_id) & (FichaTecnica.loja_id == loja_id)
            )
        )
        if not fichas:
            raise ValueError(f"Produto {produto_id} sem ficha técnica")

        bv = BaixaVenda.create(
            loja_id=loja_id,
            data=data,
            produto_id=produto_id,
            qtd=qtd,
            criado_por=usuario,
        )
        criadas.append(bv)

        for ft in fichas:
            ins = Insumo.get_by_id(ft.insumo_id)
            consumo = round(float(ft.qtd_consumida) * float(qtd), 6)
            if float(ins.qtd_atual) < consumo:
                raise ValueError(
                    f"Estoque insuficiente do insumo '{ins.nome}' (tem {ins.qtd_atual}, precisa {consumo})"
                )
            cm = float(ins.custo_medio)
            ins.qtd_atual = round(float(ins.qtd_atual) - consumo, 6)
            ins.save()
            MovimentoEstoque.create(
                loja_id=loja_id,
                insumo=ins,
                tipo=MovimentoTipo.venda.value,
                qtd=consumo,
                custo_unit=cm,
                origem="baixa_venda",
                origem_id=bv.id,
                usuario=usuario,
            )

    audit.log(
        usuario=usuario,
        acao="baixa_venda",
        entidade="baixas_venda",
        entidade_id=None,
        payload={"data": str(data), "linhas": len(linhas)},
    )
    return criadas


def cmv_periodo(loja_id: int, inicio: date, fim: date) -> float:
    t0 = datetime.combine(inicio, time.min)
    t1 = datetime.combine(fim, time.max)
    q = MovimentoEstoque.select().where(
        (MovimentoEstoque.loja_id == loja_id)
        & (MovimentoEstoque.tipo == MovimentoTipo.venda.value)
        & (MovimentoEstoque.created_at >= t0)
        & (MovimentoEstoque.created_at <= t1)
    )
    total = 0.0
    for m in q:
        total += float(m.qtd) * float(m.custo_unit)
    return round(total, 2)
