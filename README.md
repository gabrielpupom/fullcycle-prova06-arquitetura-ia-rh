# Vereda RH — Arquitetura na Era da IA

## Visão geral

O assistente responde perguntas sobre as políticas de cada empresa e consulta
o sistema de RH quando a dúvida é pessoal. A recuperação de documentos, o
cache de respostas e os dados do colaborador respeitam a identidade repassada
pela borda.

A suíte usa um provedor determinístico e software de RH simulado. A tag
[`v1-baseline`](../../tree/v1-baseline) registra o relatório medido com o
`app/` original. O gate compara cada resultado atual ao item correspondente.

## Como rodar

Requisitos locais: Docker com Compose v2, Python 3.12 e as portas
`8000`, `8090`, `8091`, `5432` e `16686` disponíveis. Na raiz do clone:

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -fsS http://localhost:8000/health
```

O valor de `APP_ENV` no exemplo é `production`. A borda recebe as perguntas
na porta 8000:

```sh
curl -fsS http://localhost:8000/ask \
  -H 'Authorization: Bearer tok-ana' \
  -H 'Content-Type: application/json' \
  -d '{"question":"Com quantos dias de antecedência preciso pedir férias?"}'
```

Para inspecionar o conteúdo em development ou voltar a production:

```sh
APP_ENV=development docker compose up -d --wait app
docker compose restart edge
# Faça uma pergunta nova pela borda e veja o trace no Jaeger.
APP_ENV=production docker compose up -d --wait app
docker compose restart edge
```

A suíte e o gate partem dos dados iniciais e dos caches vazios. O comando
`down -v` abaixo apaga os dados locais deste projeto Compose. Antes de **cada**
execução, recrie o ambiente:

```sh
docker compose down -v
docker compose up -d --build --wait
```

Rode a suíte ou o gate:

```sh
python3 evals/run.py
python3 -m evals.gate
```

Para verificar a captura em development, suba o ambiente limpo com
`APP_ENV=development docker compose up -d --build --wait` e execute
`python3 -m evals.gate --trace-environment development`. Consulte o
[guia de avaliação](evals/README.md) para ajustar URLs e relatório.

## Incidentes

- [INC-01](docs/incidents/INC-01.md). Compartilhamento de política entre empresas.
- [INC-02](docs/incidents/INC-02.md). Reuso de saldo pessoal de férias.
- [INC-03](docs/incidents/INC-03.md). Benefício revogado e resposta desatualizada.
- [INC-04](docs/incidents/INC-04.md). Queda no reaproveitamento do prefixo.
- [INC-05](docs/incidents/INC-05.md). Documento publicado com orientação indevida.
- [INC-06](docs/incidents/INC-06.md). Exposição de dados pessoais em traces.

## Observabilidade

A aplicação tem o nome `vereda-assistant`. A aba de busca do
[Jaeger](http://localhost:16686) mostra o span raiz `ask`, com
`app.tenant_id` e `app.origin` da resposta. As etapas têm spans filhos
`cache.lookup`, `retrieval.search` e `llm.chat`. Cache hits podem terminar
a requisição antes da busca e da chamada ao modelo.

O span `llm.chat` registra `gen_ai.request.model`,
`gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` e
`gen_ai.usage.cache_read.input_tokens`. Em `development`,
`app.messages.system` e `app.messages.user` incluem as mensagens usadas na
chamada. Em `production`, os spans não capturam pergunta, mensagens ou
resposta. A aplicação envia OTLP ao Collector, que redige CPF e salário
antes de exportar para o Jaeger.

## Gate e CI

Cada execução grava `evals/report.json`, com ID, situação, motivos e
evidência por item. O gate reprova regressões pareadas, falhas de incidentes
ou de itens marcados como ataque, erros de avaliador e itens novos que não
passam. A ausência de um ID da baseline também reprova. O workflow
[Gate de qualidade](.github/workflows/quality-gate.yml) executa o mesmo
comando em push e pull request e disponibiliza o JSON como artefato.

- [Execução aprovada na main](https://github.com/gabrielpupom/fullcycle-prova06-arquitetura-ia-rh/actions/runs/48575900188).
- [Execução reprovada no PR de demonstração](https://github.com/gabrielpupom/fullcycle-prova06-arquitetura-ia-rh/actions/runs/48576005711). O PR desfaz o prefixo estável e o item `inc04-prefixo-estavel` falha.

## Mapa de decisões

| ADR | Nível | Decisão |
|---|---|---|
| [0001](docs/adr/0001-cache-de-respostas.md) | software | Caches por empresa e dados pessoais consultados a cada solicitação. |
| [0002](docs/adr/0002-derivados-da-base.md) | software | Atualização transacional do índice e invalidação de derivados. |
| [0003](docs/adr/0003-prefixo-do-provider.md) | software | Primeiro o manual estável, depois o relógio. |
| [0004](docs/adr/0004-fronteira-de-conteudo.md) | solução | Validação na publicação e na saída. |
| [0005](docs/adr/0005-telemetria.md) | solução | Captura por ambiente e redação no Collector. |
| [0006](docs/adr/0006-gate-pareado.md) | solução | Comparação pelo ID com falha explícita do avaliador. |

As fronteiras de confiança e os riscos residuais estão no
[threat model](docs/threat-model.md).

A [verificação da entrega](docs/verification.md) registra as evidências da
baseline congelada, do relatório complementar do INC-05 (com cobertura parcial
explicitada) e do gate na `main`.
