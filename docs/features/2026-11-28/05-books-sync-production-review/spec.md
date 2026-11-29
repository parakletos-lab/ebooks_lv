# Books Sync production review spec

## Comparison and selection

The comparison covers title, authors, series, series position, language, publisher, tags and description. Highlight differences. Always show the four editable fields first in the same order, in a table with a fixed checkbox column. Always render their checkboxes, disabling them when no update applies. Show permanently read-only fields below, with empty checkbox cells. Title, description, series and series position are editable. Authors, tags, language and publisher are read-only; use **Edit book** for manual changes. Enable a checkbox only for an allowlisted field with a different, valid EPUB value that is non-empty after normalization. Matching values and empty EPUB values leave the library value intact.

All choices start unchecked for each opened comparison. Enable **Update metadata** once at least one eligible field is selected. The confirmation lists the fields that will change. The request contains the selected field keys and comparison revision. The backend checks admin permission and CSRF, recalculates the latest comparison, and rejects empty, unsupported or stale selections. A successful save updates only the selected fields. Description is saved as the safe plain text shown in the preview, not raw XHTML from the EPUB. The resulting preview has no checked fields.

Preserve the book ID, EPUB contents, price, product link and purchases. Title updates keep the registered file path and format filenames intact. Calibre reads from those stored values. Verify that the existing file still opens through the reader and that title sorting follows the Calibre rule. If both source and target series differ, require the operator to select the EPUB series together with its position before applying the position. A position can be changed independently when the series matches.

## Mozello synchronization

Commit the library update before attempting store synchronization. For an existing product link, send only the title and description fields changed by that save. Display the book's language before confirmation; update only the corresponding supported store translation. If the language is missing or unsupported, do not guess: save the library and direct the operator to Mozello. Preserve other translations and other product attributes. A change limited to language or to another library field requires no automatic store request. A language-only change leaves selection of the store language to the operator. A book without a product link completes the library save without creating a store product.

| Store result | Operator sees |
| --- | --- |
| The store confirms the text update | Saved in the library and synced to Mozello |
| The store rejects the update or a subsequent comparison confirms different text | Saved in the library; Mozello is out of sync |
| The request times out and the remote state cannot be checked | Saved in the library; Mozello sync could not be confirmed |

Preserve the committed library values and current product link for all store results. Report a library save before reporting the separate store outcome. On failure, show the affected fields, store language if known, and product handle so an operator with store access can check or correct the product in Mozello admin. Books Sync currently offers storefront links, not an edit or retry action for linked products. A timed-out request may have reached Mozello, so do not report a definite mismatch without checking. The message is for the current page only; there is no persistent warning or in-app retry.
