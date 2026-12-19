"""RF01, RN04 a RN07: cotação de frete.

Todo valor esperado foi calculado a partir da especificação; a conta está ao lado.
"""
import re

import pytest

from apoio import COTACOES, VIAGENS, campos_com_erro, cotacao, sem

CARGA_MAXIMA = {"VUC": 3000, "TOCO": 6000, "TRUCK": 14000, "CARRETA": 33000, "BITREM": 45000}


def cotar(client, **campos) -> dict:
    r = client.post(COTACOES, json=cotacao(**campos))
    assert r.status_code == 200, r.text
    return r.json()


# --- RF01: contrato -----------------------------------------------------------

def test_cotacao_devolve_todos_os_campos_da_especificacao(client):
    corpo = cotar(client, pracas_pedagio=2, carga_perigosa=False)
    assert corpo == {
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "carga_perigosa": False,
        "pracas_pedagio": 2,
        "frete_minimo": "530.00",   # 3,50 x 100 + 180
        "pedagio": "44.40",         # 7,40 x 3 x 2
        "valor_total": "574.40",
    }


def test_cotacao_aplica_padroes_dos_campos_opcionais(client):
    corpo = cotar(client)
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == 0
    assert corpo["pedagio"] == "0.00"


def test_cotacao_nao_cria_viagem(client):
    cotar(client)
    assert client.get(VIAGENS).json()["total_itens"] == 0


def test_valores_monetarios_sao_strings_com_duas_casas(client):
    corpo = cotar(client, distancia_km=1234.5, pracas_pedagio=7)
    for campo in ("frete_minimo", "pedagio", "valor_total"):
        assert isinstance(corpo[campo], str)
        assert re.fullmatch(r"\d+\.\d{2}", corpo[campo]), corpo[campo]


@pytest.mark.parametrize("campo", ["tipo_veiculo", "distancia_km", "peso_carga_kg"])
def test_cotacao_sem_campo_obrigatorio_e_rejeitada(client, campo):
    r = client.post(COTACOES, json=sem(cotacao(), campo))
    assert campos_com_erro(r) == [campo]


@pytest.mark.parametrize("campo, valor", [
    ("tipo_veiculo", 5),
    ("distancia_km", "cem"),
    ("peso_carga_kg", 100.5),
    ("peso_carga_kg", "pesado"),
    ("carga_perigosa", "talvez"),
    ("pracas_pedagio", 1.5),
])
def test_cotacao_com_tipo_incompativel_e_rejeitada(client, campo, valor):
    r = client.post(COTACOES, json=cotacao(**{campo: valor}))
    assert campos_com_erro(r) == [campo]


def test_cotacao_devolve_um_erro_por_campo_invalido(client):
    r = client.post(COTACOES, json=cotacao(
        tipo_veiculo="MOTO", distancia_km=0, peso_carga_kg=0, pracas_pedagio=51))
    assert sorted(campos_com_erro(r)) == [
        "distancia_km", "peso_carga_kg", "pracas_pedagio", "tipo_veiculo"]


# --- RN04: tipos e capacidade (valor-limite) -----------------------------------

@pytest.mark.parametrize("tipo", ["MOTO", ""])
def test_tipo_de_veiculo_fora_da_tabela_e_rejeitado(client, tipo):
    r = client.post(COTACOES, json=cotacao(tipo_veiculo=tipo))
    assert campos_com_erro(r) == ["tipo_veiculo"]


@pytest.mark.parametrize("peso", [-1, 0])
def test_peso_menor_ou_igual_a_zero_e_rejeitado(client, peso):
    r = client.post(COTACOES, json=cotacao(peso_carga_kg=peso))
    assert campos_com_erro(r) == ["peso_carga_kg"]


def test_peso_minimo_de_1_kg_e_aceito(client):
    assert client.post(COTACOES, json=cotacao(peso_carga_kg=1)).status_code == 200


@pytest.mark.parametrize("tipo, maximo", CARGA_MAXIMA.items())
def test_peso_1_kg_abaixo_da_carga_maxima_e_aceito(client, tipo, maximo):
    r = client.post(COTACOES, json=cotacao(tipo_veiculo=tipo, peso_carga_kg=maximo - 1))
    assert r.status_code == 200


