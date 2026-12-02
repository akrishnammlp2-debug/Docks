"""Inemuri check (tools/checks): Thesis › Group column (v6.45). Fake sequence and cases only; runs on a local copy."""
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
 D.thesis={items:[{id:'th-2099-01-01-01',date:'2099-01-01',order:1,procedure:'TURP'},{id:'th-2099-01-01-02',date:'2099-01-01',order:2,procedure:'TURP'}]};
 state.thesisRec={}; state.thesisDone={}; state.thesisNo={}; thSub='cases'; thFilter='all'; goTab('thesis'); return 0;})()"""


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
            await pg.evaluate(FAKE); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("thGrp(5)") == 1 and await pg.evaluate("thGrp(9)") == 2, 'Column 1 = Group 1, Column 2 = Group 2')
            ok(await pg.evaluate("thGrp(99)") == 0, 'a number not in the sequence has no group')
            g = await pg.evaluate("[...document.querySelectorAll('.thgrp')].map(e => e.textContent)")
            ok(g == ['Group 1', 'Group 2'], 'table shows the group for each open case ' + str(g))
            ok(await pg.evaluate("document.body.textContent.includes('Next number: 7 (Group 1)')"), 'ring card shows the next number with its group')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
