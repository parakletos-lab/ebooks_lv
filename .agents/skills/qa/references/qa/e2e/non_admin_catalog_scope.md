# E2E: Non-admin Catalog Scope (Purchased / All / Free)

Goal: Validate the non-admin catalog override behavior driven by Mozello orders.

## Preconditions

Start the [QA stack](../README.md). The QA user has a purchase for book 3. Book 5 is free.

## Steps
1. Login as non-admin user (`QA_USER_EMAIL` / `QA_USER_PASSWORD`).
2. Open `/`.
3. In page source or DOM:
   - Assert catalog payload script exists: `#mozello-catalog-state`.
4. Click "Free Books" (or open `/catalog/free-books`).
   - Expect no login redirect (anon allowed) and nav item `#nav_freebooks` active.
   - Open the detail modal for book 5 and assert the "Read in Browser" button is present and no "Buy Online" button.
5. Click "My Books" (or open `/catalog/my-books`).
   - Expect redirect to login when anonymous; when logged in, shows book 3 as the only purchase.
6. Click "All Books" (or open `/catalog/all-books`).

## Pass Criteria
- Non-admin sees the catalog scope UI injected (payload script and JS/CSS markers).
- `/catalog/free-books` reachable anonymously; free detail modal shows "Read in Browser" and no "Buy Online".
- `/catalog/my-books` redirects to login when anonymous, but works when logged in.
