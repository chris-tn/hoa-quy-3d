---
name: dung-nha-3d-threejs
description: 'Use when building, changing, checking or deploying a web 3D model of a real house renovation (single-file three.js viewer + scene.json + materials.json + patch scripts) from an owner''s chat requests - e.g. "dựng nhà 3D", "site 3D", "đưa 3d đi", "bố trí ... trên 3D", "đổi màu / gạch / vật liệu trên 3D", "thêm góc nhìn / link #...", "link 3D không vào được", "build / promote the 3D site", "add a viewer patch".'
---

# Dựng nhà 3D bằng three.js

## Overview

A real house is shown to its owner (chủ nhà) as one web page:

- `index.html`: a single-file three.js viewer, no bundler. It has "Kết cấu" and "Vật liệu" modes, plans and elevations, and cuts.
- `scene.json`: every wall, door, slab, steel member, room, furniture item and M&E point, stored as plain geometry in drawing coordinates.
- `mat/materials.json` + `mat/tex/`: the finish library used by "Vật liệu".

The owner asks for changes in short Vietnamese chat messages. Each change becomes a config JSON that holds the owner's words, plus an idempotent patch script. The patches are chained in one build script. The build rebuilds a stage from the live site, the stage is checked in a browser, and then it is promoted to live.

**Core principle:** the live site is the base, and the patch chain is a fixed point. Every patch removes the effect of its previous run before it applies again. So rebuilding from live with unchanged configs gives back live byte for byte (same md5). These all break that guarantee without any visible sign:

- a patch that is not idempotent
- JSON key order that changes between runs
- viewer code edited in place

When the guarantee breaks, every later owner request builds on a corrupted base.

**Violating the letter of these rules is violating their spirit.**

## When to use

- The owner wants to see or change something in 3D: layout, furniture, appliances, tiles, colours, doors, new or old walls, camera views or links, walk mode.
- You are setting up a 3D site for a new house from 2D plans.
- You are deploying or promoting a stage, checking what is live, or the owner says the link is broken.
- Not for: Blender renders (a separate pipeline), or structural and material decisions. Check the load on the existing foundation and columns before you advise on materials, and never decide for the owner.

## Architecture (one screen)

```
2D data (owner plans → JSON) ─ build_scene.py ─► base scene.json ─ build_site.py ─► site/[variant]/   (base; rarely rebuilt)
upstream regenerators (e.g. MEP integrate) ─► replace site/ files  ⇒ WIPE later patches → rerun the chain after them
live site/{index.html, scene.json, mat/} ─► build.sh: copy → stage.tmp → patch, patch, … (each checked idempotent) → stage/ + SOURCE_MD5
stage ─► new http.server port + Playwright ─► promote.sh (refuse if live changed · backup .N · tex → mat → index → scene · md5 check)
live ─► Playwright again ─► rebuild from live = same md5 (fixed point) ─► owner gets a link with #hash
```

