"""Fixtures compartilhadas: cliente HTTP isolado e relógio controlado."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import relogio, repositorio
from app.main import app

# 15/06/2026 às 12h00 em Recife (UTC-3): longe da virada do dia nos dois fusos.
AGORA_PADRAO = datetime(2026, 6, 15, 15, 0, tzinfo=timezone.utc)


@pytest.fixture
def definir_agora(monkeypatch):
    """Devolve uma função que fixa o instante atual visto pelo sistema."""

    def _definir(instante_utc: datetime) -> None:
        monkeypatch.setattr(relogio, "agora_utc", lambda: instante_utc)

    return _definir


@pytest.fixture(autouse=True)
def relogio_fixo(definir_agora):
    """Nenhum teste depende do dia em que é executado."""
    definir_agora(AGORA_PADRAO)


@pytest.fixture
def client():
    """Cliente HTTP em processo, com o repositório vazio a cada teste.

    `raise_server_exceptions=False` faz uma exceção não tratada chegar ao teste
    como HTTP 500, que é o que um consumidor real da API receberia.
    """
    repositorio.limpar()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    repositorio.limpar()
