# AGENTS.md — Reglas del proyecto MercaNova AI Shopping

Instrucciones para cualquier coding agent (Claude Code, Codex, Cursor…) que trabaje en este repositorio.

## Qué es el proyecto
Prototipo de e-commerce con asistente de IA (obligatorio de Sistemas de Soporte de Decisión, ORT).
- `backend/`: API FastAPI + SQLite. Lógica de negocio en `app/services/`, asistente en `app/assistant/`.
- `frontend/`: app Streamlit que solo consume la API.
- `data/`: dataset de la cátedra (Excel). La base SQLite se genera al iniciar.

## Reglas de arquitectura
1. **Una sola fuente de verdad.** Precio, stock, carrito y órdenes se leen y escriben solo a través de `app/services/`. Ni el frontend ni el asistente calculan precios o stock por su cuenta.
2. **El modelo no inventa datos.** Todo dato de producto, precio o disponibilidad que el asistente mencione debe venir de una tool que lea la base.
3. **Acciones sensibles controladas.** El asistente puede preparar un checkout, pero **nunca** confirmar una compra. La confirmación llega solo desde el frontend con `confirmed=true`.
4. **Estado consistente.** Toda operación que modifique varias tablas usa `db.transaction()`.
5. **Errores de negocio** se lanzan con las clases de `app/errors.py`; la API los traduce a JSON `{error, message}`.
6. **Secretos** solo por variables de entorno (`.env`, documentado en `.env.example`). Nunca versionar `.env`.

## Convenciones
- Python 3.11, código y nombres en inglés; mensajes al usuario y comentarios en español.
- Funciones de servicio reciben `conn` como primer parámetro (facilita los tests con bases temporales).
- Cada cambio de lógica de negocio va con su test en `backend/tests/`.

## Cómo validar un cambio
- Correr la skill `run-tests` (todos los tests deben pasar).
- Revisar el cambio con la skill `code-review` antes de hacer commit.
