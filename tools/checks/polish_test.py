"""Inemuri check (tools/checks): v6.64 polish. Runs on a local copy, nothing real is contacted."""
import asyncio, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8791', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for scheme in ('light', 'dark'):
                ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', color_scheme=scheme)
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                await pg.goto('http://localhost:8791/index.html'); await pg.wait_for_timeout(1500)
                ev = pg.evaluate
                await ev("state.settings.igOn=true;state.settings.igSince=addDays(today(),-46);goTab('today')"); await pg.wait_for_timeout(300)
                ok(await ev("(()=>{const q=document.querySelector('#page [data-act=\"quiet-on\"]'),i=document.querySelector('#page .igp');return !q||!i||q.parentNode===i.parentNode})()"), scheme + ': Post-call sits beside the Instagram pill')
                await ev("goTab('reminders')"); await pg.wait_for_timeout(300)
                ok(await ev("(()=>{const h=[...document.querySelectorAll('#page .sh')].find(x=>/Fudge/.test(x.textContent));if(!h)return true;const s=h.querySelector('span');return !!s&&s.getBoundingClientRect().left-h.getBoundingClientRect().left<12})()"), scheme + ': the Fudge heading is on the left')
                await ev("goTab('study')"); await pg.wait_for_timeout(300)
                ok(await ev("document.querySelectorAll('.li-i').length===0 && !SH_ICO['🩸'] && !SH_ICO['🏥']"), scheme + ': emojis are kept')
                ok(await ev("(()=>{const c=document.querySelector('#page .card:not(.hero):not(.calc-link)'),g=document.querySelector('#page .group');return !c||!g||getComputedStyle(c).backgroundColor===getComputedStyle(g).backgroundColor})()"), scheme + ': cards and lists match')
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + '; '.join(errs[:3]))
    sys.exit(1 if fails else 0)

asyncio.run(main())
