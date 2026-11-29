# Books Sync metadata review

Rebuild the shared stack with the [local QA guide](../README.md). Sign in as QA Administrator and open `/admin/ebookslv/books/`.

1. Confirm the filter is below Books Sync and above the existing toolbar. All five sync actions remain present. A book's chevron appears before Book ID; a Mozello-only orphan has no expander.
2. Type three nonnumeric characters. Confirm no metadata search runs. Enter four or more characters from a stored title, author's name, or description, then clear the filter. Enter an exact short book ID and confirm it finds the original row.
3. Expand a book with an EPUB. The server reads only this book on demand. Check the library and EPUB columns and the difference labels for authors, series and position. Collapse and reopen without a duplicate request. A missing or unreadable EPUB leaves the library values visible.
4. Check that unauthenticated and reader requests to the metadata endpoints are denied. Unknown Calibre IDs return 404 for an administrator.
5. For a synthetic book, compare the saved metadata and file before and after the review. Opening, filtering and collapsing must not modify them or contact Mozello.

With more than 100 QA books, confirm the row selector shows 25 by default and switches to 50, 100, and All. Search for a book beyond the first 25 to verify that filtering uses the full list and the selector limits only the visible rows.

Do not use the sync toolbar to test metadata review. It can change QA product and price fixtures independently of the filter.
