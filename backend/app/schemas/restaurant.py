
from pydantic import BaseModel


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str | None = None
    rating: float
    open_hours: str | None = None
    is_open: bool
    price_band: int | None = None

    class Config:
        from_attributes = True

