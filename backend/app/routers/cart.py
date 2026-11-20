from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.deps import get_conn
from app.services import cart as cart_svc

router = APIRouter(prefix="/carts", tags=["carrito"])


class AddItem(BaseModel):
    product_id: str
    quantity: int = Field(1, ge=1)


class SetQuantity(BaseModel):
    quantity: int = Field(ge=0)


@router.post("")
def create_cart(conn=Depends(get_conn)):
    return {"cart_id": cart_svc.create_cart(conn)}


@router.get("/{cart_id}")
def get_cart(cart_id: str, conn=Depends(get_conn)):
    return cart_svc.get_cart(conn, cart_id)


@router.post("/{cart_id}/items")
def add_item(cart_id: str, body: AddItem, conn=Depends(get_conn)):
    return cart_svc.add_item(conn, cart_id, body.product_id, body.quantity)


@router.patch("/{cart_id}/items/{product_id}")
def set_quantity(cart_id: str, product_id: str, body: SetQuantity, conn=Depends(get_conn)):
    return cart_svc.set_quantity(conn, cart_id, product_id, body.quantity)


@router.delete("/{cart_id}/items/{product_id}")
def remove_item(cart_id: str, product_id: str, conn=Depends(get_conn)):
    return cart_svc.remove_item(conn, cart_id, product_id)
