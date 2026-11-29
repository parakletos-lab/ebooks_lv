# Books Sync production review PRD

## Problem

The current Books Sync comparison proposes EPUB values for eligible fields and applies all proposed changes together. Some values in the library were corrected by hand and should be kept. In the publisher's example, book 47 has series number 4 in the library and 2.0 in the EPUB. An operator needs to be able to correct another field and keep 4.

The publisher also asked which changes reach Mozello and whether the operator needs to export the book again. [Production feedback](https://mail.google.com/mail/u/0/#all/1a227eee8c9d24fa)

## Acceptance

- Expanding a book highlights differences. Every checkbox starts unchecked and **Update metadata** stays disabled until the operator selects an eligible field.
- The operator can select supported fields with different, valid, non-empty EPUB values. Show selectable fields first and read-only differences below, without checkboxes. Keep list fields and language read-only for this release. Only title, description, series, and series position are editable in this panel.
- For a book already linked to Mozello, saving a changed title or description triggers an automatic update of that text for the book's supported store language. Show that language before the operator confirms. If none can be determined, save the library only. The interface reports the library save and store sync separately.
- If Mozello rejects the update or the result cannot be confirmed, the library changes remain saved. Show a separate store result on the current page and a manual next step. Do not mark the book as unexported or clear its Mozello link. No persistent warning or in-app retry in this release.
