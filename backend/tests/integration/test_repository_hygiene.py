"""Agent G, Fehler G3: `.gitignore` darf Testdaten nicht verstecken, muss aber Laufzeitdaten ausschließen.

Ein frischer Klon hatte `tests/domain/data/nfr3_labeled.csv` nicht, weil das Muster `data/` jeden Ordner
dieses Namens ignorierte – der NFR3-Nachweis schlug dort mit FileNotFoundError fehl.
`git check-ignore`: https://git-scm.com/docs/git-check-ignore
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]


def _ignored(relative: str) -> bool:
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", relative], cwd=REPO_ROOT, check=False
    )
    return result.returncode == 0


pytestmark = pytest.mark.skipif(
    shutil.which("git") is None or not (REPO_ROOT / ".git").exists(), reason="kein Git-Repository"
)


@pytest.mark.parametrize(
    "relative",
    ["backend/tests/domain/data/nfr3_labeled.csv", "samples/george-girokonto-2026-10.csv", ".env.example"],
)
def test_project_files_are_not_ignored(relative: str) -> None:
    assert not _ignored(relative)


@pytest.mark.parametrize(
    "relative",
    [
        "data/expenses.db",
        "data/expenses.db-wal",
        "backend/data/expenses.db",
        "backend/data/expenses.db-shm",
        ".env",
        "backend/.env",
    ],
)
def test_runtime_data_and_secrets_are_ignored(relative: str) -> None:
    assert _ignored(relative)
