# Agent B – Speicher (Crypto- und Persistence-Adapter)

**Ausgeführt von:** Claude (Subagent B), parallel zu den Agents A, C, D, E
**Datum:** 2026-12-09

## Auftrag (gekürzt)
Crypto-Adapter (`EnvKeyProvider`, `AesGcmCipher`) und Persistence-Adapter (`SqliteRepository`) gegen die Ports
`KeyProvider`, `Cipher`, `Repository` bauen; Schema exakt nach architecture.md 7.4; `key_check`; atomares Speichern;
Tests inkl. „Klartext steht nicht in der DB-Datei“ und Performance (1000 Transaktionen < 3 s). Nur im eigenen Bereich arbeiten,
Verträge nicht ändern.

## Was gebaut wurde
| Datei | Inhalt |
|---|---|
| `backend/src/expense_tracker/adapters/outbound/crypto/key_provider.py` | `EnvKeyProvider(env_var="SET_MASTER_KEY", environ=None)`: Base64 strikt dekodieren (`validate=True`), genau 32 Bytes, sonst `MissingKeyError` mit deutscher Meldung und dem Befehl zum Erzeugen eines Schlüssels. Erzeugt nie selbst einen Schlüssel (ADR-018). |
| `backend/src/expense_tracker/adapters/outbound/crypto/aes_gcm.py` | `AesGcmCipher(key_provider)`: HKDF-SHA256 leitet zwei 32-Byte-Teilschlüssel ab (`info=b"set/enc/v1"`, `b"set/dedupe/v1"`); AES-256-GCM mit 12-Byte-Nonce aus `os.urandom`, AAD = `"{table}:{record_id}"`; `InvalidTag` → `DecryptionError`; `fingerprint` = HMAC-SHA256 hex (stdlib `hmac`) mit Dedupe-Schlüssel. |
| `backend/src/expense_tracker/adapters/outbound/persistence/sqlite_repository.py` | `SqliteRepository(db_path, cipher)`: Schema `meta` / `accounts` / `transactions` wie 7.4, `schema_version = "1"`, `key_check`; JSON-Serialisierung aller Felder außer `id` (und `dedupe_key`), dann verschlüsselt; `executemany` in einer Transaktion; Fingerabdruck-Abfrage in Chunks à 500; Lock + `check_same_thread=False`; WAL. |
| `.../crypto/__init__.py`, `.../persistence/__init__.py` | Exporte `AesGcmCipher`, `EnvKeyProvider`, `SqliteRepository`, `DuplicateFingerprintError`. |
| `backend/tests/adapters/crypto/test_crypto.py` | 21 Tests |
| `backend/tests/adapters/persistence/test_sqlite_repository.py` | 17 Tests |

## Entscheidungen
- **Kein Import des Crypto-Adapters im Persistence-Adapter** – er bekommt `Cipher` über den Port (architecture.md 9.4). `lint-imports` bestätigt das.
  Die Persistence-*Tests* nutzen dagegen den echten `AesGcmCipher`, weil „falscher Schlüssel“ und „Klartext nicht in der Datei“
  nur mit echter Verschlüsselung aussagekräftig sind (import-linter prüft nur `src`).
- **HKDF mit `salt=None`**: zulässig nach RFC 5869, der Hauptschlüssel ist bereits 256 Bit Zufall. Die `info`-Werte tragen eine Version (`v1`),
  damit ein späterer Wechsel (z. B. Passphrase/Argon2id, US-09) neue Teilschlüssel ableiten kann.
- **`key_check`** wird als `"<nonce-hex>:<ciphertext-hex>"` in `meta.value` (TEXT) gespeichert, AAD = `meta:key_check`.
  Bekannter Klartext: `b"smart-expense-tracker/key-check/v1"`. Falscher Schlüssel → `DecryptionError` „Der Schlüssel passt nicht zu dieser
  Datenbank …“, die Verbindung wird vor dem Werfen geschlossen.
- **Zeitstempel** werden als UTC-ISO-String gespeichert (aware Werte nach UTC umgerechnet, naive Werte als UTC interpretiert)
  und beim Laden immer als UTC-aware `datetime` zurückgegeben. Enums werden über `.value` gespeichert und mit `Category(...)` /
  `CategorySource(...)` zurückgewandelt.
- **Transaktionssteuerung:** `isolation_level=None` und explizites `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK` in einem Context-Manager,
  damit „alles oder nichts“ (ADR-029) im Code sichtbar ist und nicht vom impliziten Verhalten des `sqlite3`-Moduls abhängt.
