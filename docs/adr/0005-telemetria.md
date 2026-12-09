# ADR 0005 — Captura por ambiente e redação no Collector

**Nível: solução**
**Estado: proposta a verificar na implementação**

## Contexto

No [INC-06](../incidents/INC-06.md), o conteúdo do prompt apareceu no Jaeger
com CPF e salário. O suporte precisa investigar os dados enviados ao modelo
em development e correlacionar etapas, origem e consumo em production.

## Opções consideradas

- Eliminar conteúdo em todos os ambientes. Reduz exposição, mas remove a
  evidência solicitada pelo suporte.
- Redigir exclusivamente na aplicação. Reduz exposição inicial, mas deixa
  o Jaeger vulnerável a um novo atributo capturado sem a política.
- Separar captura por ambiente e redação na exportação. Preserva a
  investigação em desenvolvimento e concentra a garantia no Collector.

## Decisão

Usar `APP_ENV` como única decisão de captura. Em production, registrar
atributos operacionais e totais de tokens. Em development, capturar também
as mensagens do modelo. Exportar via OTLP ao Collector, que redige CPF e
salário antes da exportação para o Jaeger. O span raiz identifica tenant e
origem. Os spans filhos separam consultas ao cache, busca e chamada ao
modelo, onde aplicam-se os atributos GenAI pedidos pelo enunciado.

## Consequências

A captura de conteúdo fica restrita a development. O Collector faz parte
do perímetro de dados de telemetria e precisa aplicar redação antes de
qualquer destino persistente.

## Evidência

`inc06-jaeger-sem-dados-sensiveis` verifica CPF e salário no Jaeger sem
copiar os valores para o relatório. A verificação de spans e do conteúdo
por ambiente será executada após a configuração do Collector.
