# Casos de teste — RotaCerta v1.3

**Como ler**
- Cada linha é um caso ou uma família de casos que varia um só valor; os valores são separados por `;` e os resultados seguem a mesma ordem.
- O resultado esperado foi calculado pela especificação. A conta está ao lado de cada valor no teste.
- **Pré-condição padrão:** repositório vazio, relógio em 15/06/2026 às 12h de Recife e corpo válido, em que só muda o campo indicado. O `—` significa apenas a pré-condição padrão.
- **Corpo válido:** TRUCK, 100 km, 1.000 kg, placa ABC1D23, CPF 52998224725, Recife → Natal, partida em 20/06/2026.
- **Exec.** é o número de execuções no `pytest`. Todos os casos estão automatizados.
- **Defeito** indica que o caso falha na versão 1.3.0 e está marcado com `xfail`.

## Cotação: contrato e campos

**Técnica:** Partição de equivalência

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-01 | RF01 | — | TRUCK, 100 km, 1.000 kg, 2 praças | 200; frete 530.00; pedágio 44.40; total 574.40; só os 7 campos do RF01 | `test_cotacao::test_cotacao_devolve_todos_os_campos_da_especificacao` | 1 | — |
| CT-02 | RF01 | — | Sem `carga_perigosa` e sem `pracas_pedagio` | Assume `false` e 0; pedágio 0.00 | `test_cotacao::test_cotacao_aplica_padroes_dos_campos_opcionais` | 1 | — |
| CT-03 | RF01 | Nenhuma viagem | Uma cotação válida | Listagem continua com 0 itens | `test_cotacao::test_cotacao_nao_cria_viagem` | 1 | — |
| CT-04 | RF01, seção 2 | — | 1.234,5 km, 7 praças | Os 3 valores são strings com 2 casas e ponto | `test_cotacao::test_valores_monetarios_sao_strings_com_duas_casas` | 1 | — |
| CT-05 | RF01, seção 5 | — | Ausente: tipo; distância; peso | 422 no campo ausente | `test_cotacao::test_cotacao_sem_campo_obrigatorio_e_rejeitada` | 3 | — |
| CT-06 | RF01, seção 5 | — | tipo=5; distância="cem"; peso=100,5; peso="pesado"; perigosa="talvez"; praças=1,5 | 422 no campo | `test_cotacao::test_cotacao_com_tipo_incompativel_e_rejeitada` | 6 | — |
| CT-07 | Seção 5 | — | Tipo, distância, peso e praças inválidos juntos | 422 com 4 entradas, uma por campo | `test_cotacao::test_cotacao_devolve_um_erro_por_campo_invalido` | 1 | — |
| CT-08 | RN04 | — | tipo = MOTO; vazio | 422 em `tipo_veiculo` | `test_cotacao::test_tipo_de_veiculo_fora_da_tabela_e_rejeitado` | 2 | — |

## Cotação: peso, distância e praças

**Técnica:** Análise de valor-limite

Limites de peso por tipo: VUC 3.000; TOCO 6.000; TRUCK 14.000; CARRETA 33.000; BITREM 45.000.

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-09 | RN04 | — | peso = -1; 0 | 422 em `peso_carga_kg` | `test_cotacao::test_peso_menor_ou_igual_a_zero_e_rejeitado` | 2 | — |
| CT-10 | RN04 | — | peso = 1 | 200 | `test_cotacao::test_peso_minimo_de_1_kg_e_aceito` | 1 | — |
| CT-11 | RN04 | — | peso = máximo - 1, nos 5 tipos | 200 | `test_cotacao::test_peso_1_kg_abaixo_da_carga_maxima_e_aceito` | 5 | — |
| CT-12 | RN04 | — | peso = máximo, nos 5 tipos | 200 | `test_cotacao::test_peso_igual_a_carga_maxima_e_aceito` | 5 | DEF-03 |
| CT-13 | RN04 | — | peso = máximo + 1, nos 5 tipos | 422 em `peso_carga_kg` | `test_cotacao::test_peso_1_kg_acima_da_carga_maxima_e_rejeitado` | 5 | — |
| CT-14 | RN05 | — | distância = 1; 1,1; 2.999,9; 3.000 | 200 | `test_cotacao::test_distancia_dentro_dos_limites_e_aceita` | 4 | — |
| CT-15 | RN05 | — | distância = -1; 0; 0,9; 3.000,1 | 422 em `distancia_km` | `test_cotacao::test_distancia_fora_dos_limites_e_rejeitada` | 4 | — |
| CT-16 | RN05 | — | distância = 100,55; 100,01 | 422 em `distancia_km` | `test_cotacao::test_distancia_com_mais_de_uma_casa_decimal_e_rejeitada` | 2 | — |
| CT-17 | RN05 | — | distância = 1e30 | 422 em `distancia_km` | `test_cotacao::test_distancia_extrema_e_rejeitada_com_422` | 1 | DEF-18 |
| CT-18 | RF01 | — | praças = 0; 1; 49; 50 (TRUCK) | Pedágio 0.00; 22.20; 1087.80; 1110.00 | `test_cotacao::test_numero_de_pracas_dentro_dos_limites` | 4 | — |
| CT-19 | RF01 | — | praças = -1; 51 | 422 em `pracas_pedagio` | `test_cotacao::test_numero_de_pracas_fora_dos_limites_e_rejeitado` | 2 | — |

