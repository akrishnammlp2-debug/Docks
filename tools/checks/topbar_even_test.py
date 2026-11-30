"""Inemuri check (tools/checks): even top bar (v6.37). Three icons each side, title centred on phone and laptop."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8773', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for w in (375, 390, 1440):
                ctx = await b.new_context(viewport={'width': w, 'height': 844}, service_workers='block')
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                pg = await ctx.new_page()
                await pg.goto('http://localhost:8773/index.html'); await pg.wait_for_timeout(1500)
                await pg.evaluate("for (let i = 0; i < 5 && sheetOpen(); i++) closeSheet(); goTab('today'); 0"); await pg.wait_for_timeout(400)
                r = await pg.evaluate("""(()=>{const q=s=>document.querySelector(s).getBoundingClientRect();const bar=q('.nb-in'),t=q('#nb-title'),l=q('.nb-l'),rr=q('.nb-r');
                  return {mid:(t.left+t.right)/2-(bar.left+bar.right)/2, gapL:t.left-l.right, gapR:rr.left-t.right,
                  nl:document.querySelectorAll('.nb-l > button').length, nr:document.querySelectorAll('.nb-r > button').length}})()""")
                if w < 1180:
                    ok(r['nl'] == 3 and r['nr'] == 3, f'{w}px: three buttons on each side ({r["nl"]}|{r["nr"]})')
                    ok(r['gapL'] >= 0 and r['gapR'] >= 0, f'{w}px: title does not overlap the icons')
                ok(abs(r['mid']) <= 1.5, f'{w}px: title centred (off by {r["mid"]:.1f} px)')
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    if fails:
        print(f'{len(fails)} problem(s)'); sys.exit(1)
    print('Top bar even')

asyncio.run(main())
