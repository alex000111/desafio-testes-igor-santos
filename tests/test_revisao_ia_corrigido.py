"""Versões corrigidas dos testes de revisao_ia/test_gerado_por_ia.py (tarefa T6).

Mantêm os nomes originais para facilitar a comparação com entrega/05_revisao_testes_ia.md.
"""
import pytest

from apoio import COTACOES, VIAGENS, campos_com_erro, cotacao, criar, criar_com_status, mudar_status, viagem


@pytest.mark.xfail(reason="DEF-01: adicional de carga perigosa incide também sobre carga e descarga",
                   raises=AssertionError)
def test_frete_carreta_carga_perigosa(client):
    r = client.post(COTACOES, json=cotacao(
        tipo_veiculo="CARRETA", distancia_km=100, peso_carga_kg=10000, carga_perigosa=True))
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "848.00"  # 4,90 x 100 x 1,20 + 260


def test_criar_viagem(client):
    r = client.post(VIAGENS, json=viagem(tipo_veiculo="CARRETA", distancia_km=500, peso_carga_kg=20000))
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["status"] == "AGENDADA"
    assert corpo["frete_minimo"] == "2710.00"  # 4,90 x 500 + 260
    assert client.get(f"{VIAGENS}/{corpo['id']}").json() == corpo


def test_listar_viagens_retorna_a_viagem_criada(client):
    criada = criar(client)
    corpo = client.get(VIAGENS).json()
    assert corpo["total_itens"] == 1
    assert corpo["itens"] == [criada]


@pytest.mark.xfail(reason="DEF-12: viagem EM_TRANSITO pode ser cancelada", raises=AssertionError)
def test_cancelar_viagem_em_transito(client):
    v = criar_com_status(client, "EM_TRANSITO")
    campos_com_erro(mudar_status(client, v["id"], "CANCELADA"), status=409)
    assert client.get(f"{VIAGENS}/{v['id']}").json()["status"] == "EM_TRANSITO"


@pytest.mark.parametrize("placa, armazenada", [
    ("ABC1234", "ABC1234"),
    ("ABC1D23", "ABC1D23"),
    pytest.param("abc1d23", "ABC1D23", marks=pytest.mark.xfail(
        reason="DEF-08: placa em minúsculas é rejeitada", raises=AssertionError)),
])
def test_placas_validas(client, placa, armazenada):
    assert criar(client, placa=placa)["placa"] == armazenada


def test_placa_invalida(client):
    r = client.post(VIAGENS, json=viagem(placa="AB12345"))
    assert campos_com_erro(r) == ["placa"]


def test_cpf_valido_e_aceito(client):
    assert criar(client, motorista_cpf="529.982.247-25")["motorista_cpf"] == "52998224725"


def test_cpf_com_digito_errado_e_rejeitado(client):
    r = client.post(VIAGENS, json=viagem(motorista_cpf="123.456.789-00"))  # o correto seria -09
    assert campos_com_erro(r) == ["motorista_cpf"]


@pytest.mark.parametrize("peso, aceito", [
    (32999, True),
    pytest.param(33000, True, marks=pytest.mark.xfail(
        reason="DEF-03: peso igual à carga máxima é rejeitado", raises=AssertionError)),
    (33001, False),
])
def test_peso_maximo_carreta(client, peso, aceito):
    r = client.post(VIAGENS, json=viagem(tipo_veiculo="CARRETA", peso_carga_kg=peso))
    if aceito:
        assert r.status_code == 201
    else:
        assert campos_com_erro(r) == ["peso_carga_kg"]


def test_tipo_veiculo_invalido(client):
    r = client.post(COTACOES, json=cotacao(tipo_veiculo="CAMINHONETE"))
    assert campos_com_erro(r) == ["tipo_veiculo"]
