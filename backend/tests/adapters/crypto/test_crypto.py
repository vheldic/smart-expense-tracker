from __future__ import annotations

import base64
import os

import pytest

from expense_tracker.adapters.outbound.crypto import AesGcmCipher, EnvKeyProvider
from expense_tracker.application.errors import DecryptionError, MissingKeyError


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


def _cipher(key: bytes | None = None) -> AesGcmCipher:
    key = key if key is not None else os.urandom(32)
    return AesGcmCipher(EnvKeyProvider(environ={"SET_MASTER_KEY": _b64(key)}))


# --- EnvKeyProvider ---


def test_key_provider_reads_32_byte_base64_key() -> None:
    key = os.urandom(32)
    assert EnvKeyProvider(environ={"SET_MASTER_KEY": _b64(key)}).master_key() == key


def test_key_provider_custom_env_var_and_whitespace() -> None:
    key = os.urandom(32)
    assert EnvKeyProvider("MY_KEY", environ={"MY_KEY": f"  {_b64(key)}\n"}).master_key() == key


@pytest.mark.parametrize("environ", [{}, {"SET_MASTER_KEY": ""}, {"SET_MASTER_KEY": "   "}])
def test_missing_key_raises_with_hint(environ: dict[str, str]) -> None:
    with pytest.raises(MissingKeyError) as info:
        EnvKeyProvider(environ=environ).master_key()
    assert "SET_MASTER_KEY" in info.value.detail
    # Hinweis auf das mitgelieferte Werkzeug statt eines Python-Einzeilers (Review F)
    assert "python -m expense_tracker.bootstrap.keygen" in info.value.detail


@pytest.mark.parametrize("length", [16, 31, 33, 64])
def test_wrong_key_length_raises(length: int) -> None:
    with pytest.raises(MissingKeyError) as info:
        EnvKeyProvider(environ={"SET_MASTER_KEY": _b64(os.urandom(length))}).master_key()
    assert "32 Bytes" in info.value.detail


def test_invalid_base64_raises() -> None:
    with pytest.raises(MissingKeyError):
        EnvKeyProvider(environ={"SET_MASTER_KEY": "das ist kein base64!"}).master_key()


def test_cipher_construction_fails_without_key() -> None:
    with pytest.raises(MissingKeyError):
        AesGcmCipher(EnvKeyProvider(environ={}))


# --- AesGcmCipher ---


def test_encrypt_decrypt_roundtrip() -> None:
    cipher = _cipher()
    nonce, ciphertext = cipher.encrypt("transactions", "id-1", "BILLA DANKT 1234 €".encode())
    assert len(nonce) == 12
    assert b"BILLA" not in ciphertext
    assert cipher.decrypt("transactions", "id-1", nonce, ciphertext) == "BILLA DANKT 1234 €".encode()


def test_same_plaintext_gives_different_ciphertexts() -> None:
    cipher = _cipher()
    a = cipher.encrypt("transactions", "id-1", b"gleich")
    b = cipher.encrypt("transactions", "id-1", b"gleich")
    assert a[0] != b[0]
    assert a[1] != b[1]


@pytest.mark.parametrize(("table", "record_id"), [("accounts", "id-1"), ("transactions", "id-2")])
def test_other_aad_fails(table: str, record_id: str) -> None:
    cipher = _cipher()
    nonce, ciphertext = cipher.encrypt("transactions", "id-1", b"geheim")
    with pytest.raises(DecryptionError):
        cipher.decrypt(table, record_id, nonce, ciphertext)


def test_tampered_ciphertext_fails() -> None:
    cipher = _cipher()
    nonce, ciphertext = cipher.encrypt("transactions", "id-1", b"geheim")
    tampered = bytes([ciphertext[0] ^ 1]) + ciphertext[1:]
    with pytest.raises(DecryptionError):
        cipher.decrypt("transactions", "id-1", nonce, tampered)


def test_wrong_key_fails() -> None:
    nonce, ciphertext = _cipher(os.urandom(32)).encrypt("t", "1", b"geheim")
    with pytest.raises(DecryptionError):
        _cipher(os.urandom(32)).decrypt("t", "1", nonce, ciphertext)


def test_invalid_nonce_length_raises_decryption_error() -> None:
    cipher = _cipher()
    _, ciphertext = cipher.encrypt("t", "1", b"geheim")
    with pytest.raises(DecryptionError):
        cipher.decrypt("t", "1", b"", ciphertext)


def test_fingerprint_is_deterministic_hex() -> None:
    key = os.urandom(32)
    fp1 = _cipher(key).fingerprint("acc|2026-01-02|-1234|billa|1")
    fp2 = _cipher(key).fingerprint("acc|2026-01-02|-1234|billa|1")
    assert fp1 == fp2
    assert len(fp1) == 64
    int(fp1, 16)


def test_fingerprint_depends_on_key_and_input() -> None:
    cipher = _cipher()
    other = _cipher()
    assert cipher.fingerprint("a") != other.fingerprint("a")
    assert cipher.fingerprint("a") != cipher.fingerprint("b")


def test_fingerprint_key_differs_from_encryption_key() -> None:
    """Der Dedupe-Schlüssel ist ein eigener HKDF-Teilschlüssel, nicht der Hauptschlüssel selbst."""
    import hashlib
    import hmac

    key = os.urandom(32)
    plain_hmac = hmac.new(key, b"x", hashlib.sha256).hexdigest()
    assert _cipher(key).fingerprint("x") != plain_hmac
