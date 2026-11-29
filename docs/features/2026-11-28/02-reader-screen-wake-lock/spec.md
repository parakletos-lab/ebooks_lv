# Reader screen wake lock spec

## Behavior

- Request a screen wake lock only in the visible reader, with at most one request pending or lock held. Release it when the reader is hidden or left, including if a request resolves after the reader was hidden. Clear the stored lock if the browser releases it.
- Request a new lock when the reader becomes visible again. If the API is missing or the request fails, reading still works. Do not poll, simulate activity, or retry continuously.
- Cover all visual reader formats: EPUB, KEPUB, PDF, TXT, DJV, DJVU, CBR, CBT, and CBZ. Reuse one script across the existing reader templates. Leave the audio player unchanged. Record which formats render and which can only be checked for script loading.
- In local browser QA, check open, hide or leave, return, and unavailable or rejected locks. On a supported phone over HTTPS, leave the book visible beyond the configured screen timeout without touching it. Then leave the reader and check that normal screen timeout resumes. Record the device, browser, and timeout.
