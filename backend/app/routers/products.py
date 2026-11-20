from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.deps import get_conn
from app.services import catalog

router = APIRouter(tags=["catálogo"])


@router.get("/products")
def list_products(category: str | None = None, brand: str | None = None,
                  min_price: float | None = None, max_price: float | None = None,
                  in_stock_only: bool = False, q: str | None = None,
                  sort: str = "rating", limit: int = Query(50, le=400),
                  offset: int = 0, conn=Depends(get_conn)):
    return catalog.list_products(conn, category=category, brand=brand, min_price=min_price,
                                 max_price=max_price, in_stock_only=in_stock_only, text=q,
                                 sort=sort, limit=limit, offset=offset)


@router.get("/categories")
def categories(conn=Depends(get_conn)):
    return catalog.list_categories(conn)


@router.get("/brands")
def brands(conn=Depends(get_conn)):
    return catalog.list_brands(conn)


@router.get("/products/{product_id}")
def product_detail(product_id: str, conn=Depends(get_conn)):
    return catalog.get_product(conn, product_id)


class CompareRequest(BaseModel):
    product_ids: list[str] = Field(min_length=2, max_length=4)


@router.post("/compare")
def compare(body: CompareRequest, conn=Depends(get_conn)):
    return catalog.compare_products(conn, body.product_ids)
