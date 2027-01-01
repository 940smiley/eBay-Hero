from sqlmodel import SQLModel, create_engine

from .paths import DATABASE_FILE, ensure_runtime_directories

ensure_runtime_directories()

engine = create_engine(f"sqlite:///{DATABASE_FILE}", echo=False)


def create_db_and_tables():
    from . import models  # noqa: F401

    SQLModel.metadata.create_all(engine)
