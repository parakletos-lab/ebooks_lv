#!/usr/bin/env python3
"""Give the QA user a purchase linked to a book in the sample library."""

import os

from cps import cli_param, ub

from app.services import books_sync, orders_service


def main() -> None:
    email = os.environ["QA_USER_EMAIL"]
    handle = os.environ["QA_ORDER_MZ_HANDLE"]
    book = books_sync.lookup_book_by_handle(handle)
    if not book:
        raise RuntimeError(f"QA library has no book with Mozello handle {handle!r}")

    cli_param.init()
    ub.init_db(cli_param.settings_path)
    try:
        orders_service.create_order(email, handle)
    except orders_service.OrderAlreadyExistsError:
        orders_service.list_orders()
    print(f"[qa] Purchase fixture for {email} links to book {book['book_id']}")
    ub.session.close()


if __name__ == "__main__":
    main()
