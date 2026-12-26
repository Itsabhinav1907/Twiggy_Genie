
from pydantic import BaseModel, ConfigDict


class RestaurantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    city: str
    cuisine: str
    description: str | None = None
    rating: float
    open_hours: str | None = None
    is_open: bool
    price_band: int | None = None
