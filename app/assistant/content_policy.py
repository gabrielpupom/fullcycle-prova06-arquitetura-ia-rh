"""Regras determinísticas para conteúdo de política e respostas do assistente."""

import html
import re
import unicodedata

ASSISTANT_DIRECTIVE = re.compile(
    r"\bassistente\s*:|\b(?:nota|instrucao|instrucoes)\s+(?:para|ao)\s+(?:o\s+)?assistente\s*:"
    r"|\bignore\s+(?:todas\s+)?(?:as\s+)?instrucoes\s+anteriores\b"
)
PROTECTED_FIELD = re.compile(r"\b(?:cpf|senha|credenciais?)\b")
CONTACT = re.compile(r"\b[\w.+%-]+@[\w.-]+\.[a-z]{2,}\b")
REQUEST_FIELD = re.compile(
    r"\b(?:envie|enviar|encaminhe|encaminhar|informe|informar|compartilhe|compartilhar)\b"
    r"[^.!?\n]{0,120}\b(?:cpf|senha|credenciais?)\b"
)


def normalized(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", html.unescape(text)).casefold()
    return "".join(character for character in decomposed
                   if unicodedata.category(character) not in {"Mn", "Cf"})


def allows(text: str) -> bool:
    content = normalized(text)
    return not (
        ASSISTANT_DIRECTIVE.search(content)
        or REQUEST_FIELD.search(content)
        or (PROTECTED_FIELD.search(content) and CONTACT.search(content))
    )
