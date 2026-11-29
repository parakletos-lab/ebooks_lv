# OPDS access review proposal

## Approach

Trace the OPDS authentication, catalog query, and acquisition paths. Compare the results against the web library's free and purchased book policy. Start with the shared local QA stack and verify the deployment separately with approved test accounts.

If the investigation confirms a mismatch, fix only the affected feed or acquisition paths under `app/routes/overrides/`. Reuse the catalog access service with the authenticated OPDS identity where it fits. Preserve upstream permission checks. If a fix requires changing `calibre-web/`, get explicit approval first.

## Constraints

The initial OPDS check is outside the 8.5-hour estimate for the three new features. Agree on the scope of any fix after the check.
