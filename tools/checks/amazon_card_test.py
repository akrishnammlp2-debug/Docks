"""Inemuri check (tools/checks): Money › Amazon Pay ICICI card before and after its first bill (v6.63). Fake cards only; runs on a local copy, nothing real is contacted."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


FAKE = """(()=>{state.private=state.private||{}; state.private.money={updated:'2026-12-21',year:2026,months:{'2026-11':{'HDFC ••1111':100}},bills:[],
 newCards:[{id:'icici-9999',bank:'ICICI Bank',last:'9999',kind:'amazon-pay',look:5,cut:25,fee:'None'}],
 cards:[{id:'hdfc-1111',bank:'HDFC Bank',kind:'millennia',look:2,last:'1111',total:100,min:1,bill:'2098-12-15',due:'2099-01-03'},
 {id:'icici-7006',bank:'ICICI Bank',kind:'coral',look:3,last:'7006',total:50,min:1,bill:'2098-12-15',due:'2099-01-08'}]}; goTab('money'); mnTab='bills'; render(); if (sheetOpen()) closeSheet(); return 0;})()"""


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8772', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    shots = sys.argv[1] if len(sys.argv) > 1 else ''
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for scheme in ('light', 'dark'):
                ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', color_scheme=scheme)
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                await pg.goto('http://localhost:8772/index.html'); await pg.wait_for_timeout(1500)
                await pg.evaluate(FAKE); await pg.wait_for_timeout(500)
                if shots:
                    await pg.evaluate("document.getElementById('mn-wallet').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(600); await pg.screenshot(path=f'{shots}/{scheme}-front.png')
                ok(await pg.evaluate("document.querySelectorAll('#mn-wallet .mn-card').length") == 3, scheme + ': the new card is in the wallet')
                ok(await pg.evaluate("document.querySelectorAll('.mn-rg').length") == 2, scheme + ': no ring for a card without a bill')
                ok('150' in await pg.evaluate("document.querySelector('.mn-big').textContent"), scheme + ': not counted in dues')
                await pg.evaluate("document.querySelector('[data-id=\"icici-9999\"]').click()"); await pg.wait_for_timeout(1200)
                ok(await pg.evaluate("/26th – 25th/.test(document.querySelector('[data-id=\"icici-9999\"] .mn-back').textContent)"), scheme + ': back shows the cycle')
                ok(await pg.evaluate("(()=>{const c=document.querySelector('[data-id=\"icici-9999\"] .mn-back'), g=c.querySelector('.mn-grid').getBoundingClientRect(), u=c.querySelector('.mn-use').getBoundingClientRect(); return g.bottom <= u.top + 1})()"), scheme + ': back text does not overlap')
                if shots:
                    await pg.evaluate("document.getElementById('mn-wallet').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(600); await pg.screenshot(path=f'{shots}/{scheme}-back.png')
                ok(await pg.evaluate("CARD_PICKS.every(p => CARD_GUIDE[p[1]])"), scheme + ': every pick names a known card')
                ok(await pg.evaluate("mnBillKey('2026-12-20','icici-9999')") == '2026-12', scheme + ': spends before the first bill use its own cycle')
                await pg.evaluate("state.private.money.cards.push({id:'icici-9999',bank:'ICICI Bank',look:1,last:'9999',total:10,min:1,bill:'2098-12-25',due:'2099-01-12'}); render(); 0"); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("document.querySelectorAll('#mn-wallet .mn-card').length") == 3, scheme + ': the first bill replaces the waiting card')
                ok(await pg.evaluate("cardFor('amazon-pay').last") == '9999', scheme + ': recognised as the Amazon Pay card')
                ok(await pg.evaluate("[mnBillKey('2026-12-25','icici-9999'), mnBillKey('2026-12-26','icici-9999'), mnBillKey('2026-12-16','icici-7006'), mnBillKey('2026-12-21','hdfc-1111')].join()") == '2026-12,2027-01,2027-01,2027-01', scheme + ': spends fall in the right cycle')
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
