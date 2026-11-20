# MercaNova AI Shopping

Prototipo de e-commerce con asistente de IA para MercaNova (obligatorio de Sistemas de Soporte de Decisión, Universidad ORT Uruguay).

## Cómo levantarlo

Requisitos: **Docker Desktop**. Por defecto el asistente usa **Groq** (plan gratuito): crear una clave en https://console.groq.com/keys y ponerla en `GROQ_API_KEY` del `.env`.

```bash
git clone https://github.com/brunogonda3/mercanova-ai-shopping
cd mercanova-ai-shopping
cp .env.example .env          # en Windows: copy .env.example .env

docker compose up --build
```

### Alternativa local con Ollama (requiere ~8 GB de RAM libres)

En `.env` poner `LLM_PROVIDER=ollama` y `LLM_MODEL=qwen2.5:7b`, y luego:

```bash
docker compose --profile ollama run --rm ollama-pull   # solo la primera vez (~4,7 GB)
docker compose --profile ollama up --build
```

- Aplicación: http://localhost:8501
- API y documentación interactiva: http://localhost:8000/docs

La base de datos se crea sola al iniciar el backend, importando `data/MercaNova_dataset.xlsx`, y queda guardada en un volumen de Docker (las órdenes y el stock persisten entre reinicios).

Para empezar de cero (borra órdenes y restablece el stock): `docker compose down -v`.

## Qué incluye

- **Tienda:** catálogo con filtros, detalle de producto, carrito, checkout en dos pasos y historial de órdenes.
- **Asistente (pestaña Asistente):** busca productos en lenguaje natural (embeddings + FAISS), recomienda y explica, compara, consulta precio y stock reales, maneja el carrito y prepara la compra. Acepta texto o voz (faster-whisper).
- **Seguridad del checkout:** el asistente puede preparar la compra pero nunca confirmarla; la confirmación es siempre un clic del usuario.

Si el asistente responde que no está disponible, revisar `GROQ_API_KEY` en `.env` y ver el error con `docker compose logs backend --tail 40`.

## Tests

```bash
docker compose run --rm backend pytest -q
```

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `backend/app/services` | Lógica de negocio: catálogo, carrito, checkout y órdenes |
| `backend/app/assistant` | Asistente: tools, prompt y bucle del agente |
| `backend/app/routers` | Endpoints de la API |
| `backend/tests` | Tests (pytest) |
| `frontend` | Interfaz en Streamlit |
| `AGENTS.md`, `.claude/skills` | Reglas y skills para el coding agent |
