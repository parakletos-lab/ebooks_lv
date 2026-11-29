# OPDS access review spec

## Baseline

The [OPDS views](../../../../calibre-web/cps/opds.py) use [HTTP Basic authentication or the configured guest path](../../../../calibre-web/cps/usermanagement.py). The acquisition view checks the download role before looking up the file. The [web catalog hook](../../../../app/routes/overrides/catalog_access.py) builds catalog state before the view authenticates the OPDS request. Its purchase and free filters apply to the scoped web catalog URLs, and its entitlement guard targets the browser reader. Do not assume those checks cover OPDS. See the [local QA results](task-list.md#initial-local-qa-results). Deployed behavior remains unverified.

## Investigation matrix

| Persona | Free file | Paid file A (only one reader bought it) | Paid file B (neither reader bought it) |
| --- | --- | --- | --- |
| Guest | Check configured guest and download permissions | Deny | Deny |
| Reader who bought A | Allow if role permits | Allow if role permits | Deny |
| Reader without orders | Allow if role permits | Deny | Deny |
| Admin | Record behavior as a control | Record behavior as a control | Record behavior as a control |

OPDS lists free titles and, for signed-in non-admin readers, titles they purchased, subject to existing catalog filters. Hide unpurchased paid titles from book feeds and search. Enforce the same entitlement on direct file requests, without bypassing the existing download role. Preserve guest and admin permissions. Keep the web catalog and shop unchanged; Buy and shop links are outside this fix. The hot feed must not remove download history when a book is invisible to the current reader. Aggregate OPDS statistics and the legacy Calibre Companion metadata lookup are outside this book-feed and file-access change.

Record feed entries separately from file results. Check the index, a book feed, search, and an author or category feed; follow a next-page link if present. For each title, record whether it appears and whether it advertises acquisition. A visible title is not proof of file access.

Use the Calibre username for Basic auth and no browser-session cookies. For local fixtures, check acquisition even if a title is absent from that persona's feed. Record the role and HTTP status, and confirm any successful response is an EPUB rather than HTML or a login redirect.

The QA runner seeds its reader with viewer and password permissions but no download role. A role-based denial does not prove purchase enforcement. Record the default behavior first, then use matched download-enabled reader roles in QA only to isolate entitlement. Keep credentials and book contents out of the evidence.
