"""Bucle del agente: el modelo decide qué tools usar y el backend las ejecuta.

Flujo de un mensaje:
1. Se arma la conversación: prompt de sistema + historial reciente + mensaje nuevo.
2. Se llama al modelo con las tools disponibles.
3. Si el modelo pide tools, el backend las ejecuta (con validación de los
   servicios) y le devuelve los resultados. Se repite hasta AGENT_MAX_STEPS.
4. Cuando el modelo responde sin pedir tools, esa es la respuesta final.
"""
import json
import logging
import re
from datetime import datetime, timezone

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from app.assistant.llm import LLMNotConfigured, build_llm
from app.assistant.prompt import SYSTEM_PROMPT
from app.assistant.toolkit import ShoppingToolkit
from app.config import settings
from app.services import catalog

log = logging.getLogger(__name__)
HISTORY_MESSAGES = 10
_SPACES = str.maketrans({"\u00a0": " ", "\u202f": " ", "\u2009": " ", "\u2007": " ",
                         "\u2011": "-", "\u2010": "-"})


def build_tools(tk: ShoppingToolkit) -> list:
    @tool
    def search_products(query: str = "", category: str | None = None,
                        brand: str | None = None, min_price: float | None = None,
                        max_price: float | None = None, in_stock_only: bool = True,
                        limit: int = 5, out_of_stock_only: bool = False) -> dict:
        """Busca productos del catálogo. query: descripción en inglés de lo que se busca.
        category: categoría exacta en inglés (opcional). Precios en USD.
        out_of_stock_only=true devuelve solo los productos sin stock.
        total_matches indica cuántos productos cumplen los filtros en total."""
        return tk.search_products(query, category, brand, min_price, max_price,
                                  in_stock_only, limit, out_of_stock_only)

    @tool
    def get_product_details(product_id: str) -> dict:
        """Detalle de un producto: descripción, especificaciones, garantía, usos
        recomendados, precio, stock y productos relacionados (alternativas y accesorios)."""
        return tk.get_product_details(product_id)

    @tool
    def get_price_and_stock(product_id: str) -> dict:
        """Precio actual y unidades disponibles de un producto."""
        return tk.get_price_and_stock(product_id)

    @tool
    def compare_products(product_ids: list[str]) -> dict:
        """Compara de 2 a 4 productos lado a lado (precio, stock, especificaciones)."""
        return tk.compare_products(product_ids)

    @tool
    def view_cart() -> dict:
        """Muestra el carrito actual del usuario con precios actualizados y total."""
        return tk.view_cart()

    @tool
    def add_to_cart(product_id: str, quantity: int = 1) -> dict:
        """Agrega un producto al carrito. Valida stock y que el producto esté activo."""
        return tk.add_to_cart(product_id, quantity)

    @tool
    def update_cart_quantity(product_id: str, quantity: int) -> dict:
        """Cambia la cantidad de un producto del carrito (0 lo quita)."""
        return tk.update_cart_quantity(product_id, quantity)

    @tool
    def remove_from_cart(product_id: str) -> dict:
        """Quita un producto del carrito."""
        return tk.remove_from_cart(product_id)

    @tool
    def prepare_checkout(name: str, email: str, delivery_method: str,
                         address: str | None = None) -> dict:
        """Prepara la compra del carrito y muestra el resumen al usuario. NO la confirma:
        el usuario debe tocar 'Confirmar compra'. delivery_method: 'pickup' o 'shipping'
        (shipping requiere address)."""
        return tk.prepare_checkout(name, email, delivery_method, address)

    @tool
    def get_order_history(email: str) -> dict:
        """Lista las compras anteriores asociadas a un email."""
        return tk.get_order_history(email)

    return [search_products, get_product_details, get_price_and_stock, compare_products,
            view_cart, add_to_cart, update_cart_quantity, remove_from_cart,
            prepare_checkout, get_order_history]


# --- Historial de la conversación ------------------------------------------------

def load_history(conn, session_id: str, limit: int = HISTORY_MESSAGES,
                 include_context: bool = False) -> list[dict]:
    """Últimos mensajes de la sesión. Los de rol "context" guardan qué productos se
    mostraron (con sus ids) para que el modelo entienda referencias como "el segundo";
    no se muestran al usuario."""
    roles = ("user", "assistant", "context") if include_context else ("user", "assistant")
    rows = conn.execute(
        f"SELECT role, content, created_at FROM chat_messages WHERE session_id = ? "
        f"AND role IN ({','.join('?' * len(roles))}) ORDER BY id DESC LIMIT ?",
        (session_id, *roles, limit)).fetchall()
    return [dict(r) for r in reversed(rows)]


