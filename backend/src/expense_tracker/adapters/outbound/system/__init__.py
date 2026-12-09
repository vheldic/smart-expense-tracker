"""System-Adapter: Uhrzeit und ID-Erzeugung (Ports `Clock` und `IdGenerator`, architecture.md 9.4)."""
from expense_tracker.adapters.outbound.system.clock import SystemClock, Uuid4Generator

__all__ = ["SystemClock", "Uuid4Generator"]
