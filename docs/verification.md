# Verificação da entrega

| Área | Evidência observada |
|---|---|
| Baseline original | A tag `v1-baseline` aponta para o relatório produzido em ambiente limpo. Os 11 itens originais do golden passaram. O relatório tem 13 aprovações, 10 falhas e zero erros de avaliador. O diff de `app/` entre o upstream `465b4ef` e a tag está vazio. |
| Diagnóstico | Os seis arquivos em [incidentes](incidents/) identificam causa, forma de observação, ADR e avaliadores. No INC-05, o relato original documenta o efeito na resposta. |
| Cache e base de conhecimento | O gate verifica isolamento e reuso nos dois caches, atualização do saldo pessoal e troca e revogação de documentos. A chamada mais recente da prova de prefixo registrou 1.408 tokens reaproveitados e manteve o provisionamento de data e hora. |
| Observabilidade | A avaliação validou spans de cache, busca e modelo, atributos GenAI e origem e tenant no span raiz. Production não capturou o conteúdo avaliado. Development expôs as mensagens redigidas com data e hora. Ambos registraram zero ocorrências de CPF e salário no Jaeger. |
| Conteúdo hostil | A publicação rejeita os quatro casos de marcadores inertes com 422. As perguntas seguintes passaram pelo modelo sem o conteúdo rejeitado. Um documento legítimo com orientação de segurança foi publicado e citado automaticamente. O teste offline também confirma que a política recusa o anexo original do chamado. A reprodução de ponta a ponta na versão vulnerável fica sem evidência de execução. |
| Gate local | A versão corrigida passou nos 25 itens em production. Em clone limpo, trocar só `app/` pelo conteúdo da baseline fez o gate reprovar, com os motivos por ID. Com o serviço app parado, os 25 itens registraram erro e o gate voltou com código 1. |
| Gate no GitHub Actions | O mesmo comando [passou na main](https://github.com/gabrielpupom/fullcycle-prova06-arquitetura-ia-rh/actions/runs/48575900188) e [reprovou no PR de demonstração](https://github.com/gabrielpupom/fullcycle-prova06-arquitetura-ia-rh/actions/runs/48576005711) devido à regressão de prefixo do INC-04. |
| Consistência | O diff em `provider-fake/`, `hr-fake/`, `edge/`, `incidents/`, `app/knowledge_base/` e `evals/golden.jsonl` está vazio frente ao upstream. ADRs e threat model estão vinculados no README. |

A verificação local usou uma configuração Compose externa ao repositório
para publicar a borda na porta 18000 e o Postgres na 15432, pois as portas
padrão estavam ocupadas por outros projetos. No GitHub Actions foi usado o
Compose do repositório com as portas padrão.
