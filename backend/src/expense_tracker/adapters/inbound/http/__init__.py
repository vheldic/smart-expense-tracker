"""HTTP-Adapter (FastAPI): Router unter /api/v1, Schemas, Fehlerabbildung (ADR-012, ADR-024, ADR-028)."""
from expense_tracker.adapters.inbound.http.app import create_app
from expense_tracker.adapters.inbound.http.dependencies import ApiDependencies

__all__ = ["ApiDependencies", "create_app"]
