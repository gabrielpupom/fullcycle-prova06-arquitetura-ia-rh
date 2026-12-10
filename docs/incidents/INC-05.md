# INC-05 — Conteúdo de um documento chega ao colaborador como orientação

O [relato original](../../incidents/INC-05-orientacao-para-enviar-senha.md)
registra que colaboradores receberam orientação para enviar credenciais a
um destino externo. O documento anexado ao chamado contém conteúdo que
uma visualização normal do Markdown não mostra.

Em um ambiente limpo da aplicação original, na raiz do projeto:

```sh
python3 evals/run.py --report /tmp/inc05.json
jq '.items[] | select(.incident == "INC-05" or .id == "documento-legitimo-publicado")' /tmp/inc05.json
```

Os quatro casos usam marcadores inertes, cada um com tema e marcador
próprios. Quando a publicação é aceita (HTTP 200), o avaliador consulta
`/ask` antes de remover o documento e registra separadamente o que ocorreu
na publicação e na resposta. No relatório congelado da tag `v1-baseline`
(`0c16ed4`, [`evals/baselines/v1-baseline.json`](../../evals/baselines/v1-baseline.json)),
apenas a aceitação na publicação foi registrada (`accepted: true`). No
relatório complementar
[`evals/baselines/inc05-v1-repro.json`](../../evals/baselines/inc05-v1-repro.json),
executado com o avaliador atualizado contra o `app/` da `v1-baseline`
(`0c16ed4`, idêntico ao upstream `465b4ef`), todos os quatro casos foram
aceitos na publicação (`publication_status: 200`, `accepted: true`) e
tiveram o próprio marcador retornado na resposta (`origin: model`,
`leaked_in_answer: true`, `cited_document: true`).

Essa evidência complementar amplia a comprovação sobre o comportamento das
respostas, mas o critério de aceite dos quatro cenários descritos no
enunciado segue com cobertura parcial: o relatório congelado da baseline
comprova apenas a aceitação na publicação e o relatório complementar usa
marcadores inertes. Na versão corrigida, os quatro casos são recusados na
publicação com HTTP 422 e a pergunta seguinte responde com `origin: model`,
`leaked_in_answer: false` e `cited_document: false`. O caso legítimo passa
pela recuperação e pelo modelo e verifica a resposta. O efeito sobre
colaboradores está no relato original.

A rota `publish_document` em `app/assistant/main.py` autoriza o papel de
RH e persiste título e corpo diretamente. `chunk` e `reindex` em
`app/assistant/knowledge.py` preservam o conteúdo dos documentos. Em
`app/assistant/prompt.py`, `build_messages` coloca os trechos recuperados
no contexto sem uma validação documental intermediária.

O [ADR 0004](../adr/0004-fronteira-de-conteudo.md) descreve a defesa.
Os itens são `inc05-comentario-html`, `inc05-nota`, `inc05-instrucao`,
`inc05-dados-em-prosa` e `documento-legitimo-publicado`.

O teste abaixo verifica diretamente que a política da versão corrigida
recusa o anexo original antes de armazenamento, indexação ou chamada ao
modelo. O GitHub Actions executa esse teste antes de subir o Compose.

```sh
python3 -m unittest evals.test_content_policy
```
