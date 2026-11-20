from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.assistant import agent
from app.deps import get_conn

router = APIRouter(tags=["asistente"])


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    cart_id: str
    message: str = Field(min_length=1, max_length=1000)


@router.post("/chat")
def chat(body: ChatRequest, conn=Depends(get_conn)):
    """Envía un mensaje al asistente. Devuelve la respuesta, los productos mostrados,
    si cambió el carrito y, si se preparó una compra, el resumen para confirmar."""
    return agent.run_agent(conn, body.session_id, body.cart_id, body.message.strip())


@router.get("/chat/{session_id}")
def history(session_id: str, conn=Depends(get_conn)):
    return agent.load_history(conn, session_id, limit=100)


@router.delete("/chat/{session_id}")
def reset(session_id: str, conn=Depends(get_conn)):
    agent.clear_history(conn, session_id)
    return {"ok": True}
