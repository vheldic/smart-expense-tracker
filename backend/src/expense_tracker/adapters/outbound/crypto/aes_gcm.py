"""Cipher mit AES-256-GCM, HKDF-SHA256 und HMAC-SHA256 (ADR-014, ADR-027, architecture.md 7.4/7.5).

Quellen:
- AESGCM: https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM
- HKDF:   https://cryptography.io/en/latest/hazmat/primitives/key-derivation-functions/#hkdf
- HMAC (stdlib): https://docs.python.org/3/library/hmac.html
- Nonce-Länge 96 Bit für GCM: NIST SP 800-38D, https://csrc.nist.gov/pubs/sp/800/38/d/final
"""
from __future__ import annotations

import hashlib
import hmac
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from expense_tracker.application.errors import DecryptionError
from expense_tracker.application.ports import KeyProvider

NONCE_LENGTH_BYTES = 12
SUBKEY_LENGTH_BYTES = 32
INFO_ENCRYPTION = b"set/enc/v1"
INFO_DEDUPE = b"set/dedupe/v1"


def derive_subkey(master_key: bytes, info: bytes) -> bytes:
    """Leitet per HKDF-SHA256 einen 32-Byte-Teilschlüssel ab; verschiedene `info` ergeben unabhängige Schlüssel."""
    # salt=None ist laut cryptography-Doku zulässig (entspricht einem Null-Salt nach RFC 5869);
    # der Hauptschlüssel ist bereits gleichverteilt zufällig. https://www.rfc-editor.org/rfc/rfc5869
    return HKDF(algorithm=hashes.SHA256(), length=SUBKEY_LENGTH_BYTES, salt=None, info=info).derive(master_key)


def _aad(table: str, record_id: str) -> bytes:
    return f"{table}:{record_id}".encode()


class AesGcmCipher:
    """Implementiert den Port `Cipher`."""

    def __init__(self, key_provider: KeyProvider) -> None:
        master_key = key_provider.master_key()
        self._aead = AESGCM(derive_subkey(master_key, INFO_ENCRYPTION))
        self._dedupe_key = derive_subkey(master_key, INFO_DEDUPE)

    def encrypt(self, table: str, record_id: str, plaintext: bytes) -> tuple[bytes, bytes]:
        nonce = os.urandom(NONCE_LENGTH_BYTES)
        ciphertext = self._aead.encrypt(nonce, plaintext, _aad(table, record_id))
        return nonce, ciphertext

    def decrypt(self, table: str, record_id: str, nonce: bytes, ciphertext: bytes) -> bytes:
        try:
            return self._aead.decrypt(nonce, ciphertext, _aad(table, record_id))
        except InvalidTag:
            raise DecryptionError(
                "Daten konnten nicht entschlüsselt werden: falscher Schlüssel oder veränderte Daten."
            ) from None
        except ValueError:
            # z. B. falsche Nonce-Länge in manipulierten Daten
            raise DecryptionError("Daten konnten nicht entschlüsselt werden: ungültiges Datenformat.") from None

    def fingerprint(self, canonical: str) -> str:
        return hmac.new(self._dedupe_key, canonical.encode(), hashlib.sha256).hexdigest()
