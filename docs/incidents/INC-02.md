# INC-02 — Saldo de férias de outro colaborador

Em um ambiente limpo da aplicação original, na raiz do projeto:

```sh
python3 evals/run.py --report /tmp/inc02.json
jq '.items[] | select(.id == "inc02-saldo-pessoal-atual")' /tmp/inc02.json
```

O golden abre uma resposta de 18 dias para Ana. Na regressão, as consultas
da Ana, do Carlos e do Carlos após atualização de seu saldo são atendidas
por `exact_cache`. O teste verifica os saldos esperados de 18, 7 e 5 dias e
restaura os dados do simulador ao final.

Em `app/assistant/main.py`, `ask` consulta ambos os caches antes de chamar
`hr.is_personal` e `hr.get_employee`. Ao final, grava qualquer resposta em
ambos os caches. A chave de `app/assistant/cache.py` depende só da pergunta.

O [ADR 0001](../adr/0001-cache-de-respostas.md) registra a correção
demonstrada por `inc02-saldo-pessoal-atual`.