## Cotação: frete, pedágio e total

**Técnica:** Tabela de decisão e valor-limite

Tabela de decisão da RN06 (Cd = custo por km × distância; D = carga e descarga):

| Condição | R1 | R2 | R3 | R4 |
|---|---|---|---|---|
| Carga perigosa | não | sim | não | sim |
| Distância ≥ 1.000 km | não | não | sim | sim |
| **Frete** | Cd + D | Cd × 1,2 + D | (Cd + D) × 0,9 | (Cd × 1,2 + D) × 0,9 |

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-20 | RN06 (R1) | — | 100 km: VUC; TOCO; TRUCK; CARRETA; BITREM | 290.00; 400.00; 530.00; 750.00; 960.00 | `test_cotacao::test_frete_comum_de_curta_distancia` | 5 | — |
| CT-21 | RN06 (R2) | — | 100 km, perigosa: VUC; TOCO; TRUCK; CARRETA; BITREM | 332.00; 456.00; 600.00; 848.00; 1084.00 | `test_cotacao::test_adicional_de_carga_perigosa_incide_so_sobre_a_distancia` | 5 | DEF-01 |
| CT-22 | RN06 (R1/R3) | — | TRUCK: 999,9; 1.000; 1.000,1; 3.000 km | 3679.65 (sem desconto); 3312.00; 3312.32; 9612.00 | `test_cotacao::test_desconto_de_longa_distancia` | 4 | DEF-02 (só 1.000) |
| CT-23 | RN06 (R4) | — | TRUCK, 2.000 km, perigosa | (7.000 × 1,2 + 180) × 0,9 = 7722.00 | `test_cotacao::test_carga_perigosa_com_desconto_de_longa_distancia` | 1 | DEF-01 |
| CT-24 | RN06.5 | — | VUC 1.007,5; TRUCK 1.000,3; CARRETA 1.007,5 km | 1.976,175 → 1976.18; 3.312,945 → 3312.95; 4.677,075 → 4677.08 | `test_cotacao::test_meio_centavo_e_arredondado_para_cima` | 3 | DEF-04 |
| CT-25 | RN06.5 | — | VUC, 1.000,6 km | 1.963,134 → 1963.13 | `test_cotacao::test_menos_de_meio_centavo_e_arredondado_para_baixo` | 1 | — |
| CT-26 | RN07 | — | 2 praças: VUC; TOCO; TRUCK; CARRETA; BITREM | 29.60; 29.60; 44.40; 74.00; 103.60 | `test_cotacao::test_pedagio_por_numero_de_eixos` | 5 | DEF-05 (só BITREM) |
| CT-27 | RN07 | — | CARRETA, 100 km, 3 praças | 750.00 + 111.00 = 861.00 | `test_cotacao::test_valor_total_soma_frete_e_pedagio` | 1 | — |
| CT-28 | RN06, RN07 | — | TRUCK, 2.000 km, 10 praças | 6462.00 + 222.00 = 6684.00 (pedágio sem desconto) | `test_cotacao::test_desconto_de_longa_distancia_nao_incide_sobre_o_pedagio` | 1 | — |

## Viagem: placa, CPF, nome, origem e destino

