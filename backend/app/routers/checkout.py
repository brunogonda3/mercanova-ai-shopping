from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.deps import get_conn
from app.services import orders

router = APIRouter(tags=["checkout y órdenes"])


class Customer(BaseModel):
    name: str
    email: str
    delivery_method: str  # "pickup" | "shipping"
    address: str | None = None


class PrepareRequest(BaseModel):
    cart_id: str
    customer: Customer


class ConfirmRequest(BaseModel):
    confirmation_token: str
    confirmed: bool


@router.post("/checkout/prepare")
def prepare(body: PrepareRequest, conn=Depends(get_conn)):
    """Paso 1: valida y devuelve el resumen. No registra la compra."""
    return orders.prepare_checkout(conn, body.cart_id, body.customer.model_dump())


@router.post("/checkout/confirm")
def confirm(body: ConfirmRequest, conn=Depends(get_conn)):
    """Paso 2: registra la compra solo con confirmación explícita del usuario."""
    return orders.confirm_checkout(conn, body.confirmation_token, body.confirmed)


@router.get("/orders")
def list_orders(email: str | None = None, conn=Depends(get_conn)):
    return orders.list_orders(conn, email=email)


@router.get("/orders/{order_id}")
def get_order(order_id: str, conn=Depends(get_conn)):
    return orders.get_order(conn, order_id)
