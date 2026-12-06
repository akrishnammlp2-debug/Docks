"""Inemuri check (tools/checks): Fudge's "I ordered ... today" button is only active when a reorder is near (6 Dec 2026).
A recent order shows "✓ Ordered <date>" with a small "Ordered again today?" link instead. Local copy only."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8782', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8782/index.html'); await pg.wait_for_timeout(1500)
            # dry food ordered 7 days ago (every 2 months), wet food last ordered 22 days ago (every 24 days)
            await pg.evaluate("""state.private = Object.assign({}, state.private || {}, { cat: { foods: [
              { id: 'dry', kind: 'dry', name: 'Dry', everyMonths: 2, orders: [addDays(today(), -7)] },
              { id: 'wet', kind: 'wet', name: 'Wet', everyDays: 24, orders: [addDays(today(), -22)] }] } }); state.catOrdered = {}; 0""")
            await pg.evaluate("goTab('fudge')"); await pg.wait_for_timeout(400)
            btn = await pg.evaluate("[...document.querySelectorAll('.fdg-btn')].map(x => x.textContent)")
            again = await pg.evaluate("document.querySelectorAll('.fdg-food .fdg-again').length")
            ok(btn == ['I ordered wet food today'], f'only the food near reorder has the big button {btn}')
            ok(again == 1, f'recently ordered food shows the small "Ordered again" link ({again})')
            ok('Ordered ' in await pg.evaluate("document.querySelector('.fdg-done').textContent"), 'recent order shows ✓ Ordered <date>')
            await pg.evaluate("catSheet()"); await pg.wait_for_timeout(300)
            n = await pg.evaluate("document.querySelectorAll('#sheet .cat-btn[data-act=cat-ordered]').length")
            ok(n == 1, f'Fudge sheet: one active button ({n})')
            # care: deworming done 10 days ago (every 90), grooming done 20 days ago (every 14 = due)
            await pg.evaluate("closeSheet && closeSheet(); state.settings.careOn = true; state.settings.groomEvery = 14; state.catCare = { deworm: addDays(today(), -10), vet: addDays(today(), -30), groom: addDays(today(), -20) }; goTab('today'); goTab('fudge'); 0")
            await pg.wait_for_timeout(400)
            cb = await pg.evaluate("[...document.querySelectorAll('.fdg-care .cat-btn[data-act=care-done]')].map(x => x.dataset.id)")
            ca = await pg.evaluate("[...document.querySelectorAll('.fdg-care .fdg-again')].map(x => x.dataset.id)")
            ok(cb == ['groom'], f'care: only the due one has the Done today button {cb}')
            ok(sorted(ca) == ['deworm', 'vet'], f'care: recently done ones show the small link {ca}')
            await pg.evaluate("catSheet()"); await pg.wait_for_timeout(300)
            n2 = await pg.evaluate("document.querySelectorAll('#sheet .cat-btn[data-act=care-done]').length")
            ok(n2 == 1, f'Fudge sheet: one active care button ({n2})')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
