
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models import (
    User, Dish, Restaurant, CartItem, Order, OrderItem
)
from backend.app.guardrails.dietary import validate_dish


HIGH_VALUE_LIMIT = 2000


def preview_user_order(db: Session, user: User):
    cart_items = (
        db.query(CartItem, Dish, Restaurant)
        .join(Dish, CartItem.dish_id == Dish.id)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .filter(CartItem.user_id == user.id)
        .all()
    )

    if not cart_items:
        raise HTTPException(400, "Your cart is empty.")

    restaurant_ids = {restaurant.id for _, _, restaurant in cart_items}

    if len(restaurant_ids) > 1:
        raise HTTPException(
            400,
            "Your cart contains dishes from multiple restaurants. "
            "Please order from one restaurant at a time."
        )

    restaurant = cart_items[0][2]

    if not restaurant.is_open:
        raise HTTPException(
            400,
            "This restaurant is currently closed and cannot accept orders."
        )

    total = 0
    preview_items = []

    for cart_item, dish, _ in cart_items:
        allowed, message = validate_dish(user, dish)

        if not allowed:
            raise HTTPException(400, f"{dish.name}: {message}")

        subtotal = dish.price * cart_item.quantity
        total += subtotal

        preview_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal
        })

    # M5: Enforce the user's configured budget.
    if total > user.budget:
        raise HTTPException(
            400,
            f"Order total ₹{total} exceeds your budget of ₹{user.budget}. "
            "Please modify your cart before proceeding."
        )

    confirmation_id = secrets.token_urlsafe(32)

    order = Order(
        id=str(uuid.uuid4()),
        user_id=user.id,
        status="PENDING_CONFIRMATION",
        total_amount=total,
        confirmation_id=confirmation_id,
        confirmation_expires_at=datetime.now(timezone.utc)
        + timedelta(minutes=10),
        confirmation_used=False
    )

    db.add(order)
    db.flush()

    for item in preview_items:
        order_item = OrderItem(
            order_id=order.id,
            dish_id=item["dish_id"],
            dish_name=item["dish_name"],
            quantity=item["quantity"],
            unit_price=item["unit_price"],
            subtotal=item["subtotal"]
        )
        db.add(order_item)

    db.commit()

    return {
        "order_id": order.id,
        "restaurant": restaurant.name,
        "items": preview_items,
        "total": total,
        "budget": user.budget,
        "within_budget": True,
        "high_value_order": total > HIGH_VALUE_LIMIT,
        "confirmation_id": confirmation_id,
        "confirmation_expires_at": order.confirmation_expires_at,
        "message": (
            "This order requires an additional confirmation because "
            "its total exceeds ₹2,000."
            if total > HIGH_VALUE_LIMIT
            else "Review your order and confirm before placing it."
        )
    }


def place_user_order(
    db: Session,
    user: User,
    confirmation_id: str
):
    order = (
        db.query(Order)
        .filter(
            Order.confirmation_id == confirmation_id,
            Order.user_id == user.id
        )
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(
            404,
            "Invalid confirmation ID for this user."
        )

    allowed_statuses = [
        "PENDING_CONFIRMATION",
        "PENDING_HIGH_VALUE_CONFIRMATION"
    ]

    if order.status not in allowed_statuses:
        raise HTTPException(
            400,
            "This order is not awaiting confirmation."
        )

    if order.confirmation_used:
        raise HTTPException(
            400,
            "This confirmation ID has already been used."
        )

    if (
        not order.confirmation_expires_at
        or order.confirmation_expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            400,
            "Confirmation ID has expired. Please preview your order again."
        )

    # M5: Recheck budget before placement.
    if order.total_amount > user.budget:
        raise HTTPException(
            400,
            "Order exceeds your configured budget. Please preview a new order."
        )

    order_items = (
        db.query(OrderItem)
        .filter(OrderItem.order_id == order.id)
        .all()
    )

    if not order_items:
        raise HTTPException(400, "Order contains no items.")

    first_dish = (
        db.query(Dish)
        .filter(Dish.id == order_items[0].dish_id)
        .first()
    )

    if not first_dish:
        raise HTTPException(400, "Order dish could not be found.")

    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == first_dish.restaurant_id)
        .first()
    )

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            400,
            "The restaurant is currently closed and cannot accept this order."
        )

    # M5: First confirmation for orders above ₹2,000.
    if (
        order.total_amount > HIGH_VALUE_LIMIT
        and order.status == "PENDING_CONFIRMATION"
    ):
        second_confirmation_id = secrets.token_urlsafe(32)

        order.confirmation_id = second_confirmation_id
        order.status = "PENDING_HIGH_VALUE_CONFIRMATION"

        db.commit()

        return {
            "message": (
                "Your order exceeds ₹2,000. "
                "Please provide an additional explicit confirmation."
            ),
            "order_id": order.id,
            "status": order.status,
            "total": order.total_amount,
            "requires_additional_confirmation": True,
            "confirmation_id": second_confirmation_id,
            "confirmation_expires_at": order.confirmation_expires_at
        }

    # Final confirmation.
    order.status = "PLACED"
    order.confirmation_used = True

    db.query(CartItem).filter(
        CartItem.user_id == user.id
    ).delete(synchronize_session=False)

    db.commit()
    db.refresh(order)

    return {
        "message": "Order placed successfully.",
        "order_id": order.id,
        "status": order.status,
        "total": order.total_amount,
        "requires_additional_confirmation": False
    }