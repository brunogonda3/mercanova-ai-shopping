"""Tests de la lógica de negocio crítica: catálogo, carrito, stock, checkout y órdenes."""
import pytest

from app.errors import InactiveProduct, InsufficientStock, InvalidCheckout, InvalidQuantity, NotFound
from app.services import cart as cart_svc
from app.services import catalog, orders

CUSTOMER = {"name": "Ana Pérez", "email": "ana@example.com", "delivery_method": "pickup"}


def _in_stock_product(conn, min_qty=3):
    return next(p for p in catalog.list_products(conn, limit=400) if p["available_qty"] >= min_qty)


def _out_of_stock_product(conn):
    return next(p for p in catalog.list_products(conn, limit=400) if p["available_qty"] == 0)


# --- Catálogo ---------------------------------------------------------------

def test_import_loads_all_products(conn):
    assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 360


def test_list_hides_inactive_products(conn):
    assert all(p["active"] for p in catalog.list_products(conn, limit=400))


def test_filters_by_category_and_max_price(conn):
    items = catalog.list_products(conn, category="Headphones", max_price=200, limit=400)
    assert items
    assert all(p["category"] == "Headphones" and p["current_price"] <= 200 for p in items)


def test_get_unknown_product_raises_not_found(conn):
    with pytest.raises(NotFound):
        catalog.get_product(conn, "MN-XXX-9999")


def test_compare_returns_specs_side_by_side(conn):
    ids = [p["product_id"] for p in catalog.list_products(conn, category="Monitors", limit=2)]
    result = catalog.compare_products(conn, ids)
    assert [r["product_id"] for r in result] == ids
    assert all(r["specifications"] for r in result)


# --- Carrito ----------------------------------------------------------------

def test_cart_add_update_remove_and_total(conn):
    p = _in_stock_product(conn)
    cid = cart_svc.create_cart(conn)
    cart = cart_svc.add_item(conn, cid, p["product_id"], 1)
    assert cart["total"] == round(p["current_price"], 2)
    cart = cart_svc.set_quantity(conn, cid, p["product_id"], 2)
    assert cart["item_count"] == 2
    assert cart["total"] == round(p["current_price"] * 2, 2)
    cart = cart_svc.remove_item(conn, cid, p["product_id"])
    assert cart["items"] == [] and cart["total"] == 0


def test_cannot_add_more_than_available(conn):
    p = _in_stock_product(conn)
    cid = cart_svc.create_cart(conn)
    with pytest.raises(InsufficientStock):
        cart_svc.add_item(conn, cid, p["product_id"], p["available_qty"] + 1)


def test_cannot_add_out_of_stock_product(conn):
    p = _out_of_stock_product(conn)
    cid = cart_svc.create_cart(conn)
    with pytest.raises(InsufficientStock):
        cart_svc.add_item(conn, cid, p["product_id"], 1)


def test_cannot_add_inactive_product(conn):
    pid = conn.execute("SELECT product_id FROM products WHERE active = 0").fetchone()[0]
    cid = cart_svc.create_cart(conn)
    with pytest.raises(InactiveProduct):
        cart_svc.add_item(conn, cid, pid, 1)


@pytest.mark.parametrize("qty", [0, -1, 999])
def test_invalid_quantities_are_rejected(conn, qty):
    p = _in_stock_product(conn)
    cid = cart_svc.create_cart(conn)
    with pytest.raises((InvalidQuantity, InsufficientStock)):
        cart_svc.add_item(conn, cid, p["product_id"], qty)


# --- Checkout y órdenes -----------------------------------------------------

def _prepared(conn, qty=2):
    p = _in_stock_product(conn, min_qty=qty)
    cid = cart_svc.create_cart(conn)
    cart_svc.add_item(conn, cid, p["product_id"], qty)
    return p, cid, orders.prepare_checkout(conn, cid, CUSTOMER)


def test_prepare_does_not_change_stock_or_create_order(conn):
    p, _, prep = _prepared(conn)
    assert prep["confirmation_token"]
    assert catalog.get_price_and_stock(conn, p["product_id"])["available_qty"] == p["available_qty"]
    assert orders.list_orders(conn) == []


def test_confirm_requires_explicit_confirmation(conn):
    _, _, prep = _prepared(conn)
    with pytest.raises(InvalidCheckout):
        orders.confirm_checkout(conn, prep["confirmation_token"], confirmed=False)
    assert orders.list_orders(conn) == []


def test_confirmed_purchase_creates_order_and_updates_stock(conn):
    p, cid, prep = _prepared(conn, qty=2)
    order = orders.confirm_checkout(conn, prep["confirmation_token"], confirmed=True)
    assert order["order_id"].startswith("ORD-")
    assert order["status"] == "CONFIRMADA"
    assert order["items"][0]["quantity"] == 2
    after = catalog.get_price_and_stock(conn, p["product_id"])["available_qty"]
    assert after == p["available_qty"] - 2
    assert cart_svc.get_cart(conn, cid)["items"] == []
    assert orders.list_orders(conn)[0]["order_id"] == order["order_id"]


def test_token_cannot_be_used_twice(conn):
    _, _, prep = _prepared(conn)
    orders.confirm_checkout(conn, prep["confirmation_token"], confirmed=True)
    with pytest.raises(InvalidCheckout):
        orders.confirm_checkout(conn, prep["confirmation_token"], confirmed=True)


def test_stock_change_before_confirm_is_handled(conn):
    p, _, prep = _prepared(conn, qty=2)
    conn.execute("UPDATE inventory SET available_qty = 0 WHERE product_id = ?", (p["product_id"],))
    with pytest.raises(InsufficientStock):
        orders.confirm_checkout(conn, prep["confirmation_token"], confirmed=True)
    assert orders.list_orders(conn) == []


def test_empty_cart_cannot_checkout(conn):
    cid = cart_svc.create_cart(conn)
    with pytest.raises(InvalidCheckout):
        orders.prepare_checkout(conn, cid, CUSTOMER)


@pytest.mark.parametrize("bad", [
    {"name": "", "email": "a@b.com", "delivery_method": "pickup"},
    {"name": "Ana", "email": "no-es-email", "delivery_method": "pickup"},
    {"name": "Ana", "email": "a@b.com", "delivery_method": "shipping", "address": ""},
])
def test_invalid_customer_data_is_rejected(conn, bad):
    p = _in_stock_product(conn)
    cid = cart_svc.create_cart(conn)
    cart_svc.add_item(conn, cid, p["product_id"], 1)
    with pytest.raises(InvalidCheckout):
        orders.prepare_checkout(conn, cid, bad)
