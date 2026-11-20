"""API de MercaNova (FastAPI).

Expone el catálogo, el carrito, el checkout, las órdenes, el asistente y la
transcripción de voz. Al arrancar crea la base y, si está vacía, importa el
dataset de la cátedra.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.db import connect
from app.errors import DomainError
from app.routers import cart, checkout, products
from scripts.import_dataset import import_dataset


@asynccontextmanager
async def lifespan(_: FastAPI):
    conn = connect()
    import_dataset(settings.dataset_path, conn)
    conn.close()
    yield


app = FastAPI(title="MercaNova AI Shopping API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError):
    return JSONResponse(status_code=exc.http_status,
                        content={"error": exc.code, "message": exc.message})


@app.exception_handler(Exception)
async def unexpected_error_handler(_: Request, exc: Exception):
    # Nunca exponer trazas internas: mensaje claro y estado sin tocar.
    return JSONResponse(status_code=500, content={
        "error": "internal_error",
        "message": "Ocurrió un error inesperado. Probá de nuevo en unos segundos."})


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(products.router)
app.include_router(cart.router)
app.include_router(checkout.router)

# El asistente y la voz se registran solo si sus dependencias están instaladas,
# así el resto de la tienda funciona aunque falte alguna librería de IA.
try:
    from app.routers import chat  # noqa: E402

    app.include_router(chat.router)
except ImportError:  # pragma: no cover
    logging.getLogger(__name__).warning("Asistente deshabilitado: falta langchain")

from app.routers import voice  # noqa: E402  (faster-whisper se importa al usarlo)

app.include_router(voice.router)
