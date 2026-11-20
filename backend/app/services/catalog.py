"""Catálogo: consulta de productos, precio actual, stock y comparación.

Es la única fuente de verdad de datos de producto. Tanto la API como las tools
del asistente leen de acá: el modelo nunca "recuerda" precios ni stock.
"""
from app.errors import NotFound

_BASE = """
SELECT p.product_id, p.name, p.brand, p.category, p.subcategory,
       p.short_description, p.rating, p.review_count, p.active, p.image_url,
       pr.currency, pr.list_price, pr.current_price, pr.discount_percent,
       COALESCE((SELECT SUM(i.available_qty) FROM inventory i
                 WHERE i.product_id = p.product_id), 0) AS available_qty
FROM products p JOIN prices pr ON pr.product_id = p.product_id
"""


def _stock_status(qty: int) -> str:
    if qty <= 0:
        return "Sin stock"
    if qty <= 5:
        return "Pocas unidades"
    return "En stock"


def _summary(row) -> dict:
    d = dict(row)
    d["active"] = bool(d["active"])
    d["stock_status"] = _stock_status(d["available_qty"])
    return d


def list_categories(conn) -> list[str]:
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT category FROM products ORDER BY category")]


def list_brands(conn) -> list[str]:
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT brand FROM products ORDER BY brand")]


def list_products(conn, category: str | None = None, brand: str | None = None,
                  min_price: float | None = None, max_price: float | None = None,
                  in_stock_only: bool = False, text: str | None = None,
                  include_inactive: bool = False, sort: str = "rating",
                  limit: int = 50, offset: int = 0) -> list[dict]:
    where, params = [], []
    if not include_inactive:
        where.append("p.active = 1")
    if category:
        where.append("LOWER(p.category) = LOWER(?)")
        params.append(category)
    if brand:
        where.append("LOWER(p.brand) = LOWER(?)")
        params.append(brand)
    if min_price is not None:
        where.append("pr.current_price >= ?")
        params.append(min_price)
    if max_price is not None:
        where.append("pr.current_price <= ?")
        params.append(max_price)
    if text:
        where.append("(LOWER(p.name) LIKE ? OR LOWER(p.tags) LIKE ? "
                     "OR LOWER(p.short_description) LIKE ?)")
        like = f"%{text.lower()}%"
        params += [like, like, like]
    sql = _BASE + (" WHERE " + " AND ".join(where) if where else "")
    if in_stock_only:
        sql = f"SELECT * FROM ({sql}) WHERE available_qty > 0"
    order = {"price_asc": "current_price ASC", "price_desc": "current_price DESC",
             "name": "name ASC"}.get(sort, "rating DESC, review_count DESC")
    sql += f" ORDER BY {order} LIMIT ? OFFSET ?"
    params += [limit, offset]
    return [_summary(r) for r in conn.execute(sql, params)]


def get_product(conn, product_id: str) -> dict:
    row = conn.execute(_BASE + " WHERE p.product_id = ?", (product_id,)).fetchone()
    if row is None:
        raise NotFound(f"No existe un producto con id {product_id}.")
    product = _summary(row)
    extra = conn.execute(
        "SELECT description, recommended_for, not_recommended_for, key_features, "
        "tags, color, weight_kg, warranty_months, return_days, launch_date "
        "FROM products WHERE product_id = ?", (product_id,)).fetchone()
    product.update(dict(extra))
    product["specifications"] = [
        dict(r) for r in conn.execute(
            "SELECT attribute_group, attribute_name, value_text, value_number, unit "
            "FROM specifications WHERE product_id = ?", (product_id,))]
    product["stock_by_warehouse"] = [
        dict(r) for r in conn.execute(
            "SELECT w.warehouse_name, w.city, i.available_qty FROM inventory i "
            "JOIN warehouses w ON w.warehouse_id = i.warehouse_id "
            "WHERE i.product_id = ? ORDER BY i.available_qty DESC", (product_id,))]
    product["related"] = [
        dict(r) for r in conn.execute(
            "SELECT r.related_product_id AS product_id, p.name, r.relation_type "
            "FROM relations r JOIN products p ON p.product_id = r.related_product_id "
            "WHERE r.product_id = ? AND p.active = 1 ORDER BY r.strength DESC",
            (product_id,))]
    return product


def get_price_and_stock(conn, product_id: str) -> dict:
    """Estado actual de precio y disponibilidad (RF-07)."""
    row = conn.execute(_BASE + " WHERE p.product_id = ?", (product_id,)).fetchone()
    if row is None:
        raise NotFound(f"No existe un producto con id {product_id}.")
    s = _summary(row)
    return {k: s[k] for k in ("product_id", "name", "currency", "list_price",
                              "current_price", "discount_percent", "available_qty",
                              "stock_status", "active")}


def compare_products(conn, product_ids: list[str]) -> list[dict]:
    """Devuelve los productos lado a lado con sus especificaciones (RF-06)."""
    out = []
    for pid in product_ids:
        p = get_product(conn, pid)
        specs = {f"{s['attribute_name']}": (
            f"{s['value_number']:g} {s['unit'] or ''}".strip()
            if s["value_number"] is not None else s["value_text"])
            for s in p["specifications"]}
        out.append({k: p[k] for k in (
            "product_id", "name", "brand", "category", "current_price", "currency",
            "rating", "review_count", "available_qty", "stock_status",
            "warranty_months", "key_features", "recommended_for",
            "not_recommended_for")} | {"specifications": specs})
    return out
