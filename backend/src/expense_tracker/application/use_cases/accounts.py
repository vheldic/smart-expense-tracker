"""Use Cases „Konto anlegen“ und „Konten auflisten“ (US-01, architecture.md 8.7)."""
from __future__ import annotations

from expense_tracker.application.errors import AccountNameTaken
from expense_tracker.application.ports import Clock, IdGenerator, Repository
from expense_tracker.domain.accounts import account_name_key, validate_account_name
from expense_tracker.domain.entities import Account


class CreateAccount:
    def __init__(self, repository: Repository, clock: Clock, ids: IdGenerator) -> None:
        self._repository = repository
        self._clock = clock
        self._ids = ids

    def execute(self, name: str) -> Account:
        """Prüft den Namen (InvalidAccountName) und die Eindeutigkeit (AccountNameTaken), legt das Konto an."""
        cleaned = validate_account_name(name)
        key = account_name_key(cleaned)
        if any(account_name_key(existing.name) == key for existing in self._repository.list_accounts()):
            raise AccountNameTaken(f"Ein Konto mit dem Namen „{cleaned}“ gibt es bereits.")
        account = Account(id=self._ids.new_id(), name=cleaned, created_at=self._clock.now())
        self._repository.add_account(account)
        return account


class ListAccounts:
    def __init__(self, repository: Repository) -> None:
        self._repository = repository

    def execute(self) -> list[Account]:
        """Konten in Anlagereihenfolge."""
        return sorted(self._repository.list_accounts(), key=lambda account: account.created_at)
