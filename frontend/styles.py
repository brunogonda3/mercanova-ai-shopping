"""Estilos visuales de MercaNova: CSS y las ilustraciones de cada categoría.

No hay lógica de negocio acá. Los bloques se identifican por la `key` que se
le da a cada st.container (Streamlit agrega la clase `st-key-<key>`).
"""

_ICONS = {
    "Laptops": '<rect x="10" y="12" width="28" height="18" rx="2"/><path d="M6 34h36l-3 4H9z"/>',
    "Monitors": '<rect x="7" y="9" width="34" height="23" rx="2"/><path d="M24 32v6M16 38h16"/>',
    "Headphones": '<path d="M11 29v-5a13 13 0 0 1 26 0v5"/><rect x="8" y="27" width="7" height="12" rx="2"/>'
                  '<rect x="33" y="27" width="7" height="12" rx="2"/>',
    "Keyboards": '<rect x="5" y="15" width="38" height="19" rx="3"/>'
                 '<path d="M11 21h3M17 21h3M23 21h3M29 21h3M35 21h2M11 27h3M16 28h16M35 27h2"/>',
    "Mice": '<rect x="15" y="7" width="18" height="32" rx="9"/><path d="M24 7v10"/>',
    "Printers": '<path d="M14 18V8h20v10"/><rect x="7" y="18" width="34" height="14" rx="2"/>'
                '<path d="M14 28h20v12H14z"/>',
    "Routers": '<rect x="7" y="26" width="34" height="12" rx="3"/><path d="M15 26l-4-13M33 26l4-13"/>'
               '<circle cx="14" cy="32" r="1.5"/><circle cx="20" cy="32" r="1.5"/>',
    "Speakers": '<rect x="13" y="5" width="22" height="38" rx="4"/><circle cx="24" cy="28" r="7"/>'
                '<circle cx="24" cy="14" r="2.5"/>',
    "Tablets": '<rect x="11" y="5" width="26" height="38" rx="4"/><path d="M21 38h6"/>',
    "Webcams": '<circle cx="24" cy="20" r="11"/><circle cx="24" cy="20" r="4"/>'
               '<path d="M24 31v7M16 41h16"/>',
    "External Storage": '<rect x="12" y="7" width="24" height="34" rx="4"/><path d="M18 33h12"/>'
                        '<circle cx="24" cy="18" r="4"/>',
    "Docking Stations": '<rect x="5" y="17" width="38" height="14" rx="3"/>'
                        '<path d="M11 24h5M20 24h5M29 24h3M36 24h2"/>',
}

# (fondo claro, fondo medio, color del ícono)
_PALETTES = [
    ("#EEF2FF", "#E0E7FF", "#4F46E5"), ("#ECFEFF", "#CFFAFE", "#0E7490"),
    ("#FDF2F8", "#FCE7F3", "#BE185D"), ("#F0FDF4", "#DCFCE7", "#15803D"),
    ("#FFF7ED", "#FFEDD5", "#C2410C"), ("#F5F3FF", "#EDE9FE", "#6D28D9"),
]


# Logo: bolsa de compras con un destello (la "nova") en el centro
LOGO = """<svg class="mn-logo" viewBox="0 0 48 48" aria-label="MercaNova">
<defs><linearGradient id="mnG" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#818CF8"/><stop offset="1" stop-color="#4338CA"/></linearGradient></defs>
<rect width="48" height="48" rx="13" fill="url(#mnG)"/>
<path d="M14 18h20l-1.6 17.2a3 3 0 0 1-3 2.8H18.6a3 3 0 0 1-3-2.8z" fill="none" stroke="#fff"
 stroke-width="2.4" stroke-linejoin="round"/>
<path d="M19 18v-2.5a5 5 0 0 1 10 0V18" fill="none" stroke="#fff" stroke-width="2.4"
 stroke-linecap="round"/>
<path d="M24 22.5l1.5 3.6 3.6 1.5-3.6 1.5-1.5 3.6-1.5-3.6-3.6-1.5 3.6-1.5z" fill="#FDE68A"/>
</svg>"""


