"""RF02, RF03 e RN10: agendamento, consulta e disponibilidade do motorista."""
from datetime import datetime

import pytest

from apoio import (CPF_A, CPF_B, VIAGENS, campos_com_erro, criar, criar_com_status, viagem)


# --- RF02: agendamento ------------------------------------------------------------

def test_viagem_criada_devolve_dados_recebidos_e_calculados(client):
    v = criar(client, tipo_veiculo="CARRETA", distancia_km=500, peso_carga_kg=20000, pracas_pedagio=4,
              placa="ABC-1234", motorista_cpf="529.982.247-25", motorista_mopp=True)
    criada_em = v.pop("criada_em")
    assert isinstance(v.pop("id"), int)
    assert v == {
        "tipo_veiculo": "CARRETA",
        "distancia_km": 500,
        "peso_carga_kg": 20000,
        "carga_perigosa": False,
        "pracas_pedagio": 4,
        "placa": "ABC1234",
        "motorista_nome": "Ana Teste",
        "motorista_cpf": "52998224725",
        "motorista_mopp": True,
        "origem": "Recife",
        "destino": "Natal",
        "data_partida": "2026-06-20",
        "status": "AGENDADA",
        "frete_minimo": "2710.00",  # 4,90 x 500 + 260
        "pedagio": "148.00",        # 7,40 x 5 x 4
        "valor_total": "2858.00",
    }
    datetime.fromisoformat(criada_em)  # a especificação só exige que o campo exista e as datas sejam ISO 8601


def test_viagem_aplica_padroes_dos_campos_opcionais(client):
    v = criar(client)
    assert (v["carga_perigosa"], v["motorista_mopp"], v["pracas_pedagio"]) == (False, False, 0)


def test_ids_sao_sequenciais(client):
    primeira = criar(client, data_partida="2026-06-20")
    segunda = criar(client, data_partida="2026-06-21")
    assert segunda["id"] == primeira["id"] + 1


# --- RF03: consulta ---------------------------------------------------------------

def test_consulta_devolve_a_viagem_criada(client):
    criada = criar(client)
    criar(client, motorista_cpf=CPF_B)
    r = client.get(f"{VIAGENS}/{criada['id']}")
    assert r.status_code == 200
    assert r.json() == criada


def test_consulta_de_viagem_inexistente_devolve_404(client):
    assert client.get(f"{VIAGENS}/999").status_code == 404


@pytest.mark.xfail(reason="DEF-16: respostas 404 não seguem o formato padrão de erro", raises=AssertionError)
def test_404_da_consulta_segue_o_formato_padrao_de_erro(client):
    campos_com_erro(client.get(f"{VIAGENS}/999"), status=404)


# --- RN10: disponibilidade do motorista (tabela de decisão) --------------------------

def test_motorista_com_viagem_agendada_na_mesma_data_recebe_409(client):
    criar(client)
    r = client.post(VIAGENS, json=viagem(placa="XYZ9876"))
    campos_com_erro(r, status=409)
    assert client.get(VIAGENS).json()["total_itens"] == 1


@pytest.mark.xfail(reason="DEF-13: viagem EM_TRANSITO não bloqueia novo agendamento do motorista",
                   raises=AssertionError)
def test_motorista_com_viagem_em_transito_na_mesma_data_recebe_409(client):
    criar_com_status(client, "EM_TRANSITO")
    campos_com_erro(client.post(VIAGENS, json=viagem()), status=409)


@pytest.mark.parametrize("status_final", ["CANCELADA", "ENTREGUE"])
def test_viagem_encerrada_libera_o_motorista(client, status_final):
    criar_com_status(client, status_final)
    assert client.post(VIAGENS, json=viagem()).status_code == 201


def test_mesmo_motorista_pode_viajar_em_outra_data(client):
    criar(client, data_partida="2026-06-20")
    assert client.post(VIAGENS, json=viagem(data_partida="2026-06-21")).status_code == 201


def test_outro_motorista_pode_viajar_na_mesma_data(client):
    criar(client, motorista_cpf=CPF_A)
    assert client.post(VIAGENS, json=viagem(motorista_cpf=CPF_B)).status_code == 201


def test_motorista_e_identificado_pelo_cpf_normalizado(client):
    criar(client, motorista_cpf="52998224725", motorista_nome="Ana")
    r = client.post(VIAGENS, json=viagem(motorista_cpf="529.982.247-25", motorista_nome="Outro Nome"))
    campos_com_erro(r, status=409)


def test_validacao_vem_antes_da_verificacao_de_disponibilidade(client):
    criar(client)
    r = client.post(VIAGENS, json=viagem(placa="INVALIDA"))
    assert campos_com_erro(r, status=422) == ["placa"]
