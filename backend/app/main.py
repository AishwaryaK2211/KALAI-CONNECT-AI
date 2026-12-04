"""KALAI CONNECT AI — FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.routers import (
    admin,
    auth,
    bulk_collaboration,
    capacity,
    cooperative,
    design_studio,
    enquiries_demand,
    heritage,
    notifications,
    production_orders,
    products,
    uploads,
)
from app.seed import seed_demo_data

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic AI-Powered Artisan Empowerment, Heritage Preservation & Capacity-Aware Production Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure upload folder exists and mount static route for product images, QR SVGs, and PDFs
settings.upload_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")

app.include_router(auth.router)
app.include_router(uploads.router)
app.include_router(notifications.router)
app.include_router(products.router)
app.include_router(enquiries_demand.router)
app.include_router(capacity.router)
app.include_router(bulk_collaboration.router)
app.include_router(production_orders.router)
app.include_router(design_studio.router)
app.include_router(heritage.router)
app.include_router(cooperative.router)
app.include_router(admin.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "integrations": settings.integration_status(),
    }
