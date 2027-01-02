"""Inemuri check (tools/checks): the plant dial (v6.41). Runs on a local copy, nothing real is contacted."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []
SHOTS = '--shots' in sys.argv


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8774', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for scheme in (['light', 'dark'] if SHOTS else ['light']):
                ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', color_scheme=scheme, device_scale_factor=2)
                await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                # fixed clock: seeds days before today, so it failed early in a month or just after midnight
                pg = await ctx.new_page(); await pg.clock.install(time='2027-01-15T14:00:00+05:30'); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                await pg.goto('http://localhost:8774/index.html'); await pg.wait_for_timeout(1500)
                await pg.evaluate("""state.habits = null; state.habitDone = {}; state.settings.plantStart = addDays(today(), -12);
                  for (let i = 1; i <= 12; i++) if (i % 4) HABITS().filter(h => !(h.every > 1)).forEach(h => state.habitDone[habitKey(h, addDays(today(), -i))] = nowISO());
                  HABITS().filter(h => !isNightHab(h) && !(h.every > 1)).forEach(h => state.habitDone[habitKey(h, today())] = nowISO()); save(); 0""")
                await pg.evaluate("habitMonthSheet()"); await pg.wait_for_timeout(700)
                ok(await pg.locator('#sheet .pdial').count() == 1, f'{scheme}: This month shows the plant dial')
                nm = await pg.evaluate("HABITS().filter(h => !isNightHab(h)).length"); nn = await pg.evaluate("HABITS().filter(isNightHab).length")
                ok(await pg.locator('#sheet .pd-seg').count() == nm + nn, f'{scheme}: one ring piece per active habit')
                days = await pg.evaluate("new Date(+today().slice(0,4), +today().slice(5,7), 0).getDate()")
                ok(await pg.locator('#sheet .pdial circle[cx]').count() >= days, f'{scheme}: a dot for every day of the month')
                ok(await pg.locator('#sheet .pd-dot.ok').count() >= 1, f'{scheme}: good days show green')
                if SHOTS: await pg.locator('#sheet .pl-dial').screenshot(path=f'/tmp/dial-{scheme}.png')
                # tap a night piece: it ticks and the sheet redraws in place
                hid = await pg.evaluate("HABITS().find(isNightHab).id")
                # after midnight a night habit belongs to yesterday's evening, which the seed already ticked: start it unticked
                await pg.evaluate(f"(() => {{ const h = HABITS().find(x => x.id === '{hid}'); delete state.habitDone[habitKey(h, habitDay(h))]; habitMonthSheet(null, true); }})()"); await pg.wait_for_timeout(300)
                await pg.locator(f'#sheet .pd-seg[data-id="{hid}"]').dispatch_event('click'); await pg.wait_for_timeout(400)
                ok(await pg.evaluate(f"!!state.habitDone[habitKey(HABITS().find(h => h.id === '{hid}'), habitDay(HABITS().find(h => h.id === '{hid}')))]"), f'{scheme}: tapping a ring piece ticks the habit')
                ok(await pg.locator(f'#sheet .pd-seg.on[data-id="{hid}"]').count() == 1, f'{scheme}: the piece fills straight away')
                # finish everything: the cup smiles
                await pg.evaluate("HABITS().forEach(h => state.habitDone[habitKey(h, habitDay(h))] = nowISO()); save(); habitMonthSheet(null, true); 0"); await pg.wait_for_timeout(400)
                ok(await pg.locator('#sheet .pd-smile').count() == 1, f'{scheme}: at 100% the cup smiles')
                if SHOTS: await pg.locator('#sheet .pl-dial').screenshot(path=f'/tmp/dial-all-{scheme}.png')
                # switch off: just the plant
                await pg.evaluate("state.settings.plantDialOn = false; habitMonthSheet(null, true); 0"); await pg.wait_for_timeout(300)
                ok(await pg.locator('#sheet .pdial').count() == 0 and await pg.locator('#sheet .plant').count() >= 1, f'{scheme}: switching the dial off leaves the plant')
                await pg.evaluate("state.settings.plantDialOn = true; closeSheet(); 0")
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
    print('PLANT DIAL: ' + ('all good' if not fails else f'{len(fails)} problem(s)'))
    sys.exit(1 if fails else 0)

asyncio.run(main())
