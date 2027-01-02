"""Inemuri check (tools/checks): Money › Card points (v6.35). Fake cards only; runs on a local copy, nothing real is contacted."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


FAKE = """(()=>{state.private=state.private||{}; state.private.money={updated:'2026-11-29',year:2026,months:{},bills:[],
 cards:[{id:'a',bank:'HDFC Bank',kind:'millennia',last:'1111',total:1,min:1,due:'2099-01-03'},{id:'b',bank:'HDFC Bank',kind:'upi-rupay',last:'2222',total:1,min:1,due:'2099-01-05'},
 {id:'c',bank:'ICICI Bank',kind:'coral',last:'3333',total:1,min:1,due:'2099-01-08'}]}; state.cardPts={}; goTab('money'); mnTab='bills'; render(); if (sheetOpen()) closeSheet(); return 0;})()"""


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8771', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8771/index.html'); await pg.wait_for_timeout(1500)
            await pg.evaluate(FAKE); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("document.querySelectorAll('.pts-row').length") == 3, 'Card points lists all three cards')
            await pg.evaluate("ptsSheet('millennia')"); await pg.wait_for_timeout(300)
            await pg.fill('#sheet input[name=n]', '4200'); await pg.click('#sheet button[type=submit]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("state.cardPts.millennia && state.cardPts.millennia.n") == 4200, 'typing points saves them')
            ok(abs(await pg.evaluate("ptsBest('millennia', 4200)") - (4200 - 59 * 2)) < 0.01, 'Millennia: ₹1 a point, fee once per month of redeeming')
            ok(await pg.evaluate("ptsBest('upi-rupay', 1000)") == 250, 'UPI RuPay: ₹0.25 a point')
            ok(abs(await pg.evaluate("ptsBest('coral', 1840)") - (460 - 116.82)) < 0.01, "Coral: ₹0.25 a point minus ICICI's ₹99 + GST")
            ok(await pg.evaluate("ptsBest('coral', 300)") == 0, 'Coral: never below zero')
            await pg.evaluate("ptsSheet('upi-rupay')"); await pg.wait_for_timeout(200)
            await pg.fill('#sheet input[name=n]', '200'); await pg.click('#sheet button[type=submit]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("/Needs 300 more/.test(document.getElementById('sheet').textContent)"), 'says how many more are needed for the minimum')
            await pg.fill('#sheet input[name=n]', ''); await pg.click('#sheet button[type=submit]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("!('upi-rupay' in state.cardPts)"), 'an empty box clears the card')
            ok(await pg.evaluate("Object.keys(syncRecords()).some(k => k.startsWith('cardPts:'))"), 'points are part of device sync')
            await pg.evaluate("closeSheet(); state.settings.ptsOn = false; render(); 0"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("!document.querySelector('.pts-row')"), 'the switch turns it off')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
