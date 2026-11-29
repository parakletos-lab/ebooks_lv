# Books Sync metadata review

Rebuild the shared stack with the [local QA guide](../README.md). Sign in as QA Administrator and open `/admin/ebookslv/books/`.

1. Confirm the filter is below Books Sync and above the existing toolbar. All five sync actions remain present. A book's chevron appears before Book ID; a Mozello-only orphan has no expander.
2. Type three nonnumeric characters. Confirm no metadata search runs. Enter four or more characters from a stored title, author's name, or description, then use the separate Clear button and confirm the original list returns. Enter an exact short book ID and confirm it finds the original row.
3. Before expanding, check that rows in view are compared in the background (at most two requests at a time). A known mismatch should show its badge while collapsed, including after filtering to that book. Selecting All must not check books outside the viewport until you scroll to them. Reload and verify checked books still show the correct comparison. The app database caches parsed EPUB metadata; the library values are read fresh, and a replaced EPUB must be parsed again. Expand a checked book and verify the library and EPUB columns without a duplicate request. A missing or unreadable EPUB leaves the library values visible.
4. Check that unauthenticated and reader requests to the metadata endpoints are denied. Unknown Calibre IDs return 404 for an administrator.
5. For a synthetic book, compare the saved metadata and file before and after the review. Opening, filtering and collapsing must not modify them or contact Mozello. An amber Metadata differs badge appears after the background comparison, independently of the pink missing-price row.

With more than 100 QA books, confirm the row selector shows 25 by default and switches to 50, 100, and All. Search for a book beyond the first 25 to verify that filtering uses the full list and the selector limits only the visible rows.

For a QA fixture with both a price and a Mozello mapping, give the library series position `4` and the EPUB position `2.0`. Open the comparison: Title, Description, Series, and Series position stay first in that order; the other fields stay below. The checkbox column never moves. All four potentially editable fields start unchecked. A checkbox is disabled when its field cannot be updated, and read-only fields have an empty cell. **Update metadata** is disabled until a field is selected. Select Description, cancel once, then confirm it. Position must stay `4` and remain available for review. Try Title separately. Compare the same book ID, file hash, price, mapping, and linked data afterward. Confirm **Update metadata** stays visible but disabled for a matching or unreadable EPUB, and that stale or CSRF-invalid apply requests are rejected. Equivalent integer positions such as `2` and `2.0`, equivalent author lists, and values present only in the library should not trigger a difference. A different usable EPUB position can still be imported. If the series also differs, select it before selecting the EPUB position.

Check the local Mozello mock logs: the two successful saves send separate `PUT /v1/store/product/<handle>/` requests with exactly one translated field each and `options.text_update_mode` set to `merge`. Check that the other translation, price, URL, and visibility did not change. Repeat with a missing mock product: Calibre still saves, the UI reports the store failure separately, and no new product is created. Never point this scenario at production.

**Edit book** opens the selected book's regular edit page, including for a book without a readable EPUB. Verify the destination without saving a change.

For a meaningful difference, confirm **Ignore differences**. The badge should disappear and the expanded row should show that the library values were kept after a reload. No Calibre rows or EPUB bytes should change. Change the book or replace the EPUB in QA and confirm the old review no longer suppresses its differences.

Do not use the sync toolbar to test metadata review. It can change QA product and price fixtures independently of the filter.
