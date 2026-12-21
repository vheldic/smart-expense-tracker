"""Fachliche Fehler. Jeder Fehler trägt einen stabilen Code aus architecture.md 8.8.

VERTRAG – nicht ändern ohne Abstimmung (siehe CLAUDE.md).
"""
from __future__ import annotations


class DomainError(Exception):
    code: str = "VALIDATION_ERROR"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class InvalidAccountName(DomainError):
    code = "VALIDATION_ERROR"


class CategoryNotAssignable(DomainError):
    code = "CATEGORY_NOT_ASSIGNABLE"
