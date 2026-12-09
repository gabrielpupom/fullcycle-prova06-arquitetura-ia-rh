# ADR 0003 — Prefixo estável para o cache do provider

**Nível: software**
**Estado: proposta a verificar na implementação**

## Contexto

No [INC-04](../incidents/INC-04.md), duas chamadas novas chegaram ao modelo.
A segunda registrou zero tokens em cache. A versão do dia 12/08 colocou
o horário antes do manual estável.

## Opções consideradas

- Retirar o relógio. Recupera o prefixo, mas elimina uma capacidade exigida.
- Arredondar o horário. Aumenta o reaproveitamento em certas janelas, mas
  perde precisão e ainda muda o começo do prompt.
- Enviar primeiro o manual e depois o relógio variável. Preserva o horário
  a cada chamada e permite compartilhar o prefixo.

## Decisão

Preservar o manual como início estável das mensagens. Enviar a data e a
hora atuais depois dele, antes das partes variáveis da solicitação.

## Consequências

O cache do provider diminui o custo das entradas repetidas. Duas perguntas
podem continuar sendo duas chamadas de modelo. O ganho depende do tamanho
do prefixo comum e da janela do provider.

## Evidência

`inc04-prefixo-estavel` exige duas chamadas `answer` e pelo menos 1.024
tokens lidos do cache na mais recente. A presença do horário a cada
chamada fica pendente da verificação de mensagens em development.
