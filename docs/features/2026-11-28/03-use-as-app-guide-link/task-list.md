# Use-as-app guide link task list

- [x] Confirm the guide link, time limit, and PWA deferral in the accepted email.
- [x] Confirm the URL in the email and verify that the public page contains the library shortcut instructions.
- [x] Confirm a visible position beside the library name in the catalog header within the 30-minute cap.
- [x] Add the link and compile the Latvian, English, and Russian labels. Keep PWA behavior unchanged.
- [x] Run the [local browser scenario](../../../../.agents/skills/qa/references/qa/e2e/use_as_app_guide_link.md) after rebuilding. Chromium passed guest and reader flows at 320 px in all three languages, including keyboard focus and touch opening a new tab. Chromium and WebKit kept the label and icon on one line at 768, 1024, and 1440 px. CaliBlur's mobile tap check also passed.
- [x] Verify the deployed guest link in desktop browser checks. In installed Firefox on macOS and in Android Chrome, opening it reached the guide in a new tab and kept the library open.
- [ ] Repeat the guest link check in Android Firefox after restoring the archived app.
