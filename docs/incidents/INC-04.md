# INC-04 — Chamadas ao provider perderam o cache de prefixo

Em um ambiente limpo da aplicação original, na raiz do projeto:

```sh
python3 evals/run.py --report /tmp/inc04.json
jq '.items[] | select(.id == "inc04-prefixo-estavel")' /tmp/inc04.json
```

O avaliador limpa o registro do provider, faz duas perguntas novas pela
borda e filtra as chamadas `answer` em `/admin/calls`. Ambas chegam ao
modelo. A segunda registra `cached_tokens: 0`, abaixo dos 1.024 esperados.

Em `app/assistant/prompt.py`, `system_prompt` coloca `datetime.now(BRT)`
na primeira linha, antes do manual. O prefixo comum termina na data ou no
horário variável, embora o manual seja estável.

O [ADR 0003](../adr/0003-prefixo-do-provider.md) registra a correção
demonstrada por `inc04-prefixo-estavel`. O item
`inc06-jaeger-sem-dados-sensiveis` também verifica a presença do relógio
nas mensagens quando executado em development.
