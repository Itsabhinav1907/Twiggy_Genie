
from sqlalchemy.orm import Session
from fastapi import HTTPException

from backend.app.models import User, Dish, CartItem
from backend.app.guardrails.dietary import validate_dish


def add_item_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int
):
    if quantity < 1:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be at least 1."
        )

    dish = db.query(Dish).filter(
        Dish.id == dish_id
    ).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found."
        )

    # Check dietary and allergen restrictions.
    allowed, message = validate_dish(user, dish)

    if not allowed:
        raise HTTPException(
            status_code=400,
            detail=message
        )

    item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == dish_id
    ).first()

    if item:
        item.quantity += quantity
    else:
        item = CartItem(
            user_id=user.id,
            dish_id=dish_id,
            quantity=quantity
        )
        db.add(item)

    db.commit()
    db.refresh(item)

    return item


def get_user_cart(db: Session, user: User):
    items = db.query(CartItem, Dish).join(
        Dish,
        CartItem.dish_id == Dish.id
    ).filter(
        CartItem.user_id == user.id
    ).all()

    result = []
    total = 0

    for item, dish in items:
        subtotal = dish.price * item.quantity
        total += subtotal

        result.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal
        })

    return {
        "user_id": user.id,
        "items": result,
        "total": total,
        "budget": user.budget,
        "within_budget": total <= user.budget
    }
