from fastapi import APIRouter, Depends, HTTPException, Request
from backend.app.rate_limit import limiter
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User, CartItem
from backend.app.services.cart import (
    add_item_to_cart,
    get_user_cart
)

router = APIRouter(prefix="/api/cart", tags=["Cart"])



security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials

    user = db.query(User).filter(
        User.api_token == token
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token."
        )

    return user



class AddCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)


@router.post("/items")
@limiter.limit("30/minute")
def add_cart_item(
    request: Request,
    payload: AddCartItemRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    item = add_item_to_cart(
        db,
        user,
        payload.dish_id,
        payload.quantity
    )

    return {
        "message": "Item added successfully.",
        "dish_id": item.dish_id,
        "quantity": item.quantity
    }


@router.get("/")
def view_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return get_user_cart(db, user)



@router.delete("/items/{dish_id}")
@limiter.limit("30/minute")
def remove_cart_item(
    request: Request,
    dish_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == dish_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found."
        )

    db.delete(item)
    db.commit()

    return {"message": "Item removed successfully."}
