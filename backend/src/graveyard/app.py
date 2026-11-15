"""Loopback application shell; repository acquisition is not enabled yet."""

from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    stage: Literal["environment"] = "environment"
    scanning_enabled: Literal[False] = False


def create_app(static_directory: Path | None = None) -> FastAPI:
    app = FastAPI(title="Graveyard", version="0.1.0")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    @app.get("/api/health", response_model=Health)
    def health() -> Health:
        return Health()

    # Mount only built application assets. API routes are registered first.
    if static_directory is not None and static_directory.is_dir():
        app.mount("/", StaticFiles(directory=static_directory, html=True), name="dashboard")
    return app


# This source checkout is the supported launch layout for the initial scaffold.
app = create_app(Path(__file__).resolve().parents[3] / "frontend" / "dist")
