
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Restaurant
from backend.app.schemas.restaurant import RestaurantResponse

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


@router.get("/", response_model=list[RestaurantResponse])
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = Query(default=0, ge=0, le=5),
    max_price_band: int | None = Query(default=None, ge=1, le=4),
    open_only: bool = True,
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))

    query = query.filter(Restaurant.rating > min_rating)

    if max_price_band is not None:
        query = query.filter(Restaurant.price_band <= max_price_band)

    if open_only:
        query = query.filter(Restaurant.is_open.is_(True))

    return query.order_by(Restaurant.rating.desc()).limit(limit).all()
