"""Inemuri check (tools/checks): away posting (v6.39) — OBG posting pauses OT list + SLCM, shows duties, diary and OBG of the day.
Runs on a local copy with the clock set inside the posting, nothing real is contacted."""
import asyncio, subprocess, time, sys, json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
P = json.load(open(ROOT + '/data/posting.json'))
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
            for scheme in ['light', 'dark']:
                ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', color_scheme=scheme)
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                await pg.clock.install(time=P['from'] + 'T09:00:00+05:30')
                await pg.goto('http://localhost:8773/index.html'); await pg.wait_for_timeout(1800)
                ok(await pg.evaluate("!!POSTING()"), scheme + ': posting is active on its first day')
                ok(await pg.evaluate("!TBP().flat().some(x => x[0] === 'ot') && TBP().flat().some(x => x[0] === 'roster' && x[1] === 'Posting')"), scheme + ': tab bar shows Posting instead of OT list')
                ok(await pg.evaluate("!!document.querySelector('#tabbar [data-tab=roster]') && !document.querySelector('#tabbar [data-tab=ot]')"), scheme + ': tab bar drawn with Posting')
                ok(await pg.evaluate("dutiesFor('2026-12-16').length === 1 && !dutiesFor('2026-12-15').length && dutiesFor('2026-12-13').length === 1"), scheme + ': duties 13 and 16 Dec, none on 15 Dec')
                ok(await pg.evaluate("/On duty today/.test(document.querySelector('#app, main, body').innerText)"), scheme + ': Today shows On duty today')
                await pg.evaluate("state.reminders.push({id:'r-slcm-t', title:'SLCM log', freq:'weekly', day:6, created: nowISO()}); render(); 0")
                ok(await pg.evaluate("!REMS().some(r => r.id === 'r-slcm-t') && state.reminders.some(r => r.id === 'r-slcm-t')"), scheme + ': SLCM reminder paused, not deleted')
                await pg.evaluate("goTab('reminders')"); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("/Paused during your/.test(document.body.innerText)"), scheme + ': Reminders says what is paused')
                await pg.evaluate("openDrawer ? openDrawer() : 0"); await pg.wait_for_timeout(200)
                ok(await pg.evaluate("!document.querySelector('#drawer [data-tab=ot]') && !document.querySelector('#drawer [data-tab=cases]')"), scheme + ': side menu hides OT list and SLCM')
                await pg.evaluate("closeDrawer ? closeDrawer() : 0; goTab('roster')"); await pg.wait_for_timeout(300)
                txt = await pg.evaluate("document.body.innerText")
                ok('OBG posting' in txt and 'Posting diary' in txt and 'Duty days' in txt, scheme + ': Posting page shows duties and diary')
                ok(await pg.evaluate("obgBites().length >= 10"), scheme + ': at least 10 OBG bites for OBG of the day')
                await pg.evaluate("document.querySelector('[data-act=pd-add]').click()"); await pg.wait_for_timeout(300)
                await pg.fill('#sheet textarea[name=text]', 'Eclampsia in labour room, MgSO4 loading'); await pg.evaluate("document.querySelector('#sheet button[type=submit]').click()"); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("state.postDiary.length === 1 && /Eclampsia/.test(document.body.innerText)"), scheme + ': diary note added and shown')
                await pg.screenshot(path=f'/tmp/posting_{scheme}.png', full_page=True)
                await pg.evaluate("goTab('today')"); await pg.wait_for_timeout(300)
                await pg.screenshot(path=f'/tmp/today_{scheme}.png', full_page=True)
                await pg.evaluate("state.settings.postingOn = false; render(); 0"); await pg.wait_for_timeout(200)
                ok(await pg.evaluate("!!document.querySelector('#tabbar [data-tab=ot]') && REMS().some(r => r.id === 'r-slcm-t')"), scheme + ': switching it off brings OT list and SLCM reminder back')
                await pg.evaluate("state.settings.postingOn = true; render(); 0")
                await pg.clock.set_system_time('2027-01-01T09:00:00+05:30'); await pg.evaluate("render(); 0")
                ok(await pg.evaluate("!POSTING() && TBP().flat().some(x => x[0] === 'ot')"), scheme + ': after 31 Dec the OT list comes back by itself')
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
