# EPUB metadata import proposal

## Approach

The new-book [upload handler](../../../../calibre-web/cps/editbooks.py) persists the metadata returned by the [uploader](../../../../calibre-web/cps/uploader.py). The [EPUB parser](../../../../calibre-web/cps/epub.py) reads creator text without checking roles and reads only `calibre:series` and `calibre:series_index` for series. Reproduce the reported cases through upload before choosing where to change those values.

If there is a narrow app-layer hook before the metadata is saved, use it for the confirmed cases. Keep title, language, cover, and identifier handling on the existing path. Do not add a separate upload pipeline. Get explicit approval before editing `calibre-web/`.
