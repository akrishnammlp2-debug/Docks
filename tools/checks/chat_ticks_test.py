"""Inemuri check (tools/checks): ticks from chat (v6.58). Runs on a local copy, nothing real is contacted."""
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
            ok(await pg.evaluate("mergePrivate(null, {habitTicks: {ticks: [1]}}).habitTicks.ticks.length === 1"), 'mergePrivate keeps habitTicks')
            ok(await pg.evaluate("SYNC_MAP.includes('chatTicks')"), 'used ticks sync between devices')
            await pg.evaluate("""state.habits = null; state.habitDone = {}; state.chatTicks = {}; state.private = {...(state.private||{}), habitTicks: {ticks: [
                {id: 'a1', h: 'm-sun', d: today()}, {id: 'a2', h: 'm-face', d: today()}, {id: 'a3', h: 'nope', d: today()},
                {id: 'a4', h: 'm-balcony', d: addDays(today(), -10)}, {id: 'a5', h: 'm-creatine', d: addDays(today(), 1)}]}}; 0""")
            r = await pg.evaluate("JSON.stringify(chatTicksApply())")
            ok('"Sunscreen","Wash face"' in r, 'today\'s ticks applied: ' + r)
            ok(await pg.evaluate("!!state.habitDone[habitKey(HABITS_ALL().find(h=>h.id==='m-sun'), today())]"), 'sunscreen ticked today')
            ok(await pg.evaluate("!Object.keys(state.habitDone).some(k => /m-balcony|m-creatine/.test(k))"), 'older than 7 days and future days ignored')
            await pg.evaluate("delete state.habitDone[habitKey(HABITS_ALL().find(h=>h.id==='m-sun'), today())]")
            ok(await pg.evaluate("chatTicksApply() === null"), 'a tick is used once (untick stays unticked)')
            await pg.evaluate("state.chatTicks = {}; state.habitDone = {}; state.settings.chatTickOn = false")
            ok(await pg.evaluate("chatTicksApply() === null && !Object.keys(state.habitDone).length"), 'switch off: nothing ticked')
            await pg.evaluate("state.settings.chatTickOn = true; chatTicksToast(chatTicksApply())"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("/Claude ticked/.test(document.getElementById('toast').textContent)"), 'toast shows')
            await pg.click('#undoBtn'); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("!Object.keys(state.habitDone).length"), 'Undo removes the ticks')
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