- **Verschlüsselung außerhalb des Locks**, nur das Schreiben/Lesen der DB liegt unter dem Lock; so blockiert eine Verschlüsselung keine Lesezugriffe anderer Threads.
- **UNIQUE-Verletzung** in `add_transactions`: Rollback, dann `DuplicateFingerprintError(ApplicationError)` (im Adapter definiert, `code = "INTERNAL_ERROR"`,
  `from exc` verkettet). Grund: Die Anwendungsschicht darf `sqlite3` nicht importieren und könnte ein rohes `sqlite3.IntegrityError` daher nicht gezielt behandeln;
  über die Basisklasse `ApplicationError` kann sie es. Im Normalfall tritt der Fehler nicht auf, weil der Use Case vorher `existing_fingerprints` prüft
  (nur bei gleichzeitigem Import oder doppeltem Fingerabdruck im selben Stapel).
- **`update_transaction` für unbekannte ID** wirft `NotFound("TRANSACTION_NOT_FOUND", …)` statt still nichts zu tun.
- Lesereihenfolge von `list_*` = Einfügereihenfolge (`ORDER BY rowid`); Sortierung ist Sache der Domäne.

## Was nicht auf Anhieb funktionierte und wie es behoben wurde
- **Ruff meldete 2 Verstöße**, obwohl die Tests sofort grün waren:
  `PYI034` – `__enter__` war mit `-> SqliteRepository` annotiert statt `-> Self`; `C408` – im Test-Helfer `_tx` stand `dict(...)` statt eines Literals.
  Behoben mit `ruff check --fix --unsafe-fixes` (beide Änderungen geprüft: verhaltensneutral), danach „All checks passed“.
- Im ersten Entwurf des Zeitzonen-Tests stand ein Notbehelf `__import__("datetime").timezone(...)`, weil `timezone` nicht importiert war;
  vor dem ersten Testlauf durch einen ordentlichen Import ersetzt.
- **Designfrage statt Fehler:** Der erste Plan war, bei UNIQUE-Verletzung das rohe `sqlite3.IntegrityError` weiterzuwerfen. Beim Prüfen der
  import-linter-Verträge fiel auf, dass die Anwendungsschicht `sqlite3` gar nicht importieren darf – daher die Kapselung in `DuplicateFingerprintError` (s. o.).
- **WAL-Datei beim Klartext-Test:** Im WAL-Modus landen frische Schreibvorgänge zunächst in `expenses.db-wal`. Ein Test, der nur `expenses.db` liest,
  hätte Klartext in der WAL-Datei übersehen. Der Test liest daher alle Dateien `expenses.db*` – einmal bei offener Verbindung (WAL vorhanden) und einmal nach `close()`.

## Abweichungen von der Architektur
- Keine inhaltlichen. Ergänzungen im eigenen Bereich: `DuplicateFingerprintError`, `SchemaVersionError` (beide `ApplicationError`), `close()` / Context-Manager.

## Wünsche an den Vertrag (nicht umgesetzt, nur beschrieben)
- `application/errors.py` könnte einen eigenen Fehler für „Fingerabdruck existiert bereits“ (z. B. Code `IMPORT_CONFLICT`) bekommen;
  derzeit fängt Agent E ihn nur als allgemeinen `ApplicationError` (→ `INTERNAL_ERROR`).
- `Repository` hat keine `close()`-Methode; `bootstrap` (Agent E) sollte `SqliteRepository.close()` beim Herunterfahren aufrufen (FastAPI-Lifespan).

## Hinweise für die Verdrahtung (Agent E)
```python
cipher = AesGcmCipher(EnvKeyProvider())               # wirft MissingKeyError, wenn SET_MASTER_KEY fehlt/ungültig
repo = SqliteRepository(os.environ["SET_DB_PATH"], cipher)  # wirft DecryptionError bei falschem Schlüssel
domain_fingerprint = cipher.fingerprint(canonical)    # canonical aus domain/fingerprint.py
```
Beide Fehler sollten beim Start abgefangen, die `detail`-Meldung ausgegeben und der Prozess beendet werden.

## Testergebnis
- `pytest tests/adapters/crypto tests/adapters/persistence`: **38 Tests, alle grün** (21 Crypto, 17 Persistence; inkl. Thread-Test mit 8 Workern).
- `lint-imports`: 3 Verträge eingehalten, 0 verletzt.
- `ruff check` auf alle eigenen Dateien: keine Befunde.

## Gemessene Performance (NFR1)
1000 Transaktionen: Fingerabdrücke prüfen + verschlüsselt speichern (`executemany`, eine Transaktion) + alle laden und entschlüsseln:
**27–37 ms** (4 Läufe, Container, Python 3.13, cryptography 51.0.1). Grenze im Test: 3 s; NFR1-Budget: 10 s inkl. Parsing und Anzeige.
Ein Cache nach ADR-032 ist für die Speicherschicht nicht nötig.
