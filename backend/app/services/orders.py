"""Checkout en dos pasos y órdenes (RF-11 a RF-16).

1. prepare_checkout: valida carrito, stock y datos del cliente, y devuelve un
   resumen con un token de confirmación. No cambia stock ni crea la orden.
2. confirm_checkout: SOLO con ese token y una confirmación explícita del
   usuario, en una única transacción: revalida stock, descuenta inventario,
   crea la orden y vacía el carrito.

El asistente puede preparar una compra pero nunca confirmarla: la confirmación
llega únicamente desde el botón del usuario en el frontend (acción controlada).
"""
import json
import re
import uuid
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.db import transaction
from app.errors import InsufficientStock, InvalidCheckout, NotFound
from app.services.cart import get_cart

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DELIVERY_METHODS = {"pickup": "Retiro en tienda", "shipping": "Envío a domicilio"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _validate_customer(customer: dict) -> dict:
    name = (customer.get("name") or "").strip()
    email = (customer.get("email") or "").strip()
    method = customer.get("delivery_method") or ""
    address = (customer.get("address") or "").strip()
    errors = []
    if len(name) < 2:
        errors.append("Falta el nombre.")
    if not EMAIL_RE.match(email):
        errors.append("El email no es válido.")
    if method not in DELIVERY_METHODS:
        errors.append("Elegí retiro en tienda o envío a domicilio.")
    if method == "shipping" and len(address) < 5:
        errors.append("Para envío a domicilio hace falta la dirección.")
    if errors:
        raise InvalidCheckout(" ".join(errors))
    return {"name": name, "email": email, "delivery_method": method,
            "address": address if method == "shipping" else None}


def prepare_checkout(conn, cart_id: str, customer: dict) -> dict:
    cart = get_cart(conn, cart_id)
    if not cart["items"]:
        raise InvalidCheckout("El carrito está vacío.")
    if cart["warnings"]:
        raise InsufficientStock(" ".join(cart["warnings"]))
    data = _validate_customer(customer)
    token = uuid.uuid4().hex
    now = _now()
    conn.execute(
        "INSERT INTO checkout_sessions (token, cart_id, customer_json, total, created_at, "
        "expires_at) VALUES (?, ?, ?, ?, ?, ?)",
        (token, cart_id, json.dumps(data), cart["total"], now.isoformat(),
         (now + timedelta(minutes=settings.checkout_ttl_minutes)).isoformat()))
    conn.commit()
    return {"confirmation_token": token, "cart": cart, "customer": data,
            "delivery_label": DELIVERY_METHODS[data["delivery_method"]],
            "message": "Revisá el resumen y confirmá la compra para registrarla."}


def _discount_stock(conn, product_id: str, quantity: int) -> None:
    """Descuenta del depósito con más stock primero, hasta cubrir la cantidad."""
    pending = quantity
    for row in conn.execute(
            "SELECT warehouse_id, available_qty FROM inventory WHERE product_id = ? "
            "AND available_qty > 0 ORDER BY available_qty DESC", (product_id,)).fetchall():
        take = min(pending, row["available_qty"])
        conn.execute(
            "UPDATE inventory SET available_qty = available_qty - ?, "
            "on_hand_qty = on_hand_qty - ?, updated_at = ? "
            "WHERE product_id = ? AND warehouse_id = ?",
            (take, take, _now().isoformat(), product_id, row["warehouse_id"]))
        pending -= take
        if pending == 0:
            return
    raise InsufficientStock(f"No hay stock suficiente de {product_id}.")


def confirm_checkout(conn, token: str, confirmed: bool) -> dict:
    if not confirmed:
        raise InvalidCheckout("La compra necesita una confirmación explícita.")
    session = conn.execute("SELECT * FROM checkout_sessions WHERE token = ?",
                           (token,)).fetchone()
    if session is None:
        raise NotFound("La compra a confirmar no existe.")
    if session["used"]:
        raise InvalidCheckout("Esta compra ya fue confirmada.")
    if datetime.fromisoformat(session["expires_at"]) < _now():
        raise InvalidCheckout("La confirmación venció. Volvé a iniciar el checkout.")

    cart = get_cart(conn, session["cart_id"])
    if not cart["items"]:
        raise InvalidCheckout("El carrito está vacío.")
    if cart["warnings"]:
        raise InsufficientStock(" ".join(cart["warnings"]))
    if round(cart["total"], 2) != round(session["total"], 2):
        raise InvalidCheckout("El total cambió desde que preparaste la compra. "
                              "Revisá el carrito y volvé a confirmar.")
    customer = json.loads(session["customer_json"])
    order_id = "ORD-" + _now().strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6].upper()

    with transaction(conn):
        for item in cart["items"]:
            _discount_stock(conn, item["product_id"], item["quantity"])
        conn.execute(
            "INSERT INTO orders (order_id, cart_id, customer_name, customer_email, "
            "delivery_method, address, total, currency, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'USD', 'CONFIRMADA', ?)",
            (order_id, session["cart_id"], customer["name"], customer["email"],
             customer["delivery_method"], customer["address"], cart["total"],
             _now().isoformat(timespec="seconds")))
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, product_name, unit_price, "
            "quantity, line_total) VALUES (?, ?, ?, ?, ?, ?)",
            [(order_id, i["product_id"], i["name"], i["unit_price"], i["quantity"],
              i["line_total"]) for i in cart["items"]])
        conn.execute("DELETE FROM cart_items WHERE cart_id = ?", (session["cart_id"],))
        conn.execute("UPDATE checkout_sessions SET used = 1 WHERE token = ?", (token,))
    return get_order(conn, order_id)


def get_order(conn, order_id: str) -> dict:
    row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    if row is None:
        raise NotFound(f"No existe la orden {order_id}.")
    order = dict(row)
    order["items"] = [dict(r) for r in conn.execute(
        "SELECT product_id, product_name, unit_price, quantity, line_total "
        "FROM order_items WHERE order_id = ?", (order_id,))]
    return order


def list_orders(conn, email: str | None = None) -> list[dict]:
    sql = "SELECT order_id FROM orders"
    params: tuple = ()
    if email:
        sql += " WHERE LOWER(customer_email) = LOWER(?)"
        params = (email,)
    return [get_order(conn, r[0]) for r in conn.execute(sql + " ORDER BY created_at DESC",
                                                        params).fetchall()]
