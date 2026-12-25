from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User
from backend.app.routes.cart import get_current_user
from backend.app.services.orders import (
    preview_user_order,
    place_user_order
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=20)


@router.post("/preview")
def preview_order(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return preview_user_order(db, user)


@router.post("/place")
def place_order(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return place_user_order(
        db,
        user,
        request.confirmation_id
    )