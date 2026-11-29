# Reader screen wake lock

## Local Chromium check

Coordinate use of the shared stack and rebuild it using the [QA guide](../README.md). Run from the repository root:

```sh
uv run --no-project --with playwright playwright install chromium --only-shell
uv run --no-project --with playwright python .agents/skills/qa/references/qa/scripts/check_reader_wake_lock.py
```

The check opens the free EPUB in the real reader. It stubs the Screen Wake Lock API to verify delayed acquisition, hide/return, leave/return, revocation, rejection, and unavailable API behavior. It also checks chapter navigation and absence of the script on the web catalog. Back can restore a cached reader or load a fresh document. Record which path the browser takes; synthetic lifecycle events cover handlers but do not prove a cached restore.

## Format coverage

With temporary original QA formats, verify the reader fetches the book, renders chapter text or the expected page image, and requests one screen lock in the top-level page. The full lifecycle only needs one representative format because all visual templates load the same script. Do not add test formats to the tracked library or leave them in the QA volume.

| Format | Local result |
| --- | --- |
| EPUB, KEPUB | Rendered chapter text and requested one lock |
| PDF, TXT | Rendered fixture text and requested one lock |
| CBR, CBT, CBZ | Rendered the expected two-color page and requested one lock |
| DJV, DJVU | Both opened the viewer and requested one lock. Chromium blocked the existing DjVu worker, including when the wake-lock asset was blocked; Firefox fetched the book but its worker reported a user-agent mismatch. Decoded pages remain unverified. |
| Audio | Loader regression confirms no wake-lock script |

Format checks used Chromium 159.0.8154.6 and retried DjVu in Firefox 159.0. They did not test a physical screen or production.

## Local Android result

Android 17, Chrome 158.0.8127.92, using USB forwarding to local QA. With the phone timeout temporarily set to 15 seconds and USB stay-awake disabled, Android still reported `Awake` after 25 seconds on the EPUB reader. Under the same conditions, the web catalog entered `Dozing` after 25 seconds. Restored the original five-minute timeout and removed USB forwarding. This is a local native wakefulness check for EPUB, not a production or all-format device pass.

## Device check after release

In a supported mobile browser, open a normal page over HTTPS and confirm the screen times out without touching it. Open an EPUB, leave it visible beyond the same timeout, and check that the screen stays on. Leave the reader and check that the normal timeout resumes. Record device, OS, browser version, screen timeout, and power mode. Chromium QA does not prove the physical screen stayed on.
