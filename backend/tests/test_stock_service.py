from app.services.stock_service import custo_medio_ponderado


def test_custo_medio_ponderado() -> None:
    assert custo_medio_ponderado(10, 5.0, 10, 7.0) == (10 * 5 + 10 * 7) / 20
    assert custo_medio_ponderado(0, 0, 5, 12) == 12.0
    assert custo_medio_ponderado(0, 0, 0, 5) == 0.0