@pytest.mark.xfail(reason="DEF-03: peso igual à carga máxima é rejeitado", raises=AssertionError)
@pytest.mark.parametrize("tipo, maximo", CARGA_MAXIMA.items())
def test_peso_igual_a_carga_maxima_e_aceito(client, tipo, maximo):
    r = client.post(COTACOES, json=cotacao(tipo_veiculo=tipo, peso_carga_kg=maximo))
    assert r.status_code == 200


@pytest.mark.parametrize("tipo, maximo", CARGA_MAXIMA.items())
def test_peso_1_kg_acima_da_carga_maxima_e_rejeitado(client, tipo, maximo):
    r = client.post(COTACOES, json=cotacao(tipo_veiculo=tipo, peso_carga_kg=maximo + 1))
    assert campos_com_erro(r) == ["peso_carga_kg"]


# --- RN05: distância (valor-limite) --------------------------------------------

@pytest.mark.parametrize("distancia", [1, 1.1, 2999.9, 3000])
def test_distancia_dentro_dos_limites_e_aceita(client, distancia):
    assert cotar(client, distancia_km=distancia)["distancia_km"] == distancia


@pytest.mark.parametrize("distancia", [-1, 0, 0.9, 3000.1])
def test_distancia_fora_dos_limites_e_rejeitada(client, distancia):
    r = client.post(COTACOES, json=cotacao(distancia_km=distancia))
    assert campos_com_erro(r) == ["distancia_km"]


@pytest.mark.parametrize("distancia", [100.55, 100.01])
def test_distancia_com_mais_de_uma_casa_decimal_e_rejeitada(client, distancia):
    r = client.post(COTACOES, json=cotacao(distancia_km=distancia))
    assert campos_com_erro(r) == ["distancia_km"]


@pytest.mark.xfail(reason="DEF-18: distância com ordem de grandeza extrema causa erro 500", raises=AssertionError)
def test_distancia_extrema_e_rejeitada_com_422(client):
    r = client.post(COTACOES, json=cotacao(distancia_km=1e30))
    assert campos_com_erro(r) == ["distancia_km"]


# --- RN06: frete mínimo (tabela de decisão: perigosa x longa distância) ---------

@pytest.mark.parametrize("tipo, frete", [
    ("VUC", "290.00"),      # 2,10 x 100 + 80
    ("TOCO", "400.00"),     # 2,80 x 100 + 120
    ("TRUCK", "530.00"),    # 3,50 x 100 + 180
    ("CARRETA", "750.00"),  # 4,90 x 100 + 260
    ("BITREM", "960.00"),   # 6,20 x 100 + 340
])
def test_frete_comum_de_curta_distancia(client, tipo, frete):
    assert cotar(client, tipo_veiculo=tipo)["frete_minimo"] == frete


@pytest.mark.xfail(reason="DEF-01: adicional de carga perigosa incide também sobre carga e descarga",
                   raises=AssertionError)
@pytest.mark.parametrize("tipo, frete", [
    ("VUC", "332.00"),      # 210 x 1,2 + 80
    ("TOCO", "456.00"),     # 280 x 1,2 + 120
    ("TRUCK", "600.00"),    # 350 x 1,2 + 180
    ("CARRETA", "848.00"),  # 490 x 1,2 + 260
    ("BITREM", "1084.00"),  # 620 x 1,2 + 340
])
def test_adicional_de_carga_perigosa_incide_so_sobre_a_distancia(client, tipo, frete):
    assert cotar(client, tipo_veiculo=tipo, carga_perigosa=True)["frete_minimo"] == frete


@pytest.mark.parametrize("distancia, frete", [
    (999.9, "3679.65"),   # 3,50 x 999,9 + 180, sem desconto
    pytest.param(1000, "3312.00",  # (3.500 + 180) x 0,9
                 marks=pytest.mark.xfail(reason="DEF-02: desconto não é aplicado em exatos 1.000 km",
                                         raises=AssertionError)),
    (1000.1, "3312.32"),  # (3.500,35 + 180) x 0,9 = 3.312,315
    (3000, "9612.00"),    # (10.500 + 180) x 0,9
])
def test_desconto_de_longa_distancia(client, distancia, frete):
    assert cotar(client, distancia_km=distancia)["frete_minimo"] == frete


