# Relatório de testes — RotaCerta v1.3

**Para:** gerente de produto · **Data:** 18/12/2026 · **Autor:** Igor Alexandre da Silva Santos

## Resumo

**Recomendo não liberar a versão 1.3.** Os testes encontraram 18 defeitos, dos quais 3 são críticos e 4 são altos. O sistema cobra a mais em todo frete de carga perigosa, recusa cerca de 17% dos CPFs válidos e aceita carga perigosa com motorista sem o curso obrigatório. As causas são localizadas, e a maior parte das correções parece pequena. A suíte automatizada já está pronta para validar a próxima versão.

## O que foi testado e como

Avaliei todas as regras da especificação (RF01 a RF06 e RN01 a RN11) pela API, com valores esperados calculados a partir da especificação. São 87 casos de teste, todos automatizados. A prioridade foi o que envolve dinheiro, segurança e bloqueio de clientes.

Na suíte, 187 verificações passam e 46 falham por causa dos defeitos relatados.

## Defeitos encontrados por severidade

| Severidade | Quantidade | IDs |
|---|---|---|
| Crítica | 3 | DEF-01, DEF-10, DEF-11 |
| Alta | 4 | DEF-03, DEF-05, DEF-12, DEF-13 |
| Média | 8 | DEF-02, DEF-07, DEF-08, DEF-09, DEF-14, DEF-15, DEF-16, DEF-17 |
| Baixa | 3 | DEF-04, DEF-06, DEF-18 |

### Os sete que impedem a liberação

| ID | O que acontece | Consequência para o negócio |
|---|---|---|
| DEF-01 | O adicional de carga perigosa é aplicado também sobre carga e descarga | Cliente cobrado a mais, de R$ 16 a R$ 68 por viagem |
| DEF-10 | CPFs válidos são recusados por erro no cálculo do dígito | Cerca de 1 em cada 6 motoristas não pode ser agendado |
| DEF-11 | Omitir a informação do curso MOPP libera a carga perigosa | Risco de segurança e de responsabilização da empresa |
| DEF-03 | Veículo com lotação máxima é recusado | Perda de viagens com carga completa |
| DEF-05 | Pedágio do BITREM considera 6 eixos, e não 7 | Prejuízo de R$ 7,40 por praça, sem aviso |
| DEF-12 | Viagem em trânsito pode ser cancelada | A operação perde o controle de um veículo na estrada |
| DEF-13 | Motorista em trânsito recebe outra viagem no mesmo dia | Dupla alocação do motorista |

Os detalhes e os passos para reproduzir estão em `04_defeitos.md`.

## Cobertura alcançada e o que ficou sem teste

- **Regras:** 17 de 17 têm casos automatizados.
- **Código:** 99% de linhas e ramos combinados. A única linha não executada é a leitura do relógio real, substituída de propósito. Cobertura mostra o que foi executado, e não garante ausência de defeitos.
- **Não testado:** desempenho, acessos simultâneos e segurança, porque a especificação não traz requisitos para eles.
- **Não definido:** 20 pontos da especificação precisam de resposta do time (`01_analise_especificacao.md`). Onde não havia base para um resultado esperado, não criei teste.

## Riscos remanescentes

1. **Rota de reset sem proteção.** `POST /api/v1/_teste/reset` apaga todas as viagens, e a API não tem autenticação. Precisa ser desativada em produção.
2. **Perda de dados ao reiniciar.** É o comportamento especificado, mas incompatível com uso real.
3. **Agendamentos simultâneos.** A verificação do motorista e a gravação são passos separados no código, e dois pedidos ao mesmo tempo podem passar. É uma hipótese pela leitura do código; não foi reproduzida.
4. **Regras de negócio ausentes.** Nada impede usar o mesmo veículo em duas viagens no mesmo dia, nem agendar o motorista para o dia seguinte a uma viagem de 3.000 km.

## Recomendação sobre a liberação

**Não liberar a versão 1.3.** Para uma versão 1.3.1, proponho:

1. **Obrigatório:** corrigir os 7 defeitos críticos e altos e desativar a rota de reset em produção.
2. **Recomendado na mesma versão:** DEF-02, DEF-07, DEF-06 e DEF-15. Os defeitos 06 e 07 devem ser corrigidos **juntos**: corrigir só o 06 faz o sistema aceitar 91 dias entre 21h e meia-noite.
3. **Pode ficar para a versão seguinte:** os demais.
4. **Critério de aceite:** suíte sem falhas, com a marca `xfail` removida dos defeitos corrigidos.

Se a liberação for inevitável antes disso, o mínimo é corrigir DEF-01, DEF-10 e DEF-11, porque nenhum deles tem contorno seguro para o usuário.
