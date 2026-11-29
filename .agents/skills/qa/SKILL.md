---
name: qa
description: Run and debug ebooks.lv locally in Docker, inspect or reset SQLite test data, verify browser end-to-end scenarios, and smoke-test deployed releases.
---

# ebooks.lv QA

Read the [QA guide](references/qa/README.md) for the local commands, database layout, and fixture expectations.

## Local and end-to-end checks

- Use the shared `ebookslv-qa` stack and run one scenario at a time. Coordinate any restart, reset, or data change with the person or agent using the stack.
- Rebuild from the working checkout with the QA runner. It creates its own Calibre settings and users/books database, copies the committed sample library into a writable QA volume, and uses the Mozello mock. The release image and deployment commands have their own configuration.
- Use `reset` when testing first startup, moving between versions with incompatible schemas, or recovering a changed fixture. It clears the QA volumes and recreates them. Keep useful screenshots and sanitized test artifacts under `references/qa/artifacts/`, which Git ignores.
- Choose the relevant scenario in [e2e](references/qa/e2e/). Use Playwright MCP for browser interactions and separate contexts or fresh cookies for anonymous, reader, and admin. Use Chrome DevTools MCP when available to inspect focused DOM, console errors, and critical requests. Record the method, path and status when network behavior matters. Verify the rendered hidden CSRF field before testing changed admin actions.
- For integration changes, consult the applicable [Mozello API](../../../docs/development/instructions/mozello_store_api.md), [catalog scopes](../../../docs/development/instructions/catalog_scope_overrides.md), [webhooks](../../../docs/development/instructions/webhook_order_sync.md), or [translations checklist](../../../docs/development/instructions/features/app_multi_language_translation_checklist.md).

## Deployed releases

- Verify the supplied deployment and expected release first. Use the relevant [deployment notes](../../../docs/development/instructions/migrate-to-droplet.md) for topology and operator commands.
- Start with HTTPS, health if routed, catalog navigation, and static assets. Use an authorized test account for private screens and report which roles and flows were exercised.
- Keep production smoke read-only by default. Use local QA for resets, test fixtures, purchase and webhook replay, and email delivery checks. A production workflow that writes data needs authorization for that specific action and a known test account or record.
