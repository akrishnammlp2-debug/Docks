"""Inemuri check (tools/checks): low-day helpers (v6.55): Start 10 min, first thing tomorrow, treats after study,
the long game, last 30 days, Fudge from study hours. Local copy only."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8782', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.clock.install(time=time.mktime(time.strptime('2026-12-08 09:30', '%Y-%m-%d %H:%M')))
            await pg.goto('http://localhost:8782/index.html'); await pg.wait_for_timeout(1500)
            await pg.evaluate("(() => { state.log = []; state.active = null; state.firstTask = {}; state.settings.fudgeGot = {}; state.settings.quietOn = false; window.dutiesFor = () => []; state.settings.homeCap = 12; save(); goTab('today'); })()")
            await pg.wait_for_timeout(300)
            ok(await pg.locator('.st10').count() == 1, 'Start 10 min is on Today before any study')
            ok(await pg.evaluate("funLocked()"), 'treats are locked with 0 minutes studied')
            await pg.evaluate("goTab('nba')"); await pg.wait_for_timeout(200)
            ok(await pg.locator('.fun-lock').count() == 1, 'NBA shows the lock card')
            await pg.evaluate("goTab('dota')"); await pg.wait_for_timeout(200)
            ok(await pg.locator('.fun-lock').count() == 1, 'Dota 2 shows the lock card')
            await pg.evaluate("goTab('others')"); await pg.wait_for_timeout(200)
            ok('Opens after' in await pg.inner_text('#page'), 'painting tile is locked in Off duty')
            # start from the lock card: no plan, so the picker opens
            await pg.evaluate("goTab('nba')"); await pg.wait_for_timeout(200)
            await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(300); await pg.evaluate("document.querySelector('.fun-lock [data-act=start10]').click()"); await pg.wait_for_timeout(300)
            await pg.fill('#sheet input[name=t]', 'Labour analgesia notes'); await pg.click('#sheet button[type=submit]'); await pg.wait_for_timeout(300)
            r = await pg.evaluate("(() => { const a = state.active, t = a && byId(state.topics, a.topicId); return { goal: a && a.goal, name: t && t.name, sub: t && (byId(state.subjects, t.subjectId) || {}).name, tab }; })()")
            ok(r['goal'] == 10 and r['name'] == 'Labour analgesia notes' and r['sub'] == 'Quick start' and r['tab'] == 'today', 'picker starts a 10 min timer on a Quick start topic and goes to Today ' + str(r))
            # 10 minutes logged unlocks
            await pg.evaluate("(() => { state.active = null; state.log.push({ id: uid(), topicId: state.topics[0].id, date: nowISO(), mins: 12, page: 0, note: '' }); save(); render(); })()")
            ok(not await pg.evaluate("funLocked()"), '10+ minutes today unlocks the treats')
            await pg.evaluate("goTab('nba')"); await pg.wait_for_timeout(200)
            ok(await pg.locator('.fun-lock').count() == 0, 'NBA opens normally after study')
            await pg.evaluate("goTab('today')"); await pg.wait_for_timeout(200)
            ok(await pg.locator('.st10').count() == 0, 'Start 10 min leaves Today after 10 minutes')
            # duty day and switch never lock
            await pg.evaluate("(() => { state.log = []; window.dutiesFor = d => d === today() ? ['Day'] : []; })()")
            ok(not await pg.evaluate("funLocked()"), 'never locked on a duty day')
            await pg.evaluate("(() => { window.dutiesFor = () => []; state.settings.funLockOn = false; })()")
            ok(not await pg.evaluate("funLocked()"), 'switch turns the lock off')
            await pg.evaluate("state.settings.funLockOn = true")
            # plan from last night is used by Start 10 min
            await pg.evaluate("(() => { state.firstTask = { [today()]: { t: 'ROL draft', cue: 'morning tea', topic: '' } }; state.active = null; save(); render(); })()")
            ok('ROL draft' in await pg.inner_text('.st10') and 'morning tea' in await pg.inner_text('.st10'), 'Start card shows last night\'s plan and cue')
            await pg.evaluate("document.querySelector('.st10 [data-act=start10]').click()"); await pg.wait_for_timeout(300)
            r = await pg.evaluate("(() => { const t = byId(state.topics, state.active.topicId); return { name: t.name, done: !!state.firstTask[today()].done }; })()")
            ok(r['name'] == 'ROL draft' and r['done'], 'Start uses the plan and marks it done ' + str(r))
            # first thing tomorrow sheet
            await pg.evaluate("(() => { state.active = null; state.log.push({ id: uid(), topicId: state.topics[0].id, date: nowISO(), mins: 20, page: 0 }); save(); ftSheet(); })()"); await pg.wait_for_timeout(300)
            await pg.click('#sheet .ft-chip >> nth=0'); await pg.fill('#sheet input[name=cue]', 'right after attendance'); await pg.click('#sheet button[type=submit]'); await pg.wait_for_timeout(300)
            r = await pg.evaluate("(() => { const x = state.firstTask[addDays(today(), 1)]; return x && { t: x.t, cue: x.cue, topic: !!x.topic }; })()")
            ok(r and r['cue'] == 'attendance' and r['topic'], 'first-thing sheet saves tomorrow\'s plan with a topic and cue ' + str(r))
            ok(await pg.evaluate("SYNC_MAP.includes('firstTask')"), 'the plan syncs between devices')
            # the long game + last 30 days
            ok(await pg.evaluate("/days to MD exam/.test(goalsCard())"), 'the long game card shows days to the exam')
            await pg.evaluate("doneWallSheet()"); await pg.wait_for_timeout(200)
            ok(await pg.locator('#sheet .dw-t').count() >= 5, 'last 30 days sheet shows the tiles')
            await pg.evaluate("closeSheet()")
            r = await pg.evaluate("(() => { state.log = [{ id: uid(), topicId: state.topics[0].id, date: addDays(today(), -5) + 'T10:00:00.000Z', mins: 50 }]; state.revDays = {}; return doneWallToday() !== ''; })()")
            ok(r, 'Today shows the last 30 days card after two days without study')
            ok(await pg.evaluate("(() => { state.log.push({ id: uid(), topicId: state.topics[0].id, date: nowISO(), mins: 5 }); return doneWallToday() === ''; })()"), '...and not once she has studied today')
            # Fudge from study hours
            r = await pg.evaluate("(() => { state.settings.fudgeGot = { book: '2026-11-30' }; state.log = [{ id: uid(), topicId: state.topics[0].id, date: nowISO(), mins: 6 * 60 }]; fudgeCheck(); const g = state.settings.fudgeGot; return { fish: !!g['h-fish'], feather: !!g['h-feather'], book: !!g.book, items: FUDGE_ITEMS().length }; })()")
            ok(r['fish'] and not r['feather'] and r['book'] and r['items'] == 11, 'Fudge finds things from study hours and keeps old finds ' + str(r))
            # laptop width renders Today without errors
            await pg.set_viewport_size({'width': 1440, 'height': 900}); await pg.evaluate("render()"); await pg.wait_for_timeout(300)
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
