"""Carrito: agregar, quitar, cambiar cantidades y calcular el total (RF-09).

El total se calcula siempre con el precio actual de la base (no con un precio
guardado), y cada cambio valida la disponibilidad (RF-10).
"""
import uuid
from datetime import datetime, timezone

from app.errors import InactiveProduct, InsufficientStock, InvalidQuantity, NotFound
from app.services.catalog import get_price_and_stock

MAX_QTY_PER_ITEM = 20


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_cart(conn) -> str:
    cart_id = uuid.uuid4().hex[:12]
    conn.execute("INSERT INTO carts (cart_id, created_at) VALUES (?, ?)", (cart_id, _now()))
    conn.commit()
    return cart_id


def _ensure_cart(conn, cart_id: str) -> None:
    if conn.execute("SELECT 1 FROM carts WHERE cart_id = ?", (cart_id,)).fetchone() is None:
        raise NotFound(f"El carrito {cart_id} no existe.")


def _check_quantity(conn, product_id: str, quantity: int) -> dict:
    if not isinstance(quantity, int) or quantity < 1:
        raise InvalidQuantity("La cantidad tiene que ser un número entero mayor a 0.")
    info = get_price_and_stock(conn, product_id)
    if not info["active"]:
        raise InactiveProduct(f"{info['name']} ya no está a la venta.")
    if info["available_qty"] <= 0:
        raise InsufficientStock(f"{info['name']} no tiene stock disponible.")
    if quantity > info["available_qty"]:
        raise InsufficientStock(
            f"Solo hay {info['available_qty']} unidades disponibles de {info['name']}.")
    if quantity > MAX_QTY_PER_ITEM:
        raise InvalidQuantity(f"La cantidad máxima por producto es {MAX_QTY_PER_ITEM}.")
    return info


def get_cart(conn, cart_id: str) -> dict:
    _ensure_cart(conn, cart_id)
    items, total, warnings = [], 0.0, []
    for row in conn.execute(
            "SELECT product_id, quantity FROM cart_items WHERE cart_id = ? "
            "ORDER BY rowid", (cart_id,)):
        info = get_price_and_stock(conn, row["product_id"])
        line = round(info["current_price"] * row["quantity"], 2)
        total += line
        if row["quantity"] > info["available_qty"]:
            warnings.append(f"{info['name']}: pediste {row['quantity']} y hay "
                            f"{info['available_qty']} disponibles.")
        items.append({"product_id": info["product_id"], "name": info["name"],
                      "unit_price": info["current_price"], "quantity": row["quantity"],
                      "line_total": line, "available_qty": info["available_qty"]})
    return {"cart_id": cart_id, "items": items, "total": round(total, 2),
            "currency": "USD", "item_count": sum(i["quantity"] for i in items),
            "warnings": warnings}


def add_item(conn, cart_id: str, product_id: str, quantity: int = 1) -> dict:
    _ensure_cart(conn, cart_id)
    row = conn.execute("SELECT quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
                       (cart_id, product_id)).fetchone()
    new_qty = (row["quantity"] if row else 0) + quantity
    _check_quantity(conn, product_id, new_qty)
    conn.execute(
        "INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?) "
        "ON CONFLICT(cart_id, product_id) DO UPDATE SET quantity = excluded.quantity",
        (cart_id, product_id, new_qty))
    conn.commit()
    return get_cart(conn, cart_id)


def set_quantity(conn, cart_id: str, product_id: str, quantity: int) -> dict:
    _ensure_cart(conn, cart_id)
    if quantity == 0:
        return remove_item(conn, cart_id, product_id)
    if conn.execute("SELECT 1 FROM cart_items WHERE cart_id = ? AND product_id = ?",
                    (cart_id, product_id)).fetchone() is None:
        raise NotFound("Ese producto no está en el carrito.")
    _check_quantity(conn, product_id, quantity)
    conn.execute("UPDATE cart_items SET quantity = ? WHERE cart_id = ? AND product_id = ?",
                 (quantity, cart_id, product_id))
    conn.commit()
    return get_cart(conn, cart_id)


def remove_item(conn, cart_id: str, product_id: str) -> dict:
    _ensure_cart(conn, cart_id)
    cur = conn.execute("DELETE FROM cart_items WHERE cart_id = ? AND product_id = ?",
                       (cart_id, product_id))
    if cur.rowcount == 0:
        raise NotFound("Ese producto no está en el carrito.")
    conn.commit()
    return get_cart(conn, cart_id)
