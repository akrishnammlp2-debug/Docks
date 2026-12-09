"""Inemuri check (tools/checks): one shared study timer (v6.57). The running timer syncs as record 'timer:', a forgotten
timer (past midnight or 3+ h) asks for minutes and logs on the day it started, and a logged session can move day."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8791', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', timezone_id='Asia/Kolkata')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.clock.install(time=time.mktime(time.strptime('2026-12-09 17:30', '%Y-%m-%d %H:%M')))
            await pg.goto('http://localhost:8791/index.html'); await pg.wait_for_timeout(1500)
            await pg.evaluate("(() => { state.log = []; state.active = null; save(); goTab('today'); })()")
            tid = await pg.evaluate("quickTopic('Spinal anaesthesia')")
            # the timer travels in the sync records, without goalHit
            r = await pg.evaluate("(() => { state.active = { topicId: '%s', start: nowISO(), goal: 10, goalHit: 1, dev: 'iPad' }; const t = syncRecords()['timer:']; return { has: !!t, gh: t && 'goalHit' in t, dev: t && t.dev }; })()" % tid)
            ok(r['has'] and not r['gh'] and r['dev'] == 'iPad', 'running timer is a sync record (goalHit stays per device) ' + str(r))
            ok(await pg.evaluate("(() => { state.active = null; return syncRecords()['timer:'] === null; })()"), 'no timer = null record')
            # finished on another device: clears here with a note
            r = await pg.evaluate("(() => { timerNote = ''; state.active = { topicId: '%s', start: nowISO(), dev: 'iPad' }; applyRecord('timer:', null); return { a: state.active, n: timerNote }; })()" % tid)
            ok(r['a'] is None and 'finished on iPad' in r['n'], 'timer finished elsewhere clears here ' + str(r))
            # started on another device: shows here
            r = await pg.evaluate("(() => { timerNote = ''; state.active = null; applyRecord('timer:', { topicId: '%s', start: nowISO(), dev: 'iPad' }); save(); render(); return { a: !!state.active, n: timerNote, card: (document.querySelector('.hero') || {}).textContent || '' }; })()" % tid)
            ok(r['a'] and r['n'] == '' and 'started on iPad' in r['card'], 'timer started on iPad shows here ' + str(r['card'][:80]))
            # replaced by a newer, different one
            r = await pg.evaluate("(() => { timerNote = ''; state.active = { topicId: '%s', start: '2026-12-09T10:00:00.000Z', dev: 'x' }; applyRecord('timer:', { topicId: '%s', start: '2026-12-09T11:00:00.000Z', dev: 'Apoorva\\u2019s Laptop' }); return timerNote; })()" % (tid, tid))
            ok('replaced' in r, 'a different newer timer replaces this one with a note')
            # same session keeps local goalHit
            r = await pg.evaluate("(() => { state.active = { topicId: '%s', start: 'S', goalHit: 1 }; applyRecord('timer:', { topicId: '%s', start: 'S', pausedAt: nowISO() }); return state.active; })()" % (tid, tid))
            ok(r.get('goalHit') == 1 and r.get('pausedAt'), 'same session: pause arrives, local goalHit kept')
            # forgotten timer from yesterday
            await pg.evaluate("(() => { state.log = []; state.active = { topicId: '%s', start: new Date('2026-12-08T21:40:00+05:30').toISOString(), dev: 'iPad' }; save(); render(); })()" % tid)
            ok(await pg.evaluate("timerStale(state.active)"), 'timer from yesterday counts as forgotten')
            ok('Left running' in await pg.inner_text('.hero'), 'Today card says Left running?')
            await pg.evaluate("finishSheet()"); await pg.wait_for_timeout(300)
            ok(await pg.locator('#sheet .tm-old').count() == 1, 'Finish sheet warns about the forgotten timer')
            ok(await pg.input_value('#sheet input[name=mins]') == '', 'minutes box starts empty')
            await pg.click('#sheet button[type=submit] >> nth=0'); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("!!state.active && state.log.length === 0"), 'empty minutes is not logged')
            await pg.fill('#sheet input[name=mins]', '40'); await pg.click('#sheet button[type=submit] >> nth=0'); await pg.wait_for_timeout(300)
            r = await pg.evaluate("(() => ({ a: state.active, n: state.log.length, d: state.log[0] && dayOf(state.log[0].date), m: state.log[0] && state.log[0].mins }))()")
            ok(r['a'] is None and r['n'] == 1 and r['d'] == '2026-12-08' and r['m'] == 40, 'logged 40 min on the day it started (8 Dec) ' + str(r))
            ok(await pg.evaluate("studyMinsOn(today()) === 0"), "yesterday's session doesn't count as today's study")
            # late start, minutes run past midnight: kept inside the start day
            ok(await pg.evaluate("dayOf(logDateFor({ start: new Date('2026-12-08T23:30:00+05:30').toISOString() }, 120)) === '2026-12-08'"), 'a session running past midnight stays on its start day')
            # same day 3+ hours = forgotten; normal same-day session prefilled
            ok(await pg.evaluate("(() => { state.active = { topicId: '%s', start: new Date(Date.now() - 200 * 60e3).toISOString() }; return timerStale(state.active); })()" % tid), '3+ hours today counts as forgotten')
            await pg.evaluate("(() => { state.active = { topicId: '%s', start: new Date(Date.now() - 25 * 60e3).toISOString() }; finishSheet(); })()" % tid); await pg.wait_for_timeout(300)
            ok(await pg.input_value('#sheet input[name=mins]') == '25' and await pg.locator('#sheet .tm-old').count() == 0, 'a normal session is prefilled, no warning')
            await pg.evaluate("closeSheet()")
            # move a logged session to another day
            await pg.evaluate("(() => { state.active = null; state.log = [{ id: 'L1', topicId: '%s', date: nowISO(), mins: 30, page: 0 }]; save(); topicSheet('%s'); })()" % (tid, tid)); await pg.wait_for_timeout(300)
            ok(await pg.locator('#sheet .lg-date').count() == 1, 'history rows have a day picker')
            await pg.evaluate("(() => { const i = document.querySelector('#sheet .lg-date'); i.value = '2026-12-08'; i.dispatchEvent(new Event('change', { bubbles: true })); })()"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("dayOf(state.log[0].date) === '2026-12-08'"), 'session moved to 8 Dec')
            await pg.set_viewport_size({'width': 1440, 'height': 900}); await pg.evaluate("render()"); await pg.wait_for_timeout(300)
            ok(not errs, 'no page errors ' + str(errs[:3]))
            await b.close()
    finally:
        srv.terminate()
    print('=> ' + ('all ok' if not fails else str(len(fails)) + ' failed'))
    sys.exit(1 if fails else 0)

asyncio.run(main())
