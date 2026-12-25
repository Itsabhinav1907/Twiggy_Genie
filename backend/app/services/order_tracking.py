
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models import Order

ORDER_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
]


def track_user_order(db: Session, user, order_id: str):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .first()
    )

    if not order:
        raise HTTPException(404, "Order not found.")

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total_amount,
        "created_at": order.created_at
    }


def cancel_user_order(db: Session, user, order_id: str):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(404, "Order not found.")

    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            400,
            "Order cannot be cancelled at this stage."
        )

    order.status = "CANCELLED"
    db.commit()

    return {
        "message": "Order cancelled successfully.",
        "order_id": order.id,
        "status": order.status
    }


def advance_order_status(db: Session, order_id: str):
    order = (
        db.query(Order)
        .filter(Order.id == order_id)
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(404, "Order not found.")

    if order.status not in ORDER_STATUSES:
        raise HTTPException(
            400,
            "Order cannot be advanced from its current status."
        )

    current_index = ORDER_STATUSES.index(order.status)

    if current_index == len(ORDER_STATUSES) - 1:
        raise HTTPException(400, "Order is already delivered.")

    order.status = ORDER_STATUSES[current_index + 1]

    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order status updated."
    }
