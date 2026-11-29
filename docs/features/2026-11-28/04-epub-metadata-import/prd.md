# EPUB metadata import PRD

## Need

Library operators should be able to upload an EPUB and get accurate authorship and series data without manual cleanup.

## Acceptance

On upload, retain the authors and exclude contributors identified as translators from the author list. Import the series name and volume or position when present. Preserve existing behavior for EPUBs that lack that information.

## Estimate

5 hours in the accepted revised quote. The scope is upload-time import.
