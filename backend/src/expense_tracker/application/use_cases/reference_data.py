"""Use Cases für Referenzdaten: Kategorien und Importformate (architecture.md 7.2, 8.7)."""
from __future__ import annotations

from dataclasses import dataclass

from expense_tracker.application.ports import FileParser
from expense_tracker.domain.categories import CATEGORY_LABELS, Category, CategoryKind, is_assignable, kind_of
from expense_tracker.domain.entities import ImportFormat


@dataclass(frozen=True, slots=True)
class CategoryInfo:
    id: Category
    label: str
    kind: CategoryKind
    assignable: bool


class ListCategories:
    def execute(self) -> list[CategoryInfo]:
        """Alle 12 Kategorien in der Reihenfolge aus architecture.md 7.2."""
        return [
            CategoryInfo(id=c, label=CATEGORY_LABELS[c], kind=kind_of(c), assignable=is_assignable(c))
            for c in Category
        ]


class ListImportFormats:
    def __init__(self, parser: FileParser) -> None:
        self._parser = parser

    def execute(self) -> list[ImportFormat]:
        return self._parser.formats()
