"""Loopback API for fixtures and the verified, opt-in Fedora worker."""

import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from graveyard.git_process import AcquisitionError
from graveyard.jobs import JobManager
from graveyard.pipeline import scan_fixture
from graveyard.public_worker import scan_public, verify_worker
from graveyard.report import Report
from graveyard.repository_acquisition import RepositoryIdentity


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    stage: Literal["fixture_integration", "restricted_worker"] = "fixture_integration"
    scanning_enabled: bool = False


class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(max_length=2048)
    fixture: Literal["mixed", "limited"] | None = None


def create_app(static_directory: Path | None = None, *, runner=scan_fixture) -> FastAPI:
    public_enabled = False

    def run(target, *args):
        if isinstance(target, RepositoryIdentity):
            if not public_enabled:
                raise AcquisitionError("isolation_unavailable")
            return scan_public(target, *args)
        return runner(target, *args)

    jobs = JobManager(run)
    token = secrets.token_urlsafe(32)

    @asynccontextmanager
    async def lifespan(app):
        nonlocal public_enabled
        public_enabled = os.getenv("GRAVEYARD_PUBLIC_SCAN") == "1" and verify_worker()
        yield
        public_enabled = False
        jobs.close()

    app = FastAPI(
        title="Graveyard",
        version="0.2.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.state.jobs = jobs

    @app.exception_handler(RequestValidationError)
    async def invalid_scan_request(request: Request, error: RequestValidationError):
        # Keep the documented 422 detail list without reflecting submitted fields or values.
        return JSONResponse(
            {
                "detail": [
                    {
                        "loc": ["body"],
                        "msg": "Provide a GitHub URL with an optional mixed or limited fixture.",
                        "type": "value_error",
                    }
                ]
            },
            status_code=422,
        )

    @app.middleware("http")
    async def local_requests(request: Request, call_next):
        if request.method == "POST" and request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            expected = f"{request.url.scheme}://{request.url.netloc}"
            development = {"http://127.0.0.1:5173", "http://localhost:5173"}
            if origin is not None and origin not in {expected, *development}:
                return JSONResponse({"detail": "Untrusted request origin."}, status_code=403)
            if not secrets.compare_digest(
                request.headers.get("x-graveyard-token", "").encode(), token.encode()
            ):
                return JSONResponse(
                    {"detail": "Refresh the page to establish a local session."}, 403
                )
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return JSONResponse({"detail": "Use application/json."}, 415)
            body = bytearray()
            async for chunk in request.stream():
                if len(body) + len(chunk) > 4096:
                    return JSONResponse({"detail": "Request body exceeds 4096 bytes."}, 413)
                body.extend(chunk)
            request._body = bytes(body)
        return await call_next(request)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

    @app.middleware("http")
    async def response_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        if request.scope["path"].startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/health", response_model=Health)
    def health() -> Health:
        return Health(
            stage="restricted_worker" if public_enabled else "fixture_integration",
            scanning_enabled=public_enabled,
        )

    @app.get("/api/session")
    def session():
        return {
            "token": token,
            "mode": "restricted_worker" if public_enabled else "trusted_fixtures_only",
            "public_scanning": public_enabled,
        }

    @app.post("/api/scans", status_code=202)
    def start_scan(payload: ScanRequest):
        try:
            identity = RepositoryIdentity.from_url(payload.url)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        if payload.fixture is None and not public_enabled:
            raise HTTPException(503, AcquisitionError("isolation_unavailable").as_dict())
        if (
            payload.fixture
            and identity.normalized_url
            != f"https://github.com/graveyard-fixtures/{payload.fixture}"
        ):
            raise HTTPException(422, "Fixture identity does not match the selected demo.")
        try:
            return jobs.start(payload.fixture or identity)
        except AcquisitionError as error:
            raise HTTPException(409, error.as_dict()) from None

    @app.get("/api/scans/{job_id}")
    def get_job(job_id: str):
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "Scan not found or no longer retained.")
        return job

    @app.get("/api/scans/{job_id}/report", response_model=Report)
    def get_report(job_id: str):
        job = jobs.get(job_id, include_report=True)
        if job is None:
            raise HTTPException(404, "Scan not found or no longer retained.")
        if job["report"] is None:
            raise HTTPException(409, "Report is not available for this scan state.")
        validated = Report.model_validate(job["report"])
        return Response(
            validated.model_dump_json(),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="graveyard-report.json"'},
        )

    @app.get("/api/report-schema")
    def report_schema():
        return Report.model_json_schema()

    # Mount only built application assets. API routes are registered first.
    if static_directory is not None and static_directory.is_dir():
        app.mount("/", StaticFiles(directory=static_directory, html=True), name="dashboard")
    return app


# This source checkout is the supported launch layout for the initial scaffold.
app = create_app(Path(__file__).resolve().parents[3] / "frontend" / "dist")
