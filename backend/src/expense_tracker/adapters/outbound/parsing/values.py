"""Umwandlung einzelner Zellwerte (Datum, Betrag, Text). Reine Funktionen, keine I/O.

Alle Funktionen behandeln Eingaben ausschließlich als Daten: es wird nichts ausgewertet oder ausgeführt.
Fehler werden als `ValueError` mit deutscher, nutzerverständlicher Meldung gemeldet.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

# Leerraum, der in Beträgen vorkommen kann (normales, geschütztes und schmales geschütztes Leerzeichen).
_AMOUNT_SPACES = str.maketrans("", "", "   \t")
_UNICODE_MINUS = "−"
_MAX_DIGITS = 20
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]+")


def cell_text(value: object) -> str:
    """Zellwert als bereinigter Text: getrimmt, Steuerzeichen/Zeilenumbrüche durch Leerzeichen ersetzt."""
    if value is None:
        return ""
    text = value if isinstance(value, str) else str(value)
    return " ".join(_CONTROL_CHARS.sub(" ", text).split())


def _display(value: object) -> str:
    """Originalwert für Fehlermeldungen, gekürzt, damit Meldungen lesbar bleiben."""
    text = cell_text(value)
    return text if len(text) <= 40 else text[:37] + "…"


def parse_date(value: object, formats: tuple[str, ...]) -> date:
    """Datum aus Text (z. B. „01.10.2026“) oder aus einer XLSX-Datumszelle."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = cell_text(value)
    if not text:
        raise ValueError("Das Datum fehlt.")
    if isinstance(value, str):
        for fmt in formats:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
    raise ValueError(f"„{_display(value)}“ ist kein gültiges Datum.")


def _decimal_from_text(text: str, decimal_sep: str, thousands_sep: str) -> Decimal | None:
    compact = text.translate(_AMOUNT_SPACES).replace(_UNICODE_MINUS, "-")
    sign = ""
    if compact and compact[0] in "+-":
        sign, compact = compact[0], compact[1:]
    if not compact:
        return None
    t, d = re.escape(thousands_sep), re.escape(decimal_sep)
    # Entweder ohne Tausendertrennzeichen („1234,56“) oder korrekt gruppiert („1.234,56“).
    pattern = rf"(?:\d+|\d{{1,3}}(?:{t}\d{{3}})+)(?:{d}\d+)?" if thousands_sep else rf"\d+(?:{d}\d+)?"
    if not re.fullmatch(pattern, compact):
        return None
    normalized = compact.replace(thousands_sep, "") if thousands_sep else compact
    normalized = normalized.replace(decimal_sep, ".")
    try:
        return Decimal(sign + normalized)
    except InvalidOperation:  # pragma: no cover - durch das Muster ausgeschlossen
        return None


def _without_float_noise(cents: Decimal) -> Decimal:
    """Rundet Binär-Rauschen einer XLSX-Zahl auf den nächsten ganzen Cent (Phase 4, J-Testgenerierung).

    Excel speichert berechnete Zellen mit voller double-Genauigkeit: =0,1+0,2 steht als 0.30000000000000004 in der
    Datei, angezeigt wird 0,30. Ein solcher Wert liegt nur um Rechenungenauigkeit neben einem ganzen Cent; eine echte
    dritte Nachkommastelle (0,001 € = 0,1 Cent) liegt weit darüber und bleibt ein Fehler.
    Genauigkeit von double (ca. 15–17 Stellen): https://docs.python.org/3/tutorial/floatingpoint.html
    """
    nearest = cents.to_integral_value()
    tolerance = max(Decimal("1e-6"), abs(nearest) * Decimal("1e-12"))
    return nearest if abs(cents - nearest) <= tolerance else cents


def parse_amount_cents(value: object, decimal_sep: str = ",", thousands_sep: str = ".") -> int:
    """Betrag in ganzen Cent (int), ohne Float-Rundung.

    Text: „-1.234,56“ -> -123456. XLSX-Zahl: über `Decimal(str(value))`, damit 12.3 nicht zu 12.2999… wird.
    Mehr als zwei Nachkommastellen (ungleich 0) sind ein Fehler, statt still zu runden.
    """
    # bool ist in Python ein int – „TRUE“ in einer Betragsspalte ist aber kein Betrag (landet im Textzweig).
    if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
        try:
            amount: Decimal | None = Decimal(str(value))
        except InvalidOperation:
            amount = None
        if amount is not None and not amount.is_finite():
            amount = None
    else:
        text = cell_text(value)
        if not text:
            raise ValueError("Der Betrag fehlt.")
        amount = _decimal_from_text(text, decimal_sep, thousands_sep)
    # Mehr als 20 Ziffern ist kein realistischer Betrag; die Grenze hält außerdem die Multiplikation unten
    # exakt (Decimal rechnet standardmäßig mit 28 Stellen).
    if amount is None or len(amount.as_tuple().digits) > _MAX_DIGITS:
        raise ValueError(f"„{_display(value)}“ ist kein gültiger Betrag.")
    cents = amount * 100
    if isinstance(value, float):
        cents = _without_float_noise(cents)
    if cents != cents.to_integral_value():
        raise ValueError(f"„{_display(value)}“ hat mehr als zwei Nachkommastellen.")
    return int(cents)