def category_art(category: str) -> str:
    names = sorted(_ICONS)
    idx = names.index(category) if category in names else 0
    light, mid, ink = _PALETTES[idx % len(_PALETTES)]
    icon = _ICONS.get(category, '<rect x="10" y="10" width="28" height="28" rx="4"/>')
    return (f'<div class="mn-art" style="background:linear-gradient(135deg,{light},{mid});'
            f'color:{ink}"><svg viewBox="0 0 48 48" fill="none" stroke="currentColor" '
            f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">{icon}</svg></div>')


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --mn-primary: #4F46E5;
  --mn-primary-dark: #4338CA;
  --mn-primary-soft: #EEF2FF;
  --mn-bg: #F6F7FB;
  --mn-card: #FFFFFF;
  --mn-text: #0F172A;
  --mn-muted: #64748B;
  --mn-border: #E5E7EB;
  --mn-ok: #15803D;
  --mn-low: #B45309;
  --mn-out: #B91C1C;
  --mn-radius: 16px;
  --mn-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.06);
}

/* --- Base ------------------------------------------------------------------- */
html, body, [class*="css"], .stApp, button, input, textarea, select {
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}
.stApp { background: var(--mn-bg); color: var(--mn-text); overflow-x: hidden; }
[data-testid="stColumn"], [data-testid="column"] { min-width: 0; }
header[data-testid="stHeader"], #MainMenu, footer,
[data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
  display: none !important;
}
.block-container, [data-testid="stMainBlockContainer"] {
  max-width: 1240px !important; padding: 1.6rem 2rem 3rem !important; margin: 0 auto;
}

