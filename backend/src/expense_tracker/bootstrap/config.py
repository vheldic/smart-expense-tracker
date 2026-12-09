"""Konfiguration aus Umgebungsvariablen (siehe `.env.example`, ADR-018, ADR-024).

Zusätzlich wird – ohne weitere Bibliothek – eine `.env`-Datei gelesen, falls vorhanden. Gesucht wird in dieser
Reihenfolge: aktuelles Arbeitsverzeichnis, `backend/`, Repository-Wurzel. Echte Umgebungsvariablen haben Vorrang
vor allen `.env`-Dateien, eine früher gefundene Datei hat Vorrang vor einer später gefundenen.
Ein relativer `SET_DB_PATH` aus einer `.env`-Datei gilt relativ zum Ordner dieser Datei, sonst relativ zum
Arbeitsverzeichnis.

Format der `.env`-Datei: `NAME=Wert` pro Zeile, `#` leitet Kommentare ein, optional `export ` davor,
Werte optional in einfachen oder doppelten Anführungszeichen.
"""
from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

ALLOWED_BIND_HOSTS = frozenset({"127.0.0.1", "localhost"})

# src/expense_tracker/bootstrap/config.py -> parents[3] = backend/, parents[4] = Repository-Wurzel.
# Gilt für die (editierbare) Installation aus dem Repository.
_BACKEND_DIR = Path(__file__).resolve().parents[3]
_REPO_ROOT = Path(__file__).resolve().parents[4]


class ConfigError(Exception):
    """Ungültige Konfiguration – der Start wird mit dieser (deutschen) Meldung abgebrochen."""


@dataclass(frozen=True)
class Settings:
    db_path: Path
    host: str
    port: int
    max_upload_mb: int
    frontend_dist: Path

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


def parse_dotenv(text: str) -> dict[str, str]:
    """Minimaler Parser für `.env`-Dateien (siehe Moduldoku)."""
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        name, value = line.split("=", 1)
        name, value = name.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()
        if name:
            values[name] = value
    return values


def default_dotenv_locations() -> list[Path]:
    seen: list[Path] = []
    for folder in (Path.cwd(), _BACKEND_DIR, _REPO_ROOT):
        candidate = (folder / ".env").resolve()
        if candidate not in seen:
            seen.append(candidate)
    return seen


@dataclass(frozen=True)
class Environment:
    """Zusammengeführte Werte: echte Umgebung vor `.env`-Dateien. `origin` merkt sich die Quelldatei."""

    values: dict[str, str]
    origin: dict[str, Path]

    def get(self, name: str, default: str | None = None) -> str | None:
        value = self.values.get(name)
        return default if value is None or value == "" else value


def load_environment(
    environ: Mapping[str, str] | None = None, dotenv_files: Sequence[Path] | None = None
) -> Environment:
    environ = os.environ if environ is None else environ
    files = default_dotenv_locations() if dotenv_files is None else list(dotenv_files)
    values: dict[str, str] = {}
    origin: dict[str, Path] = {}
    for path in files:
        if not path.is_file():
            continue
        for name, value in parse_dotenv(path.read_text(encoding="utf-8")).items():
            if name not in values:
                values[name] = value
                origin[name] = path.parent
    for name, value in environ.items():
        if value != "" or name not in values:  # leere Umgebungsvariable überschreibt keinen .env-Wert
            values[name] = value
            origin.pop(name, None)
    return Environment(values=values, origin=origin)


def _int(env: Environment, name: str, default: int, minimum: int, maximum: int) -> int:
    raw = env.get(name, str(default))
    try:
        value = int(str(raw))
    except ValueError:
        raise ConfigError(f"{name} muss eine ganze Zahl sein (erhalten: „{raw}“).") from None
    if not minimum <= value <= maximum:
        raise ConfigError(f"{name} muss zwischen {minimum} und {maximum} liegen (erhalten: {value}).")
    return value


def load_settings(env: Environment) -> Settings:
    host = str(env.get("SET_HOST", "127.0.0.1")).strip()
    if host not in ALLOWED_BIND_HOSTS:
        raise ConfigError(
            f"SET_HOST={host} ist nicht erlaubt. Das Backend bindet nur lokal an 127.0.0.1 oder localhost (ADR-024)."
        )
    db_raw = Path(str(env.get("SET_DB_PATH", "./data/expenses.db"))).expanduser()
    if not db_raw.is_absolute():
        db_raw = env.origin.get("SET_DB_PATH", Path.cwd()) / db_raw
    dist_raw = env.get("SET_FRONTEND_DIST")
    frontend_dist = Path(dist_raw).expanduser().resolve() if dist_raw else _REPO_ROOT / "frontend" / "dist"
    return Settings(
        db_path=db_raw.resolve(),
        host=host,
        port=_int(env, "SET_PORT", 8000, 1, 65535),
        max_upload_mb=_int(env, "SET_MAX_UPLOAD_MB", 10, 1, 1024),
        frontend_dist=frontend_dist,
    )
