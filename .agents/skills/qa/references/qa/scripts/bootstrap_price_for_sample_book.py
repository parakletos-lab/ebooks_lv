#!/usr/bin/env python3
"""Seed a deterministic Mozello price in Calibre custom column.

This enables stable UI checks for price formatting on the book details page.

Idempotent: re-running sets the same value again.
"""

from __future__ import annotations

import json

from app.services import books_sync


def main() -> int:
    book_id = 3
    price = 6.5
    paid_ok = books_sync.set_mz_price(book_id, price)
    free_ok = books_sync.set_mz_price(5, 0)
    ok = paid_ok and free_ok
    print(
        json.dumps(
            {
                "status": "ok" if ok else "skipped",
                "book_id": book_id,
                "mz_price": price,
            }
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
