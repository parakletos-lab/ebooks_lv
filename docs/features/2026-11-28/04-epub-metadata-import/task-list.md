# EPUB metadata import task list

- [x] Confirm the translator and series requirements and 5-hour estimate in the accepted email.
- [x] Identify the upstream upload and EPUB parser paths in source.
- [x] Reproduce the gap through the normal QA upload with an authored EPUB and a rendered CSRF token. Before the fix, the translator was persisted as an author and the EPUB 3 series was missing.
- [x] Add an app-layer fix for the documented EPUB creator roles and single-series case without changing `calibre-web/`.
- [x] Rebuild QA and verify persisted upload results for synthetic EPUBs, including ordinary EPUBs and legacy series. Verify new uploads cannot rename a shared series. Remove and verify removal of temporary books.
- [x] Reproduce the issue on two authorized customer EPUBs and two synthetic equivalents. After the fix, the four uploads saved the expected authors, series names, and positions. Cleaned up all local QA copies. Customer files and one-off QA instructions stay outside the repository.
- [ ] Verify a production upload with authorized test data if needed. No production book was uploaded for this check; both customer examples passed in local QA.

## Bonus: refresh an existing book

Track this separately from the verified new-upload fix. Do not replace the EPUB or merge existing book records.

- [x] Verify current behavior in local QA. Uploading the same EPUB twice shows a duplicate warning but still creates a second book ID and file directory. Both temporary copies were removed.
- [x] Add a live filter to the existing Books Sync list, directly below its heading and above the current toolbar. Search stored book metadata, not ebook content, and keep the existing sync controls and behavior. Use four characters for text and allow an exact short numeric book ID.
- [x] Add a chevron in an unlabeled first column before Book ID. Expanding one row compares library metadata with its stored EPUB. Check rows in view in the background with at most two concurrent reads so the amber difference badge can appear before expansion. Reuse that result in the expanded row and explain missing or unreadable files. The check itself is read-only.
- [x] Test the [Books Sync comparison](../../../../.agents/skills/qa/references/qa/e2e/books_sync_metadata_review.md) in rebuilt local QA. The UI reviewer checked the supplied screenshots and found column movement on expansion. Fixed and verified stable columns at desktop and 780 px. The reviewer's browser could not open the local page; live checks ran separately in Playwright.
- [x] Add an Update metadata action and its explanatory text above the comparison, inside the expanded row. Preview translator removal only when the retained authors match the EPUB; update series and position only when the EPUB provides an unambiguous series and usable integer position.
- [x] Apply only the previewed changes to the chosen book. Require admin permission and CSRF and reject stale previews. Keep the book ID, file, price, Mozello mapping and purchase connections. Do not rename shared author or series records.
- [x] Add Ignore differences for a reviewed comparison and Edit book for manual corrections. Ignore differences does not change Calibre data and is reset by a relevant book or EPUB change. Verify both actions and update the [operator manual](../../../operator/books_management.md#26-review-or-correct-metadata-on-an-existing-book).
- [x] Verify the production Books Sync page visually in a signed-in Safari session. View comparisons without making test mutations.
- [ ] Deferred: offer a choice before saving a duplicate in the normal upload flow. Existing-book review is already available in Books Sync; regular upload behavior has not changed.
- [x] Verify local preview, cancel, CSRF, stale and replay handling, and actual updates. Confirm the existing mapped fixture kept its ID, EPUB bytes, path, price and Mozello identifier, and another book was unchanged.
- [ ] Verify an existing purchase link after updating a QA fixture with a test purchase, and include the result in the bonus report.

## Follow-up: choose fields and sync to Mozello

- [ ] Add unchecked field choices for applicable, non-empty EPUB differences. Keep Update metadata disabled until a field is selected. Submit the selected keys and comparison revision and validate the selection against the latest server preview.
- [ ] Extend comparison and persistence to the remaining supported fields in the table. Check title and author changes through the existing Calibre editing flow so file paths and shared metadata stay consistent.
- [ ] After a successful library save, use the Mozello service to update the selected title or description on the linked product. Preserve the other languages and store settings.
- [ ] Show verified sync, out-of-sync, or unconfirmed status. Add a retry that sends the current library values. Keep local edits when the remote step fails.
- [ ] Verify a library-only change, a successful text sync, a store rejection, an ambiguous timeout, and a successful retry in local QA. Confirm that different languages and unrelated product fields are preserved.