/* --- Header ----------------------------------------------------------------- */
.mn-header {
  display: flex; align-items: center; justify-content: space-between;
  background: var(--mn-card); border: 1px solid var(--mn-border);
  border-radius: var(--mn-radius); padding: 14px 22px; box-shadow: var(--mn-shadow);
  margin-bottom: 10px;
}
.mn-brand { display: flex; align-items: center; gap: 12px; }
.mn-brand { gap: 14px !important; }
.mn-logo { width: 48px; height: 48px; flex: none; filter: drop-shadow(0 6px 12px rgba(79,70,229,.35)); }
.mn-name { font-weight: 800; font-size: 26px; letter-spacing: -.035em; line-height: 1; color: var(--mn-text); }
.mn-name span {
  background: linear-gradient(90deg, #6366F1, #4338CA); -webkit-background-clip: text;
  background-clip: text; color: transparent;
}
.mn-tag { color: var(--mn-muted); font-size: 11.5px; font-weight: 600; letter-spacing: .08em;
          text-transform: uppercase; margin-top: 5px; }
.mn-cart-pill {
  display: flex; align-items: center; gap: 10px; background: var(--mn-primary-soft);
  color: var(--mn-primary-dark); border-radius: 999px; padding: 8px 16px 8px 8px;
  font-size: 14px;
}
.mn-cart-count {
  min-width: 28px; height: 28px; border-radius: 999px; background: var(--mn-primary);
  color: #fff; display: grid; place-items: center; font-weight: 700; font-size: 13px;
}

/* --- Tabs ------------------------------------------------------------------- */
/* Selectores sin prefijo: la estructura interna de las pestañas cambia entre versiones */
[role="tablist"] {
  gap: 6px !important; background: var(--mn-card) !important;
  border: 1px solid var(--mn-border) !important; border-radius: 14px !important;
  padding: 6px !important; width: fit-content !important; max-width: 100%;
  margin: 8px auto 22px !important; box-shadow: var(--mn-shadow);
}
[role="tablist"] [role="tab"] {
  height: 42px !important; padding: 0 22px !important; margin: 0 !important;
  border-radius: 10px !important; background: transparent !important;
  color: var(--mn-muted) !important; border: none !important; box-shadow: none !important;
}
[role="tablist"] [role="tab"] p { font-size: 15px !important; font-weight: 600 !important;
                                  color: inherit !important; }
[role="tablist"] [role="tab"]:hover { background: #F1F5F9 !important; color: var(--mn-text) !important; }
[role="tablist"] [role="tab"][aria-selected="true"] {
  background: var(--mn-primary) !important; color: #fff !important;
  box-shadow: 0 4px 12px rgba(79,70,229,.3) !important;
}
[role="tablist"] [role="tab"][aria-selected="true"] p { color: #fff !important; }
/* La línea que subraya la pestaña activa */
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"],
[data-testid="stTabsHighlight"] { display: none !important; }
[role="tablist"] [role="tab"]::after, [role="tablist"] [role="tab"]::before { display: none !important; }

/* Sin íconos de enlace al lado de los títulos */
[data-testid="stHeaderActionElements"], .mn-hero a, .mn-section a, h1 a, h2 a, h3 a { display: none !important; }

/* --- Tipografía y secciones -------------------------------------------------- */
.mn-section { margin: 4px 0 16px; }
.mn-section h2 { font-size: 26px; font-weight: 800; letter-spacing: -.02em; margin: 0; padding: 0; }
.mn-section p { color: var(--mn-muted); margin: 4px 0 0; }
.mn-muted { color: var(--mn-muted); font-size: 13px; }
.mn-count { color: var(--mn-muted); font-size: 14px; margin: 4px 0 10px; }
.mn-eyebrow {
  text-transform: uppercase; letter-spacing: .06em; font-size: 11px; font-weight: 700;
  color: var(--mn-primary);
}

/* --- Tarjetas (contenedores con key) ----------------------------------------- */
[class*="st-key-card-"], [class*="st-key-mini-"], .st-key-filters, .st-key-cart-list,
.st-key-cart-summary, .st-key-checkout-form, .st-key-checkout-summary,
[class*="st-key-confirm-box-"], [class*="st-key-order-"] {
  background: var(--mn-card); border: 1px solid var(--mn-border);
  border-radius: var(--mn-radius); box-shadow: var(--mn-shadow); padding: 18px;
}
[class*="st-key-card-"] { padding: 14px; transition: transform .15s ease, box-shadow .15s ease; }
[class*="st-key-card-"]:hover { transform: translateY(-3px); box-shadow: 0 10px 28px rgba(15,23,42,.10); }
[class*="st-key-mini-"] { padding: 14px; }
.st-key-filters { padding: 14px 18px 4px; margin-bottom: 8px; }
[class*="st-key-confirm-box-"] { border: 2px solid var(--mn-primary); margin: 10px 0 18px; }
[class*="st-key-order-"] { padding: 16px 20px 8px; margin-bottom: 4px; overflow: hidden;
                           width: 100% !important; box-sizing: border-box; }
.mn-header, [class*="st-key-"] { box-sizing: border-box; max-width: 100%; }

.mn-media .mn-art { height: 150px; border-radius: 12px; display: grid; place-items: center; margin-bottom: 12px; }
.mn-media .mn-art svg { width: 64px; height: 64px; }
.mn-media-lg .mn-art { height: 260px; }
.mn-media-lg .mn-art svg { width: 110px; height: 110px; }

.mn-card-title {
  font-weight: 700; font-size: 16px; line-height: 1.3; margin: 4px 0 2px;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  min-height: 2.6em;
}
[class*="st-key-mini-"] .mn-card-title { min-height: 0; }
.mn-meta { color: var(--mn-muted); font-size: 13px; }
.mn-desc {
  color: #475569; font-size: 13px; line-height: 1.45; margin: 8px 0;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  min-height: 2.9em;
}
.mn-price-row { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; margin: 8px 0 6px; }
.mn-price { font-size: 20px; font-weight: 800; letter-spacing: -.02em; }
.mn-old { color: var(--mn-muted); text-decoration: line-through; font-size: 13px; }
.mn-off { background: #FEF2F2; color: var(--mn-out); font-weight: 700; font-size: 12px;
          border-radius: 6px; padding: 2px 6px; }
.mn-stock { display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px;
            font-weight: 600; margin-bottom: 10px; }
.mn-stock i { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.mn-stock.ok { color: var(--mn-ok); } .mn-stock.ok i { background: var(--mn-ok); }
.mn-stock.low { color: var(--mn-low); } .mn-stock.low i { background: #F59E0B; }
.mn-stock.out { color: var(--mn-out); } .mn-stock.out i { background: #EF4444; }

/* --- Detalle ----------------------------------------------------------------- */
.mn-detail-title { font-size: 26px; font-weight: 800; letter-spacing: -.02em; margin: 4px 0; padding: 0; }
.mn-detail-desc { color: #334155; line-height: 1.6; margin-top: 10px; }
.mn-facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 10px; margin: 16px 0; }
.mn-facts div { background: #F8FAFC; border: 1px solid var(--mn-border); border-radius: 12px;
                padding: 10px 14px; display: flex; flex-direction: column; gap: 2px; }
.mn-facts span { color: var(--mn-muted); font-size: 12px; }
.mn-facts b { font-size: 14px; font-weight: 600; }

/* --- Carrito / resúmenes ------------------------------------------------------ */
.mn-line-name { font-weight: 600; }
.mn-line-total { font-weight: 700; text-align: right; }
.st-key-cart-list [data-testid="stHorizontalBlock"] {
  border-bottom: 1px solid #F1F5F9; padding: 8px 0;
}
.st-key-cart-list [data-testid="stHorizontalBlock"]:last-child { border-bottom: none; }
.mn-summary-title { font-weight: 800; font-size: 18px; margin-bottom: 10px; }
.mn-row { display: flex; justify-content: space-between; gap: 16px; padding: 8px 0;
          border-bottom: 1px dashed var(--mn-border); font-size: 14px; }
.mn-row span { color: #475569; }
.mn-row b { font-weight: 600; text-align: right; }
.mn-total { border-bottom: none; font-size: 18px; padding-top: 12px; }
.mn-total span { color: var(--mn-text); font-weight: 700; }
.mn-total b { font-weight: 800; }
.mn-note { color: var(--mn-muted); font-size: 13px; margin: 10px 0 0; }
.mn-success { background: #F0FDF4; border: 1px solid #BBF7D0; color: #14532D;
              border-radius: 12px; padding: 14px 18px; margin-bottom: 14px; }

/* --- Órdenes ------------------------------------------------------------------ */
.mn-order-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.mn-order-id { font-weight: 800; font-family: ui-monospace, monospace; font-size: 15px; }
.mn-order-right { display: flex; align-items: center; gap: 14px; font-size: 17px; }
.mn-pill { background: #DCFCE7; color: var(--mn-ok); font-size: 12px; font-weight: 700;
           padding: 4px 10px; border-radius: 999px; }

/* --- Vacíos ------------------------------------------------------------------- */
.mn-empty { text-align: center; padding: 56px 20px; background: var(--mn-card);
            border: 1px dashed #CBD5E1; border-radius: var(--mn-radius); }
.mn-empty-icon { font-size: 40px; }
.mn-empty h3 { margin: 8px 0 4px; padding: 0; font-weight: 700; }
.mn-empty p { color: var(--mn-muted); margin: 0; }

/* --- Asistente ---------------------------------------------------------------- */
.mn-hero { text-align: center; max-width: 720px; margin: 28px auto 22px; }
.mn-hero-badge { display: inline-block; background: var(--mn-primary-soft); color: var(--mn-primary-dark);
                 font-weight: 700; font-size: 13px; border-radius: 999px; padding: 6px 14px; }
.mn-hero h1 { font-size: 40px; font-weight: 800; letter-spacing: -.03em; margin: 14px 0 8px; padding: 0; }
.mn-hero p { color: var(--mn-muted); font-size: 17px; line-height: 1.6; margin: 0; }
[class*="st-key-sug-"] button p {
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
  line-height: 1.4; text-align: left;
}
[class*="st-key-sug-"] button {
  min-height: 74px; height: 100%; white-space: normal; text-align: left; background: var(--mn-card);
  padding: 12px 16px !important; justify-content: flex-start;
  border: 1px solid var(--mn-border); border-radius: 14px; box-shadow: var(--mn-shadow);
}
[class*="st-key-sug-"] button:hover { border-color: var(--mn-primary); color: var(--mn-primary); }
.mn-chat-title { font-weight: 800; font-size: 20px; padding-top: 4px; }

[data-testid="stChatMessage"] {
  background: var(--mn-card); border: 1px solid var(--mn-border); border-radius: var(--mn-radius);
  padding: 14px 18px; margin-bottom: 10px; box-shadow: var(--mn-shadow);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
  background: var(--mn-primary-soft); border-color: #C7D2FE;
  width: 85% !important; max-width: 85% !important; margin-left: auto !important;
  box-sizing: border-box;
}
[data-testid="stChatMessage"] table { font-size: 14px; }

.st-key-composer {
  position: sticky; bottom: 0; z-index: 5; background: var(--mn-card);
  border: 1px solid var(--mn-border); border-radius: var(--mn-radius);
  box-shadow: 0 -4px 24px rgba(15,23,42,.08); padding: 14px 18px; margin-top: 12px;
}
[data-testid="stAudioInput"] label p { font-size: 14px; font-weight: 600; color: var(--mn-muted); }
[data-testid="stAudioInput"] > div { min-height: 4.4rem; border-radius: 14px; }
[data-testid="stAudioInput"] button {
  width: 3.2rem !important; height: 3.2rem !important; min-width: 3.2rem !important;
  border-radius: 50% !important; background: var(--mn-primary) !important;
  color: #fff !important; margin-right: .5rem; box-shadow: 0 6px 14px rgba(79,70,229,.35);
}
[data-testid="stAudioInput"] button svg { width: 1.6rem !important; height: 1.6rem !important;
                                          fill: #fff !important; color: #fff !important; }
[data-testid="stChatInput"] { border-radius: 14px; }

/* --- Botones e inputs ---------------------------------------------------------- */
.stButton button, .stFormSubmitButton button {
  border-radius: 10px; font-weight: 600; min-height: 40px; transition: all .15s ease;
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"],
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--mn-primary); border-color: var(--mn-primary);
}
.stButton button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {
  background: var(--mn-primary-dark); border-color: var(--mn-primary-dark);
}
[data-baseweb="input"], [data-baseweb="select"] > div, .stNumberInput > div > div {
  border-radius: 10px !important;
}
[data-testid="stExpander"] details { border-radius: 12px; border-color: var(--mn-border); }
[data-testid="stDialog"] [role="dialog"] { border-radius: 20px; }

/* --- Footer -------------------------------------------------------------------- */
.mn-footer { text-align: center; color: #94A3B8; font-size: 13px; margin-top: 40px; }

/* --- Pantallas chicas ------------------------------------------------------------ */
@media (max-width: 900px) {
  .block-container, [data-testid="stMainBlockContainer"] { padding: 1rem !important; }
  .mn-header { flex-direction: column; align-items: flex-start; gap: 10px; }
  .mn-hero h1 { font-size: 30px; }
  .stTabs [data-baseweb="tab-list"] { width: 100%; overflow-x: auto; }
}
</style>
"""
