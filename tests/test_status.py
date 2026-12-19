"""RF05 e RN09: ciclo de vida da viagem (transição de estados, 4 x 4 completa)."""
import pytest

from apoio import VIAGENS, campos_com_erro, criar, criar_com_status, mudar_status

PERMITIDAS = [
    ("AGENDADA", "EM_TRANSITO"),
    ("AGENDADA", "CANCELADA"),
    ("EM_TRANSITO", "ENTREGUE"),
]
PROIBIDAS = [
    ("AGENDADA", "AGENDADA"),
    ("AGENDADA", "ENTREGUE"),
    ("EM_TRANSITO", "AGENDADA"),
    ("EM_TRANSITO", "EM_TRANSITO"),
    pytest.param("EM_TRANSITO", "CANCELADA",
                 marks=pytest.mark.xfail(reason="DEF-12: viagem EM_TRANSITO pode ser cancelada",
                                         raises=AssertionError)),
    ("ENTREGUE", "AGENDADA"),
    ("ENTREGUE", "EM_TRANSITO"),
    ("ENTREGUE", "ENTREGUE"),
    ("ENTREGUE", "CANCELADA"),
    ("CANCELADA", "AGENDADA"),
    ("CANCELADA", "EM_TRANSITO"),
    ("CANCELADA", "ENTREGUE"),
    ("CANCELADA", "CANCELADA"),
]


@pytest.mark.parametrize("atual, novo", PERMITIDAS)
def test_transicao_permitida_devolve_a_viagem_atualizada(client, atual, novo):
    v = criar_com_status(client, atual)
    r = mudar_status(client, v["id"], novo)
    assert r.status_code == 200
    assert r.json() == {**v, "status": novo}
    assert client.get(f"{VIAGENS}/{v['id']}").json()["status"] == novo


@pytest.mark.parametrize("atual, novo", PROIBIDAS)
def test_transicao_proibida_devolve_409_e_preserva_o_status(client, atual, novo):
    v = criar_com_status(client, atual)
    campos_com_erro(mudar_status(client, v["id"], novo), status=409)
    assert client.get(f"{VIAGENS}/{v['id']}").json()["status"] == atual


def test_alterar_status_nao_afeta_outras_viagens(client):
    alvo = criar(client, data_partida="2026-06-20")
    outra = criar(client, data_partida="2026-06-21")
    assert mudar_status(client, alvo["id"], "CANCELADA").status_code == 200
    assert client.get(f"{VIAGENS}/{outra['id']}").json() == outra


def test_status_de_viagem_inexistente_devolve_404(client):
    assert mudar_status(client, 999, "CANCELADA").status_code == 404


@pytest.mark.xfail(reason="DEF-16: respostas 404 não seguem o formato padrão de erro", raises=AssertionError)
def test_404_da_alteracao_de_status_segue_o_formato_padrao_de_erro(client):
    campos_com_erro(mudar_status(client, 999, "CANCELADA"), status=404)


@pytest.mark.xfail(reason="DEF-17: status inexistente causa erro 500 em vez de 422", raises=AssertionError)
def test_status_inexistente_devolve_422(client):
    v = criar(client)
    assert campos_com_erro(mudar_status(client, v["id"], "PERDIDA")) == ["status"]


def test_corpo_sem_status_devolve_422(client):
    v = criar(client)
    r = client.patch(f"{VIAGENS}/{v['id']}/status", json={})
    assert campos_com_erro(r) == ["status"]
