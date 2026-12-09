"""Startpunkt `expense-tracker` (pyproject: expense_tracker.bootstrap.main:run)."""
from __future__ import annotations

import logging
import sys

from fastapi import FastAPI

from expense_tracker.adapters.inbound.http import create_app
from expense_tracker.application.errors import ApplicationError
from expense_tracker.bootstrap.config import ConfigError, load_environment, load_settings
from expense_tracker.bootstrap.container import build_container

logger = logging.getLogger("expense_tracker")

EXIT_CONFIG_ERROR = 2


def _fail(message: str) -> None:
    print(f"Start abgebrochen: {message}", file=sys.stderr)
    sys.exit(EXIT_CONFIG_ERROR)


def build_app() -> tuple[FastAPI, str, int]:
    """Liest die Konfiguration, verdrahtet alles und gibt (App, Host, Port) zurück. Bricht bei Fehlern ab."""
    try:
        env = load_environment()
        settings = load_settings(env)
        container = build_container(settings, env.values)
    except ConfigError as exc:
        _fail(str(exc))
        raise  # unerreichbar, für Typprüfung
    except ApplicationError as exc:  # MissingKeyError, DecryptionError, SchemaVersionError
        _fail(exc.detail)
        raise
    logger.info("Datenbank: %s", settings.db_path)
    return create_app(container.api), settings.host, settings.port


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    app, host, port = build_app()
    import uvicorn  # erst hier, damit Konfigurationsfehler ohne Server-Import gemeldet werden

    print(f"Smart Expense Tracker läuft auf http://{host}:{port}/  (Beenden mit Strg+C)")
    # proxy_headers=False: hinter keinem Proxy, X-Forwarded-* wird ignoriert.
    uvicorn.run(app, host=host, port=port, proxy_headers=False, log_level="info")


if __name__ == "__main__":
    run()
