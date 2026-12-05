# Inemuri (formerly Docks / Study Desk) — rules for Claude

Personal iPhone web app for Apoorva, a 3rd-year anaesthesia resident. Hosted on GitHub Pages from this repo.
Single-page app: `index.html` (+ `sw.js`, `manifest.webmanifest`); content lives in `data/*.json`.
It is built only for her and will never be monetised.

## How to work with her
- She is not a developer. Use plain, step-by-step language. Work in small batches: plan → her OK → build → test → feedback.
- Bigger changes: describe the plan first and wait for her OK. Data-only updates (OT lists, bites, schedules, articles) can go straight in.
- Commit messages are short and plain ("Bites: <title>", "December academic program: ..."). Push to `main`.
- **Before every push run `python3 tools/check.py`** (about 2–3 min; `--quick` for data-only updates). Push only when it says "Safe to push". If you add a feature, add a check for it in `tools/checks/`.
- When she says "Bye", she is shutting her PC off and going to work.
- Once her Claude usage passes 85%, don't start expensive updates unless truly necessary.

## Design rules (keep these in every change)
- One owner per kind of data; offline-first; daily features must work offline.
- Honest failure messages; warm, non-blaming wording; quiet defaults; every behaviour can be switched off.
- No mood tracking. The app never moves money.
- Uncluttered home screen. Panel instructions / "How it works" go under Settings, never inside the panels.
- Any long list shows only the first 3–5 items (depending on space) with a "More" option.
- Wide tables (e.g. OT list) keep every column and scroll sideways.
- Progress is shown as a ring with the percentage inside; at 100% it turns into a smiley face.
- Festive tab bar: subtle and clean, unique per festival; translucent, frosty, scattered motifs; nothing placed on the home button.
- Today is a "Now" stack (v5.65): each card gets a score for the time of day, only the top few show (Settings › Cards on Today, default 5), the rest wait under "More today". A card with nothing to say returns '' (batteries only when low, cat food only near reorder). Don't repeat on Today what another card already shows.
- Look (v5.68): each section's page title sits on a soft band of its menu colour (`--sec`); only "do this now" cards (.hero, .cat-due) are tinted, other cards are quiet outlined; glance tiles are chips; doodles only on Today and Off duty; section headings use line icons (SH_ICO) instead of emoji; the cat is Fudge, her cream-peach long-haired Persian, drawn from her photo (NAP_CAT asleep, AWAKE_CAT, PEEK_CAT) in empty states; motion is subtle and off under Reduce Motion.
- Colours (v5.69): status colours have one meaning each (--st-done sage, --st-soon amber, --st-over soft red, --st-info sky); rings take their section colour; dark mode is warm charcoal with night versions of the section colours; amber (--amber) is rare (focus, milestone, just-ticked); night tint after 10 PM and on quiet mornings (switchable); season/festival colour (--season) only on the top-bar edge and the Home greeting.
- Habit plant (v5.70): a day counts at ≥75% of that day's habits (every-N habits count only when done); stages at 0/1/3/6/10/15/21 good days, then a new seed; never wilts. Grows from `settings.plantStart`; `plantSeen` drives the grow animation and toast.
- Animations (v5.70): tick draw, swipe bounce, spring sheets, awake cat, viva 3D flip, count-up numbers, one-time pulse on due items, short festival flicker/snow. Nothing loops forever. `settings.animOn` and iPhone Reduce Motion turn all of it off.
- **Never restyle the tab bar's colours**: it shows the season/festival colours and she likes it that way (22 Nov 2026). The Home banner keeps its size.
- Sheet headers: Cancel (or nothing) on the left, Save / Add / Done on the right. Always.
- **Never jump back to the top** when a sheet grows in place (next step, show answer, reveal more): call `openSheet(html, true)` so the scroll position stays, then bring the newly shown part into view. Only a brand-new sheet starts at the top (23 Nov 2026).
- Music, NBA and Dota 2 live inside Off duty (tabs at the top); the side menu groups are Daily, Academics, Hospital, Life, App.
- To-dos and due reminders can be swiped right to finish (`data-swipe` + `data-swipe-act`). OT rows are not swipeable (the table scrolls sideways).
- **Wide layout (v5.91):** on screens ≥1180 px (laptop, iPad landscape) `body.wide` is set (`isWide()`, switch: `settings.wideOn`). Page widens to 1180 px, bottom tab bar hides (side menu has everything), `.w2` wrappers go two columns (calendar | day details; CONSORT | thesis card), the Today Now stack (`.now-stack`) flows in 2 columns, card lists (`article.card` / `a.card`) grid 2 across, `moreCut` shows 10 where phones show 5, sheets open as a centred panel. Esc closes sheets, ← → change month, Enter/Space flips the thesis card. Phone and iPad portrait must stay exactly as they are; test at 1440, 1280, 1180 and 390 px.
- **Any colour or theme change:** check that all text is readable in BOTH light and dark mode (`tools/contrast_check.py`) before pushing.