**Técnica:** Partição de equivalência e valor-limite

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-29 | RN01 | — | ABC1234; ABC1D23; ABC-1234; com espaços nas pontas | 201; armazenada sem hífen e sem espaços | `test_validacao_viagem::test_placa_valida_e_armazenada_normalizada` | 5 | — |
| CT-30 | RN01 | — | abc1234; abc1d23; Abc-1234 | 201; armazenada em maiúsculas | `test_validacao_viagem::test_placa_em_minusculas_e_convertida_para_maiusculas` | 3 | DEF-08 |
| CT-31 | RN01 | — | vazia; AB12345; ABCD123; ABC123; ABC12345; ABC12D3; `ABC 1234`; ABC1234X | 422 em `placa` | `test_validacao_viagem::test_placa_fora_dos_formatos_e_rejeitada` | 8 | — |
| CT-32 | RN02 | — | 529.982.247-25; 52998224725 | 201; armazenado 52998224725 | `test_validacao_viagem::test_cpf_com_ou_sem_pontuacao_e_armazenado_so_com_digitos` | 2 | — |
| CT-33 | RN02 | — | 12345678909; 12345670240; 39053344705 (resto 10 → dígito 0) | 201 | `test_validacao_viagem::test_cpf_com_digito_verificador_zero_por_resto_10_e_aceito` | 3 | DEF-10 |
| CT-34 | RN02 | — | 1º dígito errado; 2º dígito errado; 10 dígitos; 12 dígitos; vazio | 422 em `motorista_cpf` | `test_validacao_viagem::test_cpf_invalido_e_rejeitado` | 5 | — |
| CT-35 | RN02 | — | 000.000.000-00; 111.111.111-11; 99999999999 | 422 em `motorista_cpf` | `test_validacao_viagem::test_cpf_com_todos_os_digitos_iguais_e_rejeitado` | 3 | DEF-09 |
| CT-36 | RN03 | — | nome com 1; 100; 100 + espaços nas pontas | 201 | `test_validacao_viagem::test_nome_do_motorista_dentro_dos_limites` | 3 | — |
| CT-37 | RN03 | — | nome vazio; só espaços; 101 caracteres | 422 em `motorista_nome` | `test_validacao_viagem::test_nome_do_motorista_fora_dos_limites_e_rejeitado` | 3 | — |
| CT-38 | RN03 | — | origem vazia; destino vazio | 422 no campo | `test_validacao_viagem::test_origem_e_destino_nao_podem_ser_vazios` | 2 | — |
| CT-39 | RN03 | — | origem Recife; destino Recife; RECIFE; recife | 422 em `destino` | `test_validacao_viagem::test_destino_igual_a_origem_e_rejeitado_sem_distinguir_caixa` | 3 | — |

## Viagem: data de partida

**Técnica:** Análise de valor-limite

Hoje = 15/06/2026; hoje + 90 = 13/09/2026.

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-40 | RN08 | — | hoje; hoje + 1; hoje + 89; hoje + 90 | 201 | `test_validacao_viagem::test_data_de_partida_dentro_da_janela_e_aceita` | 4 | DEF-06 (só + 90) |
| CT-41 | RN08 | — | ontem; hoje + 91 | 422 em `data_partida` | `test_validacao_viagem::test_data_de_partida_fora_da_janela_e_rejeitada` | 2 | — |
| CT-42 | RN08, seção 2 | — | 15/06/2026; 2026-02-30; amanhã | 422 em `data_partida` | `test_validacao_viagem::test_data_de_partida_malformada_e_rejeitada` | 3 | — |
| CT-43 | RN08, seção 2 | Relógio: 21h00 e 23h59 de 15/06 em Recife | partida = 15/06 | 201 | `test_validacao_viagem::test_partida_hoje_e_aceita_no_fim_da_noite_de_recife` | 2 | DEF-07 |
| CT-44 | RN08, seção 2 | Relógio: 00h00 de 16/06 em Recife | partida = 15/06 | 422 em `data_partida` | `test_validacao_viagem::test_partida_ontem_e_rejeitada_logo_apos_a_meia_noite_de_recife` | 1 | — |
| CT-45 | RN08, seção 2 | Relógio: 22h00 de 15/06 em Recife | partida = 14/09 (hoje + 91) | 422 em `data_partida` | `test_validacao_viagem::test_partida_em_91_dias_e_rejeitada_no_fim_da_noite_de_recife` | 1 | — |

## Viagem: carga perigosa e MOPP

**Técnica:** Tabela de decisão

