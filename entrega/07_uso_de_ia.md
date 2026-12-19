# Declaração de uso de IA

| Ferramenta (e modelo) | Tarefas em que usei | Como usei |
|---|---|---|
| Claude (Opus 5.5), com execução de código | T1 a T8 | A ferramenta leu a especificação e o código, explorou a API, escreveu a primeira versão da suíte, dos documentos e da pipeline, e executou as verificações descritas abaixo. |

## Principais pedidos (prompts)

1. **Primeira versão das tarefas.** Enviei o e-mail e o pacote do desafio, e a ferramenta produziu a primeira versão das tarefas T1 a T8.
2. **Entendimento do projeto.** Pedi uma explicação completa da atividade: o sistema, as técnicas de teste, o uso de `xfail` e os defeitos mais graves.
3. **Organização da entrega.** Pedi ajuda para concluir a entrega: commits separados por tarefa, declaração de uso de IA e envio ao GitHub.

## O que a ferramenta verificou por execução

- Cada defeito foi reproduzido com `curl` em servidor real. O DEF-07 usou relógio simulado.
- A suíte foi executada contra cópias do sistema, fora do repositório: com cada defeito corrigido isoladamente e com os 18 corrigidos. Com todos corrigidos e as marcas `xfail` desativadas, os 233 testes passaram.
- Foram inseridos 29 erros novos na cópia corrigida. A suíte detectou 28; o restante não altera o comportamento, porque a placa que passaria a ser aceita já é válida no formato antigo.

## O que foi corrigido ou descartado durante o trabalho

- **Dado que não revelava o defeito.** O primeiro exemplo para o arredondamento (VUC, 1.000,5 km) dava o resultado certo por acaso. Uma varredura de todas as distâncias acima de 1.000 km indicou valores que revelam o erro.
- **Comportamentos observados e não relatados como defeito.** O sistema aceita letras no CPF, números enviados como texto e datas com hora. Como a especificação não é clara, viraram perguntas na T1 (AMB-03, AMB-09 e AMB-10).
- **Concorrência.** A hipótese de falha na RN10 com pedidos simultâneos não foi reproduzida e aparece só como risco.

## O que eu conferi

- Refiz à mão contas do frete (RN06).
- Executei o `pytest` na minha máquina.
- A reprodução dos 18 defeitos com `curl` e os testes contra cópias corrigidas foram executados pela ferramenta; não repeti essas etapas por conta própria.

## Reflexão: onde a IA ajudou e onde atrapalhou

Ajudou na execução e na análise do projeto. Onde ela atrapalha, eu diria que é na execução muito rápida da entrega do resultado, que impossibilita o aprendizado passo a passo.
