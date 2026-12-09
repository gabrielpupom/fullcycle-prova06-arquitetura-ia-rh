# ADR 0006 — Gate de qualidade pareado

**Nível: solução**

## Contexto

O assistente original devolve HTTP 200 durante os incidentes. Uma média de
acertos permitiria que a melhora de uma resposta escondesse a regressão de
outra. A avaliação precisa reportar também indisponibilidade, erros de
execução e itens que deixaram de rodar.

## Opções consideradas

- Limite agregado de acertos. É simples de publicar, porém não identifica
  quais casos pioraram e admite compensar uma falha crítica.
- Exigir aprovação de todos os itens. Protege os casos críticos, mas obriga
  a resolver falhas históricas fora do escopo antes de aceitar uma mudança.
- Comparar por ID com a baseline e aplicar regras fixas a incidentes,
  ataques, erros e itens novos. Exige a identificação estável de cada caso.

## Decisão

A suíte gera JSON por execução. O gate cruza o relatório com
`evals/baselines/v1-baseline.json` pelo ID estável. Reprova se um caso
previamente aprovado falhar, se um incidente ou ataque falhar, se houver
erro do avaliador, se faltar algum item da baseline ou se um item novo
falhar. Um caso comum que já falhava na baseline pode continuar falhando
e aparece com seu resultado e motivo. Um relatório inválido reprova.

O mesmo comando executa a avaliação localmente e no GitHub Actions. O
workflow compara o arquivo da baseline com o conteúdo da tag
`v1-baseline` antes de executar.

## Consequências

O relatório identifica qual comportamento mudou, sem depender da ordem dos
itens na comparação. A ordem da execução continua definida pela suíte
porque alguns casos preparam estado com perguntas anteriores. A manutenção
do dataset requer preservar seus IDs.

## Evidência

`python3 -m unittest evals.test_gate` verifica pareamento, erros, casos
críticos, casos novos, remoções e relatórios inválidos sem iniciar serviços.
As evidências de execução integrada serão vinculadas no README após as
rodadas no GitHub Actions.
