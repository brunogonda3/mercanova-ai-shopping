# MercaNova AI Shopping

Prototipo de e-commerce con asistente de IA para MercaNova (obligatorio de Sistemas de Soporte de Decisión, Universidad ORT Uruguay).

## Cómo levantarlo

Requisitos: **Docker Desktop** (con al menos 8 GB de memoria asignados si se usa Ollama).

```bash
git clone https://github.com/brunogonda3/mercanova-ai-shopping
cd mercanova-ai-shopping
cp .env.example .env          # en Windows: copy .env.example .env

# Solo la primera vez, si se usa Ollama: descarga el modelo (~4,7 GB)
docker compose --profile ollama run --rm ollama-pull

docker compose up --build
```

- Aplicación: http://localhost:8501
- API y documentación interactiva: http://localhost:8000/docs

La base de datos se crea sola al iniciar el backend, importando `data/MercaNova_dataset.xlsx`, y queda guardada en un volumen de Docker (las órdenes y el stock persisten entre reinicios).

Para empezar de cero (borra órdenes y restablece el stock): `docker compose down -v`.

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
