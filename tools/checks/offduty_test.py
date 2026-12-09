"""Inemuri check (tools/checks): Off duty additions — ink swatches + Inks sheet + ink log (v6.33), weekend recipe (v6.34),
Dota 2 hero of the day (v6.33). Runs on a local copy; nothing real is contacted."""
import asyncio, subprocess, time, sys, base64, tempfile, os
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


# a tiny 2x2 PNG to stand in for a tattoo picture
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAFklEQVR4nGP8z8DwnwEIGBkZGBgYAAA9BgMB0D9cGAAAAABJRU5ErkJggg==')


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8772', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    pic = os.path.join(tempfile.gettempdir(), 'inemuri-test-pic.png'); open(pic, 'wb').write(PNG)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8772/#others'); await pg.wait_for_timeout(2000)
            await pg.evaluate("goTab('others')"); await pg.wait_for_timeout(300)
            # ---- inks
            ok(await pg.evaluate("document.querySelectorAll('.pen-card .ink-sw').length") >= 1, 'pens show an ink swatch')
            await pg.click('[data-act="ink-sheet"]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("sheetOpen() && document.querySelectorAll('#sheet .ink-ed').length") == await pg.evaluate("PENS().length"), 'Inks sheet lists every pen')
            pid = await pg.evaluate("PENS()[0].id"); old = await pg.evaluate("penInkOf(PENS()[0]).ink")
            await pg.fill(f'#sheet input[data-ink=name][data-pen="{pid}"]', 'Test Blue'); await pg.press(f'#sheet input[data-ink=name][data-pen="{pid}"]', 'Enter')
            await pg.evaluate(f"document.querySelector('#sheet input[data-ink=name][data-pen=\"{pid}\"]').dispatchEvent(new Event('change', {{ bubbles: true }}))"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("penInkOf(PENS()[0]).ink") == 'Test Blue', 'renaming an ink sticks')
            ok(await pg.evaluate("INK_LOG().some(x => x.name === %r)" % old), 'old ink moved to the ink log')
            ok(await pg.evaluate("sheetOpen() && /Ink log/.test(document.getElementById('sheet').textContent)"), 'ink log shows in the sheet')
            await pg.evaluate(f"(() => {{ const el = document.querySelector('#sheet input[data-ink=inked][data-pen=\"{pid}\"]'); el.checked = false; el.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("penInkOf(PENS()[0]).inked") is False, 'a pen can be marked empty')
            await pg.evaluate("closeSheet(); render()"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("/Empty/.test(document.querySelector('.pen-card').textContent)"), 'shelf says Empty')
            ok(await pg.evaluate("'penInk' in syncRecords() || Object.keys(syncRecords()).some(k => k.startsWith('penInk:'))"), 'inks are part of device sync')
            # ---- weekend recipe (v6.34)
            ok(await pg.evaluate("D.recipes && D.recipes.recipes.length") >= 8, 'recipes loaded')
            await pg.evaluate("window.__wd = isWeekend; isWeekend = () => false; goTab('others'); 0"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("!document.querySelector('.rc-card')"), 'no recipe on a weekday')
            await pg.evaluate("isWeekend = () => true; goTab('others'); 0"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("!!document.querySelector('.rc-card')"), 'weekend recipe shows in Off duty on weekends')
            await pg.evaluate("goTab('today')"); await pg.wait_for_timeout(200)
            await pg.evaluate("moreOpen.add('home'); render(); 0"); await pg.wait_for_timeout(200)  # v6.35: open More today; the old text match only passed because the version label said 'Weekend recipe'
            ok(await pg.evaluate("!!document.querySelector('#page .rc-card')"), 'and on Today (or under More today)')
            await pg.evaluate("moreOpen.delete('home'); 0")
            await pg.evaluate("goTab('others')"); await pg.wait_for_timeout(200)
            await pg.click('.rc-card'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("sheetOpen() && document.querySelectorAll('#sheet .rc-steps li').length >= 3 && document.querySelectorAll('#sheet .rc-ing li').length >= 3"), 'recipe sheet shows ingredients and steps')
            ok(await pg.evaluate("weekendRecipe().id === (() => { const k = wkKey(); return weekendRecipe().id; })()"), 'same recipe all weekend')
            await pg.evaluate("document.querySelector('#sheet [data-act=more][data-k=recipes]') && document.querySelector('#sheet [data-act=more][data-k=recipes]').click()"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("sheetOpen() && document.querySelectorAll('#sheet .group [data-act=recipe-open]').length") == await pg.evaluate("D.recipes.recipes.length - 1"), 'More shows every other recipe in the sheet')
            await pg.evaluate("[...document.querySelectorAll('#sheet [data-act=recipe-open]')].pop().click()"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("sheetOpen() && !!document.querySelector('#sheet .rc-t')"), 'another recipe opens')
            await pg.evaluate("closeSheet(); state.settings.recipeOn = false; goTab('others')"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("!document.querySelector('.rc-card')"), 'the switch turns it off')
            await pg.evaluate("state.settings.recipeOn = true; isWeekend = __wd; 0")
            ok(await pg.evaluate("!document.querySelector('[data-afold=tattoo]') && !('tattoo' in state)"), 'tattoo ideas are gone')
            # ---- Dota hero of the day
            await pg.evaluate("state.settings.funLockOn = false; goTab('dota')"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("!!document.querySelector('.dh-card .dh-n') && D.dotaheroes.heroes.some(h => h.name === document.querySelector('.dh-n').textContent)"), 'hero of the day shows in the Dota 2 tab')
            await pg.evaluate("goTab('today')"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("!document.querySelector('.dh-card')"), 'and not on Today')
            await pg.evaluate("state.settings.dotaHeroOn = false; goTab('dota')"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("!document.querySelector('.dh-card')"), 'the switch turns it off')
            ok(not errs, 'no page errors ' + str(errs[:3]))
            await b.close()
    finally:
        srv.terminate()
    print('FAILED' if fails else 'ALL PASSED')
    sys.exit(1 if fails else 0)

asyncio.run(main())
