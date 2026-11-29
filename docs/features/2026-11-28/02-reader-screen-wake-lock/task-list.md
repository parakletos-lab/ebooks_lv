# Reader screen wake lock task list

- [x] Confirm feature and estimate in the accepted email.
- [x] Identify the EPUB/KEPUB and PDF templates and existing app-layer injection in source.
- [x] Confirm all nine visual reader formats load the shared app hook in local QA. Leave audio unchanged.
- [x] Implement wake-lock lifecycle handling at the existing reader integration point.
- [x] Run the [reader QA scenario](../../../../.agents/skills/qa/references/qa/e2e/reader_screen_wake_lock.md) after rebuilding. Cover opening, leaving, returning, and unavailable or rejected locks.
- [ ] Resolve or track the existing DJV/DJVU viewer failure before claiming those formats render in the browser.
- [x] Verify physical-device wakefulness on Android in local QA over USB loopback. The EPUB remained awake beyond the 15-second timeout; the web catalog entered doze. Restored the original timeout.
- [x] Verify a deployed free PDF renders and loads the wake-lock script in desktop browser checks. On Android Chrome over HTTPS, Android reported a screen wake lock during reading and it was no longer present on the free catalog page.
- [ ] Complete production screen-timeout checks at the device timeout, including Android Firefox. Firefox was archived on the test phone.