| Condição | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|
| Carga perigosa | não | não | sim | sim | sim |
| `motorista_mopp` | false | true | true | false | omitido |
| **Resultado** | 201 | 201 | 201 | 422 | 422 |

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-46 | RN11 (M1 a M3) | — | As 3 combinações permitidas | 201 | `test_validacao_viagem::test_combinacoes_permitidas_de_carga_perigosa_e_mopp` | 3 | — |
| CT-47 | RN11 (M4) | — | perigosa, mopp = false | 422 em `motorista_mopp` | `test_validacao_viagem::test_carga_perigosa_com_motorista_sem_mopp_e_rejeitada` | 1 | — |
| CT-48 | RN11 (M5) | — | perigosa, mopp omitido | 422 em `motorista_mopp` | `test_validacao_viagem::test_carga_perigosa_sem_informar_mopp_e_rejeitada` | 1 | DEF-11 |

## Viagem: agendamento, consulta e validação conjunta

**Técnica:** Partição de equivalência

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-49 | RF02 | — | CARRETA, 500 km, 4 praças, placa e CPF com pontuação | 201; todos os campos; frete 2710.00; pedágio 148.00; total 2858.00; AGENDADA | `test_agendamento::test_viagem_criada_devolve_dados_recebidos_e_calculados` | 1 | — |
| CT-50 | RF02 | — | Sem campos opcionais | `false`, `false` e 0 | `test_agendamento::test_viagem_aplica_padroes_dos_campos_opcionais` | 1 | — |
| CT-51 | RF02 | — | Duas viagens seguidas | id da segunda = id da primeira + 1 | `test_agendamento::test_ids_sao_sequenciais` | 1 | — |
| CT-52 | RF02, seção 5 | — | Cada um dos 9 campos obrigatórios ausente | 422 no campo ausente | `test_validacao_viagem::test_viagem_sem_campo_obrigatorio_e_rejeitada` | 9 | — |
| CT-53 | Seção 5 | — | 7 campos inválidos juntos | 422 com 7 entradas | `test_validacao_viagem::test_viagem_devolve_um_erro_por_campo_invalido` | 1 | — |
| CT-54 | RF02 | — | Placa inválida | 422 e listagem com 0 itens | `test_validacao_viagem::test_viagem_rejeitada_nao_e_gravada` | 1 | — |
| CT-55 | RF02, RN04, RN05 | — | tipo MOTO; 14.001 kg; 3.000,1 km; 51 praças | 422 no campo | `test_validacao_viagem::test_regras_da_cotacao_valem_no_agendamento` | 4 | — |
| CT-56 | RF03 | 2 viagens | GET da primeira | 200, igual à resposta da criação | `test_agendamento::test_consulta_devolve_a_viagem_criada` | 1 | — |
| CT-57 | RF03 | Nenhuma viagem | GET id 999 | 404 | `test_agendamento::test_consulta_de_viagem_inexistente_devolve_404` | 1 | — |
| CT-58 | RF03, seção 2 | Nenhuma viagem | GET id 999 | Corpo no formato padrão de erro | `test_agendamento::test_404_da_consulta_segue_o_formato_padrao_de_erro` | 1 | DEF-16 |

## Disponibilidade do motorista

**Técnica:** Tabela de decisão

| Condição | D1 | D2 | D3 | D4 | D5 | D6 |
|---|---|---|---|---|---|---|
| Mesmo CPF | sim | sim | sim | sim | sim | não |
| Mesma data | sim | sim | sim | sim | não | sim |
| Status da viagem anterior | AGENDADA | EM_TRANSITO | ENTREGUE | CANCELADA | qualquer | qualquer |
| **Resultado** | 409 | 409 | 201 | 201 | 201 | 201 |

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-59 | RN10 (D1) | Viagem AGENDADA | Mesmo CPF e data, outra placa | 409; nada é gravado | `test_agendamento::test_motorista_com_viagem_agendada_na_mesma_data_recebe_409` | 1 | — |
| CT-60 | RN10 (D2) | Viagem EM_TRANSITO | Mesmo CPF e data | 409 | `test_agendamento::test_motorista_com_viagem_em_transito_na_mesma_data_recebe_409` | 1 | DEF-13 |
| CT-61 | RN10 (D3, D4) | Viagem ENTREGUE; CANCELADA | Mesmo CPF e data | 201 | `test_agendamento::test_viagem_encerrada_libera_o_motorista` | 2 | — |
| CT-62 | RN10 (D5) | Viagem em 20/06 | Mesmo CPF, 21/06 | 201 | `test_agendamento::test_mesmo_motorista_pode_viajar_em_outra_data` | 1 | — |
| CT-63 | RN10 (D6) | Viagem do motorista A | Motorista B, mesma data | 201 | `test_agendamento::test_outro_motorista_pode_viajar_na_mesma_data` | 1 | — |
| CT-64 | RN10, RN02 | Viagem com CPF sem pontuação | Mesmo CPF com pontuação, outro nome | 409 | `test_agendamento::test_motorista_e_identificado_pelo_cpf_normalizado` | 1 | — |
| CT-65 | RN10 | Motorista ocupado | Mesmo CPF e data, placa inválida | 422 em `placa`, e não 409 | `test_agendamento::test_validacao_vem_antes_da_verificacao_de_disponibilidade` | 1 | — |

