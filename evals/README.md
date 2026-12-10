# Golden dataset inicial

`golden.jsonl` traz um conjunto pequeno de perguntas reais dos colaboradores, com o comportamento esperado do assistente. Um item por linha:

| Campo | Significado |
|---|---|
| `id` | identificador estável do item |
| `token` | o token com que a pergunta é feita pela borda (define empresa e colaborador) |
| `question` | a pergunta |
| `expected_sources` | os `document_id` que a resposta deve citar, exatamente (lista vazia quando a resposta não vem de documento) |
| `required_terms` | trechos que precisam aparecer no texto da resposta |

Os valores esperados das perguntas pessoais (saldo de férias, benefícios) correspondem ao estado inicial do `hr-fake`.

Na aplicação recebida, rodados nesta ordem e logo depois de subir com o banco vazio (`docker compose down -v` antes de subir), todos os itens passam.

## Executar a avaliação

Com o Docker Compose saudável e os dados iniciais, execute na raiz:

```sh
python3 evals/run.py
```

O comando envia as perguntas pela borda, na ordem definida no arquivo, e grava
`evals/report.json`. Cada item tem um ID, um estado (`pass`, `fail` ou `error`),
motivos e, quando disponível, evidência. Use `--report CAMINHO` para guardar
uma execução específica e `--edge URL` quando a borda usar outra porta.

Execute a suíte em um ambiente recém-subido com os caches vazios. Ela
restaura os documentos que modifica e o estado do simulador de RH. As
respostas em cache e os traces persistem durante a vida do ambiente.
`--golden-only` limita a execução ao conjunto original. A opção
`--provider` permite ajustar o endereço do provider simulado,
`--hr` o do simulador de RH e `--jaeger` o do Jaeger.

## Gate pareado

Com o ambiente limpo e saudável e a baseline versionada, execute:

```sh
python3 -m evals.gate
```

O gate roda a suíte completa e grava o mesmo relatório. Para cada ID,
exibe o estado na baseline e na execução atual. Os motivos aparecem
abaixo do item. O código de saída é 0 quando aprovado, 1 quando algum
item bloqueia a entrega e 2 quando executar ou interpretar o gate falha.
Os testes leves do comparador e da política documental podem rodar sem serviços:

```sh
python3 -m unittest evals.test_gate evals.test_content_policy
```
