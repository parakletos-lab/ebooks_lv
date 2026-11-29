# Use-as-app guide link spec

## Behavior

- Link directly to the existing installation guide at `https://www.e-books.lv/lietotne/` in a new tab. Use a square-arrow icon and a localized accessible description that announces the new tab.
- Use a regular link labelled "Lieto kā lietotni" in Latvian. Add the string to `translations/ebookslv/messages.pot` and all locale PO files (LV, EN, RU).
- Check the normal guest and signed-in catalog entry flows on a narrow viewport before choosing placement. Record where readers find the link and whether it fits the cap. Do not add install capability detection.
- In QA, confirm the link appears in the selected location with each localized label. Reach it with Tab, check visible focus, and press Enter to open the guide.
