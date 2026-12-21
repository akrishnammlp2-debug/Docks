"""Inemuri check (v6.62, 21 Dec 2026): year switch (My orders, My stories), rarely-changing data checked at most every 12 h,
the scheduled-updates health check, and the saved page opening without waiting for a slow network."""
import asyncio, subprocess, time, sys
from playwright.async_api import async_playwright

ROOT = str(__import__('pathlib').Path(__file__).resolve().parents[2])
fails = []
slow = {'doc': False}
SEED = open(str(__import__('pathlib').Path(__file__).resolve().parent / 'seed.js')).read()


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8771', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844})
            await ctx.add_init_script("if(!localStorage.getItem('studydesk.v1'))" + SEED)
            hits = []

            async def handle(route):
                u = route.request.url
                if not u.startswith('http://localhost'):
                    return await route.abort()
                if '/data/' in u:
                    hits.append(u.split('/data/')[1].split('.json')[0])
                if slow['doc'] and route.request.resource_type == 'document':
                    await asyncio.sleep(6)
                return await route.continue_()
            await ctx.route('**/*', handle)
            pg = await ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8771/'); await pg.wait_for_timeout(3000)

            # year switch: stories
            y = await pg.evaluate("thisYear()"); py = str(int(y) - 1)
            await pg.evaluate(f"""state.media=[{{id:'a',type:'movie',title:'Old film',status:'done',added:'{py}-05-01',done:'{py}-05-01'}},{{id:'b',type:'movie',title:'New film',status:'done',added:today(),done:today()}}];mediaKind='movie';goTab('others')""")
            await pg.wait_for_timeout(400)
            ok(await pg.locator('.yr-sw button').count() == 2, 'stories: year chips show when two years have items')
            ok('New film' in await pg.evaluate("JSON.stringify(mediaYear(yrOf('media',mediaYears())).map(m=>m.title))"), 'stories: current year by default')
            await pg.evaluate(f"document.querySelector('.yr-sw button[data-y=\"{py}\"]').click()"); await pg.wait_for_timeout(300)
            ok(await pg.locator('h2.sh', has_text=f'My {py} in stories').count() == 1, 'stories: tapping last year shows it')
            # year switch: orders
            await pg.evaluate(f"""state.private=state.private||{{}};state.private.shop={{stores:{{amazon:{{name:'Amazon',orders:[{{no:'1',date:'{py}-03-02',total:100,items:[{{n:'Old thing',q:1,p:100}}]}},{{no:'2',date:today(),total:50,items:[{{n:'New thing',q:1,p:50}}]}}]}}}}}};goTab('orders')""")
            await pg.wait_for_timeout(300)
            ok(await pg.locator('.yr-sw button').count() == 2, 'orders: year chips show')
            await pg.evaluate(f"document.querySelector('.yr-sw button[data-y=\"{py}\"]').click()"); await pg.wait_for_timeout(300)
            ok('Old thing' in await pg.inner_text('#page') and 'New thing' not in await pg.inner_text('#page'), 'orders: last year shows only last year')
            await pg.evaluate("state.private.shop={stores:{amazon:{name:'Amazon',orders:[{no:'2',date:today(),total:50,items:[{n:'New thing',q:1,p:50}]}]}}};render()")
            dbg = await pg.evaluate("[document.querySelectorAll('.yr-sw button').length, document.getElementById('page').innerText.includes('Old thing')]")
            ok(dbg == [2, True], 'orders: last year kept on the phone after it left the file ' + str(dbg))
            await pg.evaluate("localStorage.removeItem('studydesk.shopPast');shopPast={};render()")
            ok(await pg.locator('.yr-sw').count() == 0, 'orders: no chips with only one year')

            # rarely-changing files: not re-fetched within 12 h, all fetched on pull to refresh
            hits.clear(); await pg.evaluate("loadData()"); await pg.wait_for_timeout(1500)
            ok('drugs' not in hits and 'blocks' not in hits and 'ot' in hits, 'slow files skipped on a normal check: ' + ','.join(sorted(set(hits)))[:120])
            hits.clear(); await pg.evaluate("loadData(true)"); await pg.wait_for_timeout(1500)
            ok('drugs' in hits and 'blocks' in hits, 'pull to refresh checks every file')

            # health check
            await pg.evaluate("D.music=Object.assign({},D.music,{updated:'2020-01-01'});state.settings.feedCheckOn=true")
            ok('music' in await pg.evaluate("JSON.stringify(feedsLate().map(f=>f.k))"), 'late music feed is spotted')
            await pg.evaluate("goTab('backup')"); await pg.wait_for_timeout(300)
            ok(await pg.locator('#feeds .fd-dot.late').count() >= 1, 'Settings lists the late update')
            await pg.evaluate("state.settings.feedCheckOn=false")
            ok(await pg.evaluate("feedsLate().length") == 0, 'switch off: no late notes')
            await pg.evaluate("state.settings.feedCheckOn=true;D.music=Object.assign({},D.music,{updated:today()})")
            ok('music' not in await pg.evaluate("JSON.stringify(feedsLate().map(f=>f.k))"), 'fresh feed is on time')

            # saved page opens without waiting for a slow network
            await pg.reload(); await pg.wait_for_timeout(2500)
            slow['doc'] = True
            t0 = time.time(); await pg.reload(wait_until='domcontentloaded'); t = time.time() - t0
            ok(t < 3, f'saved page opened in {t:.1f}s while the network took 6s')
            slow['doc'] = False
            ok(not errs, 'no page errors: ' + '; '.join(errs[:2]))
            await b.close()
    finally:
        srv.terminate()
    print('FAILED' if fails else 'ALL PASSED')
    sys.exit(1 if fails else 0)

asyncio.run(main())
