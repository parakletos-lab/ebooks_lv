# Reader screen wake lock PRD

## Need

A mobile reader can spend longer on a page than the device's screen timeout. Keep the display awake while the browser reader is visible on supported devices.

## Acceptance

Opening an in-scope reader keeps the display awake when the browser and device grant permission. Switching away or closing the reader releases the lock. The reader remains usable where wake lock is unavailable.

## Estimate

Up to 3 hours.
