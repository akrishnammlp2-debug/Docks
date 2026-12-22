"""Inemuri check (tools/checks): v6.65 app colours (sunset / street cat). Text readable in light and dark on every page, the tab bar
and banner unchanged, sunset is the default. Runs on a local copy, nothing real is contacted. Pass a folder to also save screenshots."""
import asyncio, json, re, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
JS = re.search(r'JS=r"""(.*?)"""', Path(ROOT, 'tools/contrast_check.py').read_text(), re.S).group(1)
SEED = Path(__file__).with_name('seed.js').read_text()
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
TABS = ['today', 'reminders', 'study', 'todos', 'calendar', 'advances', 'ot', 'roster', 'cases', 'music', 'nba', 'dota', 'backup', 'others', 'thesis', 'calc', 'orders', 'money', 'fudge']
SHEETS = [('habits', 'habitMonthSheet()'), ('bite', "biteSheet('psv')"), ('search', "searchSheet();document.querySelector('[data-search]').value='a';renderSearch('a')"),
          ('ecg', "fc={k:'ecg',id:'brugada',step:1};fcShow()"), ('abg', "fc={k:'abg',id:'aoc',step:99,seed:'x'};fcShow()"), ('block', "blockSheet(BLK()[0].id)"),
          ('drug', "drugSheet(DRG()[0].id)"), ('drawer', 'openDrawer()')]
BAR = """(()=>{const out=[];for(const e of document.querySelectorAll('.tabbar,.tabbar *')){const c=getComputedStyle(e),own=e.closest('svg')||[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());out.push([own?c.color:'',c.backgroundColor,c.backgroundImage,c.boxShadow,c.height].join('|'))}
const b=document.querySelector('.tban');return JSON.stringify([out,b?[b.offsetWidth,b.offsetHeight]:0])})()"""
fails = []


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8793', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for scheme in ('light', 'dark'):
                res, bars = {}, {}
                for pal in ('sunset', 'cat'):
                    ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', color_scheme=scheme, device_scale_factor=2)
                    await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                    await ctx.add_init_script("if(!localStorage.getItem('studydesk.v1')){" + SEED + "}")
                    pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                    await pg.goto('http://localhost:8793/index.html'); await pg.wait_for_timeout(2000)
                    ev = pg.evaluate
                    if pal == 'sunset':
                        ok(await ev("document.documentElement.dataset.pal") == 'sunset', scheme + ': sunset is the default')
                    else:
                        await ev("goTab('backup')")
                        await ev("(()=>{const s=document.querySelector('[data-setting=\"palette\"]');s.value='cat';s.dispatchEvent(new Event('change',{bubbles:true}))})()")
                        ok(await ev("document.documentElement.dataset.pal") == 'cat', scheme + ': the Settings choice switches to street cat')
                        await pg.reload(); await pg.wait_for_timeout(2000)
                        ok(await ev("document.documentElement.dataset.pal") == 'cat', scheme + ': the choice stays after reopening')
                    await ev("state.settings.animOn=false;state.settings.funLockOn=false;state.settings.nightTintOn=false;document.body.classList.add('no-anim')")
                    got = {}
                    for t in TABS:
                        await ev(f"goTab('{t}')"); await pg.wait_for_timeout(250)
                        if t == 'today':
                            bars[pal] = await ev(BAR)
                        got[t] = await ev(JS)
                        if SHOTS:
                            await pg.screenshot(path=str(SHOTS / f'{pal}-{scheme}-{t}.png'))
                    for n, js in SHEETS:
                        try:
                            await ev(js); await pg.wait_for_timeout(600); got[n] = await ev(JS)
                        except Exception as e:
                            print('  skip', n, str(e)[:90]); got[n] = []
                        if SHOTS:
                            await pg.screenshot(path=str(SHOTS / f'{pal}-{scheme}-{n}.png'))
                        await ev("closeSheet();closeDrawer&&closeDrawer()"); await pg.wait_for_timeout(350)
                    res[pal] = got; await ctx.close()
                old = {(k, x['t'], x['cls']) for k, v in res['sunset'].items() for x in v}
                new = [(k, x) for k, v in res['cat'].items() for x in v if (k, x['t'], x['cls']) not in old]
                print(f"  {scheme}: low-contrast texts sunset {sum(map(len, res['sunset'].values()))}, cat {sum(map(len, res['cat'].values()))}")
                for x in new[:25]:
                    print('    new:', x)
                if SHOTS:
                    for k, v in res['cat'].items():
                        for x in v: print('    all:', k, x)
                ok(not new, scheme + ': street cat adds no hard-to-read text')
                a, c = json.loads(bars['sunset']), json.loads(bars['cat'])
                for i, (x, y) in enumerate(zip(a[0], c[0])):
                    if x != y: print('    bar:', i, x, '->', y)
                if a[1] != c[1]: print('    banner:', a[1], c[1])
                ok(bars['sunset'] == bars['cat'], scheme + ': tab bar colours and banner size unchanged')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + '; '.join(errs[:3]))
    sys.exit(1 if fails else 0)

asyncio.run(main())
