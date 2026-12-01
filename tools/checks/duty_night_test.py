"""Inemuri check (tools/checks): night routine skipped on duty days (v6.40). Runs on a local copy, nothing real is contacted."""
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
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8773/index.html'); await pg.wait_for_timeout(1500)
            # make today and the day after tomorrow duty days; tomorrow is free
            await pg.evaluate("""state.habits = null; state.habitDone = {}; state.settings.dutySkipOn = true;
              D.posting = { from: addDays(today(), -3), to: addDays(today(), 20), duties: [today(), addDays(today(), 2)], dutyLabel: 'Duty', pause: [] }; state.settings.postingOn = true; 0""")
            ok(await pg.evaluate("dutyNight(today()) && !dutyNight(addDays(today(), 1))"), 'duty days are found')
            ok(await pg.evaluate("habSkip(HABITS().find(h => h.id === 'h-brush'), today()) && !habSkip(HABITS().find(h => h.id === 'm-sun'), today())"), 'only night habits are skipped')
            # tick every morning habit today (not every-N) -> the day should count for the sunflower
            await pg.evaluate("HABITS().filter(h => h.from === 6 && !(h.every > 1)).forEach(h => state.habitDone[habitKey(h, today())] = nowISO()); 0")
            ok(await pg.evaluate("dayScore(today()).ok"), 'duty day counts with only the morning routine done')
            await pg.evaluate("state.settings.dutySkipOn = false; 0")
            ok(await pg.evaluate("!dayScore(today()).ok"), 'with the switch off, the night routine counts again')
            await pg.evaluate("state.settings.dutySkipOn = true; 0")
            st = await pg.evaluate("(() => { const s = monthStats(today().slice(0,7)); const b = s.per.find(x => x.h.id === 'h-brush'), m = s.per.find(x => x.h.id === 'm-sun'); return [b.of, m.of, s.span]; })()")
            ok(st[0] == st[1] - 1, f'month ring leaves the duty night out for night habits {st}')
            n = await pg.evaluate("notifSchedule().filter(x => x.id.startsWith('night|')).map(x => x.id.slice(6))")
            t = await pg.evaluate("[today(), addDays(today(),1), addDays(today(),2)]")
            ok(t[0] not in n and t[2] not in n, f'no 9 PM night note on duty days {n}')
            # at 10 PM on a duty day, Today shows the skipped note, not the night habits
            await pg.evaluate("window.__RealDate = Date; (() => { const R = Date; const fix = new R(today() + 'T22:00:00').getTime(); window.Date = class extends R { constructor(...a) { if (!a.length) super(fix); else super(...a); } static now() { return fix; } }; })(); 0")
            html = await pg.evaluate("habitCard()")
            ok('hab-skip' in html and 'h-brush' not in html, 'Today shows "night routine skipped" on a duty night')
            await pg.evaluate("window.Date = window.__RealDate; 0")
            await pg.evaluate("habitMonthSheet()"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("document.querySelectorAll('#sheet .hm-days i.skip').length >= 5"), 'This month shows duty nights as striped squares')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
