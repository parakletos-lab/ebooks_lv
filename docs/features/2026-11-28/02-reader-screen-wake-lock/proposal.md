# Reader screen wake lock proposal

## Approach

[Calibre-Web's reader route](../../../../calibre-web/cps/web.py) uses `read.html` for EPUB/KEPUB and `readpdf.html` for PDF. The [app template loader](../../../../app/routes/overrides/nav_injection.py) already injects reader assets into both templates without editing `calibre-web/`. Reuse that injection point if local QA confirms it, but keep wake lock independent of the existing anti-copy rule.

Use the [Screen Wake Lock API](https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API) in the top-level reader document. Detect support and let the device behave normally when it cannot grant a lock. Keep reading controls and access policy unchanged.
