"""Inemuri check (tools/checks): Bhagavad Gita on the back of the Today banner (v6.59). Runs on a local copy, nothing real is contacted."""
import asyncio, subprocess, time, sys
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = str(Path(__file__).resolve().parents[2])
fails = []
SHOTS = Path('/tmp/gita-shots'); SHOTS.mkdir(exist_ok=True)


def ok(c, m):
    print(('ok   ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)

V = """[{id:'1.1', ch:1, v:'1', title:'The Blind King Asks', date:'2026-03-23', url:'https://example.invalid/c', sa:['धृतराष्ट्र उवाच । धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः ।','मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥१॥'], iast:['dharmakṣetre'], tr:'What did my sons and the sons of Pandu do?', sub:'A loaded question', dec:['mamakāḥ: mine'], take:'Mine vs theirs.'},
 {id:'6.25', ch:6, v:'25', title:'The Practice of Gradual Stillness', date:'2026-12-14', url:'https://example.invalid/a', sa:['शनैः शनैरुपरमेद्बुद्ध्या धृतिगृहीतया ।','आत्मसंस्थं मनः कृत्वा न किञ्चिदपि चिन्तयेत् ॥२५॥'], iast:['śanaiḥ śanair uparamed'], tr:'Gradually, step by step, one should become still.', sub:'Slowly', dec:['śanaiḥ: Gradually.','a: b','c: d','e: f','g: h','i: j','k: l'], take:'Slow and steady.'},
 {id:'6.26', ch:6, v:'26', title:'Bringing the Mind Back', date:'2026-12-15', url:'https://example.invalid/b', sa:['यतो यतो निश्चरति मनश्चञ्चलमस्थिरम् ।','ततस्ततो नियम्यैतदात्मन्येव वशं नयेत् ॥२६॥'], iast:['yato yato'], tr:'Whenever and wherever the restless and unsteady mind wanders, one should restrain it and bring it back under control, directing it towards the Self alone.', sub:'Redirecting Attention', dec:['yato yataḥ: Wherever.'], take:'Be intentional about attention.'}]"""


async def main():
    srv = subprocess.Popen(['python3', '-m', 'http.server', '8782', '-d', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1); errs = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            for scheme in ('light', 'dark'):
                for w in (390, 1440):
                    ctx = await b.new_context(viewport={'width': w, 'height': 900}, service_workers='block', color_scheme=scheme)
                    await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://localhost') else r.abort())
                    pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                    await pg.goto('http://localhost:8782/index.html'); await pg.wait_for_timeout(1500)
                    tag = f'{scheme} {w}px'
                    ok(await pg.evaluate("mergePrivate(mergePrivate(null, {gita: {verses: [{id:'a'}]}}), {gita: {verses: [{id:'b'},{id:'a'}]}}).gita.verses.length === 2"), tag + ': mergePrivate keeps gita')
                    ok(await pg.evaluate("!document.querySelector('.tban.gb') && !!document.querySelector('.tban')"), tag + ': no verses → plain banner')
                    await pg.evaluate("state.private = {...(state.private||{}), gita: {verses: " + V + "}}; state.settings.gitaStart = today(); goTab('today'); closeSheet(); 0"); await pg.wait_for_timeout(500)
                    ok(await pg.evaluate("gitaToday().id === '1.1'"), tag + ': reads from the start: 1.1 on the first day')
                    # v6.61: one verse every 3 days in book order; ranges; waits on the last verse if the next hasn't arrived; switch off = newest email
                    ok(await pg.evaluate("(() => { state.settings.gitaStart = '2026-12-16'; const T = d => { const x = gitaTarget(d); return x.ch + '.' + x.v; }; const r = [T('2026-12-10'), T('2026-12-16'), T('2026-12-18'), T('2026-12-19'), T('2026-12-22'), T('2027-05-05'), T('2027-05-06'), T('2033-06-01')].join(' '); state.settings.gitaStart = today(); return r; })()") == '1.1 1.1 1.1 1.2 1.3 1.47 2.1 18.78', tag + ': 1.1 for 3 days, then 1.2, 1.3 … 2.1 after 47 verses, stops at 18.78')
                    ok(await pg.evaluate("(() => { const st = state.settings.gitaStart; state.settings.gitaStart = '2026-12-16'; const a = gitaToday('2026-12-22').id; const V = state.private.gita.verses; V.push({id:'6.20-21', ch:6, v:'20-21', title:'r', date:'2026-12-01'}); const k = 47+72+43+42+29+20; const d = isoOf(new Date(new Date('2026-12-16T12:00:00').getTime() + k*3*864e5)); const b = gitaToday(d).id; V.pop(); state.settings.gitaStart = st; return a + '|' + b; })()") == '1.1|6.20-21', tag + ': waits on the last verse it has; a 20-21 post covers verse 21')
                    ok(await pg.evaluate("(() => { state.settings.gitaPaceOn = false; const r = gitaToday().id; delete state.settings.gitaPaceOn; return r; })()") == '6.26', tag + ': switch off → newest email verse')
                    ok(await pg.evaluate("!!document.querySelector('.tban.gb .tban-f') && !!document.querySelector('.tban.gb .tban-b')"), tag + ': banner has two faces')
                    await pg.click('.tban.gb .tban-f .tban-txt'); await pg.wait_for_timeout(800)
                    ok(await pg.evaluate("document.querySelector('.tban.gb').classList.contains('flip')"), tag + ': tap flips the banner')
                    ok(await pg.evaluate("getComputedStyle(document.querySelector('.tban-b')).visibility === 'visible' && getComputedStyle(document.querySelector('.tban-f')).visibility === 'hidden'"), tag + ': verse side shows, picture side hidden')
                    txt = await pg.evaluate("document.querySelector('.tban-b').innerText")
                    ok('1.1' in txt and 'The Blind King Asks' in txt and 'धर्मक्षेत्रे' in txt, tag + ': verse text on the back')
                    # back face fits inside the banner
                    ok(await pg.evaluate("(() => { const b = document.querySelector('.tban-b'), m = b.querySelector('.gb-more'); return m.getBoundingClientRect().bottom <= b.getBoundingClientRect().bottom + 1; })()"), tag + ': Read more fits inside the banner')
                    await pg.screenshot(path=str(SHOTS / f'back-{scheme}-{w}.png'), clip={'x': 0, 'y': 0, 'width': w, 'height': 380})
                    # v6.60: centred, bold Sanskrit; a long 4-line verse still keeps Read more inside
                    ok(await pg.evaluate("(() => { const b = document.querySelector('.tban-b'), sa = b.querySelector('.gb-sa'), m = b.querySelector('.gb-more'); const br = b.getBoundingClientRect(), mr = m.getBoundingClientRect(); return getComputedStyle(b).textAlign === 'center' && parseInt(getComputedStyle(sa).fontWeight) >= 700 && Math.abs((mr.left + mr.right) / 2 - (br.left + br.right) / 2) < 3; })()"), tag + ': verse centred, Sanskrit bold, Read more centred')
                    ok(await pg.evaluate("getComputedStyle(document.querySelector('.gb-more')).color === 'rgb(46, 31, 74)'"), tag + ': Read more text is dark on its light button')
                    await pg.evaluate("(() => { const v = state.private.gita.verses.find(x => x.id === '1.1'); v.sa = ['श्रीभगवानुवाच ।','पश्य मे पार्थ रूपाणि शतशोऽथ सहस्रशः ।','नानाविधानि दिव्यानि नानावर्णाकृतीनि च ॥५॥']; v.title = 'A Very Long Title For The Vision Of The Universal Form Of The Lord'; render(); })()"); await pg.wait_for_timeout(400)
                    ok(await pg.evaluate("(() => { const b = document.querySelector('.tban-b'), m = b.querySelector('.gb-more'); return m.getBoundingClientRect().bottom <= b.getBoundingClientRect().bottom + 1; })()"), tag + ': long verse: Read more still inside the banner')
                    await pg.screenshot(path=str(SHOTS / f'back-long-{scheme}-{w}.png'), clip={'x': 0, 'y': 0, 'width': w, 'height': 380})
                    await pg.evaluate("state.private.gita.verses = " + V + "; render(); 0"); await pg.wait_for_timeout(300)
                    await pg.click('.gb-more'); await pg.wait_for_timeout(500)
                    s = await pg.evaluate("document.getElementById('sheet-body').innerText")
                    ok('Word by word' in s and 'Takeaway' in s and '1 of 3' in s and 'today' in s, tag + ': Read more opens the verse sheet')
                    await pg.screenshot(path=str(SHOTS / f'sheet-{scheme}-{w}.png'))
                    await pg.click('#sheet [data-act="gita-open"]'); await pg.wait_for_timeout(300)
                    s = await pg.evaluate("document.getElementById('sheet-body').innerText")
                    ok('Gradual Stillness' in s and ('More · ' in s or w >= 1180), tag + ': › goes to the next verse; long word list is cut with More')
                    await pg.evaluate("closeSheet()"); await pg.wait_for_timeout(300)
                    await pg.click('.tban-b'); await pg.wait_for_timeout(800)
                    ok(await pg.evaluate("!document.querySelector('.tban.gb').classList.contains('flip')"), tag + ': tap again flips back')
                    await pg.click('.tban-cam'); await pg.wait_for_timeout(300)
                    ok(await pg.evaluate("document.getElementById('sheet').classList.contains('open') && !document.querySelector('.tban.gb').classList.contains('flip')"), tag + ': camera button still opens banner pictures, no flip')
                    await pg.evaluate("closeSheet(); state.settings.gitaOn = false; render(); 0"); await pg.wait_for_timeout(200)
                    ok(await pg.evaluate("!document.querySelector('.tban.gb')"), tag + ': switch off → plain banner')
                    await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    ok(not errs, 'no page errors ' + str(errs))
    print('FAILED' if fails else 'ALL PASSED'); sys.exit(1 if fails else 0)

asyncio.run(main())
