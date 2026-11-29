# ebooks.lv

## Working in the repository

- Implement and verify the requested change directly. Changes under `calibre-web/` require explicit approval.
- Keep application logic in `app/`. Use services for mutations and invalidate the affected caches after each mutation. Use `app.config` for environment settings and `app.utils.logging.get_logger` for logging. Repositories and services must avoid retired namespaces.
- Resolve IDs from the authoritative allow-list or data source for the operation. The non-admin purchased catalog uses Mozello orders. Only widen access under documented skip conditions.
- Put Calibre-Web overrides in `app/routes/overrides/`. Navigation injection belongs in `app.routes.overrides.nav_injection`. Catalog cards, book details, and the reader have non-admin overrides.
- Update this file when adding an application environment variable or service. Give new application environment variables accessors in `app.config`.

## QA

- Use the [QA skill](.agents/skills/qa/SKILL.md) for local Docker, database fixtures, browser E2E, and release checks. Rebuild the QA image before testing. The [QA guide](.agents/skills/qa/references/qa/README.md) has commands, credentials, and reset instructions.
- People and agents share one local QA stack. Run test scenarios sequentially and finish the current scenario before restarting, resetting, or changing its data.
- For UI changes, add or update a scenario under [QA E2E](.agents/skills/qa/references/qa/e2e/) and run it in a browser with Playwright MCP. Use Chrome DevTools MCP for focused DOM and network inspection when available. For admin template or route changes, verify the rendered hidden CSRF field after rebuilding and before testing mutations.
- If a standalone QA Python script starts Calibre-Web background threads, use `os._exit(code)` once writes and output are flushed. Preserve the failure exit code.

## Mozello, books, and email

- Use the [Mozello Store API reference](docs/development/instructions/mozello_store_api.md) for products, orders, and webhooks. Keep the one-request-per-second limit in `mozello_service` and serialize product operations.
- `entrypoint/seed_library.py` creates the `mz_price` float column at startup. Store `mz_handle` as a Calibre identifier of type `mz`. The route `/mozello/books/<book_id>` opens the matching shop listing.
- Manage `email_templates` through `app.services.email_templates_service` or the admin UI at `/admin/ebookslv/email-templates`. See the [email template reference](docs/development/instructions/email_templates.md) for tokens and persistence.

## Translations and operator docs

- Update `translations/ebookslv/messages.pot` and all locale PO files when adding UI strings. For Calibre-Web overrides under `translations/calibre-web/`, run `bash scripts/compile_calibreweb_translations.sh` before rebuilding.
- Update the corresponding Latvian `*_lv.md` when editing non-technical docs in `docs/operator/`.

## Runtime and publishing

- `APP_TITLE` sets the title applied by the admin "Set default settings" action.
- `EBOOKSLV_DOMAIN` is required for TLS with `compose.droplet.caddy-https.yml`.
- `EBOOKSLV_BOOTSTRAP_ADMIN_PASSWORD` enables the local development password bootstrap. `EBOOKSLV_ADMIN_EMAIL` and `EBOOKSLV_ADMIN_PASSWORD` select the account and password. See `compose.dev.yml` for defaults.
- For an authorized production release, use the [two release commands](README.md#production-release-two-steps): publish locally, then update the droplet. Keep registry pruning and garbage collection enabled. We keep only `latest` and one `backup` because storage is limited.
- If the publisher rejects its cached DigitalOcean token, let it ask for a replacement in an interactive terminal. For a noninteractive run, use an approved secret mechanism; the publisher accepts `DOCTL_ACCESS_TOKEN` or `DIGITALOCEAN_ACCESS_TOKEN`. Never paste a token into chat or Git.
