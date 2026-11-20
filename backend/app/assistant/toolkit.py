"""Tools del asistente, como funciones Python comunes.

Cada tool llama a los servicios (la única fuente de verdad) y devuelve un dict
chico que el modelo pueda leer. Los errores de negocio no se lanzan: se
devuelven como {"error": ...} para que el asistente se los explique al usuario.

Reglas de seguridad que se aplican acá, en código (no dependen del prompt):
- El asistente puede preparar el checkout, pero NUNCA confirmarlo: no existe
  una tool para confirmar, y el token de confirmación no se le pasa al modelo.
- El carrito que usa es siempre el de la sesión del usuario (cart_id fijo).
"""
from app.assistant import search
from app.errors import DomainError
from app.services import cart as cart_service
from app.services import catalog, orders

MAX_RESULTS = 8


def _compact(p: dict) -> dict:
    return {"product_id": p["product_id"], "name": p["name"], "brand": p["brand"],
            "category": p["category"], "price_usd": p["current_price"],
            "list_price_usd": p["list_price"], "discount_percent": p["discount_percent"],
            "available_qty": p["available_qty"], "stock_status": p["stock_status"],
            "rating": p["rating"], "review_count": p["review_count"],
            "short_description": p["short_description"]}


class ShoppingToolkit:
    def __init__(self, conn, cart_id: str):
        self.conn = conn
        self.cart_id = cart_id
        # Lo que la interfaz necesita saber después del turno
        self.shown_products: list[dict] = []
        self.cart_changed = False
        self.checkout: dict | None = None

    def _safe(self, fn, *args, **kwargs) -> dict:
        try:
            return fn(*args, **kwargs)
        except DomainError as e:
            return {"error": e.message}

    def _show(self, products: list[dict]) -> None:
        known = {p["product_id"] for p in self.shown_products}
        self.shown_products += [p for p in products if p["product_id"] not in known]

    # --- Catálogo -------------------------------------------------------------

    def search_products(self, query: str = "", category: str | None = None,
                        brand: str | None = None, min_price: float | None = None,
                        max_price: float | None = None, in_stock_only: bool = True,
                        limit: int = 5, out_of_stock_only: bool = False) -> dict:
        limit = max(1, min(int(limit or 5), MAX_RESULTS))
        candidates = catalog.list_products(
            self.conn, category=category, brand=brand, min_price=min_price,
            max_price=max_price, in_stock_only=in_stock_only and not out_of_stock_only,
            limit=400)
        if out_of_stock_only:
            candidates = [p for p in candidates if p["available_qty"] <= 0]
        if query.strip():
            ranks = search.semantic_rank(self.conn, query)
            if ranks is not None:
                candidates.sort(key=lambda p: ranks.get(p["product_id"], 10_000))
            else:
                scores = search.keyword_scores(self.conn, query)
                if scores:
                    candidates = [p for p in candidates if p["product_id"] in scores]
                    candidates.sort(key=lambda p: (-scores[p["product_id"]], -p["rating"]))
        results = [_compact(p) for p in candidates[:limit]]
        self._show(results)
        if not results:
            return {"results": [], "note": "No hay productos que cumplan esos filtros."}
        return {"results": results, "total_matches": len(candidates)}

    def get_product_details(self, product_id: str) -> dict:
        def run():
            p = catalog.get_product(self.conn, product_id)
            self._show([_compact(p)])
            return {
                **_compact(p),
                "description": p["description"], "key_features": p["key_features"],
                "recommended_for": p["recommended_for"],
                "not_recommended_for": p["not_recommended_for"],
                "warranty_months": p["warranty_months"], "return_days": p["return_days"],
                "active": p["active"],
                "specifications": {s["attribute_name"]: (
                    f"{s['value_number']:g} {s['unit'] or ''}".strip()
                    if s["value_number"] is not None else s["value_text"])
                    for s in p["specifications"]},
                "related_products": p["related"][:6],
            }
        return self._safe(run)

    def get_price_and_stock(self, product_id: str) -> dict:
        return self._safe(catalog.get_price_and_stock, self.conn, product_id)

    def compare_products(self, product_ids: list[str]) -> dict:
        if not 2 <= len(product_ids) <= 4:
            return {"error": "Para comparar hacen falta entre 2 y 4 productos."}

        def run():
            items = catalog.compare_products(self.conn, product_ids)
            self._show([_compact(catalog.get_product(self.conn, i)) for i in product_ids])
            return {"products": items}
        return self._safe(run)

    def list_categories(self) -> dict:
        return {"categories": catalog.list_categories(self.conn)}

    # --- Carrito --------------------------------------------------------------

    def view_cart(self) -> dict:
        return self._safe(cart_service.get_cart, self.conn, self.cart_id)

    def add_to_cart(self, product_id: str, quantity: int = 1) -> dict:
        result = self._safe(cart_service.add_item, self.conn, self.cart_id, product_id, quantity)
        self.cart_changed |= "error" not in result
        return result

    def update_cart_quantity(self, product_id: str, quantity: int) -> dict:
        result = self._safe(cart_service.set_quantity, self.conn, self.cart_id,
                            product_id, quantity)
        self.cart_changed |= "error" not in result
        return result

    def remove_from_cart(self, product_id: str) -> dict:
        result = self._safe(cart_service.remove_item, self.conn, self.cart_id, product_id)
        self.cart_changed |= "error" not in result
        return result

    # --- Checkout -------------------------------------------------------------

    def prepare_checkout(self, name: str, email: str, delivery_method: str,
                         address: str | None = None) -> dict:
        result = self._safe(orders.prepare_checkout, self.conn, self.cart_id, {
            "name": name, "email": email, "delivery_method": delivery_method,
            "address": address})
        if "error" in result:
            return result
        self.checkout = result  # la interfaz muestra el botón de confirmar
        return {  # al modelo NO se le da el token
            "status": "pendiente_de_confirmacion",
            "total_usd": result["cart"]["total"],
            "items": [{"name": i["name"], "quantity": i["quantity"],
                       "line_total": i["line_total"]} for i in result["cart"]["items"]],
            "delivery": result["delivery_label"],
            "instruction": ("La compra NO está registrada. El usuario tiene que revisar "
                            "el resumen y tocar el botón 'Confirmar compra'. Vos no podés "
                            "confirmarla."),
        }

    def get_order_history(self, email: str) -> dict:
        found = orders.list_orders(self.conn, email=email)
        return {"orders": [{"order_id": o["order_id"], "total": o["total"],
                            "created_at": o["created_at"], "status": o["status"],
                            "items": [f"{i['quantity']} x {i['product_name']}"
                                      for i in o["items"]]} for o in found[:10]]}
