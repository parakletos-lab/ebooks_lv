# E2E: Anonymous catalog buy badges after pagination

## Goal

Verify that the green **Buy Online** cart badge is added to paid books that are appended to the anonymous catalog by infinite scroll. Free books must remain without a buy badge, and no badge may be duplicated.

## Preconditions

- Start the rebuilt local stack:

```bash
bash .agents/skills/qa/references/qa/scripts/run_all.sh
```

- The local Calibre library must contain at least three catalog pages of books. In a local test setup, set **Books per page** to `5` under `/admin/viewconfig`, then use Calibre to add several test books and set their `mz_price` to a value greater than `0`; leave at least one book with a missing or zero price so the free-book negative case is covered.
- Open a fresh browser context without logging in.
- Anonymous browsing is enabled.

## Steps

1. Open `http://localhost:8083/catalog/all-books` in a short viewport so the grid can load more pages while scrolling.
2. Confirm the page contains `#mozello-catalog-state` with:
   - `mode: "non_admin"`
   - `authenticated: false`
3. On the first page, inspect `.load-more .book.session` cards:
   - Each paid card has exactly one `.catalog-buy-badge`.
   - Each free card has no `.catalog-buy-badge`.
4. Scroll to the bottom until page 2 and page 3 have been appended (the pagination controls become hidden).
5. Inspect every appended card.

## Expected

- Every paid card, including cards appended after the initial page load, has exactly one `.catalog-buy-badge`.
- Each badge points to `/mozello/books/<book-id>` and has the localized **Buy Online** label.
- Free cards have no buy badge.
- Repeated scrolling or DOM updates do not create duplicate badges.
- No browser console errors or failed catalog requests occur.

## Role checks

- Repeat the page check as `qa_user@example.test / qa_user123`: the catalog payload remains `non_admin`, purchased books have no buy badge, and paid unpurchased books have one badge.
- Repeat as `admin@example.org / AdminTest123!`: `#mozello-catalog-state` and `.catalog-buy-badge` are absent. Admins must not receive buy badges.

## Regression control

If the grid `MutationObserver` is removed from `app/static/catalog/non_admin_catalog.js`, the cards appended from page 2 onward remain without badges. This control should fail the expected result above.
