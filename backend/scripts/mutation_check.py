"""Gezielte Mutationsanalyse (Phase 4, docs/testing.md): Erkennen die Tests eingebaute Fehler?

Jede Mutante ist ein typischer Programmierfehler an einer fachlich oder sicherheitskritischen Stelle
(Anforderungen, ADRs, docs/implementation.md Abschnitt 11). Eine Mutante gilt als „erkannt“, wenn mindestens
ein Test fehlschlägt. Überlebt sie, prüft die Testsuite diese Eigenschaft nicht – unabhängig davon, wie hoch die
Testabdeckung ist.

Das Skript arbeitet in einer temporären Kopie von `backend/` und `samples/`; der Arbeitsbereich wird nie
verändert. Pro Lauf ein frischer Bytecode-Cache (PYTHONPYCACHEPREFIX), damit nie veralteter Code getestet wird.

Aufruf im Ordner backend/:
    python scripts/mutation_check.py              # alle Mutanten, Tabelle in Markdown
    python scripts/mutation_check.py --only M04,M30
    python scripts/mutation_check.py --list
    python scripts/mutation_check.py --frontend   # Frontend-Mutanten mit Vitest (Node und npm ci nötig)
    python scripts/mutation_check.py --only M11,M12 --tests tests/integration/test_list_summary_consistency.py
        (prüft, ob bestimmte Tests ALLEIN die Mutanten erkennen – zur Bewertung neuer Tests)
Exit-Code 1, wenn eine Mutante überlebt.

Idee der Mutationsanalyse: https://en.wikipedia.org/wiki/Mutation_testing
pytest-Exit-Codes: https://docs.pytest.org/en/stable/reference/exit-codes.html
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND.parent
PACKAGE = Path("backend/src/expense_tracker")


@dataclass(frozen=True)
class Mutant:
    id: str
    file: str  # relativ zu src/expense_tracker
    replacements: tuple[tuple[str, str], ...]
    description: str  # was der eingebaute Fehler fachlich bedeutet
    requirement: str  # Anforderung/Entscheidung, die verletzt wird


def _m(id_: str, file: str, old: str, new: str, description: str, requirement: str) -> Mutant:
    return Mutant(id_, file, ((old, new),), description, requirement)


MUTANTS: tuple[Mutant, ...] = (
    # --- Verschlüsselung (NFR2) ---
    _m("M01", "adapters/outbound/crypto/aes_gcm.py",
       "nonce = os.urandom(NONCE_LENGTH_BYTES)", "nonce = bytes(NONCE_LENGTH_BYTES)",
       "Feste Nonce bei jeder Verschlüsselung", "NFR2, ADR-014"),
    Mutant("M02", "adapters/outbound/crypto/aes_gcm.py", (
        ("self._aead.encrypt(nonce, plaintext, _aad(table, record_id))", "self._aead.encrypt(nonce, plaintext, None)"),
        ("self._aead.decrypt(nonce, ciphertext, _aad(table, record_id))", "self._aead.decrypt(nonce, ciphertext, None)"),
    ), "AAD fehlt: Chiffrate lassen sich zwischen Datensätzen tauschen", "NFR2, ADR-027"),
    _m("M03", "adapters/outbound/crypto/aes_gcm.py",
       "derive_subkey(master_key, INFO_DEDUPE)", "derive_subkey(master_key, INFO_ENCRYPTION)",
       "Gleicher Teilschlüssel für Verschlüsselung und Fingerabdruck", "ADR-027"),
    _m("M04", "adapters/outbound/crypto/key_provider.py",
       "if len(key) != KEY_LENGTH_BYTES:", "if False:",
       "Schlüssel beliebiger Länge wird akzeptiert", "NFR2, ADR-018"),
    _m("M05", "adapters/outbound/persistence/sqlite_repository.py",
       "self._verify_key_check(key_check)", "pass",
       "Falscher Schlüssel wird beim Start nicht erkannt", "ADR-018"),
    _m("M06", "adapters/outbound/persistence/sqlite_repository.py",
       'self._conn.execute("ROLLBACK")', 'self._conn.execute("COMMIT")',
       "Fehler beim Speichern schreibt Teilimport fest", "ADR-029 (alles oder nichts)"),
    # --- Duplikaterkennung (US-05) ---
    _m("M07", "domain/fingerprint.py",
       "|{normalized_text}|{occurrence}\"", "|{normalized_text}|1\"",
       "Vorkommens-Nr. ignoriert: zwei gleiche Buchungen am selben Tag gelten als Duplikat", "US-05, ADR-021"),
    _m("M08", "domain/fingerprint.py",
       'return f"{account_id}|', 'return f"{0}|',
       "Konto fehlt im Fingerabdruck: gleiche Buchung auf zwei Konten gilt als Duplikat", "US-05, ADR-021"),
    _m("M09", "application/use_cases/import_transactions.py",
       "known = self._repository.existing_fingerprints(fingerprints)", "known: set[str] = set()",
       "Vorhandene Buchungen werden beim Re-Import nicht übersprungen", "US-05"),
    _m("M10", "domain/fingerprint.py",
       'return " ".join(text.split())', "return text.strip()",
       "Text wird ohne Zusammenfassen von Leerraum verglichen", "US-05, ADR-027"),
    # --- Filter, Seiten, Summen (US-04) ---
    _m("M11", "domain/query.py",
       "tx.booking_date >= flt.date_from", "tx.booking_date > flt.date_from",
       "Startdatum des Filters exklusiv", "US-04"),
    _m("M12", "domain/query.py",
       "tx.booking_date <= flt.date_to", "tx.booking_date < flt.date_to",
       "Enddatum des Filters exklusiv", "US-04"),
    _m("M13", "domain/query.py",
       "        if tx.category is Category.INCOME:\n            continue\n", "",
       "Eingänge (INCOME) zählen in den Ausgabensummen mit", "US-02, US-04"),
    _m("M14", "domain/query.py",
       "sums.get(tx.category, 0) - tx.amount_cents", "sums.get(tx.category, 0) + abs(tx.amount_cents)",
       "Erstattung erhöht die Ausgaben statt sie zu mindern", "US-04, architecture.md 8.6"),
    _m("M15", "domain/query.py",
       "key=lambda item: (-item.total_cents,", "key=lambda item: (item.total_cents,",
       "Summen aufsteigend statt absteigend sortiert", "architecture.md 8.6"),
    _m("M16", "domain/query.py",
       "total=len(transactions)", "total=min(len(transactions), limit)",
       "Gesamtzahl zählt nur die aktuelle Seite", "US-04, architecture.md 8.4"),
    _m("M17", "application/use_cases/queries.py",
       "summarize_by_category(apply_filter(self._repository.list_transactions(), flt))",
       "summarize_by_category(self._repository.list_transactions())",
       "Summen ignorieren die Filter der Liste", "US-04, US-06"),
    _m("M18", "adapters/inbound/http/routes.py",
       "categories=frozenset(categories) if categories else None",
       "categories=frozenset(categories) if categories else frozenset()",
       "Ohne Kategorie-Filter wird nichts angezeigt", "US-04"),
    _m("M19", "adapters/inbound/http/routes.py",
       "if date_from is not None and date_to is not None and date_from > date_to:", "if False:",
       "Zeitraum „von nach bis“ wird still als leere Liste beantwortet", "US-04, NFR4"),
    # --- Kategorisierung (US-02) ---
    _m("M20", "domain/categorization.py",
       "if compiled.needs_context and not _has_merchant_context(", "if False and not _has_merchant_context(",
       "Händlernamen, die auch Personennamen sind, treffen ohne Kontext („Maria Hofer“)", "US-02, NFR3"),
    _m("M21", "domain/categorization.py",
       "rank = (-compiled.length, found.start(), entry.pattern)",
       "rank = (compiled.length, found.start(), entry.pattern)",
       "Kürzestes statt längstes Muster gewinnt", "US-02"),
    _m("M22", "domain/categorization.py",
       "if is_inflow and _has_income_keyword(text):", "if _has_income_keyword(text):",
       "Gehalts-Stichwort macht auch Ausgaben zu INCOME", "US-02"),
    _m("M23", "domain/categorization.py",
       "    if hit is not None:\n        return hit.category", "    if hit is not None and not is_inflow:\n        return hit.category",
       "Erstattung eines Händlers wird INCOME statt Händlerkategorie", "US-02, architecture.md 8.6"),
    _m("M24", "domain/categorization.py",
       '_LEFT_BOUNDARY = r"(?<![^\\W_])"', '_LEFT_BOUNDARY = r""',
       "Muster trifft mitten im Wort („spar“ in „Sparkasse“)", "US-02, NFR3"),
    # --- Import (US-01, ADR-029) ---
    _m("M25", "adapters/outbound/parsing/mapped_file_parser.py",
       "        if errors:\n            bad_rows", "        if False:\n            bad_rows",
       "Fehlerhafte Zeilen werden still übersprungen", "US-01, ADR-029"),
    _m("M26", "adapters/outbound/parsing/mapped_file_parser.py",
       "                errors.extend(row_errors)\n", "                errors.extend(row_errors)\n                break\n",
       "Nur die erste fehlerhafte Zeile wird gemeldet", "ADR-029, NFR4"),
    _m("M27", "adapters/outbound/parsing/values.py",
       "if cents != cents.to_integral_value():", "if False:",
       "Mehr als zwei Nachkommastellen werden still abgeschnitten", "US-01, CLAUDE.md Regel 4"),
    _m("M28", "adapters/outbound/parsing/values.py",
       'raise ValueError(f"„{_display(value)}“ ist kein gültiges Datum.")', "return date(1970, 1, 1)",
       "Ungültiges Datum wird durch ein Ersatzdatum ersetzt", "US-01, ADR-029"),
    # --- Sicherheit und Fehlerausgabe (ADR-024, NFR4, CLAUDE.md Regel 8) ---
    _m("M29", "adapters/inbound/http/middleware.py",
       "if host_name(raw) not in self.allowed:", "if False:",
       "Host-Prüfung abgeschaltet (DNS-Rebinding)", "ADR-024"),
    _m("M30", "adapters/inbound/http/middleware.py",
       "_HOST_HEADER.fullmatch(header_value", "_HOST_HEADER.match(header_value",
       "Host-Header nur am Anfang geprüft („localhost:8000@evil.example“)", "ADR-024 (Fund F4)"),
    _m("M31", "adapters/inbound/http/middleware.py",
       "if length is not None and length.isdigit() and int(length) > self.max_body_bytes:", "if False:",
       "Zu große Uploads werden erst nach vollständigem Lesen abgelehnt", "architecture.md 8.3"),
    _m("M32", "adapters/inbound/http/routes.py",
       "if total > max_bytes:", "if total > max_bytes + 64 * 1024:",
       "Upload-Limit im Endpunkt ungenau", "architecture.md 8.3"),
    _m("M33", "adapters/inbound/http/problems.py",
       'logger.exception("Unerwarteter Fehler", exc_info=exc)\n    return problem_response("INTERNAL_ERROR", INTERNAL_DETAIL)',
       'logger.exception("Unerwarteter Fehler", exc_info=exc)\n    return problem_response("INTERNAL_ERROR", str(exc))',
       "Unerwartete Fehler geben interne Details nach außen", "CLAUDE.md Regel 8"),
    _m("M34", "adapters/inbound/http/problems.py",
       "exc.detail)\n        return problem_response(\"INTERNAL_ERROR\", INTERNAL_DETAIL)",
       "exc.detail)\n        return problem_response(\"INTERNAL_ERROR\", exc.detail)",
       "Interne Anwendungsfehler (z. B. Entschlüsselung) geben Details nach außen", "CLAUDE.md Regel 8"),
    _m("M35", "bootstrap/config.py",
       "if host not in ALLOWED_BIND_HOSTS:", "if False:",
       "Backend darf an 0.0.0.0 binden", "ADR-024"),
    # --- Konten und manuelle Korrektur (US-01, US-03) ---
    _m("M36", "application/use_cases/categories.py",
       "if not is_assignable(category):", "if False:",
       "INCOME/UNKNOWN lassen sich manuell zuweisen", "US-03, architecture.md 7.3"),
    _m("M37", "application/use_cases/categories.py",
       "category_source=CategorySource.MANUAL", "category_source=current.category_source",
       "Manuelle Korrektur wird nicht als „manuell“ markiert", "US-03, ADR-022"),
    _m("M38", "application/use_cases/accounts.py",
       "if any(account_name_key(existing.name) == key", "if any(existing.name == cleaned",
       "Kontonamen unterscheiden Groß-/Kleinschreibung", "US-01, architecture.md 7.1"),
    _m("M39", "domain/accounts.py",
       'if any(unicodedata.category(ch) == "Cc" for ch in cleaned):', "if False:",
       "Steuerzeichen im Kontonamen erlaubt", "architecture.md 7.1"),
    _m("M40", "adapters/outbound/parsing/readers.py",
       "read_only=True, data_only=True", "read_only=True, data_only=False",
       "XLSX: Formeln statt berechneter Werte gelesen", "US-01, ADR-019"),
    # --- Ergänzt in Phase 4 nach den Funden R2/R3 (Rot-Nachweis für die neuen Tests) ---
    _m("M41", "adapters/outbound/parsing/readers.py",
       "    check_xlsx_uncompressed_size(content, max_uncompressed)\n", "",
       "XLSX wird ohne Größenprüfung entpackt (ZIP-Bombe)", "Review R2, architecture.md 8.3"),
    _m("M42", "adapters/outbound/parsing/mapped_file_parser.py",
       "        if len(text) > MAX_TEXT_LENGTH:", "        if False:",
       "Text beliebiger Länge wird gespeichert", "Review R3, ADR-029"),
    _m("M43", "adapters/outbound/parsing/values.py",
       "        cents = _without_float_noise(cents)", "        pass",
       "Von Excel berechneter Betrag (0.30000000000000004) lässt den Import scheitern", "US-01 (Review R1)"),
)


FRONTEND_MUTANTS: tuple[Mutant, ...] = (
    # Dateien relativ zu frontend/src
    _m("F01", "format.ts",
       "return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]))", "return new Date(iso)",
       "Datum als UTC-Mitternacht gelesen: westlich von UTC erscheint der Vortag", "US-04 (Anzeige)"),
    _m("F02", "format.ts",
       "return `${y}-${m}-${d}`", "return date.toISOString().slice(0, 10)",
       "Filterdatum über toISOString: Tagesgrenze verschiebt sich je nach Zeitzone", "US-04"),
    _m("F03", "format.ts",
       "  text: 'Partner/Buchungstext',\n", "",
       "Feld „text“ ohne Beschriftung (Fehler G4 aus Phase 3)", "NFR4"),
    _m("F04", "api/client.ts",
       "for (const v of value) search.append(key, String(v))", "search.append(key, String(value[0]))",
       "Bei mehreren Kategorien/Konten wird nur die erste gesendet", "US-04"),
    _m("F05", "api/client.ts",
       "if (value === undefined || value === null || value === '') continue",
       "if (value === undefined || value === null) continue",
       "Leere Werte werden als leere Parameter gesendet", "US-04"),
    _m("F06", "api/client.ts",
       "summary/categories${buildQuery(filterParams(filter))}", "summary/categories",
       "Summen werden ohne Filter geladen", "US-04, US-06"),
    _m("F07", "api/client.ts",
       "if ([502, 503, 504].includes(response.status)) {", "if (false) {",
       "Proxy-Fehler ohne Hinweis „Backend nicht erreichbar“", "NFR4"),
    _m("F08", "App.vue",
       "    if (seq !== txSeq) return\n    items.value = page.items", "    items.value = page.items",
       "Verspätete ältere Antwort überschreibt neuere Liste", "US-04"),
    _m("F09", "App.vue",
       "    void loadSummary()\n    toast.add({\n      severity: 'success'",
       "    toast.add({\n      severity: 'success'",
       "Summen nach Kategorie-Korrektur nicht neu geladen", "US-03 (sofort sichtbar)"),
    _m("F10", "App.vue",
       "watch(apiFilter, () => {\n  offset.value = 0", "watch(apiFilter, () => {\n  offset.value = offset.value",
       "Neuer Filter bleibt auf alter Seite (leere Tabelle)", "US-04"),
    _m("F11", "components/ImportPanel.vue",
       "    if (!accountId.value && list.length === 1) accountId.value = list[0]?.id ?? null\n", "",
       "Einziges Konto wird nicht vorausgewählt (ein Klick mehr)", "NFR4"),
    _m("F12", "components/ImportPanel.vue",
       "    file.value = null\n    if (fileInput.value)", "    if (fileInput.value)",
       "Datei bleibt nach Import gewählt – versehentlicher Doppelimport", "US-01"),
    _m("F13", "components/TransactionTable.vue",
       "if (value && value !== row.category)", "if (value)",
       "Gleiche Kategorie erneut gewählt löst Änderung aus (Herkunft wird „manuell“)", "US-03, ADR-022"),
    _m("F14", "components/ProblemMessage.vue",
       '<div class="problem-detail">{{ error.detail }}</div>', '<div class="problem-detail" v-html="error.detail"></div>',
       "Fehlermeldung als HTML gerendert (XSS über Dateiinhalt)", "NFR2, Sicherheit"),
    _m("F15", "components/CreateAccountDialog.vue",
       "err.code === 'ACCOUNT_NAME_TAKEN' ? 'Name bereits vergeben.' : err.detail", "err.detail",
       "Vergebener Name ohne eigene Meldung", "NFR4"),
    _m("F16", "components/CreateAccountDialog.vue",
       "api.createAccount({ name: trimmed.value })", "api.createAccount({ name: name.value })",
       "Kontoname mit Leerzeichen an den Rändern gesendet", "US-01"),
)

RunTests = Callable[[list[str]], subprocess.CompletedProcess[str]]


def _copy_workspace(target: Path) -> None:
    ignore = shutil.ignore_patterns("__pycache__", "*.egg-info", ".pytest_cache", ".coverage*", "htmlcov")
    shutil.copytree(BACKEND / "src", target / "backend" / "src", ignore=ignore)
    shutil.copytree(BACKEND / "tests", target / "backend" / "tests", ignore=ignore)
    shutil.copy2(BACKEND / "pyproject.toml", target / "backend" / "pyproject.toml")
    shutil.copytree(REPO_ROOT / "samples", target / "samples", ignore=ignore)
    # Vertragstests (tests/integration/test_contract.py) vergleichen mit OpenAPI-Dokument und Frontend-Typen.
    for relative in ("docs/openapi.json", "frontend/src/api/types.ts"):
        (target / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / relative, target / relative)


def _pytest(work: Path, extra: list[str]) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as pycache:
        env = {
            **os.environ,
            "PYTHONPYCACHEPREFIX": pycache,
            "PYTHONPATH": str(work / "backend" / "src"),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-o",
               "addopts=--import-mode=importlib -q", *extra]
        return subprocess.run(cmd, cwd=work / "backend", env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=900, check=False)


@contextmanager
def _backend_workspace() -> Iterator[tuple[Path, RunTests]]:
    with tempfile.TemporaryDirectory(prefix="set-mutation-") as tmp:
        work = Path(tmp)
        _copy_workspace(work)
        # Gegenprobe: importiert wird die Kopie, nicht das Original.
        check = subprocess.run(
            [sys.executable, "-c", "import expense_tracker; print(expense_tracker.__file__)"],
            cwd=work / "backend", env={**os.environ, "PYTHONPATH": str(work / "backend" / "src")},
            capture_output=True, text=True, check=False,
        )
        if not Path(check.stdout.strip()).resolve().is_relative_to(work.resolve()):
            raise SystemExit(f"Abbruch: importiert wird {check.stdout.strip()!r} statt der Kopie.")
        yield work / PACKAGE, lambda extra: _pytest(work, extra)


@contextmanager
def _frontend_workspace() -> Iterator[tuple[Path, RunTests]]:
    """Kopie von src/ und tests/ IM Ordner frontend/, damit Node die Pakete aus frontend/node_modules findet."""
    frontend = REPO_ROOT / "frontend"
    node = shutil.which("node")
    vitest = frontend / "node_modules" / "vitest" / "vitest.mjs"
    if node is None or not vitest.is_file():
        raise SystemExit("Abbruch: node oder frontend/node_modules fehlt (vorher `npm ci` im Ordner frontend).")
    work = Path(tempfile.mkdtemp(prefix=".mutation-", dir=frontend))
    try:
        for name in ("src", "tests"):
            shutil.copytree(frontend / name, work / name)
        for name in ("vite.config.ts", "vitest.config.ts", "tsconfig.json", "package.json"):
            shutil.copy2(frontend / name, work / name)
        env = {**os.environ, "NO_COLOR": "1", "FORCE_COLOR": "0"}

        def run(extra: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run([node, str(vitest), "run", *extra], cwd=work, env=env, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=900, check=False)

        yield work / "src", run
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _apply(text: str, mutant: Mutant) -> str:
    crlf = "\r\n" in text
    for old, new in mutant.replacements:
        if crlf:
            old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"{mutant.id}: Ausgangstext {count}-mal statt genau einmal gefunden: {old!r}")
        text = text.replace(old, new)
    return text


def _first_failure(output: str) -> str:
    # pytest: „FAILED tests/…“ (nicht mitgeschnittene Logzeilen „ERROR    logger…“); Vitest: „ FAIL  tests/… > …“.
    for line in output.splitlines():
        if line.startswith(("FAILED tests/", "ERROR tests/")):
            return line.split(" ", 1)[1].split(" - ", 1)[0].removeprefix("tests/")
        if line.strip().startswith("FAIL ") and "tests/" in line:
            return line.strip().removeprefix("FAIL").strip().removeprefix("tests/")
    return ""


def run_mutant(base: Path, mutant: Mutant, run_tests: RunTests, fail_fast: list[str]) -> tuple[str, float, str]:
    target = base / mutant.file
    original = target.read_bytes()
    target.write_bytes(_apply(original.decode("utf-8"), mutant).encode("utf-8"))
    try:
        start = time.perf_counter()
        result = run_tests(fail_fast)
        seconds = time.perf_counter() - start
    finally:
        target.write_bytes(original)
    if result.returncode == 0:
        return "überlebt", seconds, ""
    if result.returncode == 1:
        return "erkannt", seconds, _first_failure(result.stdout + "\n" + result.stderr)  # Vitest: stderr
    return f"ungültig (Exit {result.returncode})", seconds, result.stdout[-300:]


def main() -> int:
    # Windows-Konsolen nutzen sonst cp1252 und zeigen Umlaute falsch an.
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frontend", action="store_true", help="Frontend-Mutanten mit Vitest statt Backend")
    parser.add_argument("--only", help="Kommagetrennte Mutanten-IDs, z. B. M04,M30")
    parser.add_argument("--list", action="store_true", help="Nur die Mutanten auflisten")
    parser.add_argument("--tests", nargs="*", default=[], help="Nur diese Testdateien/-knoten ausführen")
    args = parser.parse_args()

    catalogue = FRONTEND_MUTANTS if args.frontend else MUTANTS
    selected = list(catalogue)
    if args.only:
        wanted = {part.strip().upper() for part in args.only.split(",")}
        selected = [m for m in catalogue if m.id in wanted]
    if args.list:
        for m in selected:
            print(f"{m.id}  {m.file:55}  {m.description}")
        return 0

    workspace = _frontend_workspace() if args.frontend else _backend_workspace()
    fail_fast = ["--bail=1", *args.tests] if args.frontend else ["-x", *args.tests]
    with workspace as (base, run_tests):
        baseline = run_tests(args.tests)
        if baseline.returncode != 0:
            print("Abbruch: Die Tests sind schon ohne Mutation rot.\n" + baseline.stdout[-2000:], file=sys.stderr)
            return 2

        print("| ID | Eingebauter Fehler | Anforderung | Ergebnis | Erkannt durch (erster roter Test) | Dauer |")
        print("|---|---|---|---|---|---|")
        survivors = 0
        for mutant in selected:
            status, seconds, detail = run_mutant(base, mutant, run_tests, fail_fast)
            survivors += status == "überlebt"
            mark = {"erkannt": "✅ erkannt", "überlebt": "❌ überlebt"}.get(status, status)
            shown = f"`{detail}`" if detail else "–"
            print(f"| {mutant.id} | {mutant.description} | {mutant.requirement} | {mark} | {shown} | "
                  f"{seconds:.1f} s |", flush=True)
        killed = len(selected) - survivors
        print(f"\nMutationswert: {killed}/{len(selected)} erkannt = {killed / len(selected):.0%}")
    return 1 if survivors else 0


if __name__ == "__main__":
    sys.exit(main())
