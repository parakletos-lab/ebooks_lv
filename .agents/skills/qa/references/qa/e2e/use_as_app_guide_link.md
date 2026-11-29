# Use-as-app guide link

Rebuild the shared stack using the [QA guide](../README.md). With Standard Theme selected, run from the repository root:

```sh
uv run --no-project --with playwright python .agents/skills/qa/references/qa/scripts/check_use_as_app_guide_link.py
```

The check uses guest and reader QA roles in Latvian, English, and Russian. On desktop (768, 1024, and 1440 px), the label and external-link icon fit on one line. At 320 px, the full label fits above the collapsed menu. Tab reaches the link, which has a visible outline and a localized new-tab description. Enter and a tap both open `https://www.e-books.lv/lietotne/` in a new tab. The browser test intercepts the external page; check the public guide separately.

Install Playwright WebKit and add `--webkit` to repeat the desktop layout checks on that browser engine.

For the dark theme, reserve the stack, select CaliBlur in local QA, and run the same command with `--caliblur`. Confirm a tap opens the guide in a new tab, as in the default theme. Restore the original theme before finishing.
