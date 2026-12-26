
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from backend.app.routes import orders as orders_route
from backend.app.database import get_db
from backend.app.models import User
from backend.app.rate_limit import limiter
from backend.app.routes.cart import get_current_user
from backend.app.services.orders import (
    preview_user_order,
    place_user_order
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=20)


@router.post("/preview")
@limiter.limit("10/minute")
def preview_order(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return preview_user_order(db, user)


@router.post("/place")
@limiter.limit("5/minute")
def place_order(
    request: Request,
    payload: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return place_user_order(
        db,
        user,
        payload.confirmation_id
    )
