"""Inemuri check (tools/checks): v6.48–6.51 smart revision (FSRS), dates in Brain dump, heat maps, IndexedDB copy of her data.
Runs on a local copy, nothing real is contacted."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8783', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8783/index.html'); await pg.wait_for_timeout(1800)
            # 1. FSRS
            ok(await pg.evaluate("!!(window.FSRS && srsOn())"), 'FSRS library loaded and on')
            pv = await pg.evaluate("srsPreview(null)")
            ok(len(pv) == 4 and pv[0] <= pv[1] <= pv[2] <= pv[3] and pv[0] >= 1, f'new card preview grows Again→Easy {pv}')
            old = await pg.evaluate("srsPreview({ lvl: 2, n: 2, last: addDays(today(), -7), due: today() })")
            ok(old[2] > 7, f'an old 7-day card carries over and Good goes past 7 days {old}')
            r = await pg.evaluate("srsNext({ lvl: 2, n: 2, last: addDays(today(), -7), due: today() }, 1)")
            ok(r['lvl'] == 0 and r['due'] == await pg.evaluate("addDays(today(), 1)") and 'f' in r, f'Again brings it back tomorrow {r}')
            r3 = await pg.evaluate("srsNext(null, 3)")
            ok(r3['lvl'] == 1 and r3['n'] == 1 and r3['due'] > r3['last'], f'Good on a new card {r3}')
            ok(await pg.evaluate("(state.revDays || {})[today()] >= 2"), 'revisions counted for the heat map')
            await pg.evaluate("state.settings.fsrsOn = false; 0")
            ok(await pg.evaluate("srsNext(null, 3).due === addDays(today(), 3)"), 'switched off: old fixed gaps')
            await pg.evaluate("state.settings.fsrsOn = true; 0")
            bid = await pg.evaluate("(BITES()[0] || {}).id || ''")
            if bid:
                await pg.evaluate(f"biteSheet('{bid}', true)"); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("document.querySelectorAll('#sheet .srs-g').length") == 4, 'bite sheet shows four answer buttons')
                await pg.click('#sheet .srs-3'); await pg.wait_for_timeout(300)
                ok(await pg.evaluate(f"(state.biteRev['{bid}'] || {{}}).last === today()"), 'Good saves the bite revision')
            # OSCE
            k = await pg.evaluate("(() => { const x = OSCE()[0]; return x ? osceKey(x.id, 0, 0) : ''; })()")
            if k:
                await pg.evaluate(f"state.osceRev = {{ '{k}': {{ lvl: 1, n: 1, last: addDays(today(), -5), due: addDays(today(), -1) }} }}; 0")
                ok(await pg.evaluate("osceDueList().length") == 1, 'due OSCE card found')
                ok('orev-start' in await pg.evaluate("biteRevCard()"), 'OSCE cards due row on the revise card')
                await pg.evaluate("osceRevStart()"); await pg.wait_for_timeout(200)
                await pg.click('#sheet [data-act=orev-show]'); await pg.wait_for_timeout(200)
                await pg.click('#sheet .srs-4'); await pg.wait_for_timeout(300)
                ok(await pg.evaluate(f"state.osceRev['{k}'].last === today() && osceDueList().length === 0"), 'OSCE review round grades and clears')
            # 2. dates in Brain dump
            p1 = await pg.evaluate("nlParse('OSCE next Friday')")
            ok(p1 and p1['title'] == 'OSCE' and p1['date'] > await pg.evaluate("today()"), f'"OSCE next Friday" {p1}')
            p2 = await pg.evaluate("nlParse('pay Poornima Akka on the 1st every month')")
            ok(p2 and p2['freq'] == 'monthly' and p2['day'] == 1 and p2['title'] == 'Pay Poornima Akka', f'monthly repeat {p2}')
            p3 = await pg.evaluate("nlParse('SLCM every weekend')")
            ok(p3 and p3['freq'] == 'weekly' and p3['day'] == 5, f'weekend repeat {p3}')
            ok(await pg.evaluate("nlParse('page 21 of Miller') === null && nlParse('moved to ward 3 in Jan') === null"), 'plain notes stay notes')
            n0 = await pg.evaluate("state.events.length")
            await pg.evaluate("dumpSheet(); 0"); await pg.wait_for_timeout(300)
            has = await pg.evaluate("!!document.querySelector('form[data-form=dump] input[name=text]')")
            if has:
                await pg.fill('form[data-form=dump] input[name=text]', 'dentist 14 Dec 4pm')
                await pg.press('form[data-form=dump] input[name=text]', 'Enter'); await pg.wait_for_timeout(400)
                ev = await pg.evaluate("state.events[state.events.length - 1] || {}")
                ok(await pg.evaluate("state.events.length") == n0 + 1 and ev.get('kind') == 'mine' and ev.get('text') == 'Dentist' and ev.get('time') == '4 pm', f'dated note goes on the calendar {ev}')
            else:
                ok(False, 'Brain dump box found')
            # 3. heat maps
            await pg.evaluate("state.log.push({ id: 'hm1', topicId: 'x', date: nowISO(), mins: 45 }); aFold.add('hm'); acadTab = 'progress'; goTab('study'); 0"); await pg.wait_for_timeout(2500)
            ok(await pg.evaluate("!!document.querySelector('.hm[data-hm] svg')"), 'study heat map draws')
            await pg.evaluate("document.querySelector('[data-act=hm-mode][data-m=rev]').click()"); await pg.wait_for_timeout(1500)
            ok(await pg.evaluate("!!document.querySelector('.hm[data-hm=rev] svg')"), 'revision heat map draws')
            # 4. IndexedDB copy
            await pg.evaluate("state.profile.hmTest = 'kept'; save(); 0"); await pg.wait_for_timeout(800)
            got = await pg.evaluate("sdb.kv.get('state').then(r => JSON.parse(r.json).profile.hmTest)")
            ok(got == 'kept', 'full copy saved in IndexedDB (Dexie)')
            await pg.evaluate("localStorage.removeItem('studydesk.v1'); 0")
            await pg.reload(); await pg.wait_for_timeout(2000)
            ok(await pg.evaluate("state.profile.hmTest") == 'kept', 'data comes back from IndexedDB if localStorage is cleared')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
