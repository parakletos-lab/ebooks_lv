# OPDS access review task list

- [x] Confirm the scope in the accepted email.
- [x] Locate OPDS routes and identify the upstream acquisition role check in source.
- [ ] After the [QA smoke check](../README.md#local-qa), verify fixtures with the [QA guide](../../../../.agents/skills/qa/references/qa/README.md). The seed has one purchased paid title (book 3), one free title (book 5), and one reader. Coordinate a second paid title and a reader without orders before running the full matrix.
- [ ] Record local feed and acquisition results for guest, both readers, and admin against the [investigation matrix](spec.md#investigation-matrix). Record default role results before any QA-only role changes. Restore any changed roles and fixtures after the scenario.
- [x] Run and clean up the initial local QA check with paid book 3 and free book 5. See [results](#initial-local-qa-results). The full matrix with an additional paid title remains pending.
- [x] Verify the production guest feed. It listed the sampled free title and excluded the sampled paid title. Librera opened the production catalog as a guest on Android.
- [x] Decide OPDS visibility: show free and purchased titles, hide unpurchased paid titles, and keep buying on the website.
- [x] Apply entitlements in the app override for OPDS book feeds and acquisition without editing `calibre-web/`. Make the OPDS hot feed read-only.
- [x] Verify the fix against the rebuilt QA stack with the two seeded EPUBs. See [local verification](#local-verification-after-the-fix).
- [x] Verify Librera sign-in and purchased acquisition in local QA. See [Android authentication check](#android-authentication-check).

## Initial local QA results

The shared QA rebuild and smoke check passed. The book feed listed both sample titles and advertised EPUB acquisition for every persona. Search for book 3 also advertised its EPUB to every persona. The OPDS author index returned `404` for guest and both readers, and `200` for admin; author book feeds and pagination were not checked.

| Persona | Download permission | Paid book 3 | Free book 5 |
| --- | --- | --- | --- |
| Guest and both readers | Default, no Download | `401` | `401` |
| Admin | Default, with Download | Valid EPUB | Valid EPUB |
| Reader who bought book 3 | Download enabled for QA | Valid EPUB | Valid EPUB |
| Reader without orders | Download enabled for QA | Valid EPUB (unexpected) | Valid EPUB |

This confirms a paid-file entitlement gap for a download-enabled reader in local QA. It does not show that default roles or production allow the same access. Restored the seeded reader's role, removed the temporary reader, and verified cleanup of test-added download history.

## Android Buy-link check

Librera Reader 10.1.18 (Google Play) loaded a temporary local OPDS 1.2 catalog over USB. It downloaded and opened the free EPUB. It listed the paid title but showed no price or Buy action for its `acquisition/buy` link. Tapping the title did not open the mock shop, and the server received no shop request. This is one reader version, not a result for all OPDS clients. No checkout or payment was tested.

[OPDS 1.2](https://specs.opds.io/opds-1.2.html#521-acquisition-relations) defines Buy, price, and indirect acquisition metadata, but does not require clients to show a Buy action. A generic HTML link is not a purchase action. The spec and the Librera test do not establish consistent shop-link behavior across readers, so the fix does not add purchase links.

## Local verification after the fix

The QA rebuild and smoke check passed. The [OPDS QA script](../../../../.agents/skills/qa/references/qa/scripts/check_opds_access.py) verified the book feed, both search routes, and an author feed for guest, buyer, no-order reader, and admin. Invalid Basic credentials and missing Download permission still returned `401`. With Download enabled, both readers could get the free EPUB, but only the buyer could get the paid EPUB. The denied request returned `404` and recorded no download. The hot feed omitted the paid book for the no-order reader without deleting existing download history. Web book details stayed visible. The script restored the temporary QA data.

The full three-title runtime matrix remains pending. The Android Buy-link check above used a temporary catalog, not this implementation.

## Android authentication check

In local QA, Librera 10.1.18 prompted for a username and password after a test-only HTTP Basic `401` challenge. It then sent the buyer's credentials on the main feed, child feeds and acquisition. With Download enabled, the purchased EPUB returned `200` and opened in Librera. The guest feed excluded that EPUB. The temporary permission and download history were restored.

## Deferred: sign-in setup for external readers

Production `/opds` accepts guest requests without a challenge, and this Librera version has no credential fields in Add catalog. Do not promise that customers can add a paid library through this guest-open URL. Scope an authenticated entry point or another supported sign-in flow, then verify production catalog and acquisition with an authorized buyer and a reader without purchases. Preserve the existing Download requirement. Keep purchasing on the website; Buy links are not included.
