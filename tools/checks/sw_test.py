"""Inemuri check (tools/checks): the offline page (sw.js) still works, and a server error page never replaces the saved app."""
import asyncio, subprocess, time, sys, re
from playwright.async_api import async_playwright

ROOT = str(__import__('pathlib').Path(__file__).resolve().parents[2])
fails = []
mode = {'err': False}


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8770', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 390, 'height': 844})

            async def handle(route):
                u = route.request.url
                if not u.startswith('http://localhost'):
                    return await route.abort()
                if mode['err'] and route.request.resource_type == 'document':
                    return await route.fulfill(status=503, body='<h1>GitHub is down</h1>', content_type='text/html')
                return await route.continue_()
            await ctx.route('**/*', handle)
            pg = await ctx.new_page()
            await pg.goto('http://localhost:8770/'); await pg.wait_for_timeout(2500)
            await pg.reload(); await pg.wait_for_timeout(1500)
            ok(await pg.evaluate("!!navigator.serviceWorker.controller"), 'service worker is in charge')
            cache = re.search(r"const CACHE = '([^']+)'", open(ROOT + '/sw.js').read()).group(1)
            ok(cache in await pg.evaluate("caches.keys()"), 'cache ' + cache + ' made: ' + str(await pg.evaluate("caches.keys()")))
            mode['err'] = True
            await pg.reload(); await pg.wait_for_timeout(1500)
            ok(await pg.evaluate("typeof APP_VERSION") == 'string', 'GitHub error page: the saved app opens instead')
            mode['err'] = False
            await ctx.set_offline(True)
            await pg.reload(); await pg.wait_for_timeout(1500)
            ok(await pg.evaluate("typeof APP_VERSION") == 'string', 'offline: the saved app opens')
            await ctx.set_offline(False)
            await b.close()
    finally:
        srv.terminate()
    print('FAILED' if fails else 'ALL PASSED')
    sys.exit(1 if fails else 0)

asyncio.run(main())
