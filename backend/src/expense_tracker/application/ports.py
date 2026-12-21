"""Ports: Schnittstellen, die die Anwendungsschicht nach außen braucht (ADR-031, architecture.md 9.4).

VERTRAG – nicht ändern ohne Abstimmung (siehe CLAUDE.md).
Adapter implementieren diese Protocols; verdrahtet wird in `bootstrap`.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import datetime
from typing import Protocol
from uuid import UUID

from expense_tracker.domain.entities import Account, ImportFormat, MerchantEntry, ParsedRow, Transaction


class KeyProvider(Protocol):
    """Quelle des 32-Byte-Hauptschlüssels (ADR-018). Fehlt er, wirft die Implementierung MissingKeyError."""

    def master_key(self) -> bytes: ...


class Cipher(Protocol):
    """Verschlüsselung und Fingerabdruck (ADR-014, ADR-027). Umgesetzt vom crypto-Adapter."""

    def encrypt(self, table: str, record_id: str, plaintext: bytes) -> tuple[bytes, bytes]:
        """-> (nonce, ciphertext). AAD = f"{table}:{record_id}"."""
        ...

    def decrypt(self, table: str, record_id: str, nonce: bytes, ciphertext: bytes) -> bytes:
        """Wirft DecryptionError bei falschem Schlüssel oder manipulierten Daten."""
        ...

    def fingerprint(self, canonical: str) -> str:
        """HMAC-SHA256 (hex) mit dem abgeleiteten Dedupe-Schlüssel."""
        ...


class Repository(Protocol):
    """Speicher für Konten und Transaktionen (ADR-013, ADR-026, ADR-027). Umgesetzt vom persistence-Adapter."""

    def add_account(self, account: Account) -> None: ...

    def get_account(self, account_id: UUID) -> Account | None: ...

    def list_accounts(self) -> list[Account]: ...

    def existing_fingerprints(self, fingerprints: Iterable[str]) -> set[str]:
        """Liefert die Teilmenge der übergebenen Fingerabdrücke, die bereits gespeichert sind."""
        ...

    def add_transactions(self, items: Sequence[tuple[Transaction, str]]) -> None:
        """Speichert (Transaktion, Fingerabdruck)-Paare atomar: alle oder keine."""
        ...

    def list_transactions(self) -> list[Transaction]:
        """Alle Transaktionen, entschlüsselt (ADR-032)."""
        ...

    def get_transaction(self, transaction_id: UUID) -> Transaction | None: ...

    def update_transaction(self, transaction: Transaction) -> None:
        """Überschreibt eine bestehende Transaktion (gleiche id). Fingerabdruck bleibt unverändert."""
        ...


class FileParser(Protocol):
    """Liest Importdateien nach Format-Mapping (ADR-008, ADR-019, ADR-029). Umgesetzt vom parsing-Adapter."""

    def formats(self) -> list[ImportFormat]: ...

    def parse(self, content: bytes, filename: str, format_id: str | None = None) -> list[ParsedRow]:
        """Gibt alle Zeilen zurück oder wirft ImportFailed mit ALLEN gefundenen Fehlern."""
        ...


class MerchantDirectory(Protocol):
    """Händlerverzeichnis (ADR-015). Umgesetzt vom classification-Adapter."""

    def entries(self) -> Sequence[MerchantEntry]: ...


class Clock(Protocol):
    def now(self) -> datetime:
        """Aktuelle Zeit in UTC (timezone-aware)."""
        ...


class IdGenerator(Protocol):
    def new_id(self) -> UUID: ...