## Deliveries (26 Nov 2026)
- **Any delivery found anywhere goes on the calendar.** Whenever an order is scanned from any store (Amazon, Nykaa, email, anything new) and it is not delivered yet, save its expected date as `eta` (YYYY-MM-DD) and `status` on the order in My orders (`shop.stores.<store>.orders[]`). `allDeliveries()` in index.html merges these with the email deliveries for the Personal calendar's "On the way" list and the "📦 Arriving today" reminder; it skips duplicates (same store + same date). Once an order is delivered, set `delivered` so it drops off.
- **"Did it arrive?" (v6.07, 27 Nov 2026):** on or after a parcel's expected day the app asks her (Today card, top of Personal calendar, chip on Academic calendar, dot on the Calendar tab, count in the side menu). Arrived → `state.delSt[key] = 'y|date'` and it leaves every list; Not yet → asks again tomorrow. Keys come from `delKey()` (store + date + item). Switch: `settings.delAskOn`.
- **Amazon:** scan the Amazon.in website in her Chrome (Claude in Chrome), never Gmail. The account is Jesal's (shared); "her orders" are those shipped/delivered to Apoorva Krishna. Lock them with `node tools/lock.mjs lock <plain.json> orders-amazon` (`shop.stores.amazon`), keeping every order from this year.

## Privacy
- Never commit patient names, hospital numbers (UHID) or anything identifying in plain text.
- Private data goes only through `tools/lock.mjs` into `data/private/*.enc.json`. Unlocked private files must never be committed.

## Keeping it tidy
- Run `node tools/tidy.mjs` after data updates. Its rules: OT lists and NBA games kept 5 days; painting and fact of the day 15 days; Academics › Articles 7 days.
- Never remove SLCM records or any academic data (bites, topics, schedule).
- NBA and Dota 2 feeds update only when she pulls down to refresh — no scheduled background runs. Dota 2: tier 1 matches and patch updates only.

## Thesis tracker (Academics › Thesis, v5.85)
- Thesis: intrathecal fentanyl vs buprenorphine as adjuvant to 0.5% levobupivacaine heavy, spinal anaesthesia, elderly TURP. One of the most important things for her MD exams.
- She sends a **"urology list"** in chat. It is separate from the OT list: never put it into `data/ot.json`, never confuse the two.
- From the urology list take **only cases with TURP** in the procedure (also "transurethral resection of prostate"). **Not TURBT**, not bladder tumour. **Only pure TURP: never combined procedures like TURP + hemorrhoidectomy** (25 Nov 2026). **Never add KHSB ward cases** (ward column KHSB… / KHS…; 25 Nov 2026). Keep every detail of each case and its date.
- Add them with `node tools/thesis.mjs add <plain.json>` (plain file outside the repo; the tool writes public rows to `data/thesis.json` and locks name · age sex · UHID into `data/private/thesis-<date>.enc.json`). A date already there needs `--replace`.
- Recruited / Not recruited, then (for recruited cases only) Done / Not done in OT, are her own choices in the app (`state.thesisRec` 'y'/'n'; `state.thesisDone` date = done, 'no' = not done, '' = not marked), synced between devices. Never set them for her. Recruited cases are sometimes not done in OT, so both options stay.
- Random sequence: private file `thesis-seq` (70 numbers = rows 2–36 of her random_sequence.xlsx read row by row, ending 10, 19; first 34 used before the tracker, so the tracker starts at 27, 66, 13, 63 …). Keep it private (allocation concealment). The app gives each open case the next free number in date order; a number is used up only when the case is recruited AND done (`state.thesisNo` locks it). Recruited but not done in OT: the case comes off the list and its number passes to the next patient. Not recruited: no number, the case stays on the list greyed out with all its details. Never hand-assign numbers in data files. **Groups (v6.45, 2 Dec 2026):** `thGrp(n)` = position of n in `thesisSeq.numbers` (even = Column 1 = Group 1, odd = Column 2 = Group 2); shown in the table's Group column, next to "Next number" and in the Excel export. Test: `tools/checks/thesis_group_test.py`.
- Reasons (`state.thesisWhy`, keys `<id>~r` / `<id>~o`) feed the CONSORT counts card; Export list for Excel writes a CSV on her phone (names stay on device). Today shows a reminder for unmarked thesis cases today/tomorrow (`settings.thesisToday`).
- **Review of literature** (`data/thesis-rol.json`, second tab of Thesis): only articles verified on PubMed; findings paraphrased from abstracts; Vancouver `cite`, `title`, `doi`, `pmid`, `theme`, `use`, optional `drive` link to her Drive "Thesis Work" folder. Add new papers here when she asks; never remove. `guide` holds the writing steps.
- Thesis data is never pruned.

