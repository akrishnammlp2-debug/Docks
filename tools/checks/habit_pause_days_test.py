"""Inemuri check (tools/checks): paused days aren't counted as missed after Resume (v6.54). Local copy only."""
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
            # fixed clock: seeds days before today, so it failed early in a month or just after midnight
            pg = await ctx.new_page(); await pg.clock.install(time='2027-01-15T14:00:00+05:30'); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8781/index.html'); await pg.wait_for_timeout(1500)
            # pause creatine 2 days ago, tick it every other day; resume today
            await pg.evaluate("""(() => { const back = n => { const x = new Date(today() + 'T12:00'); x.setDate(x.getDate() - n); return x.toISOString().slice(0, 10); };
              state.habitDone = {}; state.habits = HABITS_ALL().map(h => ({ ...h })); const c = state.habits.find(h => h.id === 'm-creatine'); c.paused = back(2); c.offFix = 1;
              for (let n = 3; n <= 6; n++) state.habitDone[back(n) + '|m-creatine'] = nowISO(); window.__b = back; })()""")
            await pg.evaluate("habitMonthSheet()"); await pg.wait_for_timeout(300)
            await pg.click('#sheet [data-act=hab-pause]'); await pg.wait_for_timeout(300)
            c = "HABITS_ALL().find(h => h.id === 'm-creatine')"
            ok(await pg.evaluate(f"!{c}.paused"), 'Resume clears the pause')
            ok(await pg.evaluate(f"JSON.stringify({c}.off) === JSON.stringify([__b(2), __b(1)])"), 'the two paused days are remembered')
            ok(await pg.evaluate("habFree(HABITS().find(h => h.id === 'm-creatine'), __b(1)) && !habFree(HABITS().find(h => h.id === 'm-creatine'), __b(7))"), 'paused days are free, others are not')
            ym = await pg.evaluate("today().slice(0,7)")
            x = await pg.evaluate("(() => { const s = monthStats(today().slice(0,7)); return s.per.find(x => x.h.id === 'm-creatine'); })()")
            ok(x['sk'] >= 2 or ym != await pg.evaluate("__b(2).slice(0,7)"), 'paused days leave the month ring count')
            ok(await pg.evaluate("document.querySelectorAll('#sheet .hm-days i.pz').length >= 1"), 'paused squares are striped in This month')
            # tap a paused square to count it again, tap again to mark paused
            d1 = await pg.evaluate("__b(1)")
            await pg.click(f'#sheet .hm-days i[data-day="{d1}"][data-id="m-creatine"]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate(f"!habOffDay({c}, __b(1))"), 'tapping a paused square counts it again')
            await pg.click(f'#sheet .hm-days i[data-day="{d1}"][data-id="m-creatine"]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate(f"habOffDay({c}, __b(1))"), 'tapping a missed square marks it paused')
            # one-time fix for the earlier pause
            r = await pg.evaluate("""(() => { const back = __b; state.habitDone = {}; const c = state.habits.find(h => h.id === 'm-creatine'); delete c.off; delete c.offFix; delete c.paused;
              [0, 3, 4, 5].forEach(n => state.habitDone[back(n) + '|m-creatine'] = nowISO()); const f = habFix(); const h = state.habits.find(h => h.id === 'm-creatine');
              return { f, off: h.off, again: habFix() }; })()""")
            if await pg.evaluate("today() > '2026-12-20'"):
                ok(not r['f'], 'one-time fix has expired (it only ran until 20 Dec 2026)')
            else:
                ok(r['f'] and r['off'] == [await pg.evaluate("__b(2)"), d1] and not r['again'], 'one-time fix marks the earlier 2-day gap once ' + str(r))
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
