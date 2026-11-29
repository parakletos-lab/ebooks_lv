# E2E: Role Smoke (Anonymous / Non-admin / Admin)

Target: local dev container at `http://localhost:8083`.

## 0) Preconditions
- Run: `bash .agents/skills/qa/references/qa/scripts/run_all.sh`

## 1) Anonymous (not logged in)
1. Open `/`.
2. Assert admin nav items are not present:
   - `#top_users_books`, `#top_orders`.
3. Try to open `/admin/ebookslv/`.
4. Expect redirect to login (or login page).

## 2) Non-admin user
1. Login as `QA_USER_EMAIL` / `QA_USER_PASSWORD` from `.agents/skills/qa/references/qa/credentials.env`.
2. Assert admin nav items are not present:
   - `#top_users_books`, `#top_orders`.
3. Try to open `/admin/ebookslv/`.
4. Expect redirect/deny (non-admin).

## 3) Admin user
1. Login as `QA_ADMIN_EMAIL` / `QA_ADMIN_PASSWORD`.
2. Assert injected nav items are present:
   - `#top_users_books` -> `/admin/ebookslv/`
   - `#top_orders` -> `/admin/ebookslv/orders/`
3. Open `/admin/ebookslv/` and `/admin/ebookslv/orders/`.
4. Expect both pages to render (status 200).
5. On `/admin/ebookslv/`, click the Mozello card and expect `/admin/mozello/` to render.
