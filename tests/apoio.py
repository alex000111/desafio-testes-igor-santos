"""Dados e verificações reutilizados pelos testes (não contém testes)."""
COTACOES = "/api/v1/cotacoes"
VIAGENS = "/api/v1/viagens"

# CPFs fictícios com dígitos verificadores válidos
CPF_A = "52998224725"
CPF_B = "11144477735"

# "Hoje" nos testes é 2026-06-15 (ver conftest.py)
HOJE = "2026-06-15"
DATA_PADRAO = "2026-06-20"


def cotacao(**campos) -> dict:
    """Corpo de cotação válido; os argumentos substituem campos."""
    return {"tipo_veiculo": "TRUCK", "distancia_km": 100, "peso_carga_kg": 1000, **campos}


def viagem(**campos) -> dict:
    """Corpo de viagem válido; os argumentos substituem campos."""
    return {
        **cotacao(),
        "placa": "ABC1D23",
        "motorista_nome": "Ana Teste",
        "motorista_cpf": CPF_A,
        "origem": "Recife",
        "destino": "Natal",
        "data_partida": DATA_PADRAO,
        **campos,
    }


def sem(corpo: dict, campo: str) -> dict:
    """Cópia do corpo sem o campo indicado."""
    return {k: v for k, v in corpo.items() if k != campo}


def criar(client, **campos) -> dict:
    """Agenda uma viagem e devolve o corpo; falha se o agendamento falhar."""
    r = client.post(VIAGENS, json=viagem(**campos))
    assert r.status_code == 201, r.text
    return r.json()


def mudar_status(client, viagem_id: int, status: str):
    return client.patch(f"{VIAGENS}/{viagem_id}/status", json={"status": status})


def criar_com_status(client, status: str, **campos) -> dict:
    """Cria uma viagem e a leva até o status pedido por transições permitidas."""
    caminho = {
        "AGENDADA": [],
        "EM_TRANSITO": ["EM_TRANSITO"],
        "ENTREGUE": ["EM_TRANSITO", "ENTREGUE"],
        "CANCELADA": ["CANCELADA"],
    }[status]
    v = criar(client, **campos)
    for passo in caminho:
        r = mudar_status(client, v["id"], passo)
        assert r.status_code == 200, r.text
        v = r.json()
    assert v["status"] == status
    return v


def campos_com_erro(resposta, status: int = 422) -> list[str]:
    """Confere o status e o formato padrão de erro (seção 2); devolve os campos."""
    assert resposta.status_code == status, resposta.text
    corpo = resposta.json()
    assert list(corpo) == ["erros"], corpo
    assert corpo["erros"], "a lista de erros não pode ser vazia"
    for erro in corpo["erros"]:
        assert set(erro) == {"campo", "mensagem"}, erro
        assert isinstance(erro["mensagem"], str) and erro["mensagem"]
    return [erro["campo"] for erro in corpo["erros"]]