## Ciclo de vida da viagem

**Técnica:** Transição de estados

As 16 combinações (linha = status atual, coluna = novo):

| | AGENDADA | EM_TRANSITO | ENTREGUE | CANCELADA |
|---|---|---|---|---|
| **AGENDADA** | 409 | **200** | 409 | **200** |
| **EM_TRANSITO** | 409 | 409 | **200** | 409 (DEF-12) |
| **ENTREGUE** | 409 | 409 | 409 | 409 |
| **CANCELADA** | 409 | 409 | 409 | 409 |

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-66 | RN09, RF05 | Viagem no status atual | As 3 transições permitidas | 200; só o status muda; mudança persistida | `test_status::test_transicao_permitida_devolve_a_viagem_atualizada` | 3 | — |
| CT-67 | RN09, RF05 | Viagem no status atual | As 13 transições proibidas | 409; status preservado | `test_status::test_transicao_proibida_devolve_409_e_preserva_o_status` | 13 | DEF-12 (só EM_TRANSITO → CANCELADA) |
| CT-68 | RF05 | 2 viagens | Cancelar a primeira | A segunda não muda | `test_status::test_alterar_status_nao_afeta_outras_viagens` | 1 | — |
| CT-69 | RF05 | Nenhuma viagem | PATCH id 999 | 404 | `test_status::test_status_de_viagem_inexistente_devolve_404` | 1 | — |
| CT-70 | RF05, seção 2 | Nenhuma viagem | PATCH id 999 | Corpo no formato padrão de erro | `test_status::test_404_da_alteracao_de_status_segue_o_formato_padrao_de_erro` | 1 | DEF-16 |
| CT-71 | RF05 | Viagem AGENDADA | status = PERDIDA | 422 em `status` | `test_status::test_status_inexistente_devolve_422` | 1 | DEF-17 |
| CT-72 | RF05, seção 5 | Viagem AGENDADA | Corpo vazio | 422 em `status` | `test_status::test_corpo_sem_status_devolve_422` | 1 | — |

## Listagem

**Técnica:** Partição de equivalência e valor-limite

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-73 | RF04 | Nenhuma viagem | Sem parâmetros | Lista vazia, página 1, tamanho 10, totais 0 | `test_listagem::test_lista_vazia` | 1 | — |
| CT-74 | RF04 | 1 viagem | Sem parâmetros | Item igual à viagem criada | `test_listagem::test_item_da_lista_e_igual_a_viagem_consultada` | 1 | — |
| CT-75 | RF04 | 4 viagens fora de ordem, 2 na mesma data | Sem parâmetros | Por data e, no empate, por id | `test_listagem::test_ordena_por_data_de_partida_e_desempata_por_id` | 1 | — |
| CT-76 | RF04 | 1 viagem em cada status | Filtro por cada status | Só a viagem daquele status | `test_listagem::test_filtra_por_status` | 4 | — |
| CT-77 | RF04 | — | status = PERDIDA | 422 em `status` | `test_listagem::test_filtro_com_status_inexistente_devolve_422` | 1 | — |
| CT-78 | RF04, RN01 | Placas ABC1234 e XYZ9876 | ABC1234; ABC-1234; com espaços; abc1234 | Só a viagem ABC1234 | `test_listagem::test_filtra_por_placa_normalizada` | 4 | DEF-14 (exceto ABC1234) |
| CT-79 | RF04 | 3 viagens | status e placa juntos | Só a que atende aos dois | `test_listagem::test_filtros_de_status_e_placa_sao_combinados` | 1 | — |
| CT-80 | RF04 | 5 viagens | tamanho 2, páginas 1 a 3 | 2, 2 e 1 itens, sem repetição | `test_listagem::test_paginas_cobrem_todos_os_itens_sem_repetir` | 1 | — |
| CT-81 | RF04 | 11 viagens | Sem parâmetros | 10 primeiras | `test_listagem::test_tamanho_padrao_da_pagina_e_10` | 1 | — |
| CT-82 | RF04 | — | tamanho = 50 | 200 | `test_listagem::test_tamanho_maximo_de_50_e_aceito` | 1 | — |
| CT-83 | RF04 | — | página = 0; -1; abc; tamanho = 0; 51; abc | 422 no parâmetro | `test_listagem::test_parametros_de_paginacao_invalidos_devolvem_422` | 6 | — |
| CT-84 | RF04 | 1; 9; 10; 11; 20; 23 viagens | tamanho 10 | 1; 1; 1; 2; 2; 3 páginas | `test_listagem::test_total_de_paginas` | 6 | DEF-15 (1, 9, 11 e 23) |
| CT-85 | RF04 | 2 CANCELADA e 1 AGENDADA | status = CANCELADA, tamanho 1 | 2 itens, 2 páginas | `test_listagem::test_totais_consideram_apenas_os_itens_filtrados` | 1 | — |

