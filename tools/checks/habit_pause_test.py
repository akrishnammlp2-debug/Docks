"""Inemuri check (tools/checks): pausing a habit (v6.38). Runs on a local copy, nothing real is contacted."""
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
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8772/index.html'); await pg.wait_for_timeout(1500)
            # tick every morning habit except creatine today
            await pg.evaluate("state.habits = null; state.habitDone = {}; HABITS().filter(h => h.from === 6 && h.id !== 'm-creatine' && !(h.every > 1)).forEach(h => state.habitDone[habitKey(h, today())] = nowISO()); 0")
            before = await pg.evaluate("monthStats(today().slice(0,7)).per.some(x => x.h.id === 'm-creatine')")
            ok(before, 'creatine counts before pausing')
            await pg.evaluate("habitEditSheet()"); await pg.wait_for_timeout(300)
            i = await pg.evaluate("HABITS_ALL().findIndex(h => h.id === 'm-creatine')")
            await pg.check(f'#sheet input[name=p{i}]'); await pg.click('#sheet button[type=submit]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("!!HABITS_ALL().find(h => h.id === 'm-creatine').paused"), 'pause box saves the habit as paused')
            ok(await pg.evaluate("!HABITS().some(h => h.id === 'm-creatine')"), 'paused habit leaves Today and reminders')
            ok(await pg.evaluate("!monthStats(today().slice(0,7)).per.some(x => x.h.id === 'm-creatine')"), 'paused habit is not in the month ring')
            ok(await pg.evaluate("!notifSchedule().some(n => /Creatine/.test(n.body))"), 'no creatine notifications while paused')
            ok(await pg.evaluate("HABITS_ALL().length === HABIT_DEFAULTS.length"), 'other habits untouched')
            await pg.evaluate("habitMonthSheet()"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("/paused/.test(document.querySelector('.hm-paused')?.textContent || '')"), 'This month lists it as paused')
            await pg.click('#sheet [data-act=hab-pause]'); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("HABITS().some(h => h.id === 'm-creatine')"), 'Resume brings it back')
            ok(await pg.evaluate("!document.querySelector('.hm-paused')"), 'nothing paused after resuming')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