## Academic content
- Always double-check academic facts against sources before writing them. Never invent an article, DOI or PMID.
- **Bite-size notes** (`data/bites.json`): one note per topic, in her own-words revision style (summary, 3–6 sections, "Points for the exam / viva", pearl, real refs). Asking again updates the same note. A message ending in "BS" means: answer, then save the bite.
- **Articles** (`data/articles.json`): every academic question adds the single most relevant article (BJA Education / major anaesthesia journals preferred, verified on PubMed).
- **Case prep** (`data/caseprep.json`): procedure groups matched to OT list procedure names by `match` regexes; short anaesthetic points, linked bite ids, and 1–2 articles verified on PubMed. When a new kind of case shows up on OT lists often, add a group (verify facts and DOIs first).
- **OT calculators** (`pageCalc` in index.html): formulas and limits are sourced on the page. Never change a dose or formula without checking a primary source and re-running the worked examples.
- **More calculators (v6.16, 29 Nov 2026):** OT calculators has two tabs (`calcV.tab` 'ot' | 'pre'), sharing the patient details. In OT adds LMA size by weight, and folds under More in OT: infusion rates (maths only, no suggested doses; always per min and per hour), PBW ventilation (ARDSNet), major haemorrhage (BSH 2022, Association of Anaesthetists 2025, CRASH-2), TEG/ROTEM guide (BJA Educ 2022), TCI models. Pre-op risk: BMI (WHO + Asian Indian 2009), RCRI (Lee and CCS 2017 figures), ARISCAT (v6.46, 3 Dec 2026: Canet 2010 points, rates from Canet 2010 and PERISCOPE/Mazo 2014; age from patient details; test `tools/checks/ariscat_test.py`), STOP-Bang, DASI/METs, Wilson, COPUR, Child-Pugh, MELD-Na + MELD 3.0, CHA₂DS₂-VA/VASc/CHADS₂, FRAIL, CFS. Ideas came from the KnockoutNotes site, but every formula was written fresh and checked against its original source (nothing copied). Where sources differ, show both with a viva line.
- **ICU & labs tab (v6.17, 29 Nov 2026):** third tab `calcV.tab === 'icu'`. Shared bedside vitals (`v_*`) feed NEWS2 (RCP 2017), MEWS (Subbe 2001), qSOFA (Sepsis-3; SSC 2021 caveat), CURB-65 (Lim 2003), RTS (Champion 1989), Wells/PESI/sPESI. Blood gas uses `abgRead()` (one owner with the ABG flashcards). Burns shows ABA 2 and Parkland 4 mL/kg/%TBSA; calcium shows usual 0.8 form and Payne's original; sodium shows Katz 1.6 and Hillier 2.4; Cockcroft–Gault shows actual, ideal and adjusted weight.
- **ECG & ABG flashcards** (v5.79): one ECG + one ABG a day on Today and in Academics. ECG cases live in `data/ecg.json` (vignette, drawn strip settings in `leads`, findings, management, pearl, `src`); check every fact against the named source before adding, never remove cases. ABGs are generated from `ABG_SC` in index.html and explained by `abgRead()`; after changing either, run `node tools/flash_test.mjs`.
- **ECG pictures (v6.06, 27 Nov 2026):** every ECG card has three views: drawn 12-lead (`ecg12SVG`, settings in the case's `twelve`: `pat` lbbb/rbbb/vent/wpw/lafb/lvh/rvh, `all`, or per-lead changes; all leads come from the same beats), the short strip, and a real tracing (`img`: {file, by, what}) from Wikimedia Commons. ECG Bite-size notes have `figs` ({case}, {case, strip:true}, {draw:{leads, twelve?}}, {img}) shown in a "See it on an ECG" box. Only use Commons files found by search with a matching description; never invent a file name. Real pictures are kept offline by sw.js (`inemuri-ecg-pics`, URLs end `&ecg=1`). Any new ECG card or ECG bite should get a `twelve` and, if one exists, an `img`/`figs`; check the drawing by eye before pushing.
- **OSCE cards (v6.15, 29 Nov 2026)** (`data/osce.json`): the OSCE test / quiz at the end of each month covers that month's topics. When she asks, add a set (`sets[]`: id YYYY-MM, title, exam date, topics with 5–7 `qa` each and `src`), with every fact checked against a source first. Shown in Academics › Library › OSCE cards, and on Today and Academics › Today in the 3 days before the quiz. Cards seen (`state.osceSeen`) fill a ring and sync. Switch: `settings.osceOn`. Never remove sets. Scheduled task "Inemuri: OSCE cards before each month's quiz" (9:17 PM, only on the day 5 days before the month's last day; fires 23rd–26th and checks) adds the set before each OSCE in schedule.json and puts a PDF in Drive › Inemuri OSCE.
- **sw.js must never be empty**: check `wc -c sw.js` before committing (the 28 Nov pen-flip commit emptied it by mistake; restored in v6.15).
- **Academic schedule** (`data/schedule.json`): whenever sessions are added, every session that has a topic gets a `read` list of 1–3 verified articles (BJA Education preferred). Skip sessions with no topic (Clancon, OSCE, open journal club). See the `rule` field in that file.

## Study timer (v6.07)
- Sessions can be paused and resumed: `state.active.pausedAt` / `pausedMs`; `activeMins()` leaves out paused time. A paused timer never auto-opens the Finish sheet.
- **Website sessions (v6.08, 27 Nov 2026):** a topic's `link` can be GoodNotes or any website. `siteName(link)` names it (GoodNotes for goodnotes:// or goodnotes.com; otherwise `SITE_NAMES` or the domain). Never label a web session "GoodNotes". Log entries save `src` (the site name). A link pasted into "Something else" in Log a session becomes a topic named after the site under subject "Websites".

## Added 26 Nov 2026 (v5.97–6.05)
- **Drug doses by weight** (`DOSE_TBL` / `DOSE_SRC` in index.html, OT calculators): every number is from its listed source (SmPC/FDA label, RCUK, AAGBI, MHAUS, BJA Educ). Never change a dose, max or concentration without re-checking the source and re-running a 70 kg adult, 120 kg obese, 20 kg child and 8 kg infant.
- **Verified-only data files** (each has a `rule` field): `data/history.json` (anaesthesia history on this day), `data/stations.json` (table viva of the day), `data/heroes.json` (Marvel & DC dates), `data/examplan.json` (Road to MD; exam 20 Dec 2027, thesis submission 18 Jun 2027; phases are a suggested plan she can change). Never add an entry without a source.
- Her NBA team is the **Philadelphia 76ers**: schedule fetched from ESPN on pull-to-refresh only.
- Weekly scheduled task "Inemuri: weekly Drive backup" uploads the encrypted sync + data/private files to Drive › Inemuri backups (keeps 8).
- Fudge is **male** ("he").

## Tidier Academics and Calendar (v6.09, 27 Nov 2026)
- Academics has three tabs (`acadTab`, saved in localStorage): **Today** (timer, Ready to revise, ECG/ABG of the day, table viva, Log a session), **Library** (search, Subjects, Bite-size, Textbooks, Topics & PDFs, Articles, ECG & ABG), **Progress** (Last 7 days, Road to MD, Exam map, Viva stories, Portfolio).
- Library/Progress sections are one-row folds (`afold(key, title, html, meta)`; open state saved in `studydesk.afold`). New Academics sections go in a fold on the right tab, not stacked on the page. Link straight to one with `data-act="goto" data-tab="study" data-at="library:bites"`.
- Personal calendar is one "Coming up" list with filter chips (`pcFilter`): next 2 weeks first, the rest under More; Travel & packing, All birthdays and All festivals sit in folds below. Academic calendar's "All of <month>" is a fold.

## Money (v6.10, 27 Nov 2026)
- Side menu › Life › Money (`pageMoney`). Data is the locked private file `money` (`state.private.money`): `cards[]` (bank, last 4 digits only, total, min, bill, due, optional `paid` date / `notPaid`), `bills[]` (Airtel Wi-Fi), `months` (card bills + Wi-Fi by bill month), `invest.months` (Coin SIP allotments only; Motilal/KFintech confirmations duplicate Coin, never add both), `spend.cats` (purchase emails by kind; mostly inside card bills, so never add them on top).
- Two locked files, merged on the phone (different keys, so order doesn't matter): `money` = invest, spend, notes (refreshed only when she asks); `money-live` = updated, year, cards, bills, months (rebuilt every other day by the scheduled task "Inemuri: Money refresh", change-checked with data/private/money-live.hash).
- Sources: CRED emails (bills, "bill is due", "payment successful", including the Promotions tab), Airtel ebill, Coin allotment reports, order/Razorpay/Apple/Google receipts. Never invent a figure; never store full card or account numbers.
- She also pays outside CRED: with `settings.moneyAssume` (default on) a bill counts as paid once its due date passes, unless she says it wasn't (`notPaid`).
- Top bar: wallet icon (`#nb-money`) next to search opens Money from any page; an amber dot shows when a bill is unpaid and due within 3 days (27 Nov 2026).
- Which card? (v6.11): each card in money-live has `kind` (millennia = HDFC Millennia Visa ••7396, upi-rupay = HDFC UPI RuPay ••0264, coral = ICICI Coral ••7006). `CARD_GUIDE` (rates, perks, bank links) and `CARD_PICKS` (place → best card, by real value: Millennia point ₹1, RuPay ₹0.25, ICICI ≈₹0.25) live in index.html; app search shows a "Which card?" group. Since v6.13 there is no separate Which card section: each card's back shows the bill and `CARD_GUIDE[kind].use` (4 short lines); a card with a kind opens taller (336 px). Investments and Bought this year are one-line folds (`mnFolds`); month detail groups spending by kind in collapsed rows. Keep Money short: she dislikes long scrolling (27 Nov 2026). Re-check the banks' pages before changing any rate; never invent one.
- Month by card cycle (v6.12): tapping a month shows that month's bill (HDFC statement on the 20th = spends 21st → 20th; ICICI on the 15th = 16th → 15th; `mnBillKey`), then "Where it went": `spend.items` ({d, n, a, c = kind, card?}) and `spend.orders` (Swiggy/Instamart order dates, counted not summed) that fall in that cycle. The running cycle shows "so far". Gmail message-id >> 20 = send time in ms, handy for dates when search hides them.
- Look: wallet of flip cards (tap to flip, ring = days left), a ring per bill in the summary, year month grid (tap a month), investments ring (SIP months of 12), donut for where the money went. The app never moves money.

## Fudge page and laptop Today (v6.14, 28 Nov 2026)
- **Fudge page** (`pageFudge`, side menu › Life › Fudge, or tap sleeping Fudge at the foot of the menu): order buttons first ("I ordered dry/wet food today", undo in the toast), then his care, then his collection (3 + More). The Today card, reminder rows and calendar open this page (`cat-open` → `goTab('fudge')`).
- **Older private files on newly paired devices:** files locked before a device was paired (the laptop was paired 25 Nov) don't include it. A device that can open them re-locks a copy for all paired devices into the private sync repo (`relock/<file>`, tied to the original's `created`), and the new device reads that copy (`relockShare` in `privateSync`). `tools/lock.mjs` already locks new files for every paired device.
- **Laptop Today:** two steady columns (`.now-wide`): main jobs left, small glance cards right (`add(html, score, side)`); "More today" opens into the same columns.
- **Pen shelf flip (v6.14):** a pen with `facts` in data/pens.json is a `.pen-flip` button; tapping widens it to 232 px and flips to up to 3 short checked facts (`pen-flip` action). Pens without facts stay plain cards (28 Nov 2026).

## Nerve blocks (v6.18–6.19, 29 Nov 2026)
- Academics › Library › 💉 Nerve blocks (`blocksSection`, `blockSheet`), data in `data/blocks.json`: 44 blocks in 7 groups (upper limb, lower limb, chest wall, abdominal wall, head & neck, neuraxial, paediatric). Each has at a glance, an original ultrasound schematic (`us`, drawn by `blkUsSVG`; Labels / Needle / Spread toggles), a body map of coverage (`cov` expected, `cov2` variable), folds for anatomy, steps, complications, tips, viva pearls, and verified refs. Paediatric cards link to the adult card with `see`.
- Ideas from KnockoutNotes, but every fact was written fresh and checked against NYSORA, BJA Education, ASRA/ESRA or the original paper; no text or ultrasound images copied. Volumes stay general (no drug prescriptions); paediatric doses follow ESRA/ASRA 2018. Never remove a block.
- Case prep groups have `blocks: [ids]` and show "Blocks to consider" in the prep sheet.

## Drugs (v6.20, 29 Nov 2026)
- Academics › Library › 💊 Drugs (`drugsSection`, `drugSheet`, `drugTableSheet`), data in `data/drugs.json` (built from /home/claude/drg_b*.py by build_drugs.py when working in the cloud; edit the JSON directly otherwise). Groups in `cats`; side-by-side tables in `tables` (by cat).
- Each card: class, tag, at a glance (dose, onset, duration, half-life), optional `form`, folds (moa, dose, pk, organ, ind, adv, ci, organx, ix, rev, pearls) and refs. `calc` = the DOSE_TBL name, which shows "Dose for a weight" (OT calculators own weight-based numbers; never copy numbers between them without re-checking).
- Rules: every fact from the drug label (UK SmPC on emc, EMA, FDA) and BJA Education or the original paper, written fresh (KnockoutNotes only for the idea). Infusions always per minute AND per hour. Where sources differ, say both with a viva line. Never remove a drug. Anaesthesia drugs first (her choice); antimicrobials, anti-diabetics and steroids later if she asks. 64 drugs as of v6.26 (incl. inhalational agents table, antiemetics with the 4th vs 5th PONV consensus line, TXA).

## Search (v6.27, 29 Nov 2026)
- App search (`renderSearch`) covers calculators through `CALC_INDEX` ([name, tab, fold key or element id, extra words]); tapping one opens the right tab, opens the fold and scrolls to it (`calcGo`). **Any new calculator must be added to `CALC_INDEX`.**
- Matching ignores filler words and accents/subscripts; if nothing matches exactly it retries forgivingly (one-letter typos, different word endings) and says "Showing close matches".

## Reading mode and Mark as read (v6.28, 29 Nov 2026)
- **Reading mode:** open-book button `#nb-read` in the top bar (`readStart` / `readStopSheet` / `readExit`, page `pageRead`, tab 'read'). This device only (localStorage `studydesk.reading`). `body.reading` hides tab bar, dock, avatar/side menu, wallet, cart, +, banners and festive effects; only reading folds show (bite-size, blocks, drugs, textbooks, PDFs, articles, ECG/ABG, OSCE). New reading material goes in `pageRead` too.
- It times reading as `state.active` with `reading: true` on topic Reading › Reading mode (`readTopic()`), and `read[]` collects what she opens (`rdNote`). Turning it off asks **Pause** (`pauseActive`, the same session resumes next time) or **Done reading** (logged with `src: 'Reading mode'` and a "Read: …" note). A timer already running for another topic is left alone.
- **Mark as read:** `state.readDone['blk:<id>' | 'drg:<id>'] = date` (synced map). Button at the foot of every block and drug card (`rdBtn`); a ✓ shows in the lists. Exam map counts blocks in Regional and drugs in Drugs; tapping the ring lists them read / not read (`emapReadList`).

## Real nerve block pictures (v6.29, 29 Nov 2026)
- From her own copy of Hadzic's Peripheral Nerve Blocks 3e (she sent the PDF). Figures (transducer position + ultrasound, reverse ultrasound anatomy) are **locked privately**: `node tools/lock.mjs lock <plain.json> pic-<block id>` writes `data/private/pics/pic-<id>.enc.json` and keeps it OUT of index.json (too big for phone storage). Plain format: `{app:'study-desk-private', blockPics:{<id>:{src, pics:[{n, cap, w, h, img:data-URL}]}}}`. Never commit the plain files or the PDF; never put these pictures anywhere public.
- `BLK_PICS` in index.html lists which blocks have pictures (30 blocks; paediatric cards borrow their adult card's set via `see`). The block sheet shows "📷 Real pictures" above the schematic (`blkPicBox` / `blkPicFill`, tap to enlarge `bpZoom`); envelopes are cached encrypted in 'inemuri-blk-pics' for offline ("Save all block pictures for offline" in the Nerve blocks fold).
- No pictures in the book for: intercostobrachial, TFP, saphenous at ankle, scalp, neuraxial, penile, caudal. A newly paired device needs the pic files locked again.

## Declutter (v6.30, 29 Nov 2026)
- **Tab bar has two sets** (`TB_PAGES`): OT list · Academics · [Home] · Calendar · Off duty, and Thesis · Calculators · [Home] · To-do · Reminders. Swipe the bar sideways to switch (no dots since v6.42, 2 Dec 2026: she asked to remove them; an invisible `.tb-sw` button stays for VoiceOver); Home stays fixed; the set is remembered (`studydesk.tbpage`) and jumps to the set holding the current tab. Colours untouched (never restyle them).
- **Library** (`libFolds`, shared with reading mode) is grouped under Read / Clinical / Exams; folds that track reading show a small ring: Bite-size (revised), Textbooks (chapters done), Nerve blocks and Drugs (marked read), OSCE (cards seen). New Library folds go into `libFolds` under the right heading.
- **Settings › How things work** is grouped into folds by `HOW_GROUPS` (Daily, Academics, Hospital, Life, App); a new `it('<key>', …)` entry must be added to a group there (otherwise it lands in "Other").

## Faster start and sync (v6.31, 30 Nov 2026)
- Data files, private files and devices.json are fetched with `cache: 'no-cache'` and no `?t=` (GitHub answers "not changed" instead of resending). Don't go back to `no-store` + `?t=`.
- `loadData`: a file whose fingerprint (`studydesk.datah`) is unchanged is not parsed, re-saved or redrawn; check times in `studydesk.dataat`. Re-trims at a new day.
- `privateSync`: locked files fetched side by side; if nothing changed since the last good sync (`studydesk.privsig`) nothing is unlocked or saved. Sync now / pull down always does the full run. Re-lock checks are remembered (`studydesk.relockdone`).
- `deviceSync`: other devices' files fetched side by side; a file whose sha was already merged (`studydesk.syncsha`) is skipped (Sync now always fetches all). The notification schedule fingerprint is kept in `studydesk.pushsig`.
- Coming back to the app within 60 s doesn't re-check GitHub (`fgLast`).
- sw.js: page check waits 1.5 s (was 3 s) before using the saved copy; a GitHub error page never replaces the saved app; Google fonts kept in `inemuri-fonts`.

## More room, steadier timer (v6.32, 30 Nov 2026)
- Saved copies of the data files live in IndexedDB (`inemuri-data`, store `files`, key = file name, value `{at, data}`; `dataSave`, `dataTx`), not localStorage (only ~5 MB, shared with her own data). Old localStorage copies are moved over once and removed. Falls back to localStorage if IndexedDB is missing. First screen waits for them (`bootReady`, max 1.5 s).
- The study timer's minutes tick in place every 20 s (`.t-min`); the page is no longer redrawn every minute.
- Coming back mid-session shows a small "📚 topic · 42 min  Finish" note for 8 s (`stillStudying`) instead of opening the Finish sheet. Switch: `settings.finishPopOn` (Settings › More settings) brings the sheet back.
- Safety net: `tools/check.py` + browser tests in `tools/checks/` (every button at 390 and 1440 px, data loading, sync with a throwaway test key, offline opening). They run on a local copy only.

## Off duty additions (v6.33–6.34, 30 Nov 2026)
- **Ink swatches:** each pen shows its ink as a colour dot with Inked / Empty. She edits inks in the Inks sheet (`inkSheet`, link next to the pen count): name, colour, Inked. Her edits live in `state.penInk[penId]` (synced) and win over `data/pens.json`'s `ink`/`inkHex` (starting values only). Renaming a pen's ink moves the old one to `state.inkLog` (synced) with from/to dates. Her inks are unnamed for now ("Turquoise", "Choco Brown"); if she names them, she can do it in the app or tell Claude.
- **Tattoo ideas** were added in v6.33 and removed in v6.34 at her request (the on-device picture store `inemuri-tattoo` is deleted once). Don't bring it back unless she asks.
- **Dota 2 hero of the day** (`dotaHeroCard`, top of the Dota 2 tab only, never on Today): `data/dotaheroes.json`, 21 heroes, rotates daily. Every field from Valve's official hero data (dota2.com/datafeed/herodata?hero_id=N: attr 0 Str / 1 Agi / 2 Int / 3 Universal; attack 1 melee / 2 ranged; role_levels order Carry, Support, Nuker, Disabler, Jungler, Durable, Escape, Pusher, Initiator); lore and play lines written fresh, never copied. Add heroes the same way. Switch `settings.dotaHeroOn`.
- **Weekend recipe (v6.34)** (`recipeCard`, `recipeSheet`; `data/recipes.json`, 13 simple home recipes, mostly chicken (her choice; 9 chicken, 2 egg, 2 veg, interleaved so chicken comes most weekends)): Saturdays and Sundays only (`isWeekend`), one recipe per weekend (rotates by `wkKey`), in Off duty under the painting and on Today (low score, right column on laptop). The sheet has ingredients, steps, a tip and the other recipes. Tags veg / egg / nonveg. Nutrition notes general, no calorie figures; keep food-safety steps. Switch `settings.recipeOn`. Sheets force a light background with dark text, so new sheet styles use `color: inherit`, never `var(--fg)`.
- `wkKey()` now uses the local date (it used UTC and gave the wrong Saturday between midnight and 5:30 AM).

## Card points (Money, v6.35, 30 Nov 2026)
- She types each card's points herself (`state.cardPts[kind] = {n, d}`, synced). `PTS_RULES` in index.html holds the redemption routes per card kind (millennia / upi-rupay / coral) with ₹ per point, minimums, caps, fees and sources. `ptsBest()` = easiest route minus fees.
- Values checked 30 Nov 2026: Millennia statement ₹1 (min 500, max 3,000/month), SmartBuy/air miles/catalogue ₹0.30; UPI RuPay ₹0.25 on every route; Coral ≈ ₹0.25 (review sites; ICICI shows exact value at checkout) and ₹99 + GST per redemption (ICICI T&C), points valid 3 years. Re-check the banks' pages before changing any value. Switch: `settings.ptsOn`. Test: `tools/checks/points_test.py`.

## Smoother tab bar swipe (v6.36, 30 Nov 2026)
- The two tab-bar sets follow her finger 1:1 (soft resistance past the ends), then glide to the nearer set, or the one she flicked towards (>35% of the width, or a quick flick). `tbSet` slides the existing bar in place (data-p, dots, aria) instead of rebuilding it, so it never jumps. Colours untouched. Test: `tools/checks/tabbar_swipe_test.py`.
- **Slimmer tab bar (v6.43, 2 Dec 2026):** she found it bulky, so tabs are 50 px (icons 22 px, labels 11 px; she asked for a little more height after 46 px), bar padding 4 px, Home 54 px; the bar is 58 px tall. The invisible `.tb-sw` button is `position:absolute!important` (the festive `.tabbar > button` rule made it relative, which added an empty 14 px row). Keep it slim.
- **Full-screen overlays reach past the screen edges (v6.44):** the night tint (`body.night-tint::after`) and `#fest-fx` use `inset:-120px 0`, because on her iPhone a fixed `inset:0` layer stopped short of the bottom and left a dark seam line above the tab bar (2 Dec 2026, seen on a quiet morning).

## Even top bar (v6.37, 30 Nov 2026)
- Top bar is three icons each side with the title (Today / season) dead centre: left = avatar, cart, wallet; right = reading mode, search, +. Columns are `minmax(0,1fr) auto minmax(0,1fr)` so the title stays centred. A new top-bar icon must keep both sides equal. Test: `tools/checks/topbar_even_test.py`.

## Pause habits (v6.38, 30 Nov 2026)
- A habit can be paused (`h.paused` = date) from Edit habits (pause box) and resumed from This month (`hab-pause`) or by unticking. `HABITS()` = active habits only (Today, notifications, month ring, plant); `HABITS_ALL()` includes paused ones (edit sheet, paused list). She paused creatine (no plans to buy it). Test: `tools/checks/habit_pause_test.py`.

## Away posting (v6.39, 1 Dec 2026)
- She is on a **district OBG posting 1–31 Dec 2026** (`data/posting.json`: dates only, no colleagues). While today is inside from → to and `settings.postingOn` is on: OT list and SLCM step aside (`postPaused('ot'|'slcm')`): tab bar shows **Posting** (roster tab) instead of OT list (`TBP()`), side menu hides OT list and SLCM cases, reminders whose title has "SLCM" pause (`REMS()`; never deleted), OT/cases tiles hide on Today. Everything returns by itself after `to`. Never remove SLCM records.
- Duties: `duties[]` (her own days: 1, 4, 7, 10, 13 Dec, then alternate days 16–30 Dec). `dutiesFor()` includes them, so they reach the calendar and notifications; Today shows `postDutyCard()`. If she says a duty date changed, edit `duties` only.
- Posting page (`pagePosting`, via the roster tab): days-left ring, duty days (5 + More), OBG of the day, Posting diary (`state.postDiary`, synced; no patient names), link to the department roster.
- OBG of the day (`obgCard`, switch `settings.obgDayOn`): one bite a day from `focus` ('Obstetric') on Today and Academics › Today. 10 Obstetric bites as of v6.39; add more verified ones when she asks. Test: `tools/checks/posting_test.py`.
- For a future away posting: write a new posting.json (new `id`, dates, pause list, focus) — the code needs no change.

## Duty nights (v6.40, 1 Dec 2026)
- On her duty days (`dutiesFor(day)`: posting duties + roster) the night routine is skipped: night habits (`isNightHab`: from > to) and the evening creatine catch-up leave Today and the 9 PM note; Today shows a small "Duty tonight · night routine skipped" line. That night doesn't count for night habits in the month ring (`monthStats`) or the sunflower (`dayScore`); done anyway = bonus. Striped squares in This month. Helpers `dutyNight(day)`, `habSkip(h, day)`. Switch `settings.dutySkipOn`. Test: `tools/checks/duty_night_test.py`.

## Plant dial (v6.41, 1 Dec 2026)
- From her own picture: the habit plant now grows out of a glass cup (cream, brown and dark soil layers) with coffee-bean leaves in copper tones; still a golden sunflower at 21 good days (`plantSVG`, same stages).
- `plantDial(P, size)` (used by `plantBlock(false)`: Today habit card and This month): plant in the middle, inner ring = morning habits, outer ring = night habits (one piece each, filled when ticked today; striped on duty nights; faint when an every-N habit isn't due), dots round the edge = days of this month (green = good day, today bigger). Tapping a piece ticks the habit (`hab-tick`; the month sheet redraws in place). At 100% of today's habits the cup smiles. She found Apple-style one-ring-per-habit overwhelming, so keep it to two rings. Switch `settings.plantDialOn` (off = plant only). Test: `tools/checks/plant_dial_test.py`.

## Attendance first (v6.47, 5 Dec 2026)
- Hospital attendance is a priority: phone note at **8 AM** ("🏥 Log in your attendance"), a follow-up at 9 AM if not ticked; the Today card shows from 8 AM (`ATT_FROM`) with score 99, so it sits at the top (only a running study timer is above it). Switches unchanged (`nAttend`, `settings.attOn`). Test: `tools/checks/attendance_test.py`.

## Libraries, smart revision, dates, heat maps, storage (v6.48–6.51, 5 Dec 2026)
- Open-source libraries live in `vendor/` (offline; precached by sw.js; list and licences in `vendor/LICENSES.md`). ts-fsrs, chrono and Dexie load as plain `<script>` tags before the app script; d3 + cal-heatmap load only when a heat map is on screen (`hmLoad`). Always use them through `window.X` and keep a fallback if one is missing. Adding a vendor file means adding it to `FILES` in sw.js and bumping `CACHE`.
- **FSRS (v6.48):** `srsNext(rec, g)` (g 1–4 = Again/Hard/Good/Easy) and `srsBtns(act, attrs, rec)` are the one scheduler for `state.biteRev`, `state.flash` (ECG/ABG) and `state.osceRev` (new, synced; key = `osceKey`). Records keep `lvl, n, last, due` for older code; FSRS memory in `r.f`. Day steps only, 90% retention, max 365 days. Old records carry over (last gap → stability). `settings.fsrsOn` false = old fixed gaps. Due OSCE cards: `osceDueList()`, row in `biteRevCard`, review round `osceRevStart`. Each grade adds to `state.revDays[date]` (synced) for the heat map.
- **Dates in Brain dump (v6.49):** `nlParse(text)` → `{title, date, time}` (one-off → `state.events` kind `mine`, "My plans", via `nlAddPlan` with Undo) or `{title, freq, day}` (repeat → `nlRemSheet`, the New reminder sheet filled in). Only clear dates (named day, weekday, tomorrow, "in 2 weeks", "on the 3rd"); "buy …" and groceries are checked first. Switch `settings.nlDateOn`.
- **Heat maps (v6.50):** put `hmHtml(kind)` in a page or sheet; `heatPaint()` runs after `render()` and `openSheet()`. Kinds in `HM_KIND`/`hmData`: study, rev, spend, ig. cal-heatmap works in UTC days, so start dates are at noon. Switch `settings.heatOn`.
- **Her data in IndexedDB too (v6.51):** `save()` still writes localStorage first and also puts the whole state into Dexie (`inemuri-state`, table kv, key 'state', `{at, json}`, debounced 250 ms, flushed on pagehide). If localStorage is full a slim copy (no `private`, marked `slimCopy`) goes there instead and the save still counts. On start `stateReady` takes the newer copy by `state.meta.savedAt`, which also restores data if localStorage is cleared. Test: `tools/checks/srs_dates_heat_test.py`.