@pytest.mark.xfail(reason="DEF-01: adicional de carga perigosa incide também sobre carga e descarga",
                   raises=AssertionError)
def test_carga_perigosa_com_desconto_de_longa_distancia(client):
    # (3,50 x 2.000 x 1,2 + 180) x 0,9 = 8.580 x 0,9
    assert cotar(client, distancia_km=2000, carga_perigosa=True)["frete_minimo"] == "7722.00"


@pytest.mark.xfail(reason="DEF-04: meio centavo é arredondado para baixo", raises=AssertionError)
@pytest.mark.parametrize("tipo, distancia, frete", [
    ("VUC", 1007.5, "1976.18"),      # (2.115,75 + 80) x 0,9 = 1.976,175
    ("TRUCK", 1000.3, "3312.95"),    # (3.501,05 + 180) x 0,9 = 3.312,945
    ("CARRETA", 1007.5, "4677.08"),  # (4.936,75 + 260) x 0,9 = 4.677,075
])
def test_meio_centavo_e_arredondado_para_cima(client, tipo, distancia, frete):
    assert cotar(client, tipo_veiculo=tipo, distancia_km=distancia)["frete_minimo"] == frete


def test_menos_de_meio_centavo_e_arredondado_para_baixo(client):
    # (2,10 x 1.000,6 + 80) x 0,9 = 1.963,134
    assert cotar(client, tipo_veiculo="VUC", distancia_km=1000.6)["frete_minimo"] == "1963.13"


# --- RN07: pedágio e total ------------------------------------------------------

@pytest.mark.parametrize("tipo, pedagio", [
    ("VUC", "29.60"),      # 7,40 x 2 x 2
    ("TOCO", "29.60"),     # 7,40 x 2 x 2
    ("TRUCK", "44.40"),    # 7,40 x 3 x 2
    ("CARRETA", "74.00"),  # 7,40 x 5 x 2
    pytest.param("BITREM", "103.60",  # 7,40 x 7 x 2
                 marks=pytest.mark.xfail(reason="DEF-05: pedágio do BITREM considera 6 eixos em vez de 7",
                                         raises=AssertionError)),
])
def test_pedagio_por_numero_de_eixos(client, tipo, pedagio):
    assert cotar(client, tipo_veiculo=tipo, pracas_pedagio=2)["pedagio"] == pedagio


@pytest.mark.parametrize("pracas, pedagio", [
    (0, "0.00"),
    (1, "22.20"),     # 7,40 x 3 x 1
    (49, "1087.80"),  # 7,40 x 3 x 49
    (50, "1110.00"),  # 7,40 x 3 x 50
])
def test_numero_de_pracas_dentro_dos_limites(client, pracas, pedagio):
    assert cotar(client, pracas_pedagio=pracas)["pedagio"] == pedagio


@pytest.mark.parametrize("pracas", [-1, 51])
def test_numero_de_pracas_fora_dos_limites_e_rejeitado(client, pracas):
    r = client.post(COTACOES, json=cotacao(pracas_pedagio=pracas))
    assert campos_com_erro(r) == ["pracas_pedagio"]


def test_valor_total_soma_frete_e_pedagio(client):
    corpo = cotar(client, tipo_veiculo="CARRETA", pracas_pedagio=3)
    assert corpo["frete_minimo"] == "750.00"
    assert corpo["pedagio"] == "111.00"      # 7,40 x 5 x 3
    assert corpo["valor_total"] == "861.00"


def test_desconto_de_longa_distancia_nao_incide_sobre_o_pedagio(client):
    corpo = cotar(client, distancia_km=2000, pracas_pedagio=10)
    assert corpo["frete_minimo"] == "6462.00"  # (7.000 + 180) x 0,9
    assert corpo["pedagio"] == "222.00"        # 7,40 x 3 x 10
    assert corpo["valor_total"] == "6684.00"
