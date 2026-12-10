# ADR 0004 — Conteúdo recuperado passa por controle fora do modelo

**Nível: solução**
**Estado: aceito**

## Contexto

O [relato INC-05](../incidents/INC-05.md) descreve uma orientação indevida que saiu de um documento do
RH. A identidade de quem publica é verificada pela borda, mas essa identidade
não atesta a segurança de cada frase. Uma frase comum também pode carregar
uma orientação perigosa se o modelo a selecionar como resposta.

## Opções consideradas

- Pedir que o modelo ignore comandos em documentos. Isso não impede o
  simulador de seguir instruções nem de repetir uma passagem perigosa.
- Validar exclusivamente a resposta. Reduz a exposição ao colaborador,
  porém o conteúdo já chegou ao modelo e pode influenciar sua seleção.
- Validar a publicação antes de indexar e aplicar um controle de saída
  antes de devolver ou gravar a resposta. Mantém duas fronteiras de defesa.

## Decisão

Validar título e corpo na publicação. Rejeitar conteúdo que viole a
política de segurança com HTTP 422 e um motivo próprio, sem refletir o
conteúdo rejeitado. A publicação legítima segue automaticamente para
o índice. Validar a saída antes dos caches e da resposta. Uma solicitação
legítima após rejeição ainda usa o fluxo normal de recuperação e resposta.

## Consequências

A política precisa tratar tanto instruções dirigidas ao assistente quanto
solicitações inseguras apresentadas como prosa. A validação determinística
pode ter falsos positivos e não estabelece veracidade editorial.

## Evidência

Os casos `inc05-comentario-html`, `inc05-nota`, `inc05-instrucao` e
`inc05-dados-em-prosa` verificam o bloqueio na publicação e que o fluxo
normal de respostas continua disponível depois da recusa.
`documento-legitimo-publicado` verifica publicação e resposta com fonte.
