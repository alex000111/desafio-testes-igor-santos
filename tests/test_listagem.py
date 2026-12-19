"""RF04: listagem, filtros, ordenação e paginação."""
from datetime import date, timedelta

import pytest

from apoio import CPF_B, VIAGENS, campos_com_erro, criar, criar_com_status


def criar_varias(client, quantidade: int) -> list[int]:
    """Uma viagem por dia, a partir de hoje; devolve os ids em ordem de partida."""
    inicio = date(2026, 6, 15)
    return [criar(client, data_partida=(inicio + timedelta(days=i)).isoformat())["id"]
            for i in range(quantidade)]


def listar(client, **parametros) -> dict:
    r = client.get(VIAGENS, params=parametros)
    assert r.status_code == 200, r.text
    return r.json()


def ids(pagina: dict) -> list[int]:
    return [v["id"] for v in pagina["itens"]]


def test_lista_vazia(client):
    assert listar(client) == {
        "itens": [], "pagina": 1, "tamanho": 10, "total_itens": 0, "total_paginas": 0}


def test_item_da_lista_e_igual_a_viagem_consultada(client):
    v = criar(client)
    assert listar(client)["itens"] == [v]


# --- ordenação --------------------------------------------------------------------

def test_ordena_por_data_de_partida_e_desempata_por_id(client):
    tarde = criar(client, data_partida="2026-06-30")["id"]
    cedo_1 = criar(client, data_partida="2026-06-18")["id"]
    meio = criar(client, data_partida="2026-06-25")["id"]
    cedo_2 = criar(client, data_partida="2026-06-18", motorista_cpf=CPF_B)["id"]
    assert ids(listar(client)) == [cedo_1, cedo_2, meio, tarde]


# --- filtros ----------------------------------------------------------------------

@pytest.mark.parametrize("status", ["AGENDADA", "EM_TRANSITO", "ENTREGUE", "CANCELADA"])
def test_filtra_por_status(client, status):
    esperados = {}
    for dia, s in enumerate(["AGENDADA", "EM_TRANSITO", "ENTREGUE", "CANCELADA"], start=20):
        esperados[s] = criar_com_status(client, s, data_partida=f"2026-06-{dia}")["id"]
    pagina = listar(client, status=status)
    assert ids(pagina) == [esperados[status]]
    assert pagina["total_itens"] == 1


def test_filtro_com_status_inexistente_devolve_422(client):
    assert campos_com_erro(client.get(VIAGENS, params={"status": "PERDIDA"})) == ["status"]


@pytest.mark.parametrize("filtro", [
    "ABC1234",
    pytest.param("ABC-1234", marks=pytest.mark.xfail(
        reason="DEF-14: filtro por placa não normaliza o valor informado", raises=AssertionError)),
    pytest.param(" ABC1234 ", marks=pytest.mark.xfail(
        reason="DEF-14: filtro por placa não normaliza o valor informado", raises=AssertionError)),
    pytest.param("abc1234", marks=pytest.mark.xfail(
        reason="DEF-14: filtro por placa não normaliza o valor informado (depende também do DEF-08)",
        raises=AssertionError)),
])
def test_filtra_por_placa_normalizada(client, filtro):
    alvo = criar(client, placa="ABC1234", data_partida="2026-06-20")["id"]
    criar(client, placa="XYZ9876", data_partida="2026-06-21")
    assert ids(listar(client, placa=filtro)) == [alvo]


def test_filtros_de_status_e_placa_sao_combinados(client):
    alvo = criar_com_status(client, "CANCELADA", placa="ABC1234", data_partida="2026-06-20")["id"]
    criar(client, placa="ABC1234", data_partida="2026-06-21")
    criar_com_status(client, "CANCELADA", placa="XYZ9876", data_partida="2026-06-22")
    assert ids(listar(client, status="CANCELADA", placa="ABC1234")) == [alvo]


# --- paginação --------------------------------------------------------------------

def test_paginas_cobrem_todos_os_itens_sem_repetir(client):
    todos = criar_varias(client, 5)
    paginas = [listar(client, pagina=p, tamanho=2) for p in (1, 2, 3)]
    assert [ids(p) for p in paginas] == [todos[0:2], todos[2:4], todos[4:5]]
    assert [(p["pagina"], p["tamanho"], p["total_itens"]) for p in paginas] == [(1, 2, 5), (2, 2, 5), (3, 2, 5)]


def test_tamanho_padrao_da_pagina_e_10(client):
    todos = criar_varias(client, 11)
    assert ids(listar(client)) == todos[:10]


def test_tamanho_maximo_de_50_e_aceito(client):
    assert listar(client, tamanho=50)["tamanho"] == 50


@pytest.mark.parametrize("parametro, valor", [
    ("pagina", 0), ("pagina", -1), ("pagina", "abc"),
    ("tamanho", 0), ("tamanho", 51), ("tamanho", "abc"),
])
def test_parametros_de_paginacao_invalidos_devolvem_422(client, parametro, valor):
    assert campos_com_erro(client.get(VIAGENS, params={parametro: valor})) == [parametro]


DEF_15 = pytest.mark.xfail(reason="DEF-15: total_paginas ignora a última página incompleta",
                           raises=AssertionError)


@pytest.mark.parametrize("itens, tamanho, paginas", [
    pytest.param(1, 10, 1, marks=DEF_15),
    pytest.param(9, 10, 1, marks=DEF_15),
    (10, 10, 1),
    pytest.param(11, 10, 2, marks=DEF_15),
    (20, 10, 2),
    pytest.param(23, 10, 3, marks=DEF_15),  # exemplo da própria especificação
])
def test_total_de_paginas(client, itens, tamanho, paginas):
    criar_varias(client, itens)
    corpo = listar(client, tamanho=tamanho)
    assert corpo["total_itens"] == itens
    assert corpo["total_paginas"] == paginas


def test_totais_consideram_apenas_os_itens_filtrados(client):
    criar_com_status(client, "CANCELADA", data_partida="2026-06-20")
    criar_com_status(client, "CANCELADA", data_partida="2026-06-21")
    criar(client, data_partida="2026-06-22")
    corpo = listar(client, status="CANCELADA", tamanho=1)
    assert (corpo["total_itens"], corpo["total_paginas"]) == (2, 2)
