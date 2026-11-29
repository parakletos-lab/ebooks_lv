# ebooks.lv QA

## Start, rebuild, and reset

Run from the repository root. Start Docker and initialize the submodule on the first checkout.

```bash
git submodule update --init --recursive
qa=.agents/skills/qa/references/qa/scripts/run_all.sh
bash "$qa"
bash "$qa" compose logs --tail 100 calibre-web
```

The runner builds the current code, prepares the QA data, starts Calibre-Web and a Mozello mock, waits for health checks, and runs an HTTP smoke test. Open <http://127.0.0.1:8083> for browser scenarios. The mock uses port 9090. Both ports bind to loopback. If they are in use, export `QA_PORT=8084` and `QA_MOCK_PORT=9091` before starting and use the matching URLs in the scenarios.

People and agents share the `ebookslv-qa` Compose project and its data. Run scenarios sequentially. Alternate ports change the addresses of this same stack. Coordinate restarts, resets, and data edits before the next scenario.

```bash
bash "$qa" stop   # Stop and remove containers, retaining QA data
bash "$qa" reset  # Delete ebookslv-qa volumes, rebuild and prepare fresh data
```

The Compose project is `ebookslv-qa`. Reset deletes its two volumes, including manual test edits. The runner seeds from the library committed at `HEAD`. Application code is built from the working tree. The tracked `config/app.db`, `config/users_books.db`, and `library/metadata.db` in the working tree may contain previous local edits and are never mounted by QA. Use `reset` on schema-changing branches to exercise startup with a clean settings and orders database.

## Test data

Use the **Local QA** toolbar at the top of the site to switch between Administrator, Reader, and Guest. Use the regular sign-in form when the test needs to exercise password login.

Use [credentials.env](credentials.env) for the admin and reader accounts. Sign in with their email addresses. The reader has a purchase for `Labyrintti` (book 3, price 6.50, with picture metadata). `The house with the silver door` (book 5) is free. The IDs, covers, and EPUB files come from the sample library in Git. The mock accepts any non-empty API key, such as `test-key`, if the scenario needs an authenticated Mozello request.

## Inspect and change test data

Open a read-only SQLite connection inside the QA container. These paths belong to the QA volumes.

```bash
bash "$qa" compose exec -T calibre-web python - <<'PY'
import sqlite3

with sqlite3.connect("file:/app/config/app.db?mode=ro", uri=True) as db:
    print(db.execute("SELECT name, role FROM user ORDER BY id").fetchall())
with sqlite3.connect("file:/app/library/metadata.db?mode=ro", uri=True) as db:
    print(db.execute("SELECT id, title FROM books ORDER BY id").fetchall())
PY
```

For test changes, use an existing fixture script, the admin UI, or the application service. For example, change a test price using the book's existing Mozello handle, then restart the QA process to refresh its in-memory state.

```bash
bash "$qa" compose exec -T calibre-web python - <<'PY'
from app.services import books_sync

if not books_sync.set_mz_price_for_handle("book-3", 4.25):
    raise SystemExit("Could not update the QA book")
PY
bash "$qa" compose restart calibre-web
```

Rerun the matching scenario. The next normal start restores the baseline users, purchase, prices, and pictures. Use `reset` to discard other QA changes, including products held in the mock's memory. Store local screenshots and sanitized captures in `artifacts/`.

## Browser scenarios

Start with [role smoke](e2e/roles_smoke.md), then choose the applicable feature checklist. Use [catalog scope](e2e/non_admin_catalog_scope.md) to verify the purchased and free fixtures. The [QA skill](../../SKILL.md) covers browser evidence and deployed-release checks.
