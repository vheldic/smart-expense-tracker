"""Manipulierte Datenbank (NFR2 Integrität, CLAUDE.md Regel 8) – Integration über HTTP mit echter SQLite-Datei.

Phase 4 (Mutationsanalyse, Mutante M34): Interne Anwendungsfehler wie `DecryptionError` wurden nirgends über die
API ausgelöst. Ob ihre Meldung nach außen dringt, war ungeprüft (Coverage: problems.py Zeilen 78–79 nie ausgeführt).
Szenario: Jemand verändert verschlüsselte Bytes in `expenses.db` (oder die Datei ist beschädigt). Erwartet:
Die App zeigt keine verfälschten Daten an, antwortet mit einer allgemeinen Meldung und protokolliert die Ursache.
"""
from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import pytest

from expense_tracker.adapters.inbound.http.problems import INTERNAL_DETAIL

from .conftest import AppFactory, create_account, upload


def _flip_one_ciphertext_byte(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        row_id, ciphertext = conn.execute("SELECT id, ciphertext FROM transactions LIMIT 1").fetchone()
        tampered = bytes([ciphertext[0] ^ 0x01]) + ciphertext[1:]
        conn.execute("UPDATE transactions SET ciphertext = ? WHERE id = ?", (tampered, row_id))


def test_tampered_record_is_refused_with_generic_message(
    make_client: AppFactory, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    client = make_client(raise_server_exceptions=False)
    giro = create_account(client, "Girokonto")
    assert upload(client, giro, "george-girokonto-2026-10.csv").status_code == 200

    _flip_one_ciphertext_byte(tmp_path / "data" / "expenses.db")

    with caplog.at_level(logging.ERROR, logger="expense_tracker.http"):
        for path in ("/api/v1/transactions", "/api/v1/summary/categories"):
            response = client.get(path)
            assert response.status_code == 500, path
            body = response.json()
            assert body["code"] == "INTERNAL_ERROR"
            assert body["detail"] == INTERNAL_DETAIL
            assert "entschlüssel" not in response.text.lower()  # keine interne Meldung nach außen
    assert "DecryptionError" in caplog.text  # Ursache steht im Server-Log
