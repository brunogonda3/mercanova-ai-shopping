"""Frontend de MercaNova (Streamlit).

Toda la lógica de negocio vive en el backend: esta app solo muestra datos y
llama a la API. El carrito es el mismo para el asistente y para la tienda.
"""
import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="MercaNova", page_icon="🛒", layout="wide")

# Botones de grabar / parar más grandes y visibles
st.markdown("""
<style>
[data-testid="stAudioInput"] > div { min-height: 5rem; }
[data-testid="stAudioInput"] button {
    width: 3.5rem !important; height: 3.5rem !important;
    border-radius: 50% !important; background: #ff4b4b !important;
    color: white !important; margin-right: .5rem;
}
[data-testid="stAudioInput"] button svg {
    width: 2rem !important; height: 2rem !important;
    fill: white !important; color: white !important;
}
[data-testid="stAudioInput"] label p { font-size: 1.05rem; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


# --- Helpers de API -----------------------------------------------------------

def api(method: str, path: str, **kwargs):
    """Llama al backend. Devuelve (datos, error) sin romper la app."""
    try:
        r = requests.request(method, f"{API}{path}", timeout=120, **kwargs)
    except requests.RequestException:
        return None, "No se pudo conectar con el servidor. ¿Está levantado el backend?"
    if r.ok:
        return r.json(), None
    try:
        return None, r.json().get("message", r.text)
    except ValueError:
        return None, r.text


def money(v) -> str:
    return f"USD {v:,.2f}"


def ensure_cart() -> str:
    if "cart_id" not in st.session_state:
        data, err = api("POST", "/carts")
        if err:
            st.error(err)
            st.stop()
        st.session_state.cart_id = data["cart_id"]
    return st.session_state.cart_id


def add_to_cart(product_id: str, qty: int = 1) -> None:
    _, err = api("POST", f"/carts/{ensure_cart()}/items",
                 json={"product_id": product_id, "quantity": qty})
    if err:
        st.error(err)
    else:
        st.toast("Agregado al carrito")


# --- Pantallas ------------------------------------------------------------------

def product_card(p: dict, key: str) -> None:
    with st.container(border=True):
        st.markdown(f"**{p['name']}**")
        st.caption(f"{p['brand']} · {p['category']} · ⭐ {p['rating']} ({p['review_count']})")
        st.write(p.get("short_description", ""))
        price = money(p["current_price"])
        if p.get("discount_percent"):
            price += f"  ~~{money(p['list_price'])}~~ (-{p['discount_percent']}%)"
        st.markdown(price)
        st.caption(f"{p['stock_status']} · {p['available_qty']} disponibles")
        c1, c2 = st.columns(2)
        if c1.button("Ver detalle", key=f"det-{key}"):
            st.session_state.detail_id = p["product_id"]
        if c2.button("Agregar", key=f"add-{key}", disabled=p["available_qty"] <= 0):
            add_to_cart(p["product_id"])


def show_detail() -> None:
    pid = st.session_state.get("detail_id")
    if not pid:
        return
    p, err = api("GET", f"/products/{pid}")
    if err:
        st.error(err)
        return
    with st.expander(f"Detalle: {p['name']}", expanded=True):
        st.write(p["description"])
        c1, c2 = st.columns(2)
        c1.markdown(f"**Precio actual:** {money(p['current_price'])}")
        c1.markdown(f"**Disponibles:** {p['available_qty']} ({p['stock_status']})")
        c1.markdown(f"**Garantía:** {p['warranty_months']} meses · "
                    f"**Devolución:** {p['return_days']} días")
        c1.markdown(f"**Recomendado para:** {p['recommended_for']}")
        if p.get("not_recommended_for"):
            c1.markdown(f"**No recomendado para:** {p['not_recommended_for']}")
        c2.dataframe([{"Característica": s["attribute_name"],
                       "Valor": (f"{s['value_number']:g} {s['unit'] or ''}"
                                 if s["value_number"] is not None else s["value_text"])}
                      for s in p["specifications"]], hide_index=True)
        if st.button("Cerrar detalle"):
            st.session_state.detail_id = None
            st.rerun()


def page_catalog() -> None:
    cats, _ = api("GET", "/categories")
    c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
    q = c1.text_input("Buscar por nombre")
    cat = c2.selectbox("Categoría", ["Todas"] + (cats or []))
    max_price = c3.number_input("Precio máx. (USD)", min_value=0, value=0, step=50)
    in_stock = c4.checkbox("Solo con stock", value=True)
    params = {"limit": 60, "in_stock_only": in_stock}
    if q:
        params["q"] = q
    if cat != "Todas":
        params["category"] = cat
    if max_price:
        params["max_price"] = max_price
    items, err = api("GET", "/products", params=params)
    if err:
        st.error(err)
        return
    show_detail()
    st.caption(f"{len(items)} productos")
    cols = st.columns(3)
    for i, p in enumerate(items):
        with cols[i % 3]:
            product_card(p, f"cat-{p['product_id']}")


def page_cart() -> None:
    cart, err = api("GET", f"/carts/{ensure_cart()}")
    if err:
        st.error(err)
        return
    if not cart["items"]:
        st.info("El carrito está vacío.")
        return
    for w in cart["warnings"]:
        st.warning(w)
    for it in cart["items"]:
        c1, c2, c3, c4 = st.columns([4, 2, 2, 1])
        c1.markdown(f"**{it['name']}**  \n{money(it['unit_price'])} c/u")
        qty = c2.number_input("Cantidad", min_value=1, max_value=20, value=it["quantity"],
                              key=f"qty-{it['product_id']}")
        if qty != it["quantity"]:
            _, e = api("PATCH", f"/carts/{cart['cart_id']}/items/{it['product_id']}",
                       json={"quantity": int(qty)})
            if e:
                st.error(e)
            else:
                st.rerun()
        c3.markdown(f"Subtotal  \n**{money(it['line_total'])}**")
        if c4.button("🗑️", key=f"rm-{it['product_id']}"):
            api("DELETE", f"/carts/{cart['cart_id']}/items/{it['product_id']}")
            st.rerun()
    st.subheader(f"Total: {money(cart['total'])}")
    st.caption("Para finalizar, andá a la pestaña Checkout.")


def page_checkout() -> None:
    cart, err = api("GET", f"/carts/{ensure_cart()}")
    if err:
        st.error(err)
        return
    if not cart["items"] and "prepared" not in st.session_state:
        st.info("Agregá productos al carrito para hacer el checkout.")
        return

    if "prepared" not in st.session_state:
        with st.form("checkout"):
            name = st.text_input("Nombre")
            email = st.text_input("Email")
            method = st.radio("Entrega", ["pickup", "shipping"],
                              format_func=lambda m: {"pickup": "Retiro en tienda",
                                                     "shipping": "Envío a domicilio"}[m])
            address = st.text_input("Dirección (solo para envío)")
            st.caption("Compra ficticia: no se piden ni se usan datos de tarjeta.")
            if st.form_submit_button("Continuar"):
                data, e = api("POST", "/checkout/prepare", json={
                    "cart_id": cart["cart_id"],
                    "customer": {"name": name, "email": email,
                                 "delivery_method": method, "address": address}})
                if e:
                    st.error(e)
                else:
                    st.session_state.prepared = data
                    st.rerun()
        return

    render_confirmation("co")


def render_confirmation(key: str) -> None:
    """Resumen de la compra preparada y botón de confirmación explícita (RF-12).
    Se usa desde Checkout y desde el Asistente: confirmar siempre lo hace el usuario."""
    prep = st.session_state.prepared
    with st.container(border=True):
        st.subheader("Confirmá tu compra")
        st.table([{"Producto": i["name"], "Cantidad": i["quantity"],
                   "Subtotal": money(i["line_total"])} for i in prep["cart"]["items"]])
        st.markdown(f"**Total: {money(prep['cart']['total'])}** · {prep['delivery_label']} · "
                    f"{prep['customer']['name']} ({prep['customer']['email']})")
        c1, c2 = st.columns(2)
        if c1.button("✅ Confirmar compra", type="primary", key=f"confirm-{key}"):
            order, e = api("POST", "/checkout/confirm", json={
                "confirmation_token": prep["confirmation_token"], "confirmed": True})
            del st.session_state.prepared
            if e:
                st.error(e)
            else:
                st.session_state.last_order = order
                st.session_state.chat.append({"role": "assistant", "content": (
                    f"¡Listo! Tu compra quedó confirmada. Número de orden: "
                    f"**{order['order_id']}** por {money(order['total'])}.")})
                st.rerun()
        if c2.button("Cancelar", key=f"cancel-{key}"):
            del st.session_state.prepared
            st.rerun()


def page_orders() -> None:
    if "last_order" in st.session_state:
        o = st.session_state.pop("last_order")
        st.success(f"¡Compra confirmada! Tu número de orden es **{o['order_id']}** "
                   f"por {money(o['total'])}.")
    orders, err = api("GET", "/orders")
    if err:
        st.error(err)
        return
    if not orders:
        st.info("Todavía no hay órdenes.")
    for o in orders:
        with st.expander(f"{o['order_id']} · {money(o['total'])} · {o['created_at'][:16]}"):
            st.write(f"{o['customer_name']} ({o['customer_email']}) · {o['status']}")
            st.table([{"Producto": i["product_name"], "Cantidad": i["quantity"],
                       "Precio": money(i["unit_price"]),
                       "Subtotal": money(i["line_total"])} for i in o["items"]])


def send_to_assistant(text: str) -> None:
    st.session_state.chat.append({"role": "user", "content": text})
    with st.spinner("Pensando..."):
        data, err = api("POST", "/chat", json={
            "session_id": st.session_state.cart_id, "cart_id": ensure_cart(),
            "message": text})
    if err:
        st.session_state.chat.append({"role": "assistant", "content": f"⚠️ {err}"})
        return
    st.session_state.chat.append({"role": "assistant", "content": data["reply"],
                                  "products": data.get("products", [])})
    if data.get("checkout"):
        st.session_state.prepared = data["checkout"]


def mini_card(p: dict, key: str) -> None:
    with st.container(border=True):
        st.markdown(f"**{p['name']}**  \n{p['brand']} · ⭐ {p['rating']}")
        st.markdown(f"{money(p['price_usd'])} · {p['stock_status']} ({p['available_qty']})")
        if st.button("Agregar", key=key, disabled=p["available_qty"] <= 0):
            add_to_cart(p["product_id"])


def page_assistant() -> None:
    ensure_cart()
    if "chat" not in st.session_state:
        st.session_state.chat = []
    top1, top2 = st.columns([4, 1])
    top1.caption("Contame qué buscás: para qué lo vas a usar, presupuesto, preferencias. "
                 "Puedo recomendar, comparar, armar tu carrito y preparar la compra.")
    if top2.button("Nueva conversación"):
        api("DELETE", f"/chat/{st.session_state.cart_id}")
        st.session_state.chat = []
        st.rerun()

    for n, m in enumerate(st.session_state.chat):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            products = m.get("products") or []
            if products:
                cols = st.columns(min(len(products), 4))
                for i, p in enumerate(products[:8]):
                    with cols[i % len(cols)]:
                        mini_card(p, f"chat-{n}-{p['product_id']}")

    if "prepared" in st.session_state:
        render_confirmation("chat")

    # Micrófono: cambiar la key después de usarlo lo deja vacío para la próxima grabación
    st.session_state.setdefault("audio_key", 0)
    audio = st.audio_input("🎤 Tocá el micrófono para hablar y de nuevo para terminar",
                           key=f"audio-{st.session_state.audio_key}")
    if audio is not None:
        with st.spinner("Transcribiendo..."):
            data, err = api("POST", "/voice/transcribe",
                            files={"audio": ("audio.wav", audio.getvalue(), "audio/wav")})
        st.session_state.audio_key += 1
        if err:
            st.session_state.chat.append({"role": "assistant", "content": f"⚠️ {err}"})
        else:
            send_to_assistant(data["text"])
        st.rerun()

    text = st.chat_input("Escribí tu consulta...")
    if text:
        send_to_assistant(text)
        st.rerun()


# --- Layout -----------------------------------------------------------------------

if "chat" not in st.session_state:
    st.session_state.chat = []

st.title("🛒 MercaNova")
cart_now, _ = api("GET", f"/carts/{ensure_cart()}")
st.caption(f"Carrito: {cart_now['item_count'] if cart_now else 0} productos · "
           f"{money(cart_now['total']) if cart_now else money(0)}")

tabs = st.tabs(["💬 Asistente", "🛍️ Catálogo", "🛒 Carrito", "💳 Checkout", "📦 Órdenes"])
with tabs[0]:
    page_assistant()
with tabs[1]:
    page_catalog()
with tabs[2]:
    page_cart()
with tabs[3]:
    page_checkout()
with tabs[4]:
    page_orders()
