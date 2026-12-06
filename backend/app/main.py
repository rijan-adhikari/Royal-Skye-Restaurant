from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.routers import (
    auth,
    floors,
    menu,
    orders,
    billing,
    customers,
    credit,
    dashboard,
    expenses,
    settings as settings_router,
    operations,
    admin_control,
    users,
)

app = FastAPI(title="Royal Skye Birds POS API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(floors.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(billing.router)
app.include_router(customers.router)
app.include_router(credit.router)
app.include_router(dashboard.router)
app.include_router(expenses.router)
app.include_router(settings_router.router)
app.include_router(operations.router)
app.include_router(admin_control.router)


@app.get("/api/status")
def api_status():
    """Liveness probe: confirms the serverless API function has started."""
    return {"status": "ok", "api": "online"}


@app.get("/api/health")
def health():
    """Readiness probe: confirm both the API function and PostgreSQL are reachable."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "api": "online", "database": "connected"}
    except Exception as exc:
        # Do not leak connection strings or database error details to unauthenticated clients.
        raise HTTPException(
            status_code=503,
            detail="API is running, but the database is unavailable.",
        ) from exc
