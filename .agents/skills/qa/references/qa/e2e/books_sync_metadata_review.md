# Books Sync metadata review

Rebuild the shared stack with the [local QA guide](../README.md). Sign in as QA Administrator and open `/admin/ebookslv/books/`.

1. Confirm the filter is below Books Sync and above the existing toolbar. All five sync actions remain present. A book's chevron appears before Book ID; a Mozello-only orphan has no expander.
2. Type three nonnumeric characters. Confirm no metadata search runs. Enter four or more characters from a stored title, author's name, or description, then use the separate Clear button and confirm the original list returns. Enter an exact short book ID and confirm it finds the original row.
3. Before expanding, check that rows in view are compared in the background (at most two requests at a time). A known mismatch should show its badge while collapsed, including after filtering to that book. Selecting All must not check books outside the viewport until you scroll to them. Reload and verify checked books still show the correct comparison. The app database caches parsed EPUB metadata; the library values are read fresh, and a replaced EPUB must be parsed again. Expand a checked book and verify the library and EPUB columns without a duplicate request. A missing or unreadable EPUB leaves the library values visible.
4. Check that unauthenticated and reader requests to the metadata endpoints are denied. Unknown Calibre IDs return 404 for an administrator.
5. For a synthetic book, compare the saved metadata and file before and after the review. Opening, filtering and collapsing must not modify them or contact Mozello. An amber Metadata differs badge appears after the background comparison, independently of the pink missing-price row.

With more than 100 QA books, confirm the row selector shows 25 by default and switches to 50, 100, and All. Search for a book beyond the first 25 to verify that filtering uses the full list and the selector limits only the visible rows.

For a QA fixture with both a price and a Mozello mapping, open its comparison and check which fields are marked Will update. Cancel once, then confirm **Update metadata**. Compare the same book ID, file hash, price, mapping, and linked data afterward. Confirm the button is absent for a matching or unreadable EPUB, and that stale or CSRF-invalid apply requests are rejected.

Do not use the sync toolbar to test metadata review. It can change QA product and price fixtures independently of the filter.
