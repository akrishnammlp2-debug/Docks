"""Inemuri check (tools/checks): v6.72 answer buttons show exact days and their meaning, and fit.
Runs on a local copy, nothing real is contacted."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8834', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8834/index.html'); await pg.wait_for_timeout(1800)
            gaps = await pg.evaluate("[7, 14, 21, 24, 27, 45, 90].map(n => srsPreview({ lvl: 3, n: 3, last: addDays(today(), -n), due: today(), f: { s: n, d: 5, st: 2, r: 3, l: 0 } }).map(srsWhen))")
            ok(all(len(set(g[1:])) == 3 for g in gaps), f'Hard, Good and Easy never look the same {gaps}')
            m = await pg.evaluate("[1, 2].map(n => srsMsg({ g: 1, last: today(), due: addDays(today(), n) }))")
            ok('tomorrow' in m[0] and '2 days' in m[1], f'Again message gives the real gap {m}')
            cid = await pg.evaluate("ECGS()[0].id")
            await pg.evaluate("id => { state.flash = { ['ecg|' + id]: { lvl: 3, n: 3, last: addDays(today(), -24), due: today(), f: { s: 24, d: 5, st: 2, r: 3, l: 0 } } }; fc = { k: 'ecg', id }; openSheet('<div class=\"sheet-in\">' + fcBtns() + '</div>'); }", cid)
            for pal in ['sunset', 'wing', 'booth']:
                for dark in ['light', 'dark']:
                    await pg.evaluate("([p, d]) => { state.settings.palette = p; state.settings.theme = d; document.documentElement.dataset.pal = p; document.documentElement.dataset.theme = d; }", [pal, dark])
                    await pg.emulate_media(color_scheme=dark)
                    for w in [320, 390, 1440]:
                        await pg.set_viewport_size({'width': w, 'height': 844}); await pg.wait_for_timeout(350)
                        fit = await pg.evaluate("[...document.querySelectorAll('.srs-g')].every(b => { const r = b.getBoundingClientRect(); return [...b.children].every(c => { const q = c.getBoundingClientRect(); return q.left >= r.left - .5 && q.right <= r.right + .5; }); })")
                        ok(fit, f'labels fit inside the buttons: {pal} {dark} {w}px')
                        if w == 390 and len(sys.argv) > 1:
                            await pg.screenshot(path=f'{sys.argv[1]}/{pal}-{dark}.png')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
