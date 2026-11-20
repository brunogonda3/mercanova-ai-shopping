"""Dependencias compartidas de la API."""
from collections.abc import Iterator

from app.db import connect


def get_conn() -> Iterator:
    """Una conexión por request, cerrada siempre al terminar."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
