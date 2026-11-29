"""Inemuri check (tools/checks) for the v6.31 sync changes. Runs the local Inemuri copy in headless Chrome with a throwaway
test device key; the website's locked files and the GitHub API are answered by an in-memory fake (nothing real is
contacted). Checks private sync and device sync still merge correctly, and that unchanged files are skipped."""
import asyncio, subprocess, time, json, base64, re, hashlib, sys
from playwright.async_api import async_playwright

ROOT = str(__import__('pathlib').Path(__file__).resolve().parents[2])
site = {}      # path -> text  (data/private/*, keys/devices.json)
repo = {}      # sync repo path -> text
hits = {'site': [], 'api': []}
fails = []


def ok(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        fails.append(msg)


def sha(t):
    return hashlib.sha1(t.encode()).hexdigest()


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8768', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')

            async def handle(route):
                u = route.request.url
                m = re.match(r'http://localhost:8768/((?:data/private|keys)/[^?]+)', u)
                if m:
                    hits['site'].append(m.group(1))
                    t = site.get(m.group(1))
                    return await route.fulfill(status=200 if t is not None else 404, body=t or 'nf', content_type='application/json')
                if u.startswith('http://localhost'):
                    return await route.continue_()
                m = re.match(r'https://api\.github\.com/repos/[^/]+/[^/]+/contents/(.*)', u)
                if m:
                    path = m.group(1).split('?')[0]
                    meth = route.request.method
                    hits['api'].append(meth + ' ' + path)
                    if meth == 'PUT':
                        body = json.loads(route.request.post_data)
                        repo[path] = base64.b64decode(body['content']).decode()
                        return await route.fulfill(status=200, body='{}', content_type='application/json')
                    if meth == 'DELETE':
                        repo.pop(path, None); return await route.fulfill(status=200, body='{}')
                    if path in repo:
                        t = repo[path]
                        return await route.fulfill(status=200, body=json.dumps({'content': base64.b64encode(t.encode()).decode(), 'sha': sha(t), 'type': 'file'}), content_type='application/json')
                    kids = [{'name': k.split('/')[-1], 'type': 'file', 'sha': sha(v)} for k, v in repo.items() if k.startswith(path + '/')]
                    if kids:
                        return await route.fulfill(status=200, body=json.dumps(kids), content_type='application/json')
                    return await route.fulfill(status=404, body='{}')
                return await route.abort()
            await ctx.route('**/*', handle)
            pg = await ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('http://localhost:8768/index.html'); await pg.wait_for_timeout(1500)
            # throwaway test device on this headless browser + a fake "other" device
            me = await pg.evaluate("""(async () => { await setupSync(); const kp = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
                window.__other = { kid: 'other01', pub: b64u.enc(await crypto.subtle.exportKey('raw', kp.publicKey)), name: 'Test iPad' };
                return { kid: device.kid, pub: device.pub }; })()""")
            site['keys/devices.json'] = json.dumps([{'kid': me['kid'], 'pub': me['pub'], 'name': 'Test phone'}, {'kid': 'other01', 'pub': await pg.evaluate('__other.pub'), 'name': 'Test iPad'}])

            async def seal(obj):
                return await pg.evaluate("async o => JSON.stringify(await sealEnvelope(o, JSON.parse(%s)))" % json.dumps(site['keys/devices.json']), obj)
            site['data/private/a.enc.json'] = await seal({'app': 'study-desk-private', 'roster': {'cols': ['OT1'], 'days': [{'date': '2026-12-01', 'p': ['Apoorva']}]}})
            site['data/private/b.enc.json'] = await seal({'app': 'study-desk-private', 'presenters': {'x': 'Dr Test'}})
            site['data/private/index.json'] = json.dumps({'files': ['a.enc.json', 'b.enc.json']})

            # ---- private sync
            hits['site'].clear()
            await pg.evaluate("privateSync(false)"); await pg.wait_for_timeout(800)
            st = await pg.evaluate("({ s: syncState.status, roster: !!(state.private && state.private.roster), pres: state.private && state.private.presenters && state.private.presenters.x })")
            ok(st['s'] == 'ok' and st['roster'] and st['pres'] == 'Dr Test', 'private sync opens and merges both files ' + str(st))
            await pg.evaluate("window.__saves = 0; const _s = save; save = function () { __saves++; return _s(); }; 0")
            await pg.evaluate("privateSync(false)"); await pg.wait_for_timeout(500)
            ok(await pg.evaluate("__saves") == 0, 'second private sync with nothing changed skips unlocking/saving')
            ok(await pg.evaluate("syncState.status") == 'ok', 'status still ok after skip')
            site['data/private/b.enc.json'] = await seal({'app': 'study-desk-private', 'presenters': {'x': 'Dr Changed'}})
            await pg.evaluate("privateSync(false)"); await pg.wait_for_timeout(800)
            ok(await pg.evaluate("state.private.presenters.x") == 'Dr Changed', 'a changed locked file is picked up')
            await pg.evaluate("__saves = 0; privateSync(true)"); await pg.wait_for_timeout(800)
            ok(await pg.evaluate("__saves") >= 1, 'Sync now always does the full unlock')

            # ---- device sync
            await pg.evaluate("localStorage.setItem('studydesk.synctoken', 'test-token-local-only'); localStorage.setItem('studydesk.syncrepo', 'test/fake')")

            async def other_snap(records):
                snap = {'v': 1, 'device': 'other01', 'name': 'Test iPad', 'at': '2026-11-30T00:00:00Z', 'records': records, 'deleted': {}}
                repo['sync/other01.json'] = await seal(snap)
            now = int(time.time() * 1000)
            await other_snap({'todos:t1': {'t': now, 'v': {'id': 't1', 'text': 'From iPad', 'done': False, 'created': '2026-11-29T00:00:00Z'}}})
            await pg.evaluate("deviceSync(false)"); await pg.wait_for_timeout(1500)
            r = await pg.evaluate("({ st: devSync.status, msg: devSync.msg, todo: (state.todos.find(t => t.id === 't1') || {}).text, from: devSync.from })")
            ok(r['st'] == 'ok' and r['todo'] == 'From iPad', 'device sync pulls a record from the other device ' + str(r))
            ok(('sync/' + me['kid'] + '.json') in repo, 'device sync pushes this device\'s own file')
            hits['api'].clear()
            await pg.evaluate("deviceSync(false)"); await pg.wait_for_timeout(1200)
            gets = [h for h in hits['api'] if h == 'GET sync/other01.json']
            ok(not gets, 'unchanged other-device file is not downloaded again ' + str(hits['api']))
            r = await pg.evaluate("({ st: devSync.status, from: devSync.from })")
            ok(r['st'] == 'ok' and 'Test iPad' in (r['from'] or []), 'status/from still right after skip ' + str(r))
            await other_snap({'todos:t1': {'t': now + 5000, 'v': {'id': 't1', 'text': 'Edited on iPad', 'done': False, 'created': '2026-11-29T00:00:00Z'}}})
            await pg.evaluate("deviceSync(false)"); await pg.wait_for_timeout(1500)
            ok(await pg.evaluate("(state.todos.find(t => t.id === 't1') || {}).text") == 'Edited on iPad', 'a changed other-device file is merged')
            # local edit must still win over an older remote version
            await pg.evaluate("state.todos.find(t => t.id === 't1').text = 'Edited here'; commit('x')"); await pg.wait_for_timeout(200)
            await pg.evaluate("deviceSync(false)"); await pg.wait_for_timeout(1500)
            ok(await pg.evaluate("(state.todos.find(t => t.id === 't1') || {}).text") == 'Edited here', 'newer local edit is kept')
            # ---- relock: an older file locked only for this device gets shared once, then not checked again
            site['data/private/c.enc.json'] = await pg.evaluate("async () => JSON.stringify(await sealEnvelope({ app: 'study-desk-private', presenters: { y: 'Old' } }, [{ kid: device.kid, pub: device.pub }]))")
            site['data/private/index.json'] = json.dumps({'files': ['a.enc.json', 'b.enc.json', 'c.enc.json']})
            hits['api'].clear()
            await pg.evaluate("privateSync(false)"); await pg.wait_for_timeout(1500)
            ok('PUT relock/c.enc.json' in hits['api'] and 'relock/c.enc.json' in repo, 'old file re-locked for the other device ' + str(hits['api']))
            ok(await pg.evaluate("state.private.presenters.y") == 'Old', 'old file content merged')
            hits['api'].clear()
            await pg.evaluate("localStorage.removeItem('studydesk.privsig'); privateSync(false)"); await pg.wait_for_timeout(1200)
            ok(not any('relock' in h for h in hits['api']), 'already-shared file not checked on GitHub again ' + str(hits['api']))
            hits['api'].clear()
            await pg.evaluate("privateSync(false)"); await pg.wait_for_timeout(800)
            ok(await pg.evaluate("syncState.status") == 'ok', 'status ok')
            ok(not errs, 'no page errors ' + str(errs[:3]))
            await b.close()
    finally:
        srv.terminate()
    print('FAILED' if fails else 'ALL PASSED')
    sys.exit(1 if fails else 0)

asyncio.run(main())
