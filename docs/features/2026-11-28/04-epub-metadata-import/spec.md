# EPUB metadata import spec

## Follow-up: choose fields and sync to Mozello

In Books Sync, highlight differences when a book is opened. Show unchecked checkboxes for fields with a different, non-empty EPUB value that can be applied. Enable **Update metadata** once the operator selects at least one field. Submit field keys with the comparison revision. The server recalculates the allowed changes and applies only the confirmed selection.

Commit the library update first. If a linked Mozello product exists and the save changed the title or description, update just the changed text on that product in the applicable store language. Use the existing Mozello service, serialized requests, rate limit, cache invalidation, and language merge behavior. The manual full-book export also sends price, visibility, URL and cover, so use a text-only request for this follow-up. Keep language-only changes in the library until the operator explicitly chooses how to handle the store language.

Report library save and Mozello sync independently. If the store rejects the update or a comparison verifies that the remote text differs, show that the book is out of sync. If a timeout leaves the outcome unknown, compare the remote text when possible and show that sync is unconfirmed until the result can be verified. Preserve the saved library values in both cases. Offer a retry using the current library values and product link. Report the result rather than assuming a failed request left the store unchanged.

## Investigation and acceptance

| Fixture | Expected outcome |
| --- | --- |
| Author and explicitly identified translator | Only the author appears in the author list |
| Multiple authors with ordinary or absent role metadata | Preserve the authors supported by the current workflow |
| EPUB 3 series with `belongs-to-collection` and a matching `group-position` | Store the series name and numeric position in the corresponding Calibre fields |
| EPUB using `calibre:series` and `calibre:series_index` | Preserve both existing values |
| Missing or invalid series position | Upload succeeds; preserve the current default index of `1` when no valid index is available |
| Existing unaffected EPUB | Title, language, cover, and identifiers continue to import |

Start with a sanitized sample or recreate its OPF metadata. The report names `belongs-to-collection` and `group-position`; it does not identify how the translator is encoded. Inspect the sample for translator role `trl` on a creator or in a refinement, and check which collection the position refines. Do not assume every EPUB collection is a series.

For new uploads, recognize an explicit MARC `trl` creator refinement and an EPUB 2 `opf:role="trl"`. Keep creators with no role or conflicting roles. If filtering would leave no authors, preserve the upstream result rather than inventing an author. Do not treat translators listed only as contributors as authors.

Import a single collection explicitly refined as `series`. Keep an existing Calibre series and index together when present. Use `1` when the selected EPUB series has no usable integer index; do not flatten a hierarchical position. If the file identifies multiple series, preserve the upstream result. If names differ only by case, Latvian vowel length (`ā`, `ē`, `ī`, `ū`), or repeated whitespace, use the first stored series and keep its spelling and spacing. Other letters, punctuation, and word boundaries must match. Treat `%` and `_` literally. Do not merge existing series records or rename them. If the upstream EPUB parser falls back to default metadata, keep that fallback.

Verify the persisted fields after a new upload and before any metadata edits. Both authorized publisher samples were verified in local QA. They use MARC `trl` refinements, a collection explicitly typed as `series`, and integer positions.
