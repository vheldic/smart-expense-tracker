"""Erzeugt einen neuen 256-Bit-Hauptschlüssel (Base64) und gibt ihn nur aus (ADR-018).

Aufruf: `python -m expense_tracker.bootstrap.keygen`
Zufall aus `secrets`: https://docs.python.org/3/library/secrets.html#secrets.token_bytes
"""
from __future__ import annotations

import base64
import secrets
import sys

KEY_BYTES = 32


def generate_key() -> str:
    return base64.b64encode(secrets.token_bytes(KEY_BYTES)).decode("ascii")


def main() -> None:
    print(generate_key())
    print(
        "Diesen Wert als SET_MASTER_KEY in die .env-Datei eintragen. Achtung: Mit einem neuen Schlüssel ist eine "
        "bestehende Datenbank nicht mehr lesbar.",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
