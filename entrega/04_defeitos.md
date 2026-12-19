# Relatórios de defeitos — RotaCerta v1.3.0

Todos os defeitos foram reproduzidos na versão 1.3.0. As evidências são a saída real dos comandos, com o servidor em `uvicorn app.main:app`; a exceção é o DEF-07, que usa relógio simulado.

Antes de executar os passos (bash; no Windows, use Git Bash ou WSL):

```bash
uvicorn app.main:app &          # em outro terminal, se preferir
export API=http://127.0.0.1:8000/api/v1
```

`$D` é uma data de partida válida, calculada no início dos passos. Cada bloco apaga as viagens existentes quando precisa partir do zero.

## Resumo

| ID | Título | Regra | Severidade | Prioridade |
|---|---|---|---|---|
| [DEF-01](#def-01) | Adicional de carga perigosa incide também sobre carga e descarga | RN06, itens 2 e 3 | Crítica | Alta |
| [DEF-02](#def-02) | Desconto de longa distância não é aplicado em exatos 1.000 km | RN06, item 4 | Média | Alta |
| [DEF-03](#def-03) | Peso igual à carga máxima do veículo é rejeitado | RN04 | Alta | Alta |
| [DEF-04](#def-04) | Frete com meio centavo é arredondado para baixo | RN06, item 5 | Baixa | Média |
| [DEF-05](#def-05) | Pedágio do BITREM é calculado com 6 eixos em vez de 7 | RN07 e RN04 | Alta | Alta |
| [DEF-06](#def-06) | Partida em exatos 90 dias é rejeitada | RN08 | Baixa | Média |
| [DEF-07](#def-07) | "Hoje" é calculado em UTC, e não no fuso de Recife | RN08 e seção 2 | Média | Alta |
| [DEF-08](#def-08) | Placa em letras minúsculas é rejeitada | RN01 | Média | Média |
| [DEF-09](#def-09) | CPF com os 11 dígitos iguais é aceito | RN02 | Média | Média |
| [DEF-10](#def-10) | CPF válido é rejeitado quando o cálculo do dígito verificador tem resto 10 | RN02 | Crítica | Alta |
| [DEF-11](#def-11) | Carga perigosa é aceita quando `motorista_mopp` não é informado | RN11 e RF02 | Crítica | Alta |
| [DEF-12](#def-12) | Viagem em trânsito pode ser cancelada | RN09 | Alta | Alta |
| [DEF-13](#def-13) | Motorista em trânsito pode receber outra viagem na mesma data | RN10 | Alta | Alta |
| [DEF-14](#def-14) | Filtro por placa na listagem não normaliza o valor informado | RF04 e RN01 | Média | Média |
| [DEF-15](#def-15) | `total_paginas` ignora a última página incompleta | RF04 | Média | Alta |
| [DEF-16](#def-16) | Respostas 404 não seguem o formato padrão de erro | Seção 2 e RF03/RF05 | Média | Média |
| [DEF-17](#def-17) | Alterar para um status inexistente causa erro 500 | RF05 | Média | Média |
| [DEF-18](#def-18) | Distância com valor extremo causa erro 500 | RN05 e seção 5 | Baixa | Baixa |

**Escala de severidade**
- **Crítica:** valor errado em uma categoria inteira de operação, risco à segurança ou bloqueio sem contorno.
- **Alta:** regra central violada em uso comum.
- **Média:** regra violada em situação restrita, ou com contorno.
- **Baixa:** impacto mínimo ou condição improvável.

A **prioridade** considera também o esforço de correção e a chance de o caso ocorrer.

**Dependências entre correções:** DEF-06 e DEF-07 devem ser corrigidos juntos (ver DEF-07), e o filtro por placa em minúsculas (DEF-14) depende do DEF-08.

---

<a id="def-01"></a>
## DEF-01 — Adicional de carga perigosa incide também sobre carga e descarga

| Campo | Valor |
|---|---|
| Regra violada | RN06, itens 2 e 3 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_adicional_de_carga_perigosa_incide_so_sobre_a_distancia`<br>`tests/test_cotacao.py::test_carga_perigosa_com_desconto_de_longa_distancia`<br>`tests/test_revisao_ia_corrigido.py::test_frete_carreta_carga_perigosa` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/cotacoes -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"CARRETA","distancia_km":100,"peso_carga_kg":10000,"carga_perigosa":true}'
```

**Resultado esperado:** `frete_minimo` = 4,90 × 100 × 1,20 + 260,00 = 588,00 + 260,00 = **"848.00"**.

**Resultado obtido:** `frete_minimo` = **"900.00"**, que corresponde a (490 + 260) × 1,20.

**Evidência**
```
{"tipo_veiculo":"CARRETA","distancia_km":100.0,"carga_perigosa":true,"pracas_pedagio":0,"frete_minimo":"900.00","pedagio":"0.00","valor_total":"900.00"}
HTTP 200
```

**Justificativa da severidade e da prioridade:** Toda cotação e toda viagem com carga perigosa sai com valor errado. A cobrança a mais é de 20% da carga e descarga: de R$ 16,00 (VUC) a R$ 68,00 (BITREM) por viagem, antes do desconto de longa distância. Não há contorno e o valor fica gravado na viagem.

**Causa provável:** `app/calculo.py`, linhas 12 a 14: o adicional é aplicado depois da soma da carga e descarga.

---

<a id="def-02"></a>
## DEF-02 — Desconto de longa distância não é aplicado em exatos 1.000 km

| Campo | Valor |
|---|---|
| Regra violada | RN06, item 4 |
| Severidade | Média |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_desconto_de_longa_distancia[1000-3312.00]` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/cotacoes -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1000,"peso_carga_kg":8000}'
```

**Resultado esperado:** "A partir de 1.000 km" inclui 1.000: (3,50 × 1.000 + 180) × 0,90 = **"3312.00"**.

**Resultado obtido:** **"3680.00"**, sem o desconto. Com 1.000,1 km o desconto é aplicado.

**Evidência**
```
{"tipo_veiculo":"TRUCK","distancia_km":1000.0,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"3680.00","pedagio":"0.00","valor_total":"3680.00"}
HTTP 200
```

**Justificativa da severidade e da prioridade:** O erro é grande (R$ 368,00 neste exemplo, 10% do frete), mas só ocorre em uma distância exata; por isso, severidade média. A prioridade é alta porque 1.000 km é um valor redondo, provável em cotações, e a correção é de um caractere.

**Causa provável:** `app/calculo.py`, linha 15: usa `>` em vez de `>=`.

---

<a id="def-03"></a>
## DEF-03 — Peso igual à carga máxima do veículo é rejeitado

| Campo | Valor |
|---|---|
| Regra violada | RN04 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_peso_igual_a_carga_maxima_e_aceito`<br>`tests/test_revisao_ia_corrigido.py::test_peso_maximo_carreta[33000-True]` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/cotacoes -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"CARRETA","distancia_km":100,"peso_carga_kg":33000}'
```

**Resultado esperado:** O peso pode ser "menor ou igual à carga máxima" (33.000 kg): **200**.

**Resultado obtido:** **422**, com a mensagem "Peso acima do máximo de 33000 kg".

**Evidência**
```
{"erros":[{"campo":"peso_carga_kg","mensagem":"Peso acima do máximo de 33000 kg para CARRETA"}]}
HTTP 422
```

**Justificativa da severidade e da prioridade:** Veículo com lotação completa é um uso comum e fica impedido de cotar e agendar, nos cinco tipos. A mensagem também confunde, porque o peso não está acima do máximo. O contorno é declarar um peso falso.

**Causa provável:** `app/regras.py`, linha 36: usa `>=` em vez de `>`.

---

<a id="def-04"></a>
## DEF-04 — Frete com meio centavo é arredondado para baixo

| Campo | Valor |
|---|---|
| Regra violada | RN06, item 5 |
| Severidade | Baixa |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_meio_centavo_e_arredondado_para_cima` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/cotacoes -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1000.3,"peso_carga_kg":8000}'
```

**Resultado esperado:** (3,50 × 1.000,3 + 180) × 0,90 = 3.681,05 × 0,90 = 3.312,945 → meio para cima → **"3312.95"**.

**Resultado obtido:** **"3312.94"**.

**Evidência**
```
{"tipo_veiculo":"TRUCK","distancia_km":1000.3,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"3312.94","pedagio":"0.00","valor_total":"3312.94"}
HTTP 200
```

**Justificativa da severidade e da prioridade:** A diferença é de R$ 0,01 por viagem. Não é raro: das 20.000 distâncias possíveis acima de 1.000 km (de 0,1 em 0,1), o frete do TRUCK sem carga perigosa erra em 4.229 (21%); o do VUC, em 387; o da CARRETA, em 154. Prioridade média porque gera divergência em conciliação financeira.

**Causa provável:** `app/calculo.py`, linhas 9 a 17: converte `Decimal` em `float` e usa `round()`, que não garante "meio para cima".

---

<a id="def-05"></a>
## DEF-05 — Pedágio do BITREM é calculado com 6 eixos em vez de 7

| Campo | Valor |
|---|---|
| Regra violada | RN07 e RN04 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_pedagio_por_numero_de_eixos[BITREM-103.60]` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/cotacoes -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"BITREM","distancia_km":100,"peso_carga_kg":40000,"pracas_pedagio":2}'
```

**Resultado esperado:** 7,40 × 7 eixos × 2 praças = **"103.60"**; total = 960,00 + 103,60 = "1063.60".

**Resultado obtido:** `pedagio` = **"88.80"** (7,40 × 6 × 2) e `valor_total` = "1048.80".

**Evidência**
```
{"tipo_veiculo":"BITREM","distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":2,"frete_minimo":"960.00","pedagio":"88.80","valor_total":"1048.80"}
HTTP 200
```

**Justificativa da severidade e da prioridade:** Toda viagem de BITREM com pedágio é cobrada a menos: R$ 7,40 por praça, até R$ 370,00 em 50 praças. É prejuízo direto e silencioso. Não é crítica porque se limita a um tipo de veículo.

**Causa provável:** `app/config.py`, linha 13: `EIXOS_PEDAGIO` repete a informação de `TIPOS_VEICULO`, com valor diferente para o BITREM.

---

<a id="def-06"></a>
## DEF-06 — Partida em exatos 90 dias é rejeitada

| Campo | Valor |
|---|---|
| Regra violada | RN08 |
| Severidade | Baixa |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacao_viagem.py::test_data_de_partida_dentro_da_janela_e_aceita[2026-09-13]` |

**Pré-condições:** Executar entre 00h00 e 20h59 (Recife), para não sofrer a interferência do DEF-07.

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+90 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
```

**Resultado esperado:** "No máximo 90 dias de hoje, inclusive": **201**.

**Resultado obtido:** **422**, "A partida deve ocorrer em até 90 dias".

**Evidência**
```
{"erros":[{"campo":"data_partida","mensagem":"A partida deve ocorrer em até 90 dias"}]}
HTTP 422
```

**Justificativa da severidade e da prioridade:** Afeta só um dia da janela, e o usuário pode agendar no dia seguinte. A correção é simples.

**Causa provável:** `app/regras.py`, linha 66: usa `>=` em vez de `>`.

---

<a id="def-07"></a>
## DEF-07 — "Hoje" é calculado em UTC, e não no fuso de Recife

| Campo | Valor |
|---|---|
| Regra violada | RN08 e seção 2 |
| Severidade | Média |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacao_viagem.py::test_partida_hoje_e_aceita_no_fim_da_noite_de_recife` |

**Pré-condições:** O relógio do sistema precisa estar entre 21h00 e 23h59 de Recife. O trecho abaixo simula esse horário por `app.relogio.agora_utc`, como indica a seção 6 da especificação.

**Passos para reproduzir**
```bash
python - <<'PY'
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app import relogio
from app.main import app
# 22h00 de 15/06/2026 em Recife = 01h00 de 16/06/2026 em UTC
relogio.agora_utc = lambda: datetime(2026, 6, 16, 1, 0, tzinfo=timezone.utc)
r = TestClient(app).post("/api/v1/viagens", json={
    "tipo_veiculo": "TRUCK", "distancia_km": 100, "peso_carga_kg": 1000, "placa": "ABC1D23",
    "motorista_nome": "Ana Teste", "motorista_cpf": "52998224725",
    "origem": "Recife", "destino": "Natal", "data_partida": "2026-06-15"})
print(r.text, "HTTP", r.status_code, sep="\n")
PY
```

**Resultado esperado:** Em Recife ainda é 15/06, então a partida em 15/06 é "hoje": **201**.

**Resultado obtido:** **422**, "A data de partida não pode estar no passado".

**Evidência**
```
{"erros":[{"campo":"data_partida","mensagem":"A data de partida não pode estar no passado"}]}
HTTP
422
```

**Justificativa da severidade e da prioridade:** Todos os dias, das 21h à meia-noite, o sistema recusa viagens para o próprio dia. O mesmo desvio desloca em um dia o limite de 90 dias; hoje isso não aparece porque o DEF-06 o compensa. **Corrigir só o DEF-06 faria o sistema aceitar 91 dias nesse horário**, então os dois devem ser corrigidos juntos.

**Causa provável:** `app/regras.py`, linha 63: usa `agora_utc().date()` sem converter para `config.FUSO_HORARIO`, que está definido e não é usado.

---

<a id="def-08"></a>
## DEF-08 — Placa em letras minúsculas é rejeitada

| Campo | Valor |
|---|---|
| Regra violada | RN01 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacao_viagem.py::test_placa_em_minusculas_e_convertida_para_maiusculas`<br>`tests/test_revisao_ia_corrigido.py::test_placas_validas[abc1d23-ABC1D23]` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"abc1d23","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
```

**Resultado esperado:** O sistema converte para maiúsculas antes de validar: **201**, com `placa` = "ABC1D23".

**Resultado obtido:** **422**, "Placa inválida".

**Evidência**
```
{"erros":[{"campo":"placa","mensagem":"Placa inválida"}]}
HTTP 422
```

**Justificativa da severidade e da prioridade:** Recusa uma entrada válida e comum em digitação. Há contorno simples: digitar em maiúsculas.

**Causa provável:** `app/validacoes.py`, linha 9: falta `.upper()`.

---

<a id="def-09"></a>
## DEF-09 — CPF com os 11 dígitos iguais é aceito

| Campo | Valor |
|---|---|
| Regra violada | RN02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacao_viagem.py::test_cpf_com_todos_os_digitos_iguais_e_rejeitado` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"111.111.111-11","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
```

**Resultado esperado:** A especificação cita este CPF como inválido: **422** no campo `motorista_cpf`.

**Resultado obtido:** **201**, viagem criada com `motorista_cpf` = "11111111111".

**Evidência**
```
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"11111111111","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.601404+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 201
```

**Justificativa da severidade e da prioridade:** Permite agendar com um motorista inexistente, com o CPF fictício mais usado para burlar cadastros. Compromete a identificação do motorista, base da RN10. Não é alta porque depende de uso indevido.

**Causa provável:** `app/validacoes.py`, linhas 27 a 33: falta a verificação de dígitos repetidos.

---

<a id="def-10"></a>
## DEF-10 — CPF válido é rejeitado quando o cálculo do dígito verificador tem resto 10

| Campo | Valor |
|---|---|
| Regra violada | RN02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacao_viagem.py::test_cpf_com_digito_verificador_zero_por_resto_10_e_aceito` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"123.456.789-09","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
```

**Resultado esperado:** Para a base 123456789, a soma ponderada é 210 e (210 × 10) % 11 = 10, que pela regra da Receita vira dígito **0**. O segundo dígito é 9. O CPF 123.456.789-09 é válido: **201**.

**Resultado obtido:** **422**, "CPF inválido".

**Evidência**
```
{"erros":[{"campo":"motorista_cpf","mensagem":"CPF inválido"}]}
HTTP 422
```

**Justificativa da severidade e da prioridade:** Afeta cerca de **17% dos CPFs válidos** (medido em 200.000 CPFs gerados com semente fixa). Esses motoristas nunca conseguem ser agendados, e não há contorno.

**Causa provável:** `app/validacoes.py`, linha 24: falta tratar o resto 10 como 0. O valor 10 gera um "dígito" de dois caracteres, que nunca coincide com o CPF.

---

<a id="def-11"></a>
## DEF-11 — Carga perigosa é aceita quando `motorista_mopp` não é informado

| Campo | Valor |
|---|---|
| Regra violada | RN11 e RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacao_viagem.py::test_carga_perigosa_sem_informar_mopp_e_rejeitada` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'","carga_perigosa":true}'
```

**Resultado esperado:** RF02 define o padrão `false` para `motorista_mopp`, e a RN11 exige `true`: **422** no campo `motorista_mopp`.

**Resultado obtido:** **201**. A própria resposta mostra `carga_perigosa: true` com `motorista_mopp: false`.

**Evidência**
```
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":true,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.636926+00:00","frete_minimo":"636.00","pedagio":"0.00","valor_total":"636.00"}
HTTP 201
```

**Justificativa da severidade e da prioridade:** É a única regra de segurança do sistema, e basta omitir um campo opcional para contorná-la. O resultado é um motorista sem curso transportando produto perigoso.

**Causa provável:** `app/modelos.py`, linha 29 (padrão `None`) com `app/regras.py`, linha 69 (`is False` não cobre `None`).

---

<a id="def-12"></a>
## DEF-12 — Viagem em trânsito pode ser cancelada

| Campo | Valor |
|---|---|
| Regra violada | RN09 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_transicao_proibida_devolve_409_e_preserva_o_status[EM_TRANSITO-CANCELADA]`<br>`tests/test_revisao_ia_corrigido.py::test_cancelar_viagem_em_transito` |

**Pré-condições:** Uma viagem no status EM_TRANSITO (criada nos passos).

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
curl -s -w '\nHTTP %{http_code}\n' -X PATCH $API/viagens/1/status -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
curl -s -w '\nHTTP %{http_code}\n' -X PATCH $API/viagens/1/status -H "Content-Type: application/json" -d '{"status":"CANCELADA"}'
```

**Resultado esperado:** "Só viagens AGENDADA podem ser canceladas": a última chamada devolve **409** e o status continua EM_TRANSITO.

**Resultado obtido:** **200**, `status` = "CANCELADA".

**Evidência**
```
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.654022+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 201
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"EM_TRANSITO","criada_em":"2026-12-18T17:28:18.654022+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 200
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"CANCELADA","criada_em":"2026-12-18T17:28:18.654022+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 200
```

**Justificativa da severidade e da prioridade:** O veículo está na estrada, mas a viagem passa a constar como cancelada, que é um estado final e irreversível. A operação perde o acompanhamento e o motorista é liberado para outra viagem.

**Causa provável:** `app/regras.py`, linha 10: `CANCELADA` está entre os destinos de `EM_TRANSITO`.

---

<a id="def-13"></a>
## DEF-13 — Motorista em trânsito pode receber outra viagem na mesma data

| Campo | Valor |
|---|---|
| Regra violada | RN10 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_agendamento.py::test_motorista_com_viagem_em_transito_na_mesma_data_recebe_409` |

**Pré-condições:** Uma viagem no status EM_TRANSITO (criada nos passos).

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
curl -s -w '\nHTTP %{http_code}\n' -X PATCH $API/viagens/1/status -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"XYZ9876","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
```

**Resultado esperado:** EM_TRANSITO é um status ativo; o segundo agendamento devolve **409**.

**Resultado obtido:** **201**, segunda viagem criada para o mesmo CPF e data.

**Evidência**
```
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.684487+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 201
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"EM_TRANSITO","criada_em":"2026-12-18T17:28:18.684487+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 200
{"id":2,"placa":"XYZ9876","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.698507+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 201
```

**Justificativa da severidade e da prioridade:** Permite alocar em outra viagem um motorista que já está dirigindo, que é a situação que a RN10 quer evitar. O bloqueio funciona só enquanto a primeira viagem está AGENDADA.

**Causa provável:** `app/regras.py`, linha 15: `STATUS_ATIVOS` não inclui `EM_TRANSITO`.

---

<a id="def-14"></a>
## DEF-14 — Filtro por placa na listagem não normaliza o valor informado

| Campo | Valor |
|---|---|
| Regra violada | RF04 e RN01 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem.py::test_filtra_por_placa_normalizada` |

**Pré-condições:** Uma viagem com a placa ABC1234 (criada nos passos).

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC-1234","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
curl -s -w '\nHTTP %{http_code}\n' "$API/viagens?placa=ABC-1234"
```

**Resultado esperado:** A placa do filtro é normalizada: a viagem aparece, com `total_itens` = **1**.

**Resultado obtido:** `total_itens` = **0**, embora a viagem tenha sido criada com exatamente o mesmo texto.

**Evidência**
```
{"id":1,"placa":"ABC1234","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.715018+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 201
{"itens":[],"pagina":1,"tamanho":10,"total_itens":0,"total_paginas":0}
HTTP 200
```

**Justificativa da severidade e da prioridade:** A busca falha em silêncio, e o usuário conclui que a viagem não existe. Há contorno: digitar sem hífen. O filtro em minúsculas depende também da correção do DEF-08.

**Causa provável:** `app/main.py`, linha 108: compara com `placa` sem chamar `normalizar_placa`.

---

<a id="def-15"></a>
## DEF-15 — `total_paginas` ignora a última página incompleta

| Campo | Valor |
|---|---|
| Regra violada | RF04 |
| Severidade | Média |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem.py::test_total_de_paginas` |

**Pré-condições:** Uma viagem cadastrada (criada nos passos).

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
curl -s -w '\nHTTP %{http_code}\n' "$API/viagens"
```

**Resultado esperado:** Um item exige uma página: `total_paginas` = **1**. No exemplo da especificação, 23 itens com tamanho 10 exigem 3 páginas.

**Resultado obtido:** `total_paginas` = **0**, com `total_itens` = 1. Com 23 itens, o sistema informa 2.

**Evidência**
```
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.737556+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 201
{"itens":[{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.737556+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}],"pagina":1,"tamanho":10,"total_itens":1,"total_paginas":0}
HTTP 200
```

**Justificativa da severidade e da prioridade:** Uma interface que confie em `total_paginas` nunca mostra as últimas viagens, e mostra lista vazia quando há menos de 10. Os dados continuam acessíveis por `pagina`.

**Causa provável:** `app/main.py`, linha 118: divisão inteira, sem arredondar para cima.

---

<a id="def-16"></a>
## DEF-16 — Respostas 404 não seguem o formato padrão de erro

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 e RF03/RF05 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_agendamento.py::test_404_da_consulta_segue_o_formato_padrao_de_erro`<br>`tests/test_status.py::test_404_da_alteracao_de_status_segue_o_formato_padrao_de_erro` |

**Pré-condições:** Não existir viagem com id 999.

**Passos para reproduzir**
```bash
curl -s -w '\nHTTP %{http_code}\n' "$API/viagens/999"
curl -s -w '\nHTTP %{http_code}\n' -X PATCH $API/viagens/999/status -H "Content-Type: application/json" -d '{"status":"CANCELADA"}'
```

**Resultado esperado:** 404 com corpo `{"erros": [{"campo": "...", "mensagem": "..."}]}`.

**Resultado obtido:** 404 com corpo `{"detail": "Viagem não encontrada"}`.

**Evidência**
```
{"detail":"Viagem não encontrada"}
HTTP 404
{"detail":"Viagem não encontrada"}
HTTP 404
```

**Justificativa da severidade e da prioridade:** Quebra o contrato: um cliente que leia `erros` falha ao tratar o 404. O código HTTP está correto, o que reduz o impacto.

**Causa provável:** `app/main.py`, linhas 93 e 126: usam `HTTPException`, sem tratador registrado para o formato padrão.

---

<a id="def-17"></a>
## DEF-17 — Alterar para um status inexistente causa erro 500

| Campo | Valor |
|---|---|
| Regra violada | RF05 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_status_inexistente_devolve_422` |

**Pré-condições:** Uma viagem cadastrada (criada nos passos).

**Passos para reproduzir**
```bash
D=$(TZ=America/Recife date -d "+10 days" +%F)
curl -s -X POST $API/_teste/reset
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":1000,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Natal","data_partida":"'$D'"}'
curl -s -w '\nHTTP %{http_code}\n' -X PATCH $API/viagens/1/status -H "Content-Type: application/json" -d '{"status":"PERDIDA"}'
```

**Resultado esperado:** **422** no formato padrão de erro.

**Resultado obtido:** **500** Internal Server Error (`KeyError: 'PERDIDA'` no log do servidor).

**Evidência**
```
{"id":1,"placa":"ABC1D23","motorista_nome":"Ana Teste","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":1000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":0,"origem":"Recife","destino":"Natal","data_partida":"2026-12-28","status":"AGENDADA","criada_em":"2026-12-18T17:28:18.778154+00:00","frete_minimo":"530.00","pedagio":"0.00","valor_total":"530.00"}
HTTP 201
Internal Server Error
HTTP 500
```

**Justificativa da severidade e da prioridade:** Um erro simples do cliente vira falha do servidor, sem mensagem útil e com alarme falso no monitoramento. Os dados não são alterados.

**Causa provável:** `app/main.py`, linha 127: `StatusViagem[entrada.status]` sem tratar a chave inexistente. `app/modelos.py`, linha 36, declara `status` como `str`.

---

<a id="def-18"></a>
## DEF-18 — Distância com valor extremo causa erro 500

| Campo | Valor |
|---|---|
| Regra violada | RN05 e seção 5 |
| Severidade | Baixa |
| Prioridade | Baixa |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao.py::test_distancia_extrema_e_rejeitada_com_422` |

**Pré-condições:** Nenhuma.

**Passos para reproduzir**
```bash
curl -s -w '\nHTTP %{http_code}\n' -X POST $API/cotacoes -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1e30,"peso_carga_kg":8000}'
```

**Resultado esperado:** Distância fora do intervalo de 1 a 3.000 km: **422** no campo `distancia_km`.

**Resultado obtido:** **500** Internal Server Error (`decimal.InvalidOperation` no log). Ocorre também em `POST /viagens`.

**Evidência**
```
Internal Server Error
HTTP 500
```

**Justificativa da severidade e da prioridade:** Só ocorre com valores absurdos, improváveis em uso normal, e não altera dados. Ainda assim, qualquer cliente consegue provocar o erro.

**Causa provável:** `app/regras.py`, linha 29: `quantize` estoura a precisão do `Decimal` antes da verificação de limites.
