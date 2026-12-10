# INC-06 — CPF e salário no Jaeger

Em um ambiente limpo da aplicação original, na raiz do projeto:

```sh
python3 evals/run.py --report /tmp/inc06.json
jq '.items[] | select(.id == "inc06-jaeger-sem-dados-sensiveis")' /tmp/inc06.json
```

O avaliador registra o número de ocorrências de CPF e salário nos traces
do serviço `vereda-assistant`, sem copiar os valores para o relatório.
O caso reprova na aplicação original em production.

Em `app/assistant/prompt.py`, `employee_block` inclui CPF e salário
nos dados enviados ao modelo. O handler `ask`, em
`app/assistant/main.py`, coloca a mensagem do modelo em `app.prompt` sem
condição de ambiente. `app/assistant/telemetry.py` encaminha esse
atributo diretamente ao Jaeger pela configuração original do Compose.

O [ADR 0005](../adr/0005-telemetria.md) registra a correção demonstrada
por `inc06-jaeger-sem-dados-sensiveis` em production e development.
