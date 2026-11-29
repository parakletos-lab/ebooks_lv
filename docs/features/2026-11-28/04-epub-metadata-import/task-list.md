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
- [x] Add a chevron in an unlabeled first column before Book ID. Expanding one row compares library metadata with its stored EPUB. Read only that EPUB on demand, highlight differences, and explain missing or unreadable files. Keep this first pass read-only.
- [x] Test the [Books Sync comparison](../../../../.agents/skills/qa/references/qa/e2e/books_sync_metadata_review.md) in rebuilt local QA. The UI reviewer checked the supplied screenshots and found column movement on expansion. Fixed and verified stable columns at desktop and 780 px. The reviewer's browser could not open the local page; live checks ran separately in Playwright.
- [ ] Decide which fields may be updated without altering storage before adding confirmation or a write action.
- [ ] Apply only the previewed changes to that book. Require edit permission and CSRF, and reject a stale preview. Keep the same book ID and EPUB bytes. Preserve price, Mozello mapping, purchases, other metadata, and linked data. Do not rename shared author or series records.
- [ ] Scope a choice before saving a duplicate in the normal upload flow. Offer the existing-book refresh rather than silently updating or creating a copy. Do not select a match based only on title. Keep an explicit way to create a separate edition. If this requires a broader change, record it as a separate follow-up.
- [ ] Verify in local QA that preview makes no changes, confirmation keeps the existing book and file, and the original purchase or other linked data still points to the same book. Check deny, stale preview, and cancel paths. Report the work separately as a bonus.
