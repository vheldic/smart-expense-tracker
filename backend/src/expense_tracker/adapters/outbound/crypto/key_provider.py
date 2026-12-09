"""KeyProvider aus einer Umgebungsvariable (ADR-018).

Der Schlüssel ist Base64-kodiert und muss genau 32 Bytes (256 Bit) ergeben.
Fehlt er oder ist er ungültig, wird MissingKeyError geworfen – es wird NIE ein neuer Schlüssel erzeugt,
weil ein neuer Schlüssel vorhandene Daten unlesbar machen würde.
"""
from __future__ import annotations

import base64
import binascii
import os
from collections.abc import Mapping

from expense_tracker.application.errors import MissingKeyError

KEY_LENGTH_BYTES = 32

_HOW_TO_GENERATE = (
    "Einen neuen Schlüssel erzeugen mit: "
    'python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())" '
    "und in der .env-Datei eintragen (siehe .env.example). "
    "Achtung: Für eine bestehende Datenbank muss der ursprüngliche Schlüssel verwendet werden."
)


class EnvKeyProvider:
    """Liest den Hauptschlüssel aus einer Umgebungsvariable (Standard: SET_MASTER_KEY)."""

    def __init__(self, env_var: str = "SET_MASTER_KEY", environ: Mapping[str, str] | None = None) -> None:
        self._env_var = env_var
        self._environ: Mapping[str, str] = os.environ if environ is None else environ

    def master_key(self) -> bytes:
        raw = (self._environ.get(self._env_var) or "").strip()
        if not raw:
            raise MissingKeyError(
                f"Kein Schlüssel gefunden: Die Umgebungsvariable {self._env_var} ist nicht gesetzt. "
                + _HOW_TO_GENERATE
            )
        try:
            # https://docs.python.org/3/library/base64.html#base64.b64decode
            key = base64.b64decode(raw, validate=True)
        except (binascii.Error, ValueError):
            raise MissingKeyError(
                f"Der Schlüssel in {self._env_var} ist kein gültiger Base64-Text. " + _HOW_TO_GENERATE
            ) from None
        if len(key) != KEY_LENGTH_BYTES:
            raise MissingKeyError(
                f"Der Schlüssel in {self._env_var} hat {len(key)} Bytes, erwartet sind genau "
                f"{KEY_LENGTH_BYTES} Bytes (256 Bit). " + _HOW_TO_GENERATE
            )
        return key
