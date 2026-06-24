from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import init_db
from .routers import analysis, exercises, plans
from .seed import localize_images_in_db, seed_database

IMAGES_DIR = Path(__file__).resolve().parent.parent / "data" / "exercise_images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    try:
        result = seed_database(force=False, source="auto")
        print(f"[startup] seed: {result}")
    except Exception as exc:
        print(f"[startup] seed failed: {exc}")
    try:
        localized = localize_images_in_db()
        if localized:
            print(f"[startup] локальных картинок подключено: {localized}")
    except Exception as exc:
        print(f"[startup] localize images failed: {exc}")
    yield


app = FastAPI(title="GymBalance API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(exercises.router)
app.include_router(plans.router)
app.include_router(analysis.router)


app.mount(
    "/static/exercise_images",
    StaticFiles(directory=str(IMAGES_DIR)),
    name="exercise_images",
)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
