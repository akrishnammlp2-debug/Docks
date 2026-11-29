"""Inemuri check (tools/checks): checks v6.31 data loading (unchanged files skipped, changed files picked up, offline keeps the saved copy)."""
import asyncio, subprocess, time, sys
from playwright.async_api import async_playwright

ROOT = str(__import__('pathlib').Path(__file__).resolve().parents[2])
fails = []
mode = {'offline': False, 'ot': None}


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8769', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')

            async def handle(route):
                u = route.request.url
                if not u.startswith('http://localhost'):
                    return await route.abort()
                if '/data/' in u and mode['offline']:
                    return await route.abort()
                if u.split('?')[0].endswith('/data/ot.json') and mode['ot']:
                    return await route.fulfill(status=200, body=mode['ot'], content_type='application/json')
                return await route.continue_()
            await ctx.route('**/*', handle)
            pg = await ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8769/index.html'); await pg.wait_for_timeout(2000)
            ok(await pg.evaluate("Object.keys(D).length") == await pg.evaluate("DATA_FILES.length"), 'all data files loaded')
            await pg.reload(); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("Object.keys(D).length") == await pg.evaluate("DATA_FILES.length"), 'saved copies available straight after reopening')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("window.__r = 0; window.__w = 0; const _r = render; render = function () { __r++; return _r(); }; const _w = dataSave; dataSave = function (f, c) { __w++; return _w(f, c); }; 0")
            await pg.evaluate("loadData(false)"); await pg.wait_for_timeout(800)
            ok(await pg.evaluate("__r") == 0 and await pg.evaluate("__w") == 0, 'nothing changed: no redraw, no re-save (%s, %s)' % (await pg.evaluate("__r"), await pg.evaluate("__w")))
            ok(await pg.evaluate("dataStatus.ot.from") == 'network', 'still marked as checked')
            mode['ot'] = '{"items":[{"date":"%s","proc":"TEST CASE","id":"zz"}]}' % (await pg.evaluate("today()"))
            await pg.evaluate("loadData(false)"); await pg.wait_for_timeout(800)
            ok(await pg.evaluate("__r") == 1 and await pg.evaluate("__w") == 1, 'changed OT list: one redraw, one re-save')
            ok(await pg.evaluate("OTL().length") == 1 and await pg.evaluate("OTL()[0].proc") == 'TEST CASE', 'new OT list in use')
            mode['offline'] = True
            await pg.evaluate("loadData(true)"); await pg.wait_for_timeout(800)
            ok(await pg.evaluate("OTL().length") == 1 and await pg.evaluate("dataStatus.ot.from") == 'saved', 'offline keeps the saved copy and says so')
            mode['offline'] = False; mode['ot'] = None
            await pg.reload(); await pg.wait_for_timeout(2000)
            ok(await pg.evaluate("OTL().length") != 1 or await pg.evaluate("OTL()[0].proc") != 'TEST CASE', 'back online: real OT list again')
            # v6.32: saved copies live in IndexedDB; old localStorage copies are moved over once and removed
            ok(await pg.evaluate("dataIdb") is True, 'saved copies are kept in IndexedDB')
            ok(await pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('studydesk.data.')).length") == 0, 'no data copies left in localStorage')
            await pg.evaluate("(async () => { const c = await dataTx('readonly', st => st.get('bites')); localStorage.setItem('studydesk.data.bites', JSON.stringify({ at: '2099-01-01T00:00:00Z', data: { ...c.data, oldCopy: 1 } })); await dataTx('readwrite', st => st.delete('bites')); })()")
            mode['offline'] = True
            await pg.reload(); await pg.wait_for_timeout(1200)
            ok(await pg.evaluate("D.bites && D.bites.oldCopy === 1"), 'an old localStorage copy is used straight after updating (offline)')
            ok(await pg.evaluate("localStorage.getItem('studydesk.data.bites')") is None, 'and moved out of localStorage')
            ok(await pg.evaluate("dataTx('readonly', st => st.get('bites')).then(c => !!(c && c.data && c.data.oldCopy))"), 'and saved in IndexedDB')
            mode['offline'] = False
            await pg.evaluate("loadData(true)"); await pg.wait_for_timeout(1500)
            ok(await pg.evaluate("!(D.bites && D.bites.oldCopy)"), 'then replaced by the fresh copy from GitHub')
            ok(await pg.evaluate("dataTx('readonly', st => st.get('bites')).then(c => !!(c && c.data && !c.data.oldCopy))"), 'and the fresh copy is what is saved')
            # v6.32: timer ticks in place, coming back shows the small note
            await pg.evaluate("(() => { const t = { id: 'tt', subjectId: 'x', name: 'Test topic', created: nowISO() }; state.topics.push(t); state.active = { topicId: 'tt', start: new Date(Date.now() - 25 * 60e3).toISOString() }; goTab('study'); })()")
            await pg.wait_for_timeout(300)
            ok(await pg.evaluate("!!document.querySelector('.t-min')"), 'timer card shows')
            await pg.evaluate("window.__r = 0; const _r2 = render; render = function () { __r++; return _r2(); }; 0")
            await pg.wait_for_timeout(21500)
            ok(await pg.evaluate("__r") == 0, 'timer ticking does not redraw the page')
            await pg.evaluate("stillStudying()"); await pg.wait_for_timeout(200)
            ok(await pg.evaluate("document.getElementById('toast').classList.contains('show') && /Test topic/.test(document.getElementById('toast').textContent) && !sheetOpen()"), 'coming back mid-session shows the Still studying note, not the sheet')
            await pg.evaluate("document.getElementById('undoBtn').click()"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("sheetOpen()"), 'Finish on the note opens the Finish sheet')
            await pg.evaluate("closeSheet(); state.settings.finishPopOn = true; stillStudying()"); await pg.wait_for_timeout(300)
            ok(await pg.evaluate("sheetOpen()"), 'with the setting on, the sheet opens straight away')
            await pg.evaluate("closeSheet(); state.active = null; state.settings.finishPopOn = false; state.topics = state.topics.filter(t => t.id !== 'tt'); save()")
            ok(not errs, 'no page errors ' + str(errs[:3]))
            await b.close()
    finally:
        srv.terminate()
    print('FAILED' if fails else 'ALL PASSED')
    sys.exit(1 if fails else 0)

asyncio.run(main())
