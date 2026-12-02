"""Inemuri check (tools/checks): tab bar swipe (v6.36). The tabs follow the finger, glide to a set, and the bar is not rebuilt."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8772', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', has_touch=True, is_mobile=True)
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8772/index.html'); await pg.wait_for_timeout(1500)
            await pg.evaluate("for (let i = 0; i < 5 && sheetOpen(); i++) closeSheet(); tbSet(0); goTab('today'); 0"); await pg.wait_for_timeout(500)
            cdp = await ctx.new_cdp_session(pg)
            box = await pg.evaluate("(()=>{const r=document.querySelector('.tb-side').getBoundingClientRect();return [r.left+r.width*0.8, r.top+r.height/2, r.width]})()")
            x, y, W = box
            await pg.evaluate("window.__tr = document.querySelector('.tb-tr'); 0")

            async def touch(kind, px):
                await cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': px, 'y': y}]})

            # slow drag, short: should snap back
            await touch('touchStart', x)
            for i in range(1, 6):
                await touch('touchMove', x - i * 6); await pg.wait_for_timeout(40)
            mid = await pg.evaluate("document.querySelector('.tb-tr').style.transform")
            ok('translate3d(-30' in mid, 'tabs follow the finger while dragging (' + mid + ')')
            await touch('touchEnd', 0); await pg.wait_for_timeout(600)
            ok(await pg.evaluate("tbPage") == 0, 'a short slow drag springs back')
            # long drag: goes to set 2
            await touch('touchStart', x)
            for i in range(1, 16):
                await touch('touchMove', x - i * W * 0.04); await pg.wait_for_timeout(40)
            await touch('touchEnd', 0); await pg.wait_for_timeout(600)
            ok(await pg.evaluate("tbPage") == 1, 'a long drag moves to the second set')
            ok(await pg.evaluate("window.__tr === document.querySelector('.tb-tr')"), 'bar is slid in place, not rebuilt (so it glides)')
            ok(await pg.evaluate("document.querySelectorAll('.tb-dots').length") == 0, 'no dots under the tab bar')
            ok(await pg.evaluate("Math.round(document.querySelector('.tabbar').getBoundingClientRect().height)") <= 62, 'tab bar is slim (no empty row under the tabs)')
            ok(await pg.evaluate("[...document.querySelector('.tb-tr').children].slice(2).every(e => !e.hasAttribute('aria-hidden'))"), 'second set is reachable')
            # quick flick back
            await touch('touchStart', x - W * 0.5)
            for i in range(1, 4):
                await touch("touchMove", x - W * 0.5 + i * 22); await pg.wait_for_timeout(16)
            await touch('touchEnd', 0); await pg.wait_for_timeout(600)
            ok(await pg.evaluate("tbPage") == 0, 'a quick flick switches back')
            # dragging past the end resists
            await touch('touchStart', x - W * 0.6)
            for i in range(1, 6):
                await touch('touchMove', x - W * 0.6 + i * 20); await pg.wait_for_timeout(40)
            t = await pg.evaluate("document.querySelector('.tb-tr').style.transform")
            ok('translate3d(30px' in t, 'soft resistance past the first set (' + t + ')')
            await touch('touchEnd', 0); await pg.wait_for_timeout(600)
            ok(await pg.evaluate("tbPage") == 0 and await pg.evaluate("document.querySelector('.tb-tr').style.transform") == '', 'settles back cleanly')
            await pg.evaluate("document.querySelector('.tb-sw').click(); 0"); await pg.wait_for_timeout(500)
            ok(await pg.evaluate("tbPage") == 1, 'tapping the dots still switches')
            await pg.evaluate("goTab('study'); 0"); await pg.wait_for_timeout(400)
            ok(await pg.evaluate("tbPage") == 0, 'opening a tab from the other set jumps to its set')
            await pg.screenshot(path='/tmp/tb.png', clip={'x': 0, 'y': 744, 'width': 390, 'height': 100})
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
