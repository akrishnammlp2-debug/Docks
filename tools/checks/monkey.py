"""Inemuri check (tools/checks):  opens every page of the local Inemuri copy in headless Chrome and taps every
button once (sheets included), recording JavaScript errors. External network is blocked; dialogs dismissed."""
import asyncio, sys, subprocess, time, json
from playwright.async_api import async_playwright

W = int(sys.argv[1]) if len(sys.argv) > 1 else 390
ROOT = str(__import__('pathlib').Path(__file__).resolve().parents[2])
CL = [0]
SEED = open(str(__import__('pathlib').Path(__file__).resolve().parent / 'seed.js')).read()


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8766', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    errs = {}
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': W, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page()
            cur = {'where': 'boot'}
            pg.on('pageerror', lambda e: errs.setdefault(str(e)[:300] + ' @ ' + (e.stack or '').split('\n')[1][:160] if e.stack and '\n' in e.stack else str(e)[:300], cur['where']))
            pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
            await pg.goto('http://localhost:8766/index.html')
            await pg.evaluate(SEED)
            await pg.reload(); await pg.wait_for_timeout(2000)
            tabs = await pg.evaluate("Object.keys(PAGES)")
            for t in tabs:
                await pg.evaluate(f"goTab('{t}')"); await pg.wait_for_timeout(150)
                n = await pg.evaluate("document.querySelectorAll('#page [data-act]').length")
                for i in range(min(n, 120)):
                    cur['where'] = f'{t} #{i}'
                    try:
                        info = await pg.evaluate(f"""(() => {{ if (typeof tab!=='undefined' && tab !== '{t}') goTab('{t}'); if (sheetOpen()) closeSheet && closeSheet(); const els=[...document.querySelectorAll('#page [data-act]')]; const el=els[{i}]; if(!el) return null; const a=el.dataset.act; if (/del|remove|reset|wipe|off-sync|turn-off|restore|import|clear|logout|unpair/i.test(a)) return 'skip '+a; (el.click ? el.click() : el.dispatchEvent(new MouseEvent('click', {{bubbles: true}}))); return a; }})()""")
                        CL[0] += 1; cur['where'] = f'{t} #{i} {info}'
                        await pg.wait_for_timeout(40)
                        # inside a sheet, tap its buttons too
                        m = await pg.evaluate("sheetOpen() ? document.querySelectorAll('#sheet [data-act]').length : 0")
                        for j in range(min(m, 25)):
                            a2 = await pg.evaluate(f"""(() => {{ if (!sheetOpen()) return null; const el=[...document.querySelectorAll('#sheet [data-act]')][{j}]; if(!el) return null; const a=el.dataset.act; if (/del|remove|reset|wipe|restore|import|clear|close|save|add|done|finish/i.test(a)) return 'skip'; (el.click ? el.click() : el.dispatchEvent(new MouseEvent('click', {{bubbles: true}}))); return a; }})()""")
                            cur['where'] = f'{t} #{i} {info} > sheet {a2}'
                            await pg.wait_for_timeout(20)
                        await pg.evaluate("sheetOpen() && closeSheet && closeSheet()")
                    except Exception as e:
                        errs.setdefault('HARNESS ' + str(e)[:200], cur['where'])
            await b.close()
    finally:
        srv.terminate()
    for k, v in errs.items():
        print(v, '=>', k)
    print('errors:', len(errs), 'buttons tapped:', CL[0])
    sys.exit(1 if errs or CL[0] < 100 else 0)

asyncio.run(main())
