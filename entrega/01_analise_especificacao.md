# Análise da especificação — RotaCerta v1.3

Cada item traz a pergunta que eu faria ao time e a premissa adotada para seguir. Quando a premissa é frágil, preferi **não automatizar**, para não criar um teste com expectativa inventada.

## Ambiguidades, lacunas e inconsistências

| ID | Trecho | Problema | Pergunta ao time | Premissa adotada | Testes afetados |
|---|---|---|---|---|---|
| AMB-01 | RN01 | **Ambiguidade.** O texto manda remover o hífen antes de validar, mas só diz que o formato *antigo* pode ser informado com hífen. `ABC-1D23` é válida? | O hífen é aceito na placa Mercosul? | Aceito, pela regra geral de normalização. O sistema se comporta assim. | Nenhum automatizado |
| AMB-02 | RN01 | **Lacuna.** Não diz em que posição o hífen é aceito. `A-B-C1234` vira `ABC1234`. | O hífen deve ser aceito só depois da terceira letra? | Só testo a posição usual, `ABC-1234`. | `test_placa_valida_e_armazenada_normalizada` |
| AMB-03 | RN02 | **Ambiguidade.** "Com ou sem pontuação" não define os caracteres aceitos. O sistema descarta qualquer não dígito, e `x529982y24725` é aceito. | Letras e outros símbolos devem invalidar o CPF? | Pontuação é só ponto e hífen, na máscara usual. Outros caracteres não são testados. | `test_cpf_com_ou_sem_pontuacao_e_armazenado_so_com_digitos` |
| AMB-04 | RF02, RN03 | **Inconsistência.** O nome desconsidera espaços nas pontas; para origem e destino isso não é dito. `"   "` é vazio? `"Recife "` é igual a `"Recife"`? | Espaços nas pontas contam em origem e destino? | Testo só a string vazia e a diferença de maiúsculas. | `test_origem_e_destino_nao_podem_ser_vazios`, `test_destino_igual_a_origem_e_rejeitado_sem_distinguir_caixa` |
| AMB-05 | RF02 | **Lacuna.** Só placa e CPF são citados como normalizados na resposta. O nome volta com ou sem os espaços das pontas? | O nome deve ser armazenado sem os espaços? | As duas formas são aceitas; o teste compara sem os espaços. | `test_nome_do_motorista_dentro_dos_limites` |
| AMB-06 | RN11, seção 5 | **Lacuna.** A cotação aceita `carga_perigosa`, mas não tem `motorista_mopp`. A RN11 vale para ela? | A cotação deve avisar que será exigido MOPP? | A RN11 vale só para viagens, como diz o texto. | Testes de carga perigosa em `test_cotacao.py` |
| AMB-07 | RN11, RF02 | **Lacuna.** O que fazer com `motorista_mopp: null` explícito? | `null` é ausência (vale `false`) ou tipo incompatível? | Em ambos os casos o resultado com carga perigosa seria 422. Automatizo só a omissão do campo. | `test_carga_perigosa_sem_informar_mopp_e_rejeitada` |
| AMB-08 | Seção 5 | **Ambiguidade.** "Uma entrada por campo inválido" vale quando há, ao mesmo tempo, campo ausente e regra violada? O sistema valida em duas etapas e devolve só a primeira. | Todos os erros devem vir em uma única resposta? | Erros do mesmo tipo vêm juntos. Não testo a mistura. | `test_cotacao_devolve_um_erro_por_campo_invalido`, `test_viagem_devolve_um_erro_por_campo_invalido` |
| AMB-09 | Seção 5 | **Ambiguidade.** "Tipo incompatível" não diz se há conversão. O sistema aceita `"100"` e `true` como peso, e `"yes"` como booleano. | A API deve ser estrita com os tipos? | Testo só valores impossíveis de converter (`"cem"`, `100.5` para inteiro). | `test_cotacao_com_tipo_incompativel_e_rejeitada` |
| AMB-10 | Seção 2, RN08 | **Ambiguidade.** Data só como `AAAA-MM-DD`, mas o sistema aceita também `2026-06-20T00:00:00` e número de segundos. | Outros formatos devem ser rejeitados? | Testo só formatos claramente inválidos. | `test_data_de_partida_malformada_e_rejeitada` |
| AMB-11 | RF02 | **Lacuna.** `criada_em` não tem formato nem fuso definidos. O sistema responde em UTC, e o fuso de referência é Recife. | Qual o formato e o fuso de `criada_em`? | Basta existir e ser ISO 8601. | `test_viagem_criada_devolve_dados_recebidos_e_calculados` |
| AMB-12 | RF05 | **Lacuna.** Viagem inexistente e status inexistente na mesma requisição: 404 ou 422? | Qual erro tem precedência? | Testo um erro por vez. | `test_status_de_viagem_inexistente_devolve_404`, `test_status_inexistente_devolve_422` |
| AMB-13 | RF04 | **Lacuna.** Página além da última: lista vazia ou 404? | O que devolver quando `pagina > total_paginas`? | 200 com lista vazia seria o usual; não automatizado. | Nenhum |
| AMB-14 | RF04 | **Lacuna.** Filtro com placa malformada ou vazia: 422, lista vazia ou sem filtro? | O filtro deve validar a placa? | Só testo filtros com placas válidas. | `test_filtra_por_placa_normalizada` |
| AMB-15 | Seção 2 | **Lacuna.** O formato padrão cobre "toda resposta 404, 409 ou 422", mas não diz o valor de `campo` em 404 e 409. Rotas desconhecidas também seguem o formato? | Qual `campo` usar em 404 e 409? | Verifico a estrutura, não o nome do campo, em 404 e 409. Não testo rotas desconhecidas. | `test_404_*`, testes de 409 |
| AMB-16 | RN10 | **Lacuna de negócio.** O conflito considera só a data de partida. Uma viagem de 3.000 km dura dias, e o motorista pode ser agendado para o dia seguinte. | O conflito deve considerar a duração da viagem? | Vale o texto: só a mesma data. | `test_mesmo_motorista_pode_viajar_em_outra_data` |
| AMB-17 | RN10 | **Lacuna de negócio.** Nada impede duas viagens ativas do mesmo *veículo* na mesma data. | O veículo também deve ter controle de disponibilidade? | Não há restrição por placa. | `test_outro_motorista_pode_viajar_na_mesma_data` (usa a mesma placa) |
| AMB-18 | RN09 | **Lacuna de negócio.** Não há relação entre status e data: uma viagem pode ir para EM_TRANSITO ou ENTREGUE antes da partida. | A transição deve respeitar `data_partida`? | Não há restrição por data. | Todos em `test_status.py` |
| AMB-19 | RF06 | **Risco.** `POST /api/v1/_teste/reset` apaga tudo, e a API não prevê autenticação. | A rota será desativada em produção? Quem controla o acesso? | A rota existe nesta versão, como especificado. | `test_reset_apaga_todas_as_viagens` |
| AMB-20 | RF01 | **Inconsistência.** A resposta da cotação devolve os dados recebidos, exceto `peso_carga_kg`. | A omissão é intencional? | Vale a lista do RF01, sem o peso. | `test_cotacao_devolve_todos_os_campos_da_especificacao` |

## Interpretações em que o texto é suficiente

- **RN06, item 4:** "a partir de 1.000 km" inclui 1.000,0 km.
- **RN08:** "no máximo 90 dias de hoje, inclusive" inclui hoje + 90.
- **RN06, item 2:** o adicional incide "sobre o componente de distância", portanto não sobre carga e descarga.
- **RN06, itens 3 e 4:** o desconto incide sobre o frete, que inclui carga e descarga, mas não sobre o pedágio (RN07).
- **RN07:** o arredondamento do pedágio nunca altera o valor, porque 7,40 × inteiro tem no máximo duas casas.

## Perguntas que eu levaria primeiro

1. **AMB-19**, porque uma chamada sem autenticação apaga todos os dados.
2. **AMB-16 e AMB-17**, porque a regra atual permite alocações impossíveis na prática.
3. **AMB-09**, porque define o contrato com os sistemas clientes.
