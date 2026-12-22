"""Exercise the public UI in desktop and touch layouts. Pass a deployed URL or use localhost."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8652/'
out = Path(__file__).resolve().parent/'.work'
out.mkdir(exist_ok=True)


def settle(page):
    page.evaluate('new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(1))))')


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for phone in [False,True]:
        ctx = browser.new_context(viewport=dict(width=390,height=844) if phone else dict(width=1280,height=800),
            reduced_motion='reduce',has_touch=phone,is_mobile=phone,
            permissions=['clipboard-read','clipboard-write'])
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('response', lambda r: errors.append(r.url) if r.status>=400 else None)
        page.goto(url)
        page.wait_for_selector('body[data-ready]',timeout=20000)
        settle(page)
        page.screenshot(path=out/('phone.png' if phone else 'desktop.png'),full_page=True)
        assert page.evaluate('document.body.scrollWidth <= innerWidth')
        assert page.locator('canvas').bounding_box()['height']>180
        for i in (0,2,1):
            page.locator('#looks button').nth(i).click()
            page.wait_for_selector(f'#looks button:nth-child({i+1})[aria-pressed=true]')
            settle(page)
            if i==2: assert page.locator('#poses button').nth(2).get_attribute('aria-pressed')=='true'
        for i in range(6):
            page.locator('#poses button').nth(i).click()
            settle(page)
            assert page.locator('#poses button').nth(i).get_attribute('aria-pressed')=='true'
        page.click('#reset')
        settle(page)
        page.locator('canvas').click()
        assert page.is_visible('#manual')
        for i in range(5):
            page.locator('#tabs button').nth(i).click()
            assert page.locator('input[type=range]').count()==(2 if i==0 else 4)
        page.click('#shuffle')
        page.click('#zero')
        page.locator('#tabs button').first.click()
        page.locator('input[type=range]').first.fill('23')
        page.locator('input[type=color]').first.fill('#437dd7')
        page.click('#plus')
        page.click('#spin')
        page.click('#spin')
        page.click('#expand')
        assert page.locator('body').get_attribute('class')=='expanded'
        page.click('#expand')
        page.click('#share')
        link = page.evaluate('navigator.clipboard.readText()')
        assert '#1,0,23,' in link and '~437dd7' in link
        page.goto(link)
        page.reload()
        page.wait_for_selector('body[data-ready]')
        page.click('#adjust')
        assert page.locator('input[type=range]').first.input_value()=='23'
        assert page.locator('input[type=color]').first.input_value()=='#437dd7'
        settle(page)
        with page.expect_download() as download:
            page.click('#photo')
        assert download.value.path().stat().st_size>10000
        assert not errors,errors
        print('touch' if phone else 'desktop','OK:',url,flush=True)
        ctx.close()
    browser.close()
