"""Tests de las tools del asistente (sin modelo de lenguaje)."""
import pytest

from app.assistant import search
from app.assistant.toolkit import ShoppingToolkit
from app.services import cart as cart_service


@pytest.fixture
def tk(conn, monkeypatch):
    # Búsqueda por palabras: determinística y sin descargar modelos
    monkeypatch.setattr(search, "semantic_rank", lambda *a, **k: None)
    return ShoppingToolkit(conn, cart_service.create_cart(conn))


def test_search_uses_filters_and_real_prices(tk, conn):
    out = tk.search_products("laptop", category="Laptops", max_price=1200)
    assert out["results"]
    for p in out["results"]:
        assert p["category"] == "Laptops"
        assert p["price_usd"] <= 1200
        assert p["available_qty"] > 0
        db_price = conn.execute("SELECT current_price FROM prices WHERE product_id = ?",
                                (p["product_id"],)).fetchone()[0]
        assert p["price_usd"] == db_price  # el precio sale de la base, no del modelo


def test_search_without_results_says_so(tk):
    out = tk.search_products("", category="Laptops", max_price=1)
    assert out["results"] == []
    assert "note" in out


def test_search_limits_results(tk):
    assert len(tk.search_products("", limit=50)["results"]) <= 8


def test_unknown_product_returns_error_not_exception(tk):
    assert "error" in tk.get_product_details("NO-EXISTE")
    assert "error" in tk.get_price_and_stock("NO-EXISTE")


def test_compare_needs_two_to_four(tk, conn):
    pid = conn.execute("SELECT product_id FROM products WHERE active=1").fetchone()[0]
    assert "error" in tk.compare_products([pid])


def test_add_out_of_stock_returns_error_and_cart_unchanged(tk, conn):
    pid = conn.execute(
        "SELECT p.product_id FROM products p JOIN inventory i USING(product_id) "
        "WHERE p.active=1 GROUP BY p.product_id HAVING SUM(i.available_qty)=0").fetchone()[0]
    out = tk.add_to_cart(pid, 1)
    assert "error" in out
    assert tk.cart_changed is False
    assert tk.view_cart()["items"] == []


def test_prepare_checkout_does_not_leak_token_or_create_order(tk, conn):
    pid = tk.search_products("", in_stock_only=True)["results"][0]["product_id"]
    tk.add_to_cart(pid, 1)
    out = tk.prepare_checkout("Ana", "ana@test.com", "pickup")
    assert out["status"] == "pendiente_de_confirmacion"
    assert "confirmation_token" not in str(out)        # el modelo nunca ve el token
    assert tk.checkout["confirmation_token"]           # la interfaz sí
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0


def test_toolkit_has_no_way_to_confirm(tk):
    assert not [m for m in dir(tk) if "confirm" in m.lower()]


def test_prepare_checkout_invalid_email(tk):
    pid = tk.search_products("")["results"][0]["product_id"]
    tk.add_to_cart(pid, 1)
    assert "error" in tk.prepare_checkout("Ana", "no-es-email", "pickup")


def test_search_out_of_stock_only(tk):
    out = tk.search_products("", category="Laptops", out_of_stock_only=True)
    assert out["results"] and all(p["available_qty"] == 0 for p in out["results"])
    assert out["total_matches"] == len(out["results"])
