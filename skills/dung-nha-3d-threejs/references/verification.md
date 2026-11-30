# Verification

The order is fixed: build checks → stage in a browser → promote → live in a browser → fixed-point rebuild → public link. Claim nothing to the owner before the live checks pass.

## 1. Build checks (inside the build script; all must print OK)

- Each scene patch: a second run on a copy of its output gives the same bytes (`cmp -s`).
- Each index patch: a second run prints `unchanged` as its last line. After a new block is inserted, every older index patch must also print `unchanged`.
- `node --check` of the main script (done by each index patch before writing).
- Materials patches: a second run on a copy prints `unchanged <path>` and `cmp` is equal. Generated textures have the same md5 on a rerun.
- Every `texture` referenced in `materials.json` exists in the stage, and every material id the chain needs is present (the `need` set).
- `site unchanged during the build`. If live changed while you built, build again.
- Read the printed summaries (`patched … · A-may-giat@T2, …`). An empty summary for a patch you just changed means its config didn't match.

## 2. Stage server (fresh every build)

```bash
python3 -m http.server 88NN --bind 127.0.0.1 --directory "<abs path>/wc5/stage" >/tmp/stage88NN.log 2>&1 &
# … tests …
kill %1        # or the pid; never leave stage servers running
```

- **Use a new port after every build.** The build replaces the stage directory (`rm -rf stage; mv stage.tmp stage`), so a server started before that serves a deleted directory. A new port is also a new origin, so the browser has no cached textures or JSON from the previous stage.
- Always pass `--directory` with an absolute path. Don't `cd` into the stage.
- A bare `http.server` sends no charset. The stage `index.html` is already wrapped with `<meta charset="utf-8">`; if you ever serve an unwrapped source, Vietnamese text will be mojibake locally only.
- Never point QA at the live site before promote. Never restart the live servers for QA.

## 3. Playwright harness

The pattern is `wc5/tools/wc5_qa.cjs` (screenshots plus errors) and `p2611/wallnew_qa.cjs` (state plus pixel probes). Usage: `node <qa>.cjs <base-url> <out-dir> [only-prefix]`.

```js
const { chromium } = require(process.env.PW);              // path to a playwright install
const browser = await chromium.launch({ executablePath: process.env.CHROME,   // chrome-headless-shell
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });   // WebGL in headless
const DESK  = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 };
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true };
// per case: new context (colorScheme light|dark), collect
page.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning') && !/GL Driver Message|GPU stall/.test(m.text())) errs.push(m.text()); });
page.on('pageerror', e => errs.push('pageerror: ' + e.message));
page.on('requestfailed', r => errs.push('requestfailed: ' + r.url()));
page.on('response', r => { if (r.status() >= 400) errs.push('http ' + r.status() + ' ' + r.url()); });
await page.goto(base + 'index.html?debug#' + hash, { waitUntil: 'load' });
await page.waitForFunction(() => document.getElementById('loading').hidden, null, { timeout: 30000 });
if (/vat-lieu/.test(hash)) { await page.waitForFunction(() => window.__hqDebug.info().matReady, null, { timeout: 30000 }); await page.waitForTimeout(2500); }
await page.waitForTimeout(1500);
// record: #vtName + #vtSub, visible warnings, open card text, horizontal scroll (scrollWidth > innerWidth), screenshot
```

**Hash matrix for every change:**

- Every new hash on desktop and phone, in both Kết cấu and Vật liệu (`-vat-lieu`), with one dark-mode sample.
- Plan versions of the change (`#mat-bang-…-t2`).
- Regression set: `''`, `#vat-lieu`, `#mat-bang-t3`, and each feature's old hash (`#wc-moi`, `#wc-a`, `#bep-a`, `#tuong-moi`, `#de-xuat-dien-nuoc`, `#nguoi-di`, `#vat-lieu-pn3-bep`, `#vat-lieu-bep-t1` …).
- Interaction cases where relevant: tap the new object and read the card text; toggle the layer chip off and on; switch modes after opening a view; use the quick-view buttons.

**Pass:**

- 0 errors and 0 warnings in every case;
- no horizontal scroll at 390 px;
- titles and subtitles as intended;
- card text in Vietnamese with decimal commas and "−";
- **your own look at each screenshot of the changed area**: correct position, nothing floating or buried, no z-fighting, no speckled cut.

Screenshots are evidence for you only. Never send them to the owner, and never ship them in `site/`.

## 4. Pixel probes (when colour or visibility is the change)

- Add a `?debug` hook that maps a scene point to screen px and reports what a tap there hits (`__hqWN.probe`).
- Pick points on the faces to test: the centre of each wall `h` piece face, 5 mm out, or the plan cap centre in plans.
- Confirm that the hit id is the expected object, then sample the screenshot pixel and compare it with the expected colour within a tolerance.
- Also check the inverse: switch off → the colour is back to the default.
- For "this should look identical to live" claims (e.g. WC close-ups with a new switch off), compare pixels against a copy of live served on another port: 0 px different.

## 5. Independent review (big or risky changes)

Run a separate reviewer agent with three lenses (as in `wc5/review_3d_log.md`), and log each finding with a verdict:

1. **Fidelity:** model vs config, layout JSON and owner sketch: positions, sizes, which side the back is, heights, counts, quantities.
2. **Browser / owner:** what the owner will see: dark scenes, black mirrors (env map built while clip planes are active), tiles indistinguishable from walls, cut planes slicing handles, jargon or internal codes on cards, wrong floor opened by a combined hash.
3. **Regression / safety:** other hashes, layer off = old layout exactly, cards of neighbouring objects, build and promote steps, upstream regenerators silently wiping the change.

## 6. Promote, then live

- Run the promote script and read every `live <file> <md5>` line. A `MISMATCH` stops everything.
- Re-run the same Playwright matrix (or at least the new hashes plus 3 regression hashes) against live `http://127.0.0.1:8800/`, again with 0 errors.
- Rebuild from live and compare md5s (the fixed point, see patch-chain.md). Promote a second time only for the legitimate one-time difference.
- Check the public link with curl. It returns 401 or the password page without the cookie, and 200 with it. Don't print the cookie or password.
- Write the PROGRESS.md section: owner quote, files, live md5s, backup suffix, checks run with counts ("19 ca, 0 lỗi console"), known limits, and what waits for the owner.

## 7. When the owner says "link không vào được"

1. Is the host awake? Run `pmset -g log | tail` to look for sleep/wake, lid closed, or battery power (`caffeinate -s` only holds on AC power).
2. Are the servers up? `curl -sI 127.0.0.1:8800/` and `127.0.0.1:8801/`.
3. Is the tunnel config still there? Then curl the public URL.

Report what was wrong and what you changed. Before telling the owner it works, open the deep link they used.
