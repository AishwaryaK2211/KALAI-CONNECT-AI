"""KALAI CONNECT AI — FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.routers import (
    admin,
    agents,
    assistants,
    auth,
    bulk_collaboration,
    collab_workspace,
    capacity,
    cooperative,
    design_studio,
    enquiries_demand,
    heritage,
    maps_stories,
    notifications,
    pricing_whatif,
    production_orders,
    products,
    rescue_ack,
    trust_passport,
    uploads,
    craft_library,
)
from app.services.media_seed import restore_media_in_background
from app.services.qr_service import sync_qr_codes
from app.seed import seed_demo_data

settings = get_settings()


def enforce_row_level_security(bind) -> None:
    """PostgreSQL/Supabase only: make sure every table has RLS on (no policies = the public Supabase Data API sees
    nothing). The backend connects as the table owner, which bypasses RLS, so the app is unaffected."""
    if bind.dialect.name != "postgresql":
        return
    from sqlalchemy import text

    with bind.begin() as conn:
        missing = [r[0] for r in conn.execute(text(
            "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = current_schema() AND c.relkind = 'r' AND NOT c.relrowsecurity"))]
        for t in missing:
            conn.execute(text(f'ALTER TABLE "{t}" ENABLE ROW LEVEL SECURITY'))
    if missing:
        logging.getLogger("kalai.security").info("Enabled RLS on %d table(s): %s", len(missing), ", ".join(missing))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    enforce_row_level_security(engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
        # Restore tracked media (backend/media_seed) into uploads/ + DB on a fresh deployment, in the background so
        # the API is available immediately; a no-op once everything is present.
        restore_media_in_background()
        # Keep every stored QR code pointing at the configured PUBLIC_BASE_URL (fixes codes baked with localhost).
        try:
            res = sync_qr_codes(db)
            if not res.get("skipped"):
                logging.getLogger("kalai.qr").info("QR codes re-rendered for %s: %s", res["base_url"], res)
        except Exception:  # never block startup on QR rendering
            logging.getLogger("kalai.qr").exception("QR sync failed")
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
app.include_router(agents.router)
app.include_router(pricing_whatif.router)
app.include_router(trust_passport.router)
app.include_router(rescue_ack.router)
app.include_router(assistants.router)
app.include_router(maps_stories.router)
app.include_router(collab_workspace.router)
app.include_router(craft_library.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "integrations": settings.integration_status(),
    }
