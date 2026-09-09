from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.database import Base, engine, SessionLocal
from backend.app.models.spill import OilSpill
from backend.app.routers import cause_router, impact_router, map_router, reports_router, vessels_router

Base.metadata.create_all(bind=engine)


def _ensure_seeded() -> None:
    """Ensure a fresh database starts with the spill catalogue populated.

    Deployment environments (free-tier PaaS) often start with an empty or
    ephemeral database; this keeps the platform usable immediately and is a
    no-op once spills exist.
    """
    db = SessionLocal()
    try:
        if db.query(OilSpill).count() == 0:
            print("No spills present; seeding spill catalogue.")
            from backend.app.seed.demo_data import seed

            seed()
    finally:
        db.close()


_ensure_seeded()

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(map_router, prefix=settings.API_PREFIX)
app.include_router(impact_router, prefix=settings.API_PREFIX)
app.include_router(reports_router, prefix=settings.API_PREFIX)
app.include_router(vessels_router, prefix=settings.API_PREFIX)
app.include_router(cause_router, prefix=settings.API_PREFIX)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}
