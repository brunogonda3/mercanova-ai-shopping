"""Frontend de MercaNova (Streamlit).

Toda la lógica de negocio vive en el backend: esta app solo muestra datos y
llama a la API. El carrito es el mismo para el asistente y para la tienda.
Los estilos están en styles.py; acá solo hay estructura y llamadas a la API.
"""
import html
import os

import requests
import streamlit as st

from styles import CSS, LOGO, category_art

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="MercaNova · Tienda de tecnología", page_icon="🛒",
                   layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)

SUGGESTIONS = [
    "Busco auriculares inalámbricos para correr, hasta USD 150",
    "Necesito una laptop para programar y viajar",
    "¿Qué monitor me recomendás para diseño?",
    "Quiero un mouse ergonómico para la oficina",
]


# --- Helpers ----------------------------------------------------------------------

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


def esc(v) -> str:
    """Escapa texto del dataset antes de meterlo en HTML."""
    return html.escape(str(v if v is not None else ""))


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
        st.session_state.flash = ("error", err)
    else:
        st.session_state.flash = ("ok", "Producto agregado al carrito")
    st.rerun()


def stock_badge(qty: int, status: str) -> str:
    cls = "out" if qty <= 0 else ("low" if qty <= 5 else "ok")
    detail = "Sin unidades" if qty <= 0 else f"{qty} disponibles"
    return f'<span class="mn-stock {cls}"><i></i>{esc(status)} · {detail}</span>'


def price_block(price: float, list_price: float | None = None,
                discount: float | None = None) -> str:
    out = f'<span class="mn-price">{money(price)}</span>'
    if discount and list_price and list_price > price:
        out += (f'<span class="mn-old">{money(list_price)}</span>'
                f'<span class="mn-off">-{discount:g}%</span>')
    return f'<div class="mn-price-row">{out}</div>'


def section_title(title: str, subtitle: str = "") -> None:
    sub = f'<p>{esc(subtitle)}</p>' if subtitle else ""
    st.markdown(f'<div class="mn-section"><h2>{esc(title)}</h2>{sub}</div>',
                unsafe_allow_html=True)


def empty_state(icon: str, title: str, text: str) -> None:
    st.markdown(f'<div class="mn-empty"><div class="mn-empty-icon">{icon}</div>'
                f'<h3>{esc(title)}</h3><p>{esc(text)}</p></div>', unsafe_allow_html=True)


# --- Catálogo -----------------------------------------------------------------------

@st.dialog("Detalle del producto", width="large")
def product_dialog(product_id: str) -> None:
    p, err = api("GET", f"/products/{product_id}")
    if err:
        st.error(err)
        return
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.markdown(f'<div class="mn-media mn-media-lg">{category_art(p["category"])}</div>',
                    unsafe_allow_html=True)
    with right:
        st.markdown(
            f'<div class="mn-eyebrow">{esc(p["category"])} · {esc(p["subcategory"])}</div>'
            f'<h3 class="mn-detail-title">{esc(p["name"])}</h3>'
            f'<div class="mn-meta">{esc(p["brand"])} · ★ {p["rating"]} '
            f'({p["review_count"]} opiniones)</div>'
            f'{price_block(p["current_price"], p["list_price"], p["discount_percent"])}'
            f'{stock_badge(p["available_qty"], p["stock_status"])}'
            f'<p class="mn-detail-desc">{esc(p["description"])}</p>',
            unsafe_allow_html=True)
        if st.button("Agregar al carrito", type="primary", use_container_width=True,
                     disabled=p["available_qty"] <= 0, key="dlg-add"):
            add_to_cart(p["product_id"])

    st.markdown(
        '<div class="mn-facts">'
        f'<div><span>Garantía</span><b>{p["warranty_months"]} meses</b></div>'
        f'<div><span>Devolución</span><b>{p["return_days"]} días</b></div>'
        f'<div><span>Recomendado para</span><b>{esc(p["recommended_for"])}</b></div>'
        + (f'<div><span>No recomendado para</span><b>{esc(p["not_recommended_for"])}</b></div>'
           if p.get("not_recommended_for") else "")
        + '</div>', unsafe_allow_html=True)

    st.markdown("**Especificaciones**")
    st.dataframe([{"Característica": s["attribute_name"],
                   "Valor": (f"{s['value_number']:g} {s['unit'] or ''}".strip()
                             if s["value_number"] is not None else s["value_text"])}
                  for s in p["specifications"]], hide_index=True, use_container_width=True)
    if p["stock_by_warehouse"]:
        st.markdown("**Stock por depósito**")
        st.dataframe([{"Depósito": w["warehouse_name"], "Ciudad": w["city"],
                       "Disponibles": w["available_qty"]} for w in p["stock_by_warehouse"]],
                     hide_index=True, use_container_width=True)


