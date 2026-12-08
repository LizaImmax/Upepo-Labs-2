"""Chakula Express partner API (starter). Run: fastapi dev app.py"""
from fastapi import Depends, FastAPI, HTTPException

from orders import ORDERS
from security import current_client

app = FastAPI(title="Chakula Express Partner API", version="1.0.0")
BY_ID = {o["id"]: o for o in ORDERS}


@app.get("/v1/orders")
def list_orders(client: str = Depends(current_client)):
    """Every order. (Partners call this every few seconds to look for new ones.)"""
    return ORDERS


@app.get("/v1/orders/{order_id}")
def get_order(order_id: int, client: str = Depends(current_client)):
    if order_id not in BY_ID:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    return BY_ID[order_id]
