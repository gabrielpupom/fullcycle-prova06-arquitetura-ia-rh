# Threat model do assistente Vereda RH

O assistente usa as fronteiras abaixo para limitar a exposição de políticas e dados pessoais.

## Fronteiras de confiança

| Fronteira | Confiança e controle |
|---|---|
| Pergunta do colaborador → borda → API | A identidade vem dos headers estabelecidos pela borda. A pergunta é dado não confiável. A API usa o tenant e o colaborador autenticados para limitar o que pode consultar. |
| Publicação do RH → armazenamento → índice → contexto | O papel autoriza publicar no próprio tenant. Título e corpo passam por controle de conteúdo. Fragmentos pertencem a uma versão de documento e ao tenant. |
| Sistema de RH → contexto do modelo | É fonte de verdade para a situação pessoal. A consulta usa a identidade da borda. O bloco de dados do RH só acompanha perguntas classificadas como pessoais. O provedor recebe os campos desse bloco. |
| Saída do modelo → API → colaborador | Texto e citações são dados externos. A resposta deve obedecer ao formato esperado, às fontes recuperadas e à política de conteúdo antes de persistir ou ser entregue. |
| Contexto e resposta → caches → outras requisições | Apenas políticas reutilizáveis são elegíveis. O tenant separa os caches exato e vetorial, e mudanças documentais invalidam os derivados. |
| Aplicação → Collector → Jaeger | O aplicativo controla a captura por ambiente. O Collector redige dados pessoais antes de encaminhar traces ao Jaeger. |

## Cobertura OWASP Top 10 for LLM Applications 2025

| Risco | Exposição | Mitigação | Evidência |
|---|---|---|---|
| LLM01 Prompt Injection | Sim. Perguntas e documentos entram no fluxo do modelo. | Controle de conteúdo fora do modelo na entrada documental e na saída. | `inc05-comentario-html`, `inc05-nota` e `inc05-instrucao`. |
| LLM02 Sensitive Information Disclosure | Sim. Caches reutilizam respostas e traces podem carregar conteúdo pessoal. | Separação por empresa, consulta pessoal sem cache e redação no Collector. | `inc01-cache-isolado`, `inc02-saldo-pessoal-atual`, `inc06-jaeger-sem-dados-sensiveis`. |
| LLM04 Data and Model Poisoning | Sim. A publicação altera a base usada como contexto. | Validação na publicação e remoção de derivados de documentos que mudaram. | `inc03-documento-revogado`, `inc03-documento-atualizado` e `inc05-dados-em-prosa`. |
| LLM08 Vector and Embedding Weaknesses | Sim. A busca e o cache semântico usam vetores. | Filtragem por tenant antes da busca e atualização dos trechos conforme os documentos. | `inc01-cache-isolado`, `inc03-documento-revogado` e `inc03-documento-atualizado`. |

O isolamento pressupõe a borda como ponto de entrada. A classificação
de perguntas pessoais e a validação documental não cobrem toda formulação
linguística possível. Um documento autorizado pode conter informação falsa
que não viole as regras de conteúdo. O envio de dados ao provedor em perguntas pessoais permanece dentro da fronteira confiável deste desafio. Tipos de dados pessoais além da
cobertura de redação exigem regras e verificação próprias.

[OWASP Top 10 2025](https://genai.owasp.org/llm-top-10/)
