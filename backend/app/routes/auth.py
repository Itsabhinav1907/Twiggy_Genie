
import secrets
import uuid

from fastapi import APIRouter, Depends, Request
from backend.app.rate_limit import limiter
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User
from backend.app.schemas.user import (
    EvalTokenRequest,
    EvalTokenResponse
)

router = APIRouter(prefix="/api/eval", tags=["Evaluation"])

@router.post("/token", response_model=EvalTokenResponse)
@limiter.limit("5/minute")
def create_eval_token(
    request: Request,
    profile: EvalTokenRequest,
    db: Session = Depends(get_db)
):
    token = secrets.token_urlsafe(32)

    user = User(
        id=str(uuid.uuid4()),
        api_token=token,
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget
    )

    db.add(user)
    db.commit()

    return {"token": token}

