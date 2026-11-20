"""Búsqueda de productos: semántica (embeddings + FAISS) con respaldo por palabras.

Usa el mismo enfoque que el ejemplo de RAG de clase: embeddings de HuggingFace
(all-MiniLM-L6-v2) e índice FAISS. Acá cada "chunk" es un producto completo
(nombre, marca, categoría, descripción, usos recomendados y tags), porque cada
producto es corto y queremos recuperar productos enteros, no fragmentos.

Si los embeddings no están disponibles (ENABLE_EMBEDDINGS=false o falta la
librería), se usa un ranking por coincidencia de palabras, para que la app
nunca se rompa por la búsqueda.
"""
import logging
import re
import threading

from app.config import settings

log = logging.getLogger(__name__)

_index = None
_index_failed = False
_lock = threading.Lock()


def product_text(row: dict) -> str:
    return (f"{row['name']}. Brand: {row['brand']}. Category: {row['category']} / "
            f"{row.get('subcategory') or ''}. {row.get('short_description') or ''} "
            f"Recommended for: {row.get('recommended_for') or ''}. "
            f"Features: {row.get('key_features') or ''}. Tags: {row.get('tags') or ''}")


def _rows(conn) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT product_id, name, brand, category, subcategory, short_description, "
        "recommended_for, key_features, tags FROM products WHERE active = 1")]


def _build_index(conn):
    from langchain_community.vectorstores import FAISS
    from langchain_huggingface import HuggingFaceEmbeddings

    rows = _rows(conn)
    embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)
    return FAISS.from_texts([product_text(r) for r in rows], embeddings,
                            metadatas=[{"product_id": r["product_id"]} for r in rows])


def semantic_rank(conn, query: str, k: int = 80) -> dict[str, int] | None:
    """Devuelve {product_id: posición} ordenado por similitud, o None si no hay índice."""
    global _index, _index_failed
    if not settings.enable_embeddings or _index_failed:
        return None
    with _lock:
        if _index is None:
            try:
                _index = _build_index(conn)
            except Exception:  # librería o modelo no disponible
                log.exception("No se pudo crear el índice semántico; uso búsqueda por palabras")
                _index_failed = True
                return None
    docs = _index.similarity_search(query, k=k)
    return {d.metadata["product_id"]: i for i, d in enumerate(docs)}


def keyword_scores(conn, query: str) -> dict[str, int]:
    """Cuenta cuántas palabras de la consulta aparecen en el texto de cada producto."""
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
    if not words:
        return {}
    scores = {}
    for r in _rows(conn):
        text = product_text(r).lower()
        score = sum(1 for w in words if w in text)
        if score:
            scores[r["product_id"]] = score
    return scores
