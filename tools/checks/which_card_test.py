"""Inemuri check (tools/checks): Money › Which card, Ornge and Rubyx (v6.71). Fake cards only; runs on a local copy, nothing real is contacted."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


FAKE = """(()=>{const d=n=>addDays(today(),n); state.private=state.private||{}; state.private.money={updated:today(),year:+today().slice(0,4),months:{[today().slice(0,7)]:{'HDFC ••4444':250}},
 newCards:[{id:'icici-9999',bank:'ICICI Bank',last:'9999',kind:'amazon-pay',look:5,cut:25,fee:'None'}],
 addCards:[{id:'hdfc-4444',bank:'HDFC Bank',last:'4444',kind:'ornge',look:6,fee:'None, for life'},{id:'icici-rubyx',bank:'ICICI Bank',last:'',kind:'rubyx',look:7,fee:'None, for life'}],
 bills:[{id:'airtel-wifi',name:'Airtel Wi-Fi',plan:'Plan',total:500,late:600,period:'1 – 30',bill:d(-5),due:d(12)}],
 cards:[{id:'hdfc-2222',bank:'HDFC Bank',kind:'upi-rupay',look:1,last:'2222',total:100,min:1,bill:d(-10),due:d(9)},{id:'hdfc-1111',bank:'HDFC Bank',kind:'millennia',look:2,last:'1111',total:100,min:1,bill:d(-10),due:d(9)},
 {id:'icici-3333',bank:'ICICI Bank',kind:'coral',look:3,last:'3333',total:50,min:1,bill:d(-10),due:d(8)}]}; state.cardPts={}; goTab('money'); if (sheetOpen()) closeSheet(); return 0;})()"""
W = "document.documentElement.scrollWidth <= innerWidth + 1"


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8783', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    shots = sys.argv[1] if len(sys.argv) > 1 else ''
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for w, h, scheme, pal in ((390, 844, 'light', 'sunset'), (390, 844, 'dark', 'sunset'), (390, 844, 'light', 'wing'), (390, 844, 'dark', 'booth'), (1440, 900, 'light', 'sunset')):
                t = f'{w} {scheme} {pal}: '
                ctx = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block', color_scheme=scheme)
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                ev = pg.evaluate

                async def shot(n):
                    if shots:
                        await pg.wait_for_timeout(700); await pg.screenshot(path=f'{shots}/{w}-{scheme}-{pal}-{n}.png', full_page=True)
                await pg.goto('http://localhost:8783/index.html'); await pg.wait_for_timeout(1500)
                await ev(f"state.settings.palette='{pal}'; 0"); await ev(FAKE); await pg.wait_for_timeout(500)
                ok(await ev("document.querySelectorAll('.mn-tile').length") == 8 and await ev("!document.getElementById('mn-wallet')"), t + 'opens on Which card with 8 everyday places')
                ok(await ev("CARD_PICKS.every(p => CARD_GUIDE[p[1]] && p[4] && p[5]) && MN_ORDER.length === Object.keys(CARD_GUIDE).length"), t + 'every place names a known card')
                ok(await ev("document.querySelectorAll('.mn-mini').length") == 6, t + 'all six cards in the strip')
                ok(await ev(W), t + 'no sideways scrolling')
                await shot('use')
                await ev("document.querySelector('.mn-mini[data-id=ornge]').click()"); await pg.wait_for_timeout(300)
                ok(await ev("/Swiggy/.test(document.querySelector('.mn-one .mn-places').textContent) && /No bill yet/.test(document.querySelector('.mn-one').textContent)"), t + 'tapping a card lists its places')
                await shot('ornge')
                await ev("document.querySelector('.mn-mini[data-id=coral]').click()"); await pg.wait_for_timeout(200)
                ok(await ev("/No place where it wins/.test(document.querySelector('.mn-one').textContent)"), t + 'Coral says it wins nowhere')
                await pg.fill('#mn-q', 'wifi'); await pg.wait_for_timeout(200)
                ok(await ev("/Amazon Pay ICICI/.test(document.getElementById('mn-hits').textContent) && document.getElementById('mn-browse').hidden"), t + 'search finds the Wi-Fi bill')
                ok(await ev("getComputedStyle(document.getElementById('mn-browse')).display") == 'none', t + 'search hides the rest')
                await shot('search')
                await pg.fill('#mn-q', 'zzzz'); ok(await ev("!document.getElementById('mn-pick-none').hidden"), t + 'an unknown place gets the fallback')
                await pg.fill('#mn-q', ''); ok(await ev("!document.getElementById('mn-browse').hidden"), t + 'clearing the box brings everything back')
                await ev("document.querySelector('[data-act=mn-tab][data-m=bills]').click()"); await pg.wait_for_timeout(300)
                ok(await ev("document.querySelectorAll('#mn-wallet .mn-card').length") == 7, t + 'six cards and the Wi-Fi in the wallet')
                ok('750' in await ev("document.querySelector('.mn-big').textContent"), t + 'new cards add nothing to the dues')
                await shot('bills')
                for i in ('hdfc-4444', 'icici-rubyx', 'icici-3333'):
                    await ev(f"document.querySelector('.mn-card[data-id=\"{i}\"]').click()"); await pg.wait_for_timeout(1000)
                    ok(await ev(f"(()=>{{const c=document.querySelector('.mn-card[data-id=\"{i}\"] .mn-back'), g=c.querySelector('.mn-grid').getBoundingClientRect(), u=c.querySelector('.mn-use').getBoundingClientRect(); return g.bottom <= u.top + 1}})()"), t + i + ': back text does not overlap')
                    await shot(i)
                await ev("document.querySelector('[data-act=mn-tab][data-m=spend]').click()"); await pg.wait_for_timeout(300)
                ok(await ev("!!document.querySelector('.mn-months') && !document.getElementById('mn-wallet')"), t + 'Spending has the year')
                ok(await ev(W), t + 'Spending: no sideways scrolling')
                # first bills: matched by digits, or by bank
                await ev("state.private.money.cards.push({id:'hdfc-4444',bank:'HDFC Bank',look:1,last:'4444',total:250,min:1,bill:today(),due:addDays(today(),2)},{id:'icici-7777',bank:'ICICI Bank',look:2,last:'7777',total:5,min:1,bill:today(),due:addDays(today(),15)},{id:'icici-9999',bank:'ICICI Bank',look:3,last:'9999',total:5,min:1,bill:today(),due:addDays(today(),15)}); goTab('money'); 0"); await pg.wait_for_timeout(300)
                ok(await ev("['ornge','rubyx','amazon-pay'].map(k => cardFor(k).last).join()") == '4444,7777,9999', t + 'first bills land on the right cards')
                ok(await ev("mnTab === 'bills' && document.querySelectorAll('#mn-wallet .mn-card').length === 7"), t + 'a bill due in 2 days opens Bills; no card shows twice')
                ok(await ev("mnCol('HDFC ••4444')") == '#d9772b', t + 'Ornge has its own colour in the year view')
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
