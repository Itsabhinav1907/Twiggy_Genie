from sqlalchemy import (
    Column, String, Float, Integer, Boolean,
    ForeignKey, Index, DateTime
)

from sqlalchemy.types import JSON

from sqlalchemy.sql import func

from backend.app.database import Base

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(10), primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    city = Column(String(100), nullable=False, index=True)
    cuisine = Column(String(100), nullable=False, index=True)
    description = Column(String(1000))
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, nullable=False)
    open_hours = Column(String(50))
    is_open = Column(Boolean, default=True, nullable=False)
    price_band = Column(Integer)


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(10), primary_key=True, index=True)
    restaurant_id = Column(
        String(10),
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True
    )
    name = Column(String(150), nullable=False)
    veg_type = Column(String(20), nullable=False, index=True)
    jain_friendly = Column(Boolean, default=False, nullable=False)
    spice_level = Column(Integer, nullable=False)
    allergens = Column(JSON, default=list, nullable=False)
    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=True)

    api_token = Column(String(100), unique=True, nullable=False, index=True)

    diet = Column(String(20), nullable=False)
    allergens = Column(JSON, default=list, nullable=False)
    city = Column(String(100), nullable=False)
    budget = Column(Integer, default=500, nullable=False)

    address = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(
        String(36),
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String(10),
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(Integer, nullable=False, default=1)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True, index=True)

    user_id = Column(
        String(36),
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    status = Column(
        String(50),
        nullable=False,
        default="PLACED"
    )

    total_amount = Column(Integer, nullable=False)

    confirmation_id = Column(
        String(100),
        unique=True,
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    confirmation_expires_at = Column(
    DateTime(timezone=True),
    nullable=True
    )

    confirmation_used = Column(
        Boolean,
        default=False,
        nullable=False
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, autoincrement=True)

    order_id = Column(
        String(36),
        ForeignKey("orders.id"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String(10),
        ForeignKey("dishes.id"),
        nullable=False
    )

    dish_name = Column(String(150), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)
    subtotal = Column(Integer, nullable=False)


Index("idx_dish_price", Dish.price)
Index("idx_restaurant_city_open", Restaurant.city, Restaurant.is_open)