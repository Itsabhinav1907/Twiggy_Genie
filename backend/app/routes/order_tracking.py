import os

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User, Order
from backend.app.rate_limit import limiter
from backend.app.routes.cart import get_current_user
from backend.app.services.order_tracking import (
    track_user_order,
    cancel_user_order,
    advance_order_status,
)

router = APIRouter(
    prefix="/api/orders",
    tags=["Order Tracking"],
)


@router.get("/{order_id}/track")
def track_order(
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return track_user_order(db, user, order_id)


@router.post("/{order_id}/cancel")
@limiter.limit("5/minute")
def cancel_order(
    request: Request,
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return cancel_user_order(db, user, order_id)


@router.post("/{order_id}/simulate")
def simulate_order_status(
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    app_env = os.getenv("APP_ENV", "").strip().lower()

    if app_env != "development":
        raise HTTPException(
            status_code=404,
            detail="Endpoint not found.",
        )

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id,
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    return advance_order_status(db, order_id)