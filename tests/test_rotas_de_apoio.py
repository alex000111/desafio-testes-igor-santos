"""RF06: saúde e reset."""
from apoio import VIAGENS, criar


def test_health_informa_status_e_versao(client):
    r = client.get("/health")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["status"] == "ok"
    assert isinstance(corpo["versao"], str) and corpo["versao"]


def test_reset_apaga_todas_as_viagens(client):
    v = criar(client)
    r = client.post("/api/v1/_teste/reset")
    assert r.status_code == 204
    assert r.content == b""
    assert client.get(VIAGENS).json()["total_itens"] == 0
    assert client.get(f"{VIAGENS}/{v['id']}").status_code == 404
