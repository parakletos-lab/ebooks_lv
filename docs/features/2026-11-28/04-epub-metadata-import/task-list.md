# EPUB metadata import task list

- [x] Confirm the translator and series requirements and 5-hour estimate in the accepted email.
- [x] Identify the upstream upload and EPUB parser paths in source.
- [x] Reproduce the gap through the normal QA upload with an authored EPUB and a rendered CSRF token. Before the fix, the translator was persisted as an author and the EPUB 3 series was missing.
- [x] Add an app-layer fix for the documented EPUB creator roles and single-series case without changing `calibre-web/`.
- [x] Rebuild QA and verify persisted upload results for synthetic EPUBs, including ordinary EPUBs and legacy series. Verify new uploads cannot rename a shared series. Remove and verify removal of temporary books.
- [x] Reproduce the issue on two authorized customer EPUBs and two synthetic equivalents. After the fix, the four uploads saved the expected authors, series names, and positions. Cleaned up all local QA copies. Customer files and one-off QA instructions stay outside the repository.
- [ ] Verify the production upload after the combined release with authorized test data.

## Bonus: refresh an existing book

Track this separately from the verified new-upload fix. Do not replace the EPUB or merge existing book records.

- [x] Verify current behavior in local QA. Uploading the same EPUB twice shows a duplicate warning but still creates a second book ID and file directory. Both temporary copies were removed.
- [x] Add a live filter to the existing Books Sync list, directly below its heading and above the current toolbar. Search stored book metadata, not ebook content, and keep the existing sync controls and behavior. Use four characters for text and allow an exact short numeric book ID.
- [x] Add a chevron in an unlabeled first column before Book ID. Expanding one row compares library metadata with its stored EPUB. Check rows in view in the background with at most two concurrent reads so the amber difference badge can appear before expansion. Reuse that result in the expanded row and explain missing or unreadable files. The check itself is read-only.
- [x] Test the [Books Sync comparison](../../../../.agents/skills/qa/references/qa/e2e/books_sync_metadata_review.md) in rebuilt local QA. The UI reviewer checked the supplied screenshots and found column movement on expansion. Fixed and verified stable columns at desktop and 780 px. The reviewer's browser could not open the local page; live checks ran separately in Playwright.
- [x] Add an Update metadata action and its explanatory text above the comparison, inside the expanded row. Preview translator removal only when the retained authors match the EPUB; update series and position only when the EPUB provides an unambiguous series and usable integer position.
- [x] Apply only the previewed changes to the chosen book. Require admin permission and CSRF and reject stale previews. Keep the book ID, file, price, Mozello mapping and purchase connections. Do not rename shared author or series records.
- [ ] Scope a choice before saving a duplicate in the normal upload flow. Offer the existing-book refresh rather than silently updating or creating a copy. Do not select a match based only on title. Keep an explicit way to create a separate edition. If this requires a broader change, record it as a separate follow-up.
- [x] Verify local preview, cancel, CSRF, stale and replay handling, and actual updates. Confirm the existing mapped fixture kept its ID, EPUB bytes, path, price and Mozello identifier, and another book was unchanged.
- [ ] Verify an existing purchase link after updating a QA fixture with a test purchase, and include the result in the bonus report.
