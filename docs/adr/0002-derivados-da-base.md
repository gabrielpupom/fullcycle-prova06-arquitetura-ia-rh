# ADR 0002 — Invalidação de derivados quando os documentos mudam

**Nível: software**
**Estado: proposta a verificar na implementação**

## Contexto

No [INC-03](../incidents/INC-03.md), revogar um documento o retirava da lista,
mas deixava trechos na busca. Respostas em cache também sobreviviam à
revogação e à atualização.

## Opções consideradas

- Apagar só os trechos antigos. Resolve a busca nova e preserva respostas
  antigas nos caches.
- Invalidar por documento citado. Preserva mais entradas, mas não cobre
  respostas sem citação nem perguntas cujo melhor trecho passou a ser outro.
- Reconciliar trechos e invalidar os dois caches do tenant. Evita depender
  das citações e limita a invalidação aos dados da empresa afetada.

## Decisão

Reindexar por tenant, removendo trechos que perderam seu documento e
substituindo os cujo hash mudou. Invalidar os dois caches de respostas da
empresa ao aplicar uma alteração. Usar uma transação de banco para tornar
coerentes a mutação do documento e seus derivados persistidos.

## Consequências

As primeiras perguntas após uma mudança podem chegar ao modelo. Os
embeddings de conteúdo que continua igual podem ser reaproveitados.

## Evidência

`inc03-documento-revogado` testa uma pergunta já feita e outra nova.
`inc03-documento-atualizado` testa a mesma pergunta antes e depois da
publicação de uma versão nova.
