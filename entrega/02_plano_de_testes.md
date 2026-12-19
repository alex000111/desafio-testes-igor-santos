# Plano de testes — RotaCerta v1.3

## 1. Objetivo e escopo

Avaliar se a versão 1.3 cumpre `docs/ESPECIFICACAO.md` e dar ao gerente de produto base para decidir sobre a liberação.

### 1.1 Dentro do escopo
- RF01 a RF06 e RN01 a RN11, pela interface HTTP.
- Contrato das respostas: códigos, campos, formato monetário e formato de erro.
- Comportamento na virada do dia em Recife.

### 1.2 Fora do escopo (e por quê)

| Item | Motivo |
|---|---|
| Desempenho e carga | Não há requisito de tempo ou volume para servir de critério. |
| Segurança (autenticação, autorização) | A especificação não trata do tema; registrado como risco (AMB-19). |
| Concorrência | Os dados ficam em memória e não há requisito; registrado como risco remanescente. |
| Persistência | Reiniciar apaga tudo, por definição (seção 1). |
| Interface gráfica | Não existe. |

## 2. Análise de riscos

Probabilidade e impacto de 1 (baixo) a 3 (alto); a exposição é o produto.

| # | Risco | Prob. | Imp. | Exp. | Prioridade | Como será tratado |
|---|---|---|---|---|---|---|
| R1 | Frete, pedágio ou total errado (RN06, RN07). Há várias etapas, ordem de operações e arredondamento. | 3 | 3 | 9 | Alta | Tabela de decisão, todos os tipos, limites de 1.000 km e meio centavo, valores calculados à parte |
| R2 | Motorista sem MOPP com carga perigosa (RN11) | 2 | 3 | 6 | Alta | Tabela de decisão completa, inclusive campo omitido |
| R3 | Motorista alocado em duas viagens (RN10) | 2 | 3 | 6 | Alta | Uma verificação para cada status da viagem anterior |
| R4 | Transição indevida de status (RN09) | 2 | 3 | 6 | Alta | Matriz 4 × 4 completa |
| R5 | Cliente válido recusado por erro de limite (RN04, RN05, RN08) | 3 | 2 | 6 | Alta | Valor-limite: abaixo, no limite e acima |
| R6 | CPF válido recusado ou inválido aceito (RN02) | 2 | 3 | 6 | Alta | Partições, inclusive resto 10 e dígitos repetidos |
| R7 | "Hoje" errado perto da meia-noite (RN08) | 2 | 2 | 4 | Média | Relógio simulado às 21h00, 23h59 e 00h00 de Recife |
| R8 | Listagem incompleta (RF04) | 2 | 2 | 4 | Média | Ordenação, filtros e total de páginas |
| R9 | Erro fora do contrato ou HTTP 500 (seções 2 e 5) | 2 | 2 | 4 | Média | Estrutura de erro conferida em todos os testes negativos |
| R10 | Placa não normalizada (RN01) | 2 | 1 | 2 | Baixa | Partições de formato |
| R11 | Rotas de apoio (RF06) | 1 | 1 | 1 | Baixa | Um teste por rota |

A ordem de trabalho segue a exposição: cálculo, depois segurança e ciclo de vida, depois validações, e por fim listagem e apoio.

## 3. Abordagem

**Nível e tipos.** Testes funcionais de API em processo, com `TestClient`. Esse nível exercita validação, regra e serialização juntas, executa em segundos e não depende da estrutura interna, o que permite rodar a mesma suíte em uma versão corrigida. Não há testes unitários de funções internas, porque elas podem mudar na correção.

**Técnicas**

| Técnica | Onde |
|---|---|
| Partição de equivalência | Placa, CPF, tipos, campos ausentes ou incompatíveis |
| Valor-limite | Peso, distância, praças, data, nome, paginação, 1.000 km |
| Tabela de decisão | Frete (perigosa × distância), MOPP, disponibilidade do motorista |
| Transição de estados | RN09, com as 16 combinações |
| Suposição de erro | Fuso horário, meio centavo, resto 10 no CPF, valores extremos |

**Manual e automatizado.** A exploração inicial da API levanta hipóteses. Toda hipótese confirmada vira teste automatizado e relatório de defeito. O que não tem base na especificação vira pergunta na T1.

**Oráculo.** O valor esperado vem sempre da especificação, com a conta ao lado do teste, nunca da resposta do sistema.

## 4. Ambiente e dados de teste

- Python 3.11 e 3.13, com as versões de `requirements.txt`; execução local e no GitHub Actions.
- Repositório em memória limpo antes e depois de cada teste.
- Relógio fixo em 15/06/2026, 12h de Recife, por `app.relogio.agora_utc`.
- Dados fictícios; cada teste parte de um corpo válido e altera só o campo em estudo.
- Cada teste isola um defeito. Exemplo: os testes de arredondamento não usam carga perigosa, para não misturar com o DEF-01.

## 5. Critérios

**Entrada:** ambiente instalado, os 3 testes de exemplo passando e a especificação lida.

**Saída**
- Todas as regras RF01–RF06 e RN01–RN11 com pelo menos um caso positivo e um negativo, quando aplicável.
- Riscos de prioridade alta com todos os casos automatizados.
- `pytest` sem falhas, com cada `xfail` ligado a um defeito reproduzido.
- Cobertura de ramos de `app/` de pelo menos 90%, usada para achar lacunas e não como meta de qualidade.

**Suspensão:** a API não sobe ou a suíte de exemplo falha. Retomo quando o ambiente voltar.

**Critério proposto para liberar a versão:** nenhum defeito crítico ou alto aberto.

## 6. Cronograma e acompanhamento

| Período | Atividade |
|---|---|
| 0h00–0h30 | Ambiente, repositório e leitura |
| 0h30–1h30 | T1: análise da especificação |
| 1h30–2h15 | T2: riscos e plano |
| 2h15–3h30 | T3: casos de teste |
| 3h30–6h00 | T4: automação, na ordem dos riscos |
| 6h00–7h15 | T5: reprodução e relato dos defeitos |
| 7h15–8h00 | T6: revisão dos testes de IA |
| 8h00–8h30 | T7: pipeline e README |
| 8h30–9h00 | T8: relatório final e uso de IA |
| 9h00–10h00 | Reserva, revisão geral e entrega |

**Se o tempo faltar**, corto primeiro R10 e R11, depois reduzo R8. Os riscos altos não são cortados.

**Métricas:** casos automatizados sobre casos projetados, regras cobertas sobre 17, defeitos por severidade, e cobertura de ramos.
