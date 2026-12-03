"""Inemuri check (tools/checks): ARISCAT in OT calculators › Pre-op risk (v6.46). Points from Canet 2010; bands < 26 / 26–44 / ≥ 45."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


def setv(d):
    return "(()=>{Object.keys(calcV).filter(k=>k.startsWith('p_ar')).forEach(k=>delete calcV[k]); delete calcV.age; Object.assign(calcV," + d + "); return ariscatRes();})()"


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8772', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8772/index.html'); await pg.wait_for_timeout(1500)
            r = await pg.evaluate(setv('{}')); ok('0 points' in r and 'Low' in r, 'nothing ticked: 0, low')
            r = await pg.evaluate(setv("{age:'65', p_ar5:'15', p_ar6:'16'}")); ok('34 points' in r and 'Intermediate' in r, '65 y, upper abdominal, 2–3 h: 3+15+16 = 34, intermediate')
            r = await pg.evaluate(setv("{age:'85', p_ar2:'8', p_ar5:'24', p_ar6:'23', p_ar3:true, p_ar4:true, p_ar7:true}")); ok('107 points' in r and 'High' in r, '85 y, SpO₂ 91–95, intrathoracic, > 3 h, infection, anaemia, emergency: 107, high')
            r = await pg.evaluate(setv("{p_ar1:'16', p_ar2:'24', p_ar5:'24', p_ar6:'23', p_ar3:true, p_ar4:true, p_ar7:true}")); ok('123 points' in r, 'all worst options: 123 points')
            r = await pg.evaluate(setv("{p_ar5:'15', p_ar4:true}")); ok('26 points' in r and 'Intermediate' in r, '26 is intermediate')
            r = await pg.evaluate(setv("{p_ar5:'24', p_ar6:'16', p_ar1:'3'}")); ok('43 points' in r and 'Intermediate' in r, '43 intermediate')
            r = await pg.evaluate(setv("{p_ar5:'24', p_ar6:'16', p_ar1:'3', p_ar2:'8'}")); ok('51 points' in r and 'High' in r, '≥ 45 high')
            await pg.evaluate("calcV.tab='pre'; goTab('calc'); 0"); await pg.wait_for_timeout(400)
            ok(await pg.evaluate("!!document.querySelector('[data-k=\"calc:ar\"], #calc-ar') || /ARISCAT/.test(document.body.textContent)"), 'ARISCAT shows on Pre-op risk')
            ok(await pg.evaluate("CALC_INDEX.some(c => c[2] === 'calc:ar')"), 'ARISCAT is in app search')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
