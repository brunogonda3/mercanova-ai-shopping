"""Importa el dataset de la cátedra (Excel) a la base SQLite.

Es idempotente: si ya hay productos cargados no hace nada, para no pisar el
stock ni las órdenes generadas por las compras.

Uso: python -m scripts.import_dataset [--force]
"""
import sys

import pandas as pd

from app.config import settings
from app.db import connect, init_schema, transaction


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
        elif pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].str.strip()
    return df.astype(object).where(pd.notna(df), None)


def _insert(conn, table: str, df: pd.DataFrame, columns: dict[str, str]) -> None:
    df = _clean(df)[list(columns)].rename(columns=columns)
    cols = ", ".join(df.columns)
    marks = ", ".join("?" for _ in df.columns)
    conn.executemany(
        f"INSERT INTO {table} ({cols}) VALUES ({marks})",
        [tuple(r) for r in df.itertuples(index=False)],
    )


def import_dataset(xlsx_path: str, conn, force: bool = False) -> int:
    init_schema(conn)
    already = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if already and not force:
        return 0
    sheets = pd.read_excel(xlsx_path, sheet_name=None)
    with transaction(conn):
        _load(conn, sheets, force)
    return len(sheets["Products"])


def _load(conn, sheets: dict, force: bool) -> None:
    if force:
        for t in ("order_items", "orders", "checkout_sessions", "cart_items", "carts",
                  "relations", "inventory", "warehouses", "prices", "specifications",
                  "products", "chat_messages"):
            conn.execute(f"DELETE FROM {t}")
    p = sheets["Products"]
    _insert(conn, "products", p, {c: c for c in [
        "product_id", "sku", "name", "brand", "category", "subcategory",
        "short_description", "description", "recommended_for", "not_recommended_for",
        "key_features", "tags", "color", "weight_kg", "warranty_months", "return_days",
        "rating", "review_count", "launch_date", "active", "image_url"]})
    _insert(conn, "specifications", sheets["Specifications"], {c: c for c in [
        "product_id", "attribute_group", "attribute_name", "value_text", "value_number", "unit"]})
    _insert(conn, "prices", sheets["Pricing"], {
        "product_id": "product_id", "currency": "currency", "list_price": "list_price",
        "current_price": "current_price", "discount_percent": "discount_percent",
        "price_updated_at": "price_updated_at"})
    _insert(conn, "warehouses", sheets["Warehouses"], {c: c for c in [
        "warehouse_id", "warehouse_name", "city", "department",
        "pickup_enabled", "shipping_enabled"]})
    _insert(conn, "inventory", sheets["Inventory"], {
        "product_id": "product_id", "warehouse_id": "warehouse_id",
        "on_hand_qty": "on_hand_qty", "reserved_qty": "reserved_qty",
        "available_qty": "available_qty", "inventory_updated_at": "updated_at"})
    _insert(conn, "relations", sheets["Relations"], {c: c for c in [
        "product_id", "related_product_id", "relation_type", "strength"]})


if __name__ == "__main__":
    conn = connect()
    n = import_dataset(settings.dataset_path, conn, force="--force" in sys.argv)
    print(f"Productos importados: {n}" if n else "La base ya tenía datos: no se importó nada.")
