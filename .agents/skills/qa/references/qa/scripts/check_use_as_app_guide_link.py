"""Check the localized catalog guide link in the rebuilt local QA stack."""

import re
import sys

from playwright.sync_api import expect, sync_playwright

BASE = 'http://127.0.0.1:8083'
GUIDE = 'https://www.e-books.lv/lietotne/'
LABELS = {'lv': 'Lieto kā lietotni', 'en': 'Use as an app', 'ru': 'Использовать как приложение'}
DESCRIPTIONS = {'lv': 'Atveras jaunā cilnē', 'en': 'Opens in a new tab', 'ru': 'Открывается в новой вкладке'}


def check_caliblur(browser):
    context = browser.new_context(viewport={'width': 320, 'height': 750}, is_mobile=True, has_touch=True)
    context.route(GUIDE, lambda route: route.fulfill(body='Local check: guide navigation reached'))
    page = context.new_page()
    page.goto(BASE + '/')
    expect(page.locator('body')).to_have_class(re.compile(r'\bblur\b'))
    link = page.get_by_role('link', name=LABELS['lv'], exact=True)
    expect(link).to_be_visible()
    assert link.evaluate('''element => {
        const box = element.getBoundingClientRect();
        const header = element.closest('.navbar').getBoundingClientRect();
        return box.height >= 44 && box.bottom <= header.bottom;
    }''')
    # CaliBlur opens external links in a new tab.
    with page.expect_popup() as popup:
        link.tap()
    expect(popup.value).to_have_url(GUIDE)
    context.close()
    print('CaliBlur: visible mobile link opened its guide on tap')


def check_desktop(page, link):
    for width in (768, 1024, 1440):
        page.set_viewport_size({'width': width, 'height': 850})
        assert link.evaluate('''element => {
            const box = element.getBoundingClientRect();
            const range = document.createRange();
            range.selectNode(element.firstChild);
            const lines = [...range.getClientRects()];
            const icon = element.querySelector('.glyphicon').getBoundingClientRect();
            const others = ['#query', '#advanced_search', '#top_user'].map(selector =>
                document.querySelector(selector).getBoundingClientRect());
            return lines.length === 1 && lines[0].right <= icon.left + 1 && icon.right <= box.right &&
                others.every(rect => box.right <= rect.left || box.left >= rect.right ||
                    box.bottom <= rect.top || box.top >= rect.bottom);
        }'''), width
    page.set_viewport_size({'width': 320, 'height': 750})


def main():
    engine = 'webkit' if '--webkit' in sys.argv[1:] else 'chromium'
    with sync_playwright() as playwright, getattr(playwright, engine).launch() as browser:
        print(f'{browser.browser_type.name} {browser.version}')
        if '--caliblur' in sys.argv[1:]:
            check_caliblur(browser)
            return
        for role in ('Guest', 'Reader'):
            mobile = engine == 'chromium'
            context = browser.new_context(viewport={'width': 320 if mobile else 1024, 'height': 750},
                                          is_mobile=mobile, device_scale_factor=1, has_touch=mobile)
            # Intercept the new tab from its first request, without depending on external uptime.
            context.route(GUIDE, lambda route: route.fulfill(body='Local check: guide navigation reached'))
            page = context.new_page()
            page.goto(BASE + '/')
            if role == 'Reader':
                page.get_by_role('button', name='Reader', exact=True).click()
                expect(page.locator('#top_user')).to_have_attribute('href', '/me')
            else:
                expect(page.locator('#top_user')).to_have_attribute('href', re.compile(r'^/login\b'))
            for locale, label in LABELS.items():
                link = page.get_by_role('link', name=label, exact=True)
                if not mobile:
                    page.set_viewport_size({'width': 1024, 'height': 750})
                if link.count() == 0:
                    if mobile:
                        page.locator('.navbar-toggle').click()
                    page.locator(f'#ub-lang-switch button[data-lang="{locale}"]').click()
                    expect(link).to_be_visible()
                page.goto(BASE + '/')  # Verify the persisted locale with the menu closed.
                expect(link).to_have_count(1)
                expect(link).to_be_visible()
                expect(link).to_have_attribute('href', GUIDE)
                expect(link).to_have_accessible_description(DESCRIPTIONS[locale])
                expect(link.locator('.glyphicon-new-window')).to_be_visible()
                check_desktop(page, link)
                if not mobile:
                    print(f'{role} {locale}: desktop label and icon stay on one line')
                    continue
                expect(page.locator('.navbar-collapse')).not_to_have_class(re.compile(r'\b(?:in|collapsing)\b'))
                page.evaluate('document.fonts.ready')
                assert link.evaluate('''element => {
                    const box = element.getBoundingClientRect();
                    const toggle = document.querySelector('.navbar-toggle').getBoundingClientRect();
                    const range = document.createRange();
                    range.selectNodeContents(element);
                    return box.height >= 44 && box.left >= 0 && box.right <= innerWidth &&
                        box.right <= toggle.left + 1 && [...range.getClientRects()].every(rect =>
                            rect.left >= box.left && rect.right <= box.right &&
                            rect.top >= box.top && rect.bottom <= box.bottom);
                }'''), (role, locale)
                for _ in range(20):
                    page.keyboard.press('Tab')
                    if link.evaluate('element => element === document.activeElement'):
                        break
                expect(link).to_be_focused()
                assert link.evaluate('''element => element.matches(':focus-visible') &&
                    getComputedStyle(element).outlineStyle !== 'none' &&
                    parseFloat(getComputedStyle(element).outlineWidth) >= 2''')
                with page.expect_popup() as popup:
                    page.keyboard.press('Enter')
                expect(popup.value).to_have_url(GUIDE)
                popup.value.close()
                with page.expect_popup() as popup:
                    link.tap()
                expect(popup.value).to_have_url(GUIDE)
                popup.value.close()
                expect(page).to_have_url(BASE + '/')
                print(f'{role} {locale}: desktop label, mobile touch target, and new-tab navigation passed')
            context.close()


if __name__ == '__main__':
    main()
