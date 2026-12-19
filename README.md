# Desafio de Engenharia de Testes — RotaCerta API v1.3

Suíte automatizada e documentos de avaliação da versão 1.3 da RotaCerta.

## Como executar

Requisitos: Python 3.11 a 3.13 e Git. Não é preciso subir o servidor.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

Resultado esperado na versão 1.3.0: **187 passed, 46 xfailed**, sem falhas.

| Objetivo | Comando |
|---|---|
| Cobertura do pacote `app` | `pytest --cov=app --cov-branch --cov-report=term-missing` |
| Um arquivo | `pytest tests/test_cotacao.py` |
| Testes ligados a um defeito | `pytest -rx`, que lista os `xfailed` com o número do defeito |
| Ver os defeitos como falhas | `pytest --runxfail` (46 falhas na versão 1.3.0) |

## Como ler o resultado

- **passed**: o sistema cumpre a regra.
- **xfailed**: o teste encontrou um defeito já relatado; o motivo cita o `DEF-NN` de [entrega/04_defeitos.md](entrega/04_defeitos.md).
- **FAILED com `XPASS(strict)`**: o defeito foi corrigido. Remova a marca `xfail` do teste.
- **FAILED comum**: regressão em uma regra que funcionava.

## Organização

| Arquivo | Conteúdo |
|---|---|
| `tests/conftest.py` | cliente HTTP com repositório limpo e relógio fixo em 15/06/2026, 12h de Recife |
| `tests/apoio.py` | dados válidos de base e verificações comuns |
| `tests/test_cotacao.py` | RF01, RN04 a RN07 |
| `tests/test_validacao_viagem.py` | RN01 a RN03, RN08, RN11 e validações combinadas |
| `tests/test_agendamento.py` | RF02, RF03, RN10 |
| `tests/test_status.py` | RF05, RN09 |
| `tests/test_listagem.py` | RF04 |
| `tests/test_rotas_de_apoio.py` | RF06 |
| `tests/test_revisao_ia_corrigido.py` | versões corrigidas dos testes da tarefa T6 |
| `entrega/` | documentos das tarefas T1 a T3, T5, T6 e T8 |

## Integração contínua

A cada push, `.github/workflows/testes.yml` executa a suíte em Python 3.11 e 3.13, mostra o resultado no resumo da execução (aba **Actions**) e publica log, JUnit e cobertura como artefatos.
