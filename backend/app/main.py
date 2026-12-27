import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.routes.agent import router as agent_router
from backend.app.routes.auth import router as auth_router
from backend.app.routes.restaurants import router as restaurant_router
from backend.app.routes.menus import router as menu_router
from backend.app.routes.cart import router as cart_router
from backend.app.routes.orders import router as order_router
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from backend.app.rate_limit import limiter
from backend.app.routes.order_tracking import (
    router as tracking_router
)
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    if origin.strip()
]
app = FastAPI(
    title="Twiggy Genie API",
    description="Food ordering API with MCP integration",
    version="1.0.0"
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

# Allow the Next.js frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(restaurant_router)
app.include_router(menu_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(tracking_router)
app.include_router(agent_router)

@app.get("/")
def health_check():
    return {"status": "Twiggy Genie API is running"}
