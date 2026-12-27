"""Inemuri check (tools/checks): Habits page (v6.69). Late ticks, yesterday, after midnight, duty nights. Runs on a local copy."""
import asyncio, subprocess, time, sys
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
SHOT = sys.argv[1] if len(sys.argv) > 1 else None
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

            async def at(when, w=390, dark=False):
                ctx = await b.new_context(viewport={'width': w, 'height': 844}, service_workers='block', timezone_id='Asia/Kolkata', color_scheme='dark' if dark else 'light')
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                await pg.clock.install(time=datetime.fromisoformat(when + '+05:30'))
                await pg.goto('http://localhost:8793/index.html'); await pg.clock.run_for(2500)
                await pg.evaluate("state.habits = null; state.habitDone = {}; state.settings.dutySkipOn = false; sheetOpen() && closeSheet(); 0"); await pg.clock.run_for(1000)
                return pg

            # 5:30 PM: the Today card's morning hours are over
            pg = await at('2027-02-10T17:30:00')
            ok(await pg.evaluate("!/Sunscreen/.test(habitCard())"), 'Today card still hides the morning routine after 3 PM')
            await pg.evaluate("renderDrawer(); 0")
            ok(await pg.evaluate("/Habits/.test(document.querySelector('#drawer .ditem[data-tab=habits]').textContent) && /5 left/.test(document.querySelector('#drawer .ditem[data-tab=habits]').textContent)"), 'Habits is in the side menu with 5 left (night not started)')
            await pg.evaluate("document.querySelector('#drawer .ditem[data-tab=habits]').click()")
            ok(await pg.evaluate("tab === 'habits' && document.querySelectorAll('#page .hbp').length === 10"), 'page lists all 10 habits')
            await pg.click('#page .hbp[data-id=m-sun]')
            ok(await pg.evaluate("!!state.habitDone['2027-02-10|m-sun'] && document.querySelector('.hbp[data-id=m-sun]').getAttribute('aria-pressed') === 'true'"), 'a morning habit ticks at 5:30 PM for today')
            ok(await pg.evaluate("monthStats('2027-02').per.find(x => x.h.id === 'm-sun').c === 1"), 'the late tick counts in This month')
            if SHOT:
                await pg.evaluate("window.scrollTo(0,0)"); await pg.screenshot(path=SHOT + '-light.png', full_page=True)
            await pg.click('#page .hbp[data-id=m-sun]')
            ok(await pg.evaluate("!state.habitDone['2027-02-10|m-sun']"), 'tapping again unticks')
            await pg.click('#page [data-act=hab-day][data-m=yest]'); await pg.click('#page .hbp[data-id=h-floss]')
            ok(await pg.evaluate("!!state.habitDone['2027-02-09|h-floss'] && !state.habitDone['2027-02-10|h-floss']"), 'Yesterday ticks yesterday only')
            await pg.evaluate("goTab('today'); goTab('habits')")
            ok(await pg.evaluate("habViewDay() === '2027-02-10'"), 'opening the page again starts on Today')
            await pg.evaluate("state.habitDone['2027-02-08|m-living'] = 'x'; render()")
            ok(await pg.evaluate("/Next due in 3 days/.test(document.querySelector('.hbp[data-id=m-living]').textContent)"), 'every-5-days habit says when it is due')
            ok(await pg.evaluate("/0 of 9 done/.test(document.querySelector('.hbp-sum').textContent)"), 'and is not counted until then')
            await pg.evaluate("HABITS().forEach(h => state.habitDone[habitKey(h, today())] = 'x'); render()")
            ok(await pg.evaluate("!!document.querySelector('.hbp-sum .ring.smile') && habLeft() === 0"), 'all done: smiley ring, no count in the menu')

            # duty night
            await pg.evaluate("state.habitDone = {}; state.settings.dutySkipOn = true; window.__d = dutiesFor; dutiesFor = () => [{}]; render()")
            ok(await pg.evaluate("/Duty night, not counted/.test(document.querySelector('.hbp[data-id=h-brush]').textContent) && /of 5 done/.test(document.querySelector('.hbp-sum').textContent)"), 'duty night: night routine not counted')

            # 1 AM: still finishing the evening
            pg = await at('2027-02-11T01:00:00')
            await pg.evaluate("goTab('habits')"); await pg.click('#page .hbp[data-id=h-brush]'); await pg.click('#page .hbp[data-id=m-face]')
            ok(await pg.evaluate("!!state.habitDone['2027-02-10|h-brush'] && !!state.habitDone['2027-02-10|m-face']"), 'at 1 AM ticks go to the evening\'s date')

            for w, dark in ((390, True), (1440, False)):
                pg = await at('2027-02-10T21:30:00', w, dark); await pg.evaluate("state.habitDone['2027-02-10|m-sun'] = 'x'; state.habitDone['2027-02-08|m-living'] = 'x'; goTab('habits')")
                ok(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), f'no sideways overflow at {w}px')
                if SHOT:
                    await pg.screenshot(path=f'{SHOT}-{w}{"-dark" if dark else ""}.png', full_page=True)
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
