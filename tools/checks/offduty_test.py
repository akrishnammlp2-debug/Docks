"""Inemuri check (tools/checks): v6.33 Off duty additions — ink swatches + Inks sheet + ink log, tattoo ideas (notes and a
picture kept on this device), Dota 2 hero of the day. Runs on a local copy; nothing real is contacted."""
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
            # ---- tattoo ideas
            await pg.evaluate("(() => { const d = document.querySelector('details[data-afold=tattoo]'); if (d) d.open = true; })()")
            await pg.fill('form[data-form=tattoo] input[name=text]', 'Fudge on a rune')
            await pg.click('form[data-form=tattoo] button[type=submit]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("state.tattoo.length") == 1 and await pg.evaluate("state.tattoo[0].text") == 'Fudge on a rune', 'a typed idea is added')
            await pg.evaluate("(() => { const d = document.querySelector('details[data-afold=tattoo]'); if (d) d.open = true; })()")
            await pg.fill('form[data-form=tattoo] input[name=text]', 'Rune sketch')
            await pg.set_input_files('#tt-file', pic); await pg.wait_for_timeout(1200)
            ok(await pg.evaluate("state.tattoo.length") == 2 and await pg.evaluate("!!state.tattoo.find(t => t.pic && t.text === 'Rune sketch')"), 'a picture idea is added with its caption')
            await pg.evaluate("(() => { const d = document.querySelector('details[data-afold=tattoo]'); if (d) d.open = true; })()"); await pg.wait_for_timeout(600)
            ok(await pg.evaluate("!!document.querySelector('.tt-im img')"), 'the picture shows on this device')
            ok(await pg.evaluate("!JSON.stringify(state.tattoo).includes('data:image')"), 'the picture itself is not in synced data')
            await pg.evaluate("(() => { const t = state.tattoo.find(x => x.pic); state.tattoo.push({ ...t, id: 'away1', pic: 'not-here', picOn: 'iPad', created: new Date(Date.now() + 1000).toISOString() }); commit(); document.querySelector('details[data-afold=tattoo]').open = true; })()"); await pg.wait_for_timeout(600)
            ok(await pg.evaluate("/on your iPad/.test(document.querySelector('.tt-im.away') ? document.querySelector('.tt-im.away').textContent : '')"), 'a picture from another device says where it is')
            await pg.evaluate("state.tattoo = state.tattoo.filter(t => t.id !== 'away1'); commit()")
            n = await pg.evaluate("state.tattoo.length")
            await pg.evaluate("(() => { document.querySelector('details[data-afold=tattoo]').open = true; document.querySelector('[data-act=tt-remove]').click(); })()"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("state.tattoo.length") == n - 1, 'Remove works')
            await pg.evaluate("document.getElementById('undoBtn').click()"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("state.tattoo.length") == n, 'Undo brings it back')
            # ---- Dota hero of the day
            await pg.evaluate("goTab('dota')"); await pg.wait_for_timeout(300)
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
