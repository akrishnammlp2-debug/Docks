"""Inemuri check (tools/checks): attendance reminder at 8 AM, top of Today (v6.47). Runs on a local copy, nothing real is contacted."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8781', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8781/index.html'); await pg.wait_for_timeout(1500)
            await pg.evaluate("state.attDone = {}; state.settings.attOn = true; state.settings.notif = Object.assign({}, state.settings.notif || {}, { nAttend: true }); 0")
            hrs = await pg.evaluate("notifSchedule().filter(x => x.id.startsWith('att')).map(x => [x.id.split('|')[0], new Date(x.at).getHours()])")
            ok(['att', 8] in hrs, f'phone note at 8 AM {hrs}')
            ok(['att2', 9] in hrs, f'follow-up at 9 AM if not done {hrs}')
            # at 8:05 AM the card shows and sits first on Today
            await pg.evaluate("window.__R = Date; (() => { const R = Date; const fix = new R(today() + 'T08:05:00').getTime(); window.Date = class extends R { constructor(...a) { if (!a.length) super(fix); else super(...a); } static now() { return fix; } }; })(); 0")
            ok('att-done' in await pg.evaluate("attCard()"), 'attendance card shows from 8 AM')
            await pg.evaluate("goTab('today')"); await pg.wait_for_timeout(400)
            first = await pg.evaluate("(() => { const c = document.querySelector('.now-stack .card, .now-wide .card'); return c ? c.className : ''; })()")
            ok('att-due' in first, f'attendance is the first card on Today ({first})')
            await pg.evaluate("window.Date = window.__R; state.attDone[today()] = nowISO(); 0")
            hrs2 = await pg.evaluate("notifSchedule().filter(x => x.id.startsWith('att|') || x.id.startsWith('att2|')).map(x => x.id)")
            t = await pg.evaluate("today()")
            ok(not any(t in i for i in hrs2), 'no note today once ticked')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