Worked example: the Hòa Quý house (T1 is the owner's home; T2 and T3 hold 5 rental flats A, B, D, E, G; steel roof; ALC walls).

- Live site: `3d/work/web3d/site/`
- Build chain: `3d/work/wc5/tools/wc5_build.sh` + `wc5_promote.sh`
- Patches: `3d/work/p2611/`, `p2811/`, `p2911/`, `p3011/`, `wc5/tools/`
- History: `3d/work/web3d/PROGRESS.md`

## Core workflow

1. **Read the request** (references/owner-workflow.md). Copy the exact text, its UTC time and the photo id.
   - If a short phrase gives a position, read it against the image you are discussing.
   - If it is still ambiguous, ask one question with a quick sketch, or ask the owner to circle the spot.
   - Fixtures, tiles, colours and furniture go straight to 3D.
   - If the owner flips back and forth, wait for the final word.
2. **Find the objects** in the live `scene.json` by `ref`, `room`, `fl` and `id`. Never find them by list index. Write down their current boxes: these become the "expected old" values.
3. **Write or extend a config JSON** next to its patch. It holds:
   - `source`: the owner's quote and UTC time
   - `read_as`: your interpretation
   - `items`, each with `old` + `new`
   - `views`
   - the superseded versions, kept under keys like `before_2911` or `cancelled_1147`

   Back up the config first as `name.before-<HHMM of the owner message>.json`.
4. **Write or extend the patch** (references/patch-chain.md). It can be a scene patch, a materials patch, an index block, or a mix. Every patch:
   - strips its previous run first
   - checks the expected old values
   - writes `.tmp` then `os.replace`
   - prints `patched …` or `unchanged`
5. **Hook it into the build script** at the place its dependencies require, with its own second-run check. Back up the build script as `.before-<tag>.sh`.
6. **Build to the stage.** Every idempotency line must pass. Read every warning (for example "site changed during the build").
7. **Verify on the stage** (references/verification.md):
   - start a new static server on a new port
   - run Playwright on desktop 1440×900 and phone 390×844
   - check the new hashes plus the regression hashes
   - require 0 console errors and 0 warnings
   - look at the screenshots of the changed area yourself
8. **Promote, then check live, then rebuild from live and compare md5.** If the md5 is the same, you have a fixed point. If it differs once because an object changed storage place, build and promote again; after that it must be stable.
9. **Report to the owner.** Send the link with its hash plus 2–5 Vietnamese lines covering:
   - what changed
   - what you chose yourself
   - what waits for the owner
   - what downstream is NOT updated yet (quantities, 2D drawings, quotes)

   Send no screenshots. Then add a PROGRESS.md section and update the memory note.

For a job longer than about 15 minutes, start a background `sleep 900` timer and send a short status update each time it fires.

## Hard rules (learned the hard way)

### Patches
- **Strip first, then apply.**
  - Added objects carry `<tag>_new: true` and are dropped on strip.
  - Changed objects keep their originals (`<tag>_b_old`, `<field>_before_<ddmm>`, or `meta.<KEY>.items[].b_old`).
  - Removed objects are kept as `[index, object]` in `meta.<KEY>.removed` and put back at that index on strip.
- **A second run on its own output must change nothing.** For a scene patch, check with `cmp -s`. For an index patch, the last line must be `unchanged`. The build script checks this for every patch. After it inserts a new index block, it re-runs every older index patch, and each must still say `unchanged`.
- **Check the expected old values** (box, `id`+`ref`+`fl`, polygon). If something upstream changed, stop with `sys.exit('… scene changed, check <cfg>')`. Never guess.
- **To cancel a change, empty its config items and keep the patch in the chain.** The empty run still strips the old effect. Keep the old version in the config under `cancelled_<HHMM>`. If you only delete a patch from the chain, its objects stay in live forever.
- **Each patch's meta key is popped during strip and assigned again at the end.** That makes dict order depend only on chain order. Without it, a patch in the middle of the chain changes the md5 on rebuild.
- **Never build JSON-bound dicts or lists from a `set()`.** String hashing changes per process, so the order changes. Use ordered lists, or `sorted()`.
- **Keep the input's format.** Write compact if the input is compact (`separators=(',', ':')`), otherwise `indent=1`. Always use `ensure_ascii=False`.
- **Give new object ids a fixed range per patch, below the auto-allocated range.** In Hòa Quý, the WC5 patch numbers from `max(id)+1` and p2611 uses fixed ids from 9001, so new ids go in 8901–8999. Check for collisions. Never allocate `max+1` in a new patch.
- **Generated textures must be deterministic:** use a fixed seed, and write the file only if its bytes changed.
- **Mind dependencies inside the chain.** A patch that moves inputs must run before the patch that derives from them. In Hòa Quý, the kitchen patch moves hobs and must run before the range-hood patch, which places hoods from the hob positions.

### Viewer (index.html)
- **Never edit viewer code in place.** Each feature is one block between `/* ---- NAME: … ---- */` and `/* ---- /NAME ---- */`. Insert it before the newest existing block, which you find from a `BEFORE` marker list, falling back to the final `boot();\n})();\n</script>`. One old block (P2611) owns everything from its marker to `boot()`, so anything put after it gets eaten when that patch strips.
- **Inside the block, only wrap.** For example, `const base = parseHash; parseHash = () => { base(); … };`, or `const b = GEN.x; GEN.x = g => cond(g) ? mine(g) : b(g);`. Other patches find their place by exact text; editing that text breaks them.
- **The patch must check every anchor it relies on** (a `NEED` list) and exit with "viewer version not supported" if one is missing. Run `node --check` on the main script before writing.
- **Coordinates:** scene and configs use drawing coordinates (x, y, z up). three.js uses `V(x,y,z) = [x, z, −y]`. Views, boxes and debug `look()` all take scene coordinates.
- **Never put a clip or cut plane exactly on a common height or face.** Walk mode cuts at 2,43, not 2,40, because wall and window tops at 2,40 and 6,00 speckle. Move section planes off door handles, and check the pixels.
- **Match hash words as whole words**, e.g. `/(?:^|-)bep-(a|b|d)(?=$|-)/`. They combine with `vat-lieu`, a floor suffix (`-t2`) and `mat-bang-`.
- **Debug and QA hooks load only with `?debug` in the URL** (`window.__hqDebug`, `__hqWN`).

### Build and deploy
- **Only the promote script writes to live.** The build reads live and writes only the stage. Promote refuses if live md5 ≠ `stage/SOURCE_MD5`.
- **Promote order:** textures → materials.json → index.html → scene.json. A new index with the old scene must still render as before. Each file is copied to `.tmp` and then `mv`'d, and its md5 is checked against the stage. Backups are `.before-X[.N]` and are never overwritten. Promote never restarts the servers.
- **Upstream regenerators wipe the patches.** In Hòa Quý that is `dx_integrate.py`, which rebuilds the M&E layers. Always rerun build + promote right after one; make such regenerators print a warning.
- **Never promote without all three:** every idempotency line passing, Playwright on the stage with 0 errors, and your own look at the changed area.

### Owner
- **Follow the owner's sketch or photo.** Don't take short phrases literally (on 07/11, ten wrong options came from that). The owner's dimensions are fixed: report a conflict (e.g. "thiếu 140 mm") instead of changing them.
- **Never invent decisions.**
  - A choice made under delegation goes in `info` and in the report, e.g. "em tự chọn – chủ nhà có thể đổi".
  - An open question is marked `CHỜ chủ nhà`.
  - A short "có" in answer to your question is not approval of a wider scope.
- **Record the owner's words with UTC time** in the config `source`, the patch's meta key and the object `info` (`… | 29/11 chủ nhà: …`).
- **Send links with a hash, not screenshots.** Owner-facing text uses Vietnamese, decimal commas, a real minus "−", and no internal codes.

## Red flags: stop and redo

| Thought | Reality |
|---|---|
| "Quick fix straight in site/index.html" | Nothing records it, the next index patch may lose its anchor, and the edit outlives its reason. Write a block. |
| "The second-run check is overkill for this tiny patch" | A patch that is not idempotent doubles itself on the next owner request. |
| "I'll just delete the old patch from the chain" | Its effect stays in live forever. Empty the config and keep the patch. |
| "md5 differs after the rebuild, but the page looks right" | Find the cause (key order, set(), a key that moved) before promoting anything else. |
| "I'll pick the next free id after the max" | That shifts every id another patch allocates. Use a fixed reserved range. |
| "The stage server from the last build is still up, I'll reuse it" | The stage directory was replaced. Start a new server on a new port. |
| "A few console warnings, fine" | The target is 0 errors and 0 warnings (only GPU driver noise is filtered). |
| "The owner said 'có', so I'll extend it to the landings too" | Describe the scope with a link before calling it done; the owner cancelled exactly this on 29/11. |
| "I'll send a screenshot so the owner sees it faster" | The owner said links only ("ko cần chụp ảnh!"). |
| "Owner hasn't answered; I'll pick the obvious option silently" | Either wait, or pick it and say so in `info` and the report. |

## Quick reference (worked example, run from `3d/work`)

```
bash wc5/tools/wc5_build.sh                       # stage = live + every patch; prints site md5 and stage md5
python3 -m http.server 88NN --bind 127.0.0.1 --directory "$PWD/wc5/stage" &   # NEW port after every build; kill after
node wc5/tools/wc5_qa.cjs http://127.0.0.1:88NN/ <out-dir>   # or a focused Playwright script; 0 errors
bash wc5/tools/wc5_promote.sh                     # refuses if live changed; backup .N; tex→mat→index→scene; md5 verify
bash wc5/tools/wc5_build.sh                       # fixed point: "stage:" md5 == "site:" md5
```

- Live for agents: `http://127.0.0.1:8800/`.
- The public link goes through a one-field password page behind a tunnel. Never write the password into files, skills or logs.

## References

- `references/architecture.md`: components, data flow, file layout, variants, serving, starting a new house
- `references/scene-schema.md`: scene.json lists and fields, views, bookkeeping fields, query snippets
- `references/materials-library.md`: materials.json, mapping lookup order, adding a finish
- `references/patch-chain.md`: scene, materials and index patch templates; chain order; promote; config generators; 2D from the same data
- `references/viewer-hooks.md`: map of the viewer (state, `V()`, `GEN`, buckets, modes, views, hashes, clip, titles, walk mode)
- `references/verification.md`: build checks, stage server, Playwright harness, pixel probes, review lenses, live and fixed-point checks
- `references/owner-workflow.md`: reading requests, asking vs building, recording decisions, reporting, status updates, link problems