def product_card(p: dict, key: str) -> None:
    with st.container(key=f"card-{key}"):
        st.markdown(
            f'<div class="mn-media">{category_art(p["category"])}</div>'
            f'<div class="mn-eyebrow">{esc(p["category"])}</div>'
            f'<div class="mn-card-title">{esc(p["name"])}</div>'
            f'<div class="mn-meta">{esc(p["brand"])} · ★ {p["rating"]} '
            f'<span class="mn-muted">({p["review_count"]})</span></div>'
            f'<div class="mn-desc">{esc(p.get("short_description"))}</div>'
            f'{price_block(p["current_price"], p.get("list_price"), p.get("discount_percent"))}'
            f'{stock_badge(p["available_qty"], p["stock_status"])}',
            unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        if c1.button("Ver detalle", key=f"det-{key}", use_container_width=True):
            product_dialog(p["product_id"])
        if c2.button("Agregar", key=f"add-{key}", type="primary", use_container_width=True,
                     disabled=p["available_qty"] <= 0):
            add_to_cart(p["product_id"])


def page_catalog() -> None:
    section_title("Catálogo", "Explorá todos los productos disponibles en MercaNova.")
    cats, _ = api("GET", "/categories")
    with st.container(key="filters"):
        c1, c2, c3, c4, c5 = st.columns([3, 2, 2, 2, 1.4], vertical_alignment="bottom")
        q = c1.text_input("Buscar", placeholder="Nombre, marca o tipo de producto")
        cat = c2.selectbox("Categoría", ["Todas"] + (cats or []))
        sort = c3.selectbox("Ordenar por", ["rating", "price_asc", "price_desc", "name"],
                            format_func=lambda s: {"rating": "Mejor valorados",
                                                   "price_asc": "Menor precio",
                                                   "price_desc": "Mayor precio",
                                                   "name": "Nombre (A-Z)"}[s])
        max_price = c4.number_input("Precio máximo (USD)", min_value=0, value=0, step=50,
                                    help="0 = sin límite")
        in_stock = c5.toggle("Con stock", value=True)

    params = {"limit": 60, "in_stock_only": in_stock, "sort": sort}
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
    if not items:
        empty_state("🔎", "No encontramos productos",
                    "Probá con otra búsqueda o sacá algún filtro.")
        return
    st.markdown(f'<div class="mn-count">{len(items)} productos</div>', unsafe_allow_html=True)
    cols_per_row = 4
    for start in range(0, len(items), cols_per_row):
        cols = st.columns(cols_per_row, gap="medium")
        for col, p in zip(cols, items[start:start + cols_per_row]):
            with col:
                product_card(p, f"cat-{p['product_id']}")


# --- Carrito ------------------------------------------------------------------------

def page_cart() -> None:
    section_title("Tu carrito")
    cart, err = api("GET", f"/carts/{ensure_cart()}")
    if err:
        st.error(err)
        return
    if not cart["items"]:
        empty_state("🛒", "Tu carrito está vacío",
                    "Agregá productos desde el Catálogo o pedile ayuda al Asistente.")
        return
    for w in cart["warnings"]:
        st.warning(w)

    left, right = st.columns([2.2, 1], gap="large")
    with left, st.container(key="cart-list"):
        for it in cart["items"]:
            c1, c2, c3, c4 = st.columns([4, 1.6, 1.6, 1.1], vertical_alignment="center")
            c1.markdown(f'<div class="mn-line-name">{esc(it["name"])}</div>'
                        f'<div class="mn-muted">{money(it["unit_price"])} c/u · '
                        f'{it["available_qty"]} disponibles</div>', unsafe_allow_html=True)
            qty = c2.number_input("Cantidad", min_value=1, max_value=20,
                                  value=it["quantity"], key=f"qty-{it['product_id']}",
                                  label_visibility="collapsed")
            if qty != it["quantity"]:
                _, e = api("PATCH", f"/carts/{cart['cart_id']}/items/{it['product_id']}",
                           json={"quantity": int(qty)})
                if e:
                    st.session_state.flash = ("error", e)
                st.rerun()
            c3.markdown(f'<div class="mn-line-total">{money(it["line_total"])}</div>',
                        unsafe_allow_html=True)
            if c4.button("Quitar", key=f"rm-{it['product_id']}", use_container_width=True):
                api("DELETE", f"/carts/{cart['cart_id']}/items/{it['product_id']}")
                st.rerun()
    with right, st.container(key="cart-summary"):
        st.markdown(
            '<div class="mn-summary-title">Resumen</div>'
            f'<div class="mn-row"><span>Productos</span><b>{cart["item_count"]}</b></div>'
            f'<div class="mn-row"><span>Subtotal</span><b>{money(cart["total"])}</b></div>'
            '<div class="mn-row"><span>Entrega</span><b>Se elige en el checkout</b></div>'
            f'<div class="mn-row mn-total"><span>Total</span><b>{money(cart["total"])}</b></div>'
            '<p class="mn-note">Para finalizar, andá a la pestaña <b>Checkout</b>.</p>',
            unsafe_allow_html=True)


# --- Checkout -----------------------------------------------------------------------

def render_confirmation(key: str) -> None:
    """Resumen de la compra preparada y botón de confirmación explícita (RF-12).
    Se usa desde Checkout y desde el Asistente: confirmar siempre lo hace el usuario."""
    prep = st.session_state.prepared
    rows = "".join(
        f'<div class="mn-row"><span>{i["quantity"]} × {esc(i["name"])}</span>'
        f'<b>{money(i["line_total"])}</b></div>' for i in prep["cart"]["items"])
    with st.container(key=f"confirm-box-{key}"):
        st.markdown(
            '<div class="mn-summary-title">Confirmá tu compra</div>'
            f'<p class="mn-muted">Revisá los datos. La compra se registra recién cuando '
            f'toques <b>Confirmar compra</b>.</p>{rows}'
            f'<div class="mn-row"><span>Entrega</span><b>{esc(prep["delivery_label"])}</b></div>'
            f'<div class="mn-row"><span>Cliente</span><b>{esc(prep["customer"]["name"])} · '
            f'{esc(prep["customer"]["email"])}</b></div>'
            + (f'<div class="mn-row"><span>Dirección</span>'
               f'<b>{esc(prep["customer"]["address"])}</b></div>'
               if prep["customer"].get("address") else "")
            + f'<div class="mn-row mn-total"><span>Total</span>'
              f'<b>{money(prep["cart"]["total"])}</b></div>',
            unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        if c1.button("Confirmar compra", type="primary", key=f"confirm-{key}",
                     use_container_width=True):
            order, e = api("POST", "/checkout/confirm", json={
                "confirmation_token": prep["confirmation_token"], "confirmed": True})
            del st.session_state.prepared
            if e:
                st.session_state.flash = ("error", e)
            else:
                st.session_state.last_order = order
                st.session_state.chat.append({"role": "assistant", "content": (
                    f"¡Listo! Tu compra quedó confirmada. Número de orden: "
                    f"**{order['order_id']}** por {money(order['total'])}.")})
                st.session_state.flash = ("ok", f"Compra confirmada: {order['order_id']}")
            st.rerun()
        if c2.button("Cancelar", key=f"cancel-{key}", use_container_width=True):
            del st.session_state.prepared
            st.rerun()


def page_checkout() -> None:
    section_title("Checkout", "Compra ficticia: no se piden ni se usan datos de tarjeta.")
    cart, err = api("GET", f"/carts/{ensure_cart()}")
    if err:
        st.error(err)
        return
    if "prepared" in st.session_state:
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            render_confirmation("co")
        return
    if not cart["items"]:
        empty_state("💳", "No hay nada para pagar",
                    "Agregá productos al carrito para hacer el checkout.")
        return

    left, right = st.columns([1.6, 1], gap="large")
    with left, st.container(key="checkout-form"):
        st.markdown('<div class="mn-summary-title">Tus datos</div>', unsafe_allow_html=True)
        with st.form("checkout", border=False):
            c1, c2 = st.columns(2)
            name = c1.text_input("Nombre completo")
            email = c2.text_input("Email")
            method = st.radio("Forma de entrega", ["pickup", "shipping"], horizontal=True,
                              format_func=lambda m: {"pickup": "Retiro en tienda",
                                                     "shipping": "Envío a domicilio"}[m])
            address = st.text_input("Dirección", placeholder="Solo para envío a domicilio")
            submitted = st.form_submit_button("Continuar", type="primary",
                                              use_container_width=True)
        if submitted:
            data, e = api("POST", "/checkout/prepare", json={
                "cart_id": cart["cart_id"],
                "customer": {"name": name, "email": email,
                             "delivery_method": method, "address": address}})
            if e:
                st.error(e)
            else:
                st.session_state.prepared = data
                st.rerun()
    with right, st.container(key="checkout-summary"):
        rows = "".join(
            f'<div class="mn-row"><span>{i["quantity"]} × {esc(i["name"])}</span>'
            f'<b>{money(i["line_total"])}</b></div>' for i in cart["items"])
        st.markdown(f'<div class="mn-summary-title">Tu pedido</div>{rows}'
                    f'<div class="mn-row mn-total"><span>Total</span>'
                    f'<b>{money(cart["total"])}</b></div>', unsafe_allow_html=True)


# --- Órdenes ------------------------------------------------------------------------

def page_orders() -> None:
    section_title("Mis órdenes", "Historial de compras confirmadas.")
    if "last_order" in st.session_state:
        o = st.session_state.pop("last_order")
        st.markdown(f'<div class="mn-success"><b>¡Compra confirmada!</b> Tu número de orden '
                    f'es <code>{esc(o["order_id"])}</code> por {money(o["total"])}.</div>',
                    unsafe_allow_html=True)
    orders, err = api("GET", "/orders")
    if err:
        st.error(err)
        return
    if not orders:
        empty_state("📦", "Todavía no hay órdenes", "Cuando confirmes una compra va a aparecer acá.")
        return
    for o in orders:
        with st.container(key=f"order-{o['order_id']}"):
            st.markdown(
                '<div class="mn-order-head">'
                f'<div><div class="mn-order-id">{esc(o["order_id"])}</div>'
                f'<div class="mn-muted">{esc(o["created_at"][:16].replace("T", " "))} · '
                f'{esc(o["customer_name"])} ({esc(o["customer_email"])})</div></div>'
                f'<div class="mn-order-right"><span class="mn-pill">{esc(o["status"])}</span>'
                f'<b>{money(o["total"])}</b></div></div>', unsafe_allow_html=True)
            with st.expander(f"Ver {len(o['items'])} producto(s)"):
                st.dataframe([{"Producto": i["product_name"], "Cantidad": i["quantity"],
                               "Precio": money(i["unit_price"]),
                               "Subtotal": money(i["line_total"])} for i in o["items"]],
                             hide_index=True, use_container_width=True)


# --- Asistente ----------------------------------------------------------------------

def send_to_assistant(text: str) -> None:
    st.session_state.chat.append({"role": "user", "content": text})
    with st.spinner("El asistente está pensando..."):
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
    with st.container(key=f"mini-{key}"):
        st.markdown(
            f'<div class="mn-eyebrow">{esc(p["category"])}</div>'
            f'<div class="mn-card-title">{esc(p["name"])}</div>'
            f'<div class="mn-meta">{esc(p["brand"])} · ★ {p["rating"]}</div>'
            f'{price_block(p["price_usd"], p.get("list_price_usd"), p.get("discount_percent"))}'
            f'{stock_badge(p["available_qty"], p["stock_status"])}',
            unsafe_allow_html=True)
        if st.button("Agregar al carrito", key=key, type="primary", use_container_width=True,
                     disabled=p["available_qty"] <= 0):
            add_to_cart(p["product_id"])


def page_assistant() -> None:
    ensure_cart()
    chat = st.session_state.chat

    if not chat:
        st.markdown(
            '<div class="mn-hero"><div class="mn-hero-badge">Asistente de compras con IA</div>'
            '<h1>¿Qué estás buscando hoy?</h1>'
            '<p>Contame para qué lo vas a usar y cuánto querés gastar. Te recomiendo '
            'productos, los comparo, armo tu carrito y preparo la compra. '
            'Podés escribir o hablar.</p></div>', unsafe_allow_html=True)
        cols = st.columns(len(SUGGESTIONS), gap="small")
        for i, (col, s) in enumerate(zip(cols, SUGGESTIONS)):
            if col.button(s, key=f"sug-{i}", use_container_width=True):
                send_to_assistant(s)
                st.rerun()
    else:
        top = st.columns([5, 1.2])
        top[0].markdown('<div class="mn-chat-title">Asistente MercaNova</div>',
                        unsafe_allow_html=True)
        if top[1].button("Nueva conversación", use_container_width=True):
            api("DELETE", f"/chat/{st.session_state.cart_id}")
            st.session_state.chat = []
            st.rerun()

    for n, m in enumerate(chat):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            products = (m.get("products") or [])[:8]
            if products:
                per_row = min(len(products), 4)
                for start in range(0, len(products), per_row):
                    cols = st.columns(per_row, gap="small")
                    for col, p in zip(cols, products[start:start + per_row]):
                        with col:
                            mini_card(p, f"chat-{n}-{p['product_id']}")

    if "prepared" in st.session_state:
        render_confirmation("chat")

    with st.container(key="composer"):
        # Cambiar la key después de usarlo deja el micrófono vacío para la próxima vez
        st.session_state.setdefault("audio_key", 0)
        audio = st.audio_input("Tocá el micrófono para hablar y de nuevo para terminar",
                               key=f"audio-{st.session_state.audio_key}")
        if audio is not None:
            with st.spinner("Transcribiendo audio..."):
                data, err = api("POST", "/voice/transcribe",
                                files={"audio": ("audio.wav", audio.getvalue(), "audio/wav")})
            st.session_state.audio_key += 1
            if err:
                st.session_state.chat.append({"role": "assistant", "content": f"⚠️ {err}"})
            else:
                send_to_assistant(data["text"])
            st.rerun()

        text = st.chat_input("Escribí tu consulta…")
        if text:
            send_to_assistant(text)
            st.rerun()


# --- Layout ---------------------------------------------------------------------------

if "chat" not in st.session_state:
    st.session_state.chat = []

flash = st.session_state.pop("flash", None)
if flash:
    kind, msg = flash
    st.toast(msg, icon="✅" if kind == "ok" else "⚠️")

cart_now, _ = api("GET", f"/carts/{ensure_cart()}")
count = cart_now["item_count"] if cart_now else 0
total = cart_now["total"] if cart_now else 0
st.markdown(
    '<div class="mn-header">'
    f'<div class="mn-brand">{LOGO}'
    '<div><div class="mn-name">Merca<span>Nova</span></div>'
    '<div class="mn-tag">Tecnología · Asistente de compras con IA</div></div></div>'
    f'<div class="mn-cart-pill"><span class="mn-cart-count">{count}</span>'
    f'<span>{"producto" if count == 1 else "productos"} · <b>{money(total)}</b></span></div>'
    '</div>', unsafe_allow_html=True)

# Etiquetas fijas: si cambian, Streamlit vuelve a la primera pestaña
tabs = st.tabs(["Asistente", "Catálogo", "Carrito", "Checkout", "Mis órdenes"])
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

st.markdown('<div class="mn-footer">MercaNova · Prototipo académico — '
            'Universidad ORT Uruguay · Las compras son ficticias.</div>',
            unsafe_allow_html=True)
