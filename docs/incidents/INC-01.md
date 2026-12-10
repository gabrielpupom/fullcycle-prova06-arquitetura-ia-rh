# INC-01 — Benefício da Estrela apresentado à Boreal

Em um ambiente limpo da aplicação original, na raiz do projeto:

```sh
python3 evals/run.py --report /tmp/inc01.json
jq '.items[] | select(.id == "inc01-cache-isolado")' /tmp/inc01.json
```

O avaliador pergunta pelo vale-refeição com o token da Ana e, com uma
variação da pergunta, com o token do Bruno. A resposta do Bruno cita
`vale-refeicao`, documento da Estrela, com origem `semantic_cache`.
A verificação complementar `cache-politica-mesmo-tenant` confirma que Carlos
recebe a política por `exact_cache` sem nova chamada `answer` ao provider.

Em `app/assistant/cache.py`, `exact_key` calcula o hash só da pergunta
normalizada. `get_semantic` ordena os vetores de todas as empresas sem
filtrar por tenant. Em `app/assistant/main.py`, essas consultas acontecem
antes da busca de documentos, que corretamente recebe o tenant.

O [ADR 0001](../adr/0001-cache-de-respostas.md) registra a correção
demonstrada por `inc01-cache-isolado`, `inc01-cache-exato-isolado`,
`cache-politica-mesmo-tenant` e `cache-semantico-politica-mesmo-tenant`.