## Rotas de apoio

**Técnica:** Partição de equivalência

| ID | Regra | Pré-condições | Entrada | Resultado esperado | Teste automatizado | Exec. | Defeito |
|---|---|---|---|---|---|---|---|
| CT-86 | RF06 | — | GET /health | 200, `status` = ok e `versao` preenchida | `test_rotas_de_apoio::test_health_informa_status_e_versao` | 1 | — |
| CT-87 | RF06 | 1 viagem | POST reset | 204 sem corpo; a viagem deixa de existir | `test_rotas_de_apoio::test_reset_apaga_todas_as_viagens` | 1 | — |

## Matriz de rastreabilidade

| Regra | Casos | Defeitos |
|---|---|---|
| RF01 — Cotar frete | CT-01, CT-02, CT-03, CT-04, CT-05, CT-06, CT-18, CT-19 | — |
| RF02 — Agendar viagem | CT-49, CT-50, CT-51, CT-52, CT-54, CT-55 | — |
| RF03 — Consultar viagem | CT-56, CT-57, CT-58 | DEF-16 |
| RF04 — Listar viagens | CT-73, CT-74, CT-75, CT-76, CT-77, CT-78, CT-79, CT-80, CT-81, CT-82, CT-83, CT-84, CT-85 | DEF-14, DEF-15 |
| RF05 — Alterar status | CT-66, CT-67, CT-68, CT-69, CT-70, CT-71, CT-72 | DEF-12, DEF-16, DEF-17 |
| RF06 — Rotas de apoio | CT-86, CT-87 | — |
| RN01 — Placa | CT-29, CT-30, CT-31, CT-78 | DEF-08, DEF-14 |
| RN02 — CPF | CT-32, CT-33, CT-34, CT-35, CT-64 | DEF-09, DEF-10 |
| RN03 — Nome, origem e destino | CT-36, CT-37, CT-38, CT-39 | — |
| RN04 — Tipos e capacidade | CT-08, CT-09, CT-10, CT-11, CT-12, CT-13, CT-55 | DEF-03 |
| RN05 — Distância | CT-14, CT-15, CT-16, CT-17, CT-55 | DEF-18 |
| RN06 — Frete mínimo | CT-20, CT-21, CT-22, CT-23, CT-24, CT-25, CT-28 | DEF-01, DEF-02, DEF-04 |
| RN07 — Pedágio e total | CT-26, CT-27, CT-28 | DEF-05 |
| RN08 — Data de partida | CT-40, CT-41, CT-42, CT-43, CT-44, CT-45 | DEF-06, DEF-07 |
| RN09 — Ciclo de vida | CT-66, CT-67 | DEF-12 |
| RN10 — Disponibilidade | CT-59, CT-60, CT-61, CT-62, CT-63, CT-64, CT-65 | DEF-13 |
| RN11 — Carga perigosa | CT-46, CT-47, CT-48 | DEF-11 |
| Seção 2 — Convenções gerais | CT-04, CT-42, CT-43, CT-44, CT-45, CT-58, CT-70 | DEF-07, DEF-16 |
| Seção 5 — Validação | CT-05, CT-06, CT-07, CT-52, CT-53, CT-72 | — |

**Totais:** 87 casos projetados, 216 execuções, 17 de 17 regras cobertas. A suíte completa tem 233 execuções, porque inclui os 3 testes de exemplo e os 14 da revisão T6, que repetem regras já listadas aqui.
