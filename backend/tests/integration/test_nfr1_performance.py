"""NFR1: 1000 Transaktionen importieren und anzeigen in unter 10 Sekunden (über HTTP, echte Adapter)."""
from __future__ import annotations

import logging
import time

from .conftest import AppFactory, create_account, upload

logger = logging.getLogger(__name__)

NFR1_LIMIT_SECONDS = 10.0


def test_nfr1_import_and_show_1000_transactions(make_client: AppFactory) -> None:
    client = make_client()
    acc = create_account(client, "Benchmark")
    start = time.perf_counter()
    result = upload(client, acc, "benchmark-1000.csv")
    t_import = time.perf_counter()
    page = client.get("/api/v1/transactions", params={"limit": 500})
    t_list = time.perf_counter()
    summary = client.get("/api/v1/summary/categories")
    end = time.perf_counter()

    assert result.status_code == 200, result.text
    assert result.json()["imported"] == 1000
    assert page.json()["total"] == 1000 and len(page.json()["items"]) == 500
    assert summary.status_code == 200
    total = end - start
    message = (
        f"NFR1: gesamt {total:.3f} s (Import {t_import - start:.3f} s, Liste {t_list - t_import:.3f} s, "
        f"Summen {end - t_list:.3f} s)"
    )
    logger.warning(message)
    print(message)
    assert total < NFR1_LIMIT_SECONDS, message
