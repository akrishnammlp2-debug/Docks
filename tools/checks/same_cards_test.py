"""Inemuri check (tools/checks): v6.68. ECG/ABG of the day is the same on every device: no pick is shared before pulling the other
devices, and a finished card that isn't due is never served again. Local copy only."""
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
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8797', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
            await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8797/index.html'); await pg.wait_for_timeout(2500)
            await pg.evaluate("""window.R = (last, due, x) => ({ lvl: 2, n: 2, last: addDays(today(), last), due: addDays(today(), due), f: { s: 14, d: 5, st: 2, r: 2, l: 0 }, ...(x || {}) });
              window.sent = 0; deviceSync = async () => { sent++; }; 0""")
            # laptop opens with old answers (vt still due), sync on, nothing pulled yet
            await pg.evaluate("localStorage.setItem('studydesk.synctoken', 'x'); devPullDay = ''; state.fcDay = null; state.fcPicks = {}; state.flash = { 'ecg|vt': R(-16, -14), 'ecg|vf': R(-17, -9) }; 0")
            d = await pg.evaluate("fcDay()")
            ok(d['ecg'] == 'vt' and await pg.evaluate("!state.fcPicks[today()]"), f'before the first pull the pick stays on this device ({d["ecg"]})')
            # the pull brings last night's answers
            await pg.evaluate("devPullDay = today(); state.flash['ecg|vt'] = R(-1, 14); state.flash['abg|' + state.fcDay.abg] = R(-1, 7); window.a0 = state.fcDay.abg; 0")
            d = await pg.evaluate("fcDay()")
            ok(d['ecg'] == 'vf' and d['abg'] != await pg.evaluate("a0"), f'finished cards are swapped for due or new ones ({d["ecg"]}, {d["abg"]})')
            ok(await pg.evaluate("state.fcPicks[today()].ecg === 'vf'"), 'and the pick is shared after the pull')
            # a wrong pick arriving from a device on the old version repairs itself
            await pg.evaluate("state.fcPicks[today()] = { ecg: 'vt', abg: a0 }; 0"); d = await pg.evaluate("fcDay()")
            ok(d['ecg'] == 'vf', 'a stale pick from another device is repaired')
            t = await pg.evaluate("(() => { fc = { k: 'ecg', id: fcDay().ecg, step: 1 }; return fcBtns(); })()")
            ok('keeps ' not in t, "the day's card shows real, different dates")
            w = await pg.evaluate("srsPreview(fcRec('ecg', 'vf'))"); ok(w[1] < w[2] < w[3], f'Hard < Good < Easy ({w})')
            # done today on the phone: stays the card of the day here, shown as done
            await pg.evaluate("state.flash['ecg|vf'] = R(0, 9); 0"); d = await pg.evaluate("fcDay()")
            ok(d['ecg'] == 'vf' and await pg.evaluate("fcDone('ecg', 'vf')"), 'done on the phone = done here')
            await pg.evaluate("state.fcPicks[today()] = { ecg: 'vt', abg: state.fcDay.abg }; state.fcDay = null; 0"); d = await pg.evaluate("fcDay()")
            ok(d['ecg'] == 'vf', "a stale pick can't hide the card done today")
            # everything seen, nothing due: settles, no endless swapping or saving
            await pg.evaluate("fcIds('ecg').forEach((id, i) => state.flash['ecg|' + id] = R(-2 - i % 5, 9)); state.fcDay = null; state.fcPicks = {}; 0")
            r = await pg.evaluate("(() => { const a = fcDay().ecg, b = fcDay().ecg, s = state.meta.savedAt; const c = fcDay().ecg; return [a === b && b === c, s === state.meta.savedAt]; })()")
            ok(all(r), 'nothing due: the pick is steady and is not saved again on each redraw')
            # sync off: works on its own
            await pg.evaluate("localStorage.removeItem('studydesk.synctoken'); devPullDay = ''; state.fcDay = null; state.fcPicks = {}; state.flash = {}; 0")
            ok(await pg.evaluate("!!fcDay().ecg && !!state.fcPicks[today()]"), 'without device sync the pick is kept as before')
            # an open window checks the other devices, but not while typing or with a sheet open
            r = await pg.evaluate("""(() => { localStorage.setItem('studydesk.synctoken', 'x'); fc = null; closeSheet(); if (document.activeElement) document.activeElement.blur(); const o = [];
              const go = () => { sent = 0; peerLast = 0; peerCheck(60e3); o.push(sent); };
              go(); const i = document.createElement('input'); document.body.appendChild(i); i.focus(); go(); i.remove(); sent = 0; peerCheck(60e3); o.push(sent); go(); return o; })()""")
            ok(r[0] == 1 and r[1] == 0 and r[3] == 1, f'open window pulls; not while typing ({r})')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
