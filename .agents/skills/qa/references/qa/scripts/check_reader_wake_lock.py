"""Exercise the deployed reader asset in a local Chromium browser with Playwright."""

import re

from playwright.sync_api import expect, sync_playwright

BASE = 'http://127.0.0.1:8083'
READER = '/read/5/epub'
ASSET = '/app_static/reader/screen_wake_lock.js'

STUB = r'''
    let state = "visible";
    Object.defineProperty(document, "visibilityState", {get: () => state});
    const test = window.wakeTest = {
        requests: [], releases: 0, lock: null, restored: false,
        visibility(next) {
            state = next;
            document.dispatchEvent(new Event("visibilitychange"));
        },
        grant() {
            const lock = new EventTarget();
            lock.released = false;
            lock.expire = () => {
                lock.released = true;
                lock.dispatchEvent(new Event("release"));
            };
            lock.release = async () => { test.releases++; lock.expire(); };
            test.lock = lock;
            test.requests.at(-1).resolve(lock);
        },
    };
    window.addEventListener("pageshow", event => { test.restored = event.persisted; });
    Object.defineProperty(navigator, "wakeLock", {value: {
        request(type) {
            if (type !== "screen") throw new Error("Wrong lock type");
            return new Promise((resolve, reject) => test.requests.push({resolve, reject}));
        },
    }});
'''


def check_page_turn(page):
    body = page.frame_locator('#viewer iframe').locator('body').first
    expect(body).to_have_class(re.compile(r'\bx-ebookmaker-coverpage\b'))
    page.locator('#next').click()
    expect(body).to_contain_text('silver door', ignore_case=True)
    expect(body).not_to_have_class(re.compile(r'\bx-ebookmaker-coverpage\b'))


def main():
    with sync_playwright() as playwright, playwright.chromium.launch(
        ignore_default_args=['--disable-back-forward-cache']
    ) as browser:
        print(f'Chromium {browser.version}')
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.add_init_script(STUB)
        with page.expect_response(lambda response: response.url == BASE + ASSET) as asset:
            page.goto(BASE + READER)
        assert asset.value.ok
        assert page.locator(f'script[src="{ASSET}"]').count() == 1
        page.wait_for_function('wakeTest.requests.length === 1')

        # Returning while the first request is pending must discard the stale lock.
        page.evaluate('wakeTest.visibility("hidden"); wakeTest.visibility("visible"); wakeTest.grant()')
        page.wait_for_function('wakeTest.releases === 1 && wakeTest.requests.length === 2')
        page.evaluate('wakeTest.grant()')
        page.evaluate('window.dispatchEvent(new Event("pagehide"))')
        page.wait_for_function('wakeTest.releases === 2')
        page.evaluate('window.dispatchEvent(new Event("pageshow"))')
        page.wait_for_function('wakeTest.requests.length === 3')

        # A browser release or rejected request must not retry until the next return.
        page.evaluate('wakeTest.grant()')
        page.evaluate('wakeTest.lock.expire()')
        assert page.evaluate('wakeTest.requests.length') == 3
        page.evaluate('wakeTest.visibility("hidden"); wakeTest.visibility("visible")')
        page.wait_for_function('wakeTest.requests.length === 4')
        page.evaluate('wakeTest.requests.at(-1).reject(new DOMException("Denied", "NotAllowedError"))')
        assert page.evaluate('wakeTest.requests.length') == 4
        check_page_turn(page)
        page.evaluate('wakeTest.visibility("hidden"); wakeTest.visibility("visible")')
        page.wait_for_function('wakeTest.requests.length === 5')
        assert not errors, errors

        page.evaluate('wakeTest.grant()')
        page.goto(BASE + '/catalog/free-books')
        page.go_back()
        page.wait_for_function('wakeTest.requests.length > 0')
        if page.evaluate('wakeTest.restored'):
            page.wait_for_function('wakeTest.requests.length === 6')
            assert page.evaluate('wakeTest.releases') == 3
            print('Back restored the same document and requested one new lock')
        else:
            assert page.evaluate('wakeTest.requests.length') == 1
            print('Back reloaded the reader and requested one lock; no cached restore on this run')
        assert not errors, errors
        page.close()

        page = browser.new_page()
        page.add_init_script('Object.defineProperty(navigator, "wakeLock", {value: undefined})')
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(BASE + READER)
        check_page_turn(page)
        assert not errors, errors
        page.goto(BASE + '/catalog/free-books')
        assert page.locator(f'script[src="{ASSET}"]').count() == 0
        print('Wake-lock lifecycle, Back navigation, denied/missing API, reader content, and reader-only injection passed')


if __name__ == '__main__':
    main()