def save_message(conn, session_id: str, role: str, content: str) -> None:
    conn.execute("INSERT INTO chat_messages (session_id, role, content, created_at) "
                 "VALUES (?, ?, ?, ?)",
                 (session_id, role, content, datetime.now(timezone.utc).isoformat()))


def clear_history(conn, session_id: str) -> None:
    conn.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))


# --- Agente --------------------------------------------------------------------

def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)


def _invoke(model, messages, retries: int = 2):
    """Llama al modelo. Si arma mal una llamada a tool (JSON inválido, error
    'tool_use_failed' del proveedor), le avisa y reintenta."""
    for attempt in range(retries + 1):
        try:
            if attempt == 0:
                return model.invoke(messages)
            return model.invoke(messages + [HumanMessage(
                "(Mensaje del sistema) Tu llamada anterior a una tool tenía un formato "
                "inválido. Volvé a intentarlo con argumentos JSON válidos.")])
        except Exception as e:
            if "tool_use_failed" not in str(e) or attempt == retries:
                raise
            log.warning("Llamada a tool mal formada, reintentando (%s)", attempt + 1)


def run_agent(conn, session_id: str, cart_id: str, message: str, llm=None) -> dict:
    tk = ShoppingToolkit(conn, cart_id)
    tools = build_tools(tk)
    by_name = {t.name: t for t in tools}

    system = SYSTEM_PROMPT.format(categories=", ".join(catalog.list_categories(conn)))
    messages = [SystemMessage(system)]
    for m in load_history(conn, session_id, limit=HISTORY_MESSAGES + 5, include_context=True):
        if m["role"] == "user":
            messages.append(HumanMessage(m["content"]))
        elif m["role"] == "assistant":
            messages.append(AIMessage(m["content"]))
        else:
            messages.append(SystemMessage(m["content"]))
    messages.append(HumanMessage(message))

    reply, tools_used = None, []
    try:
        base = llm or build_llm()
        model = base.bind_tools(tools)
        for _ in range(settings.agent_max_steps):
            ai = _invoke(model, messages)
            messages.append(ai)
            if not ai.tool_calls:
                reply = _text(ai.content).strip()
                break
            for call in ai.tool_calls:
                tools_used.append(call["name"])
                fn = by_name.get(call["name"])
                try:
                    result = fn.invoke(call["args"]) if fn else {
                        "error": f"La tool {call['name']} no existe."}
                except Exception as e:  # argumentos inválidos, etc.
                    result = {"error": f"No se pudo ejecutar {call['name']}: {e}"}
                messages.append(ToolMessage(
                    json.dumps(result, ensure_ascii=False, default=str),
                    tool_call_id=call["id"]))
        if reply is None:
            # Se llegó al límite de pasos: pedir una respuesta final sin más tools
            messages.append(HumanMessage(
                "(Mensaje del sistema) Ya no podés usar más tools. Respondé al usuario "
                "con la información que obtuviste hasta ahora."))
            try:
                final = base.bind_tools(tools, tool_choice="none").invoke(messages)
                reply = _text(final.content).strip() or None
            except Exception:
                log.exception("No se pudo obtener la respuesta final")
        if reply is None:
            reply = ("No pude resolver tu pedido en este intento. "
                     "¿Me lo podés decir de otra forma?")
    except LLMNotConfigured as e:
        reply = f"El asistente no está configurado: {e}"
    except Exception:
        log.exception("Error del modelo")
        reply = ("El asistente no está disponible en este momento (puede ser un límite "
                 "del servicio del modelo). Probá de nuevo en unos segundos o usá el "
                 "catálogo mientras tanto.")

    reply = reply or "¿En qué más te puedo ayudar?"
    # Algunos modelos usan espacios y guiones "especiales" (no separables); se normalizan
    reply = reply.translate(_SPACES)
    # Nunca mostrar ids internos al usuario, aunque el modelo los escriba
    reply = re.sub(r"\s*\(?\bid:?\s*[A-Z]{2,}-[A-Z]{2,}-\d+\)?", "", reply)
    save_message(conn, session_id, "user", message)
    if tk.shown_products:
        listing = "; ".join(f"{i}. {p['name']} (id {p['product_id']}, USD {p['price_usd']})"
                            for i, p in enumerate(tk.shown_products[:8], 1))
        save_message(conn, session_id, "context",
                     f"Productos mostrados al usuario en este turno, en este orden: {listing}")
    save_message(conn, session_id, "assistant", reply)

    checkout = None
    if tk.checkout:
        checkout = tk.checkout
    # Tarjetas: solo los productos que el asistente nombró en la respuesta
    # (si no nombró ninguno, los que encontró)
    named = [p for p in tk.shown_products if p["name"].lower() in reply.lower()]
    return {"reply": reply, "products": (named or tk.shown_products)[:8],
            "cart_changed": tk.cart_changed, "checkout": checkout,
            "tools_used": tools_used}
