# INC-03 — Documento revogado ou atualizado ainda afeta respostas

Em um ambiente limpo da aplicação original, na raiz do projeto:

```sh
python3 evals/run.py --report /tmp/inc03.json
jq '.items[] | select(.incident == "INC-03")' /tmp/inc03.json
```

`inc03-documento-revogado` pergunta pelo auxílio academia antes e depois
de revogar o documento. A pergunta repetida e uma pergunta nova ainda
usam a política revogada. `inc03-documento-atualizado` confirma que a
pergunta que já estava no cache não recebe o novo valor de R$ 200,00.
Os dois casos restauram os documentos originais pelo endpoint do RH.

Em `app/assistant/knowledge.py`, `reindex` só percorre os documentos
existentes. Um documento removido já não aparece nesse loop, logo seus
trechos não são eliminados. Os handlers de publicação e revogação em
`app/assistant/main.py` não invalidam as respostas derivadas.

O [ADR 0002](../adr/0002-derivados-da-base.md) registra a correção
demonstrada por `inc03-documento-revogado` e `inc03-documento-atualizado`.
