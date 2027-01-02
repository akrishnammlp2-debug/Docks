#!/usr/bin/env python3
"""Inemuri safety net (v6.32, 30 Nov 2026). Run before EVERY push:   python3 tools/check.py
Quick mode (no browser tests, for data-only updates):                 python3 tools/check.py --quick

Checks, in order:
  1. sw.js is not empty and is valid JavaScript (the 28 Nov empty-sw.js mistake)
  2. the app's script in index.html is valid JavaScript, and has no undefined names (eslint, if it can be installed)
  3. every data/*.json file and the manifest parse
  4. ABG flashcards (tools/flash_test.mjs)
  5. browser tests in headless Chrome (tools/checks/): tap every button on every page at phone and laptop size,
     data loading and saved copies, private + device sync with a throwaway test key, offline opening.
Nothing here touches the real website, GitHub or her private data: everything runs on a local copy.
Exit code 0 = safe to push."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUICK = '--quick' in sys.argv
bad = []


def step(name, ok, detail=''):
    print(('  ok    ' if ok else '  FAIL  ') + name + (('  ' + detail) if detail and not ok else ''))
    if not ok:
        bad.append(name)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


print('Inemuri checks')
sw = (ROOT / 'sw.js').read_text()
step('sw.js is not empty', len(sw) > 1000, f'{len(sw)} bytes')
r = run(['node', '--check', str(ROOT / 'sw.js')]); step('sw.js is valid', r.returncode == 0, r.stderr[-300:])

html = (ROOT / 'index.html').read_text()
a = html.index('<script>') + 8; b = html.rindex('</script>')
off = html[:a].count('\n')
with tempfile.TemporaryDirectory() as td:
    js = Path(td) / 'app.js'; js.write_text(html[a:b])
    r = run(['node', '--check', str(js)]); step('index.html script is valid', r.returncode == 0, r.stderr[-400:])
    lint = Path(tempfile.gettempdir()) / 'inemuri-lint'
    if not (lint / 'node_modules' / 'eslint').exists():
        lint.mkdir(exist_ok=True); run(['npm', 'init', '-y'], cwd=lint); run(['npm', 'i', 'eslint@9', 'globals'], cwd=lint)
    if (lint / 'node_modules' / 'eslint').exists():
        (lint / 'eslint.config.mjs').write_text('import globals from "globals";\nexport default [{ files: ["**/*.js"], languageOptions: { ecmaVersion: 2024, sourceType: "script", globals: { ...globals.browser } }, rules: { "no-undef": "error", "no-dupe-keys": "error", "no-const-assign": "error", "no-func-assign": "error", "no-duplicate-case": "error", "no-use-before-define": ["error", { functions: false, classes: false, variables: false }] } }];\n')
        (lint / 'app.js').write_text(html[a:b])
        r = run(['npx', 'eslint', 'app.js', '-f', 'json'], cwd=lint)
        try:
            msgs = json.loads(r.stdout)[0]['messages']
        except Exception:
            msgs = [{'line': 0, 'message': (r.stderr or r.stdout)[-300:]}]
        step('no undefined names or duplicate keys (eslint)', not msgs, '; '.join(f"line {m.get('line', 0) + off}: {m['message']}" for m in msgs[:5]))
    else:
        print('  skip  eslint (could not install)')

for f in sorted((ROOT / 'data').glob('*.json')) + [ROOT / 'manifest.webmanifest', ROOT / 'data' / 'private' / 'index.json']:
    try:
        json.loads(f.read_text())
    except Exception as e:
        step(f'{f.relative_to(ROOT)} parses', False, str(e)[:200])
step('data files parse', not any('parses' in x for x in bad))
r = run(['node', str(ROOT / 'tools' / 'flash_test.mjs')]); step('ABG flashcards', r.returncode == 0, r.stdout[-300:])

if not QUICK:
    C = ROOT / 'tools' / 'checks'
    for name, args in [('every button, phone size (390 px)', ['monkey.py', '390']), ('every button, laptop size (1440 px)', ['monkey.py', '1440']),
                       ('data loading and saved copies, study timer', ['data_test.py']), ('private and device sync (test key)', ['sync_test.py']),
                       ('offline opening (sw.js)', ['sw_test.py']),
                       ('Off duty: inks, weekend recipe, Dota hero', ['offduty_test.py']),
                       ('Money: card points', ['points_test.py']),
                       ('Tab bar swipe', ['tabbar_swipe_test.py']),
                       ('Even top bar', ['topbar_even_test.py']),
                       ('Pause habits', ['habit_pause_test.py']),
                       ('Paused days not counted as missed', ['habit_pause_days_test.py']),
                       ('Away posting (OBG Dec 2026)', ['posting_test.py']),
                       ('Duty nights skip the night routine', ['duty_night_test.py']),
                       ('Plant dial', ['plant_dial_test.py']),
                       ('Habits page: late ticks, yesterday', ['habits_page_test.py']),
                       ('Thesis groups', ['thesis_group_test.py', 'thesis_change_group_test.py']),
                       ('ARISCAT', ['ariscat_test.py']),
                      ('Attendance at 8 AM', ['attendance_test.py']),
                      ('Fudge order button', ['cat_order_test.py']),
                      ('Extra practice, chip rows wrap', ['extra_practice_test.py']),
                      ('Smart revision, dates, heat maps, storage', ['srs_dates_heat_test.py']),
                      ('Revision answer buttons', ['srs_labels_test.py']),
                      ('Low days: Start 10 min, first thing, treats after study, Fudge hours', ['lowday_test.py']),
                      ('My orders: every store, Other stores', ['shop_groups_test.py']),
                      ('One shared study timer, forgotten timers', ['shared_timer_test.py']),
                      ('Gita banner flip', ['gita_banner_test.py']),
                      ('Year switch, faster start, update check', ['year_feeds_test.py']),
                      ('Money: Amazon Pay ICICI card', ['amazon_card_test.py']),
                      ('Money: Which card, Ornge and Rubyx', ['which_card_test.py']),
                       ('Same ECG/ABG of the day on every device', ['same_cards_test.py']),
                       ('Polish: cards, headings, emojis kept', ['polish_test.py']),
                       ('App colours: every palette, light and dark, phone and laptop', ['palette_test.py'])]:
        r = run([sys.executable, str(C / args[0])] + args[1:], timeout=900)
        out = (r.stdout + r.stderr).strip().splitlines()
        step(name, r.returncode == 0, ' | '.join([l for l in out if 'FAIL' in l or '=>' in l or 'Error' in l][:6]) or (out[-1] if out else ''))

print('\n' + ('NOT safe to push: ' + ', '.join(bad) if bad else 'All checks passed. Safe to push.'))
sys.exit(1 if bad else 0)
