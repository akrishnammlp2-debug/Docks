"""Inemuri check (tools/checks): My orders for every store (v6.56). Amazon and Nykaa always get their own tab, a store with 3+ orders
this year gets its own tab, rarer stores share "Other stores" (store name on each order). Fake orders on a local copy; nothing real is contacted."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


SEED = """
const y = today().slice(0, 4); const o = (d, n, t, extra) => ({ date: y + d, no: 'X' + d, total: t, items: [{ n, q: 1, p: t }], ...(extra || {}) });
state.private = state.private || {};
state.private.shop = { stores: {
  amazon: { name: 'Amazon', orders: [o('-01-05', 'Pen', 500)] },
  nykaa: { name: 'Nykaa', orders: [o('-02-05', 'Sunscreen', 400)] },
  myntra: { name: 'Myntra', orders: [o('-03-01', 'Kurta', 900), o('-04-01', 'Shoes', 2000), o('-11-01', 'Jeans', 1500, { eta: addDays(today(), 2), status: 'shipped' })] },
  snitch: { name: 'Snitch', orders: [o('-05-01', 'Shirt', 1200)] },
  ajio: { name: 'Ajio', orders: [o('-06-01', 'Bag', 800), o('-07-01', 'Belt', 300)] } } };
0"""


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8781', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for w, scheme in [(390, 'light'), (390, 'dark'), (1440, 'light')]:
                ctx = await b.new_context(viewport={'width': w, 'height': 844}, service_workers='block', color_scheme=scheme)
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                await pg.goto('http://localhost:8781/index.html'); await pg.wait_for_timeout(1800)
                tag = f'{w} {scheme}: '
                await pg.evaluate(SEED)
                g = await pg.evaluate("shopGroups()")
                ok(g['own'] == ['amazon', 'nykaa', 'myntra'], tag + 'own tabs Amazon, Nykaa, Myntra (3 orders)')
                ok(g['other'] == ['ajio', 'snitch'], tag + 'Ajio and Snitch share Other stores')
                await pg.evaluate("closeSheet(); shopKey = 'myntra'; goTab('orders')"); await pg.wait_for_timeout(300)
                tabs = await pg.evaluate("[...document.querySelectorAll('.shop-tabs button')].map(b => b.textContent)")
                ok(tabs == ['Amazon', 'Nykaa', 'Myntra', 'Other stores'], tag + 'tabs drawn in order: ' + ', '.join(tabs))
                ok(await pg.evaluate("/arriving/.test(document.querySelector('.shop-order').innerText)"), tag + 'order on the way shows arriving')
                await pg.click('.shop-tabs button:last-child'); await pg.wait_for_timeout(300)
                txt = await pg.evaluate("document.body.innerText")
                ok('Snitch ·' in txt and 'Ajio ·' in txt, tag + 'Other stores shows store name on each order')
                ok(await pg.evaluate("document.querySelectorAll('.shop-order').length === 3"), tag + 'Other stores lists all 3 orders')
                await pg.evaluate("shopKey = 'snitch'; render()"); await pg.wait_for_timeout(200)
                ok(await pg.evaluate("document.querySelector('.shop-tabs button.on').textContent === 'Other stores'"), tag + 'search hit on a small store opens Other stores')
                ok(await pg.evaluate("allDeliveries().some(d => d.store === 'Myntra')"), tag + 'Myntra parcel reaches the calendar')
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
    print('PASS' if not fails else f'{len(fails)} FAILED'); sys.exit(1 if fails else 0)

asyncio.run(main())
