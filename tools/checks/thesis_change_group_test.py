"""Inemuri check (tools/checks): Thesis › change group (v6.70). Fake sequence and cases only; runs on a local copy."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


FAKE = """(()=>{state.private=state.private||{}; state.private.thesisSeq={numbers:[5,9,7,3,11,2],usedBefore:2};
 state.private.thesis={'th-2099-01-01-01':'Test A · 70 M · 1','th-2099-01-01-02':'Test B · 72 M · 2'};
 D.thesis={items:[{id:'th-2099-01-01-01',date:'2099-01-01',order:1,procedure:'TURP'},{id:'th-2099-01-01-02',date:'2099-01-01',order:2,procedure:'TURP'},{id:'th-2099-01-02-03',date:'2099-01-02',order:3,procedure:'TURP'}]};
 state.thesisRec={}; state.thesisDone={}; state.thesisNo={}; state.thesisGrp={}; thSub='cases'; thFilter='all'; goTab('thesis'); return 0;})()"""


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8793', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8793/index.html'); await pg.wait_for_timeout(1500)
            await pg.evaluate(FAKE); await pg.wait_for_timeout(300)
            nums = "Object.fromEntries(Object.entries(thNumbers().map).map(([k, v]) => [k.slice(-2), v.n]))"
            async def change(row, pick):
                await pg.evaluate(f"document.querySelector('.thgrp[data-id$=\"-{row}\"]').click()"); await pg.wait_for_timeout(400)
                vals = await pg.evaluate("[...document.querySelectorAll('[data-form=th-grp] [name=pick]')].map(e => e.value)")
                await pg.evaluate(f"document.querySelector('[data-form=th-grp] [name=pick][value=\"{pick}\"]').click()")
                await pg.screenshot(path='/tmp/thgrp-' + row + '.png')
                await pg.evaluate("document.querySelector('[data-form=th-grp]').requestSubmit()"); await pg.wait_for_timeout(400)
                return vals
            ok(await pg.evaluate(nums) == {'01': 7, '02': 3, '03': 11}, 'starts in list order')
            v = await change('02', 'g1'); ok(v == ['', 'g1'], 'waiting case offers the other group ' + str(v))
            ok(await pg.evaluate(nums) == {'01': 3, '02': 7, '03': 11}, 'second patient taken first: numbers swap, later day untouched ' + str(await pg.evaluate(nums)))
            ok('✎' in await pg.evaluate("document.querySelector('.thgrp[data-id$=\"-02\"]').textContent"), 'changed group is marked')
            v = await change('02', 'auto'); ok(await pg.evaluate(nums) == {'01': 7, '02': 3, '03': 11}, 'back to list order')
            await pg.evaluate("['01','02'].forEach(k => { state.thesisRec['th-2099-01-01-' + k] = 'y'; }); render()")
            for k in ('01', '02'):
                await pg.evaluate(f"document.querySelector('[data-act=th-out][data-v=done][data-id$=\"-01-{k}\"]').click()"); await pg.wait_for_timeout(300)
            v = await change('01', 'sth-2099-01-01-02'); ok(v == ['', 'sth-2099-01-01-02', 'n2'], 'done case offers swap and unused number ' + str(v))
            ok(await pg.evaluate(nums) == {'01': 3, '02': 7, '03': 11}, 'done cases swapped')
            v = await change('02', 'n2'); m = await pg.evaluate(nums)
            ok(m == {'01': 3, '02': 2, '03': 7}, 'done case takes unused number; freed number passes on ' + str(m))
            ok(await pg.evaluate("thNumbers().used") == 4, 'count of used numbers unchanged')
            ok(await pg.evaluate("thGLog('th-2099-01-01-02').length") == 4, 'every change is logged')
            ok(await pg.evaluate("SYNC_MAP.includes('thesisGrp')"), 'group changes sync')
            await pg.evaluate("state.thesisGrp = {}; state.thesisDone = {}; state.thesisNo = {}; render(); 0")
            await change('02', 'g1')
            await pg.evaluate("document.querySelector('[data-act=th-rec][data-v=n][data-id$=\"-01-02\"]').click()"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate(nums) == {'01': 7, '03': 3}, 'not recruited: its number is freed')
            await pg.screenshot(path='/tmp/thpage.png')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
