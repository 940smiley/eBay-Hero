from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from .core.config import get_cors_origins, settings
from .database import create_db_and_tables
from .paths import LOGS_DIR, ensure_runtime_directories
from .routes import register_routers


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_runtime_directories()
    create_db_and_tables()
    yield


app = FastAPI(title=f"{settings.app_name} API", lifespan=lifespan)

ensure_runtime_directories()
app.mount("/images", StaticFiles(directory=str(LOGS_DIR)), name="images")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_routers(app)

@app.get("/")
def read_root():
    return {"app": settings.app_name, "status": "ok"}


@app.get("/health")
def health():
    return {"status": "ok"}
