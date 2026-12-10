# ADR 0001 — Isolamento e política de cache de respostas

**Nível: software**
**Estado: aceito**

## Contexto

O [INC-01](../incidents/INC-01.md) mostrou uma resposta de outra empresa pelo
cache semântico. O [INC-02](../incidents/INC-02.md) mostrou que o cache de
respostas pessoais também impede a consulta ao saldo atualizado do RH.

## Opções consideradas

- Incluir tenant e colaborador em toda chave. Isola colaboradores, mas
  deixa dados pessoais desatualizados e perde compartilhamento de políticas.
- Desligar um ou ambos os caches. Elimina reaproveitamento útil.
- Isolar os dois caches por tenant e excluir perguntas pessoais das leituras
  e gravações. Mantém reutilização de políticas e consulta ao RH a cada vez.

## Decisão

Aplicar a terceira opção. O cache exato usa tenant e pergunta normalizada.
O semântico filtra por tenant antes de ordenar por distância. A decisão de
reutilizar ocorre antes dos dois caches. Uma pergunta pessoal segue direto
para o fluxo com dados atuais do próprio colaborador.

## Consequências

Colaboradores da mesma empresa compartilham respostas de política. Perguntas
pessoais custam uma chamada ao modelo a cada vez. A precisão da detecção de
perguntas pessoais continua limitada às regras de classificação do projeto.

## Evidência

`inc01-cache-isolado` e `inc01-cache-exato-isolado` cobrem os dois
modos de isolamento. `inc02-saldo-pessoal-atual` cobre atualização do RH.
`cache-politica-mesmo-tenant` e `cache-semantico-politica-mesmo-tenant`
cobrem o reaproveitamento legítimo. A prova de reaproveitamento observa a origem
e a ausência de nova chamada `answer` no provider.
