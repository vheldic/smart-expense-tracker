"""App-Factory für den HTTP-Adapter (ADR-012, ADR-016, ADR-024, ADR-028)."""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from expense_tracker.adapters.inbound.http.dependencies import ApiDependencies
from expense_tracker.adapters.inbound.http.middleware import HostCheckMiddleware, UploadLimitMiddleware
from expense_tracker.adapters.inbound.http.problems import install_exception_handlers
from expense_tracker.adapters.inbound.http.routes import api, health_router

logger = logging.getLogger("expense_tracker.http")

API_TITLE = "Smart Expense Tracker API"
API_VERSION = "1.0.0"
IMPORT_PATH = "/api/v1/imports"

# Hinweisseite, wenn `frontend/dist` fehlt (z. B. frisch geklont, `npm run build` vergessen).
FRONTEND_MISSING_HTML = """<!doctype html>
<html lang="de"><head><meta charset="utf-8"><title>Smart Expense Tracker</title></head>
<body style="font-family: sans-serif; max-width: 40rem; margin: 3rem auto;">
<h1>Oberfläche noch nicht gebaut</h1>
<p>Das Backend läuft, aber das gebaute Frontend (<code>frontend/dist</code>) wurde nicht gefunden.
Bitte einmal im Ordner <code>frontend</code> ausführen:</p>
<pre>npm ci
npm run build</pre>
<p>Danach das Backend neu starten (<code>expense-tracker</code>) und diese Seite neu laden.</p>
</body></html>
"""


def create_app(deps: ApiDependencies) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        # Lifespan: https://fastapi.tiangolo.com/advanced/events/#lifespan
        yield
        if deps.on_shutdown is not None:
            deps.on_shutdown()

    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        description="Lokale REST-API des Smart Expense Tracker (architecture.md Abschnitt 8).",
        lifespan=lifespan,
        # Swagger UI/ReDoc laden Skripte aus einem CDN – im lokalen Betrieb abgeschaltet.
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json",
    )
    app.state.deps = deps
    install_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(api)
    _mount_frontend(app, deps.frontend_dist)

    # Reihenfolge: zuletzt hinzugefügte Middleware läuft zuerst -> Host-Prüfung vor allem anderen.
    # Bewusst KEINE CORSMiddleware (ADR-024): Frontend und API liegen im selben Ursprung.
    app.add_middleware(UploadLimitMiddleware, max_file_bytes=deps.max_upload_bytes, paths=[IMPORT_PATH])
    app.add_middleware(HostCheckMiddleware)
    return app


def _mount_frontend(app: FastAPI, dist: Path | None) -> None:
    """Liefert das gebaute Frontend aus (ADR-016): `/` -> index.html, `/assets/...` statisch.

    Nur diese Pfade werden belegt, damit `/api` und `/health` nie verdeckt werden.
    """
    index = dist / "index.html" if dist is not None else None
    if dist is None or index is None or not index.is_file():
        logger.warning(
            "Kein gebautes Frontend gefunden (%s). Die API läuft trotzdem; "
            "für die Oberfläche einmal `cd frontend && npm run build` ausführen.",
            dist,
        )

        @app.get("/", include_in_schema=False)
        def frontend_missing() -> HTMLResponse:
            return HTMLResponse(FRONTEND_MISSING_HTML, status_code=503)

        return
    assets = dist / "assets"
    if assets.is_dir():
        # StaticFiles: https://fastapi.tiangolo.com/tutorial/static-files/
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/", include_in_schema=False)
    def spa_index() -> FileResponse:
        return FileResponse(index, media_type="text/html")
