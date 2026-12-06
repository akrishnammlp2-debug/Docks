"""Inemuri check (tools/checks): v6.53 (6 Dec 2026). ECG/ABG cards shown before they are due are extra practice:
Hard/Good/Easy keep the due date, Again reschedules. Chip rows wrap on mouse screens so they can be reached. Local copy only."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8785', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8785/index.html'); await pg.wait_for_timeout(2500)
            # a card last seen 2 days ago, due in 25 days
            await pg.evaluate("""state.settings.fcExtraOn = true; state.flash = { 'abg|dka': { lvl: 2, n: 3, last: addDays(today(), -2), due: addDays(today(), 25), f: { s: 27, d: 5, st: 2, r: 3, l: 0 } } };
              fc = { k: 'abg', id: 'dka', step: 99, seed: 's1' }; 0""")
            html = await pg.evaluate("fcBtns()")
            ok('Extra practice' in html and html.count('keeps ') == 3, 'early card: buttons say Hard/Good/Easy keep the date')
            due0 = await pg.evaluate("state.flash['abg|dka'].due")
            await pg.evaluate("fcMark(3)")
            r = await pg.evaluate("state.flash['abg|dka']")
            ok(r['due'] == due0 and r['ex'] == await pg.evaluate("today()"), f'Good on an early card keeps the due date ({r})')
            ok(await pg.evaluate("fcDone('abg', 'dka')"), 'extra practice counts as done today')
            await pg.evaluate("state.flash['abg|dka'].ex = addDays(today(), -1); fc = { k: 'abg', id: 'dka', step: 99, seed: 's1' }; fcMark(1)")
            r2 = await pg.evaluate("state.flash['abg|dka']")
            ok(r2['due'] < due0 and r2['last'] == await pg.evaluate("today()"), f'Again on an early card brings it back sooner ({r2["due"]})')
            # a due card still uses normal spacing
            await pg.evaluate("state.flash = { 'abg|dka': { lvl: 2, n: 3, last: addDays(today(), -27), due: today(), f: { s: 27, d: 5, st: 2, r: 3, l: 0 } } }; fc = { k: 'abg', id: 'dka', step: 99, seed: 's1' }; 0")
            ok('Extra practice' not in await pg.evaluate("fcBtns()"), 'due card shows normal buttons')
            # chip rows wrap with a mouse
            await pg.evaluate("goTab('study'); 0"); await pg.wait_for_timeout(300)
            fw = await pg.evaluate("(() => { const d = document.createElement('div'); d.className = 'strip'; document.body.appendChild(d); const w = getComputedStyle(d).flexWrap; d.remove(); return w; })()")
            ok(fw == 'wrap', f'chip rows wrap on a mouse screen ({fw})')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
