# Books Sync production review task list

Implemented and verified in local QA. See the [operator workflow](spec.md#operator-workflow) for the current actions and what reaches Mozello.

- [x] Compare all eight fields. Allow title, description, series and series position; keep authors, tags, language and publisher read-only. Verify the reader still opens the EPUB after changing the title without moving files.
- [x] Highlight eligible differences, render unchecked checkboxes and disable **Update metadata** until a field is selected. Confirm the selected fields and submit their keys with the current comparison revision.
- [x] Validate the selection against the current preview and preserve unselected values. Verify admin access, CSRF, stale comparisons, invalid field keys and series-position dependencies.
- [x] After a successful library save, send only the changed title or description to the linked Mozello product through the existing service. Show and use the book's supported store language, or skip store sync if it is missing or unsupported. Preserve the other store values and translations.
- [x] Show the library result separately from Mozello sync. On failure, retain the product link and explain how to correct the product in Mozello admin. Use a message on the current page only; defer persistent warnings and an in-app retry.
- [x] Rebuild local QA. The synthetic version of book 47 kept series position `4` after description and title updates. Chromium verified the exact text-only requests in the Mozello mock, preserved file and mapping values, and saved Calibre even when the mock returned `404`. Automated transport tests cover timeout and readback.
- [x] Update the browser E2E scenario, locale strings, and operator manuals. Apply the UI review feedback on selection visibility and wording.
- [ ] After the owner deploys, verify the production layout and confirmation controls without writing metadata or store data. Dainis will verify actual saves and store sync.
