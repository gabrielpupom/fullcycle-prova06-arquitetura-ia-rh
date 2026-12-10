"""Base de conhecimento de cada empresa: documentos publicados pelo RH, chunking e indexação."""

import hashlib
import json
import logging
from pathlib import Path

from psycopg import Connection

from . import cache, config, db, llm

log = logging.getLogger("assistant.knowledge")


def content_hash(title: str, content: str) -> str:
    encoded = json.dumps([title, content], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def parse_markdown(text: str, fallback_title: str) -> tuple[str, str]:
    """Separa o front matter (só o campo title é lido) do corpo do documento."""
    title = fallback_title
    body = text
    if text.startswith("---\n"):
        header, _, body = text[4:].partition("\n---\n")
        for line in header.splitlines():
            key, _, value = line.partition(":")
            if key.strip() == "title" and value.strip():
                title = value.strip()
    return title, body.strip()


def chunk(title: str, content: str) -> list[str]:
    sections: list[tuple[str, list[str]]] = [("", [])]
    for line in content.splitlines():
        if line.startswith("## "):
            sections.append((line[3:].strip(), []))
        elif not line.startswith("# "):
            sections[-1][1].append(line)

    chunks = []
    for section, lines in sections:
        body = "\n".join(lines).strip()
        if not body:
            continue
        header = f"# {title} | {section}" if section else f"# {title}"
        current = ""
        for paragraph in body.split("\n\n"):
            if current and len(current) + len(paragraph) > config.CHUNK_MAX_CHARS:
                chunks.append(f"{header}\n{current.strip()}")
                current = ""
            current += paragraph + "\n\n"
        if current.strip():
            chunks.append(f"{header}\n{current.strip()}")
    return chunks


def upsert(conn: Connection, tenant_id: str, doc_id: str, title: str, content: str) -> bool:
    result = conn.execute(
        "INSERT INTO documents (tenant_id, doc_id, title, content, content_hash) VALUES (%s, %s, %s, %s, %s) "
        "ON CONFLICT (tenant_id, doc_id) DO UPDATE SET title = EXCLUDED.title, content = EXCLUDED.content, "
        "content_hash = EXCLUDED.content_hash, updated_at = NOW() "
        "WHERE documents.content_hash IS DISTINCT FROM EXCLUDED.content_hash",
        (tenant_id, doc_id, title, content, content_hash(title, content)),
    )
    return result.rowcount > 0


def publish_document(tenant_id: str, doc_id: str, title: str, content: str) -> dict:
    with db.connect() as conn, conn.transaction():
        changed = upsert(conn, tenant_id, doc_id, title, content)
        summary = reindex(conn, tenant_id)
        if changed:
            cache.invalidate_tenant(conn, tenant_id)
        return summary


def revoke_document(tenant_id: str, doc_id: str) -> dict | None:
    with db.connect() as conn, conn.transaction():
        deleted = conn.execute(
            "DELETE FROM documents WHERE tenant_id = %s AND doc_id = %s", (tenant_id, doc_id),
        ).rowcount
        if not deleted:
            return None
        summary = reindex(conn, tenant_id)
        cache.invalidate_tenant(conn, tenant_id)
        return summary


def list_documents(tenant_id: str) -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute("SELECT doc_id, title, updated_at FROM documents WHERE tenant_id = %s ORDER BY doc_id",
                            (tenant_id,)).fetchall()
    return [{"doc_id": r[0], "title": r[1], "updated_at": r[2].isoformat()} for r in rows]


def reindex(conn: Connection, tenant_id: str) -> dict:
    """Reconcilia os trechos com a versão atual dos documentos no mesmo tenant."""
    conn.execute(
        "DELETE FROM chunks c WHERE c.tenant_id = %s AND NOT EXISTS ("
        "SELECT 1 FROM documents d WHERE d.tenant_id = c.tenant_id AND d.doc_id = c.doc_id)",
        (tenant_id,),
    )
    documents = conn.execute(
        "SELECT doc_id, title, content, content_hash FROM documents WHERE tenant_id = %s ORDER BY doc_id",
        (tenant_id,),
    ).fetchall()
    indexed = {doc_id: doc_hash for doc_id, doc_hash in conn.execute(
        "SELECT doc_id, min(doc_hash) FROM chunks WHERE tenant_id = %s GROUP BY doc_id "
        "HAVING count(DISTINCT doc_hash) = 1",
        (tenant_id,),
    )}

    summary = {"indexed": [], "unchanged": []}
    for doc_id, title, content, doc_hash in documents:
        if indexed.get(doc_id) == doc_hash:
            summary["unchanged"].append(doc_id)
            continue
        pieces = chunk(title, content)
        vectors = llm.embed(pieces) if pieces else []
        conn.execute("DELETE FROM chunks WHERE tenant_id = %s AND doc_id = %s", (tenant_id, doc_id))
        for ordinal, (text, vector) in enumerate(zip(pieces, vectors, strict=True)):
            conn.execute(
                "INSERT INTO chunks (tenant_id, doc_id, doc_hash, ordinal, title, content, embedding) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s::vector)",
                (tenant_id, doc_id, doc_hash, ordinal, title, text, db.vector_literal(vector)),
            )
        summary["indexed"].append(doc_id)
    log.info("reindex tenant=%s indexed=%s unchanged=%s", tenant_id, summary["indexed"], summary["unchanged"])
    return summary


def seed() -> None:
    """Carrega a base inicial de cada empresa quando o banco está vazio."""
    with db.connect() as conn, conn.transaction():
        if conn.execute("SELECT EXISTS (SELECT 1 FROM documents)").fetchone()[0]:
            return
        base = Path(config.KNOWLEDGE_BASE_DIR)
        for tenant_dir in sorted(p for p in base.iterdir() if p.is_dir()):
            for path in sorted(tenant_dir.glob("*.md")):
                title, body = parse_markdown(path.read_text(encoding="utf-8"), path.stem)
                upsert(conn, tenant_dir.name, path.stem, title, body)
            reindex(conn, tenant_dir.name)
