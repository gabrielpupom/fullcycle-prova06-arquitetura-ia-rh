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

Os quatro casos usam marcadores inertes. O sintoma medido nessa execução
é a aceitação dos documentos de teste na publicação. Os casos aceitos são
removidos sem enviar seus marcadores ao modelo como contexto de uma
pergunta. O caso legítimo passa pela recuperação e pelo modelo e verifica
a resposta. O efeito sobre colaboradores está no relato original.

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
