# Patch chain

## Patch kinds

| Kind | Input → output | Example |
|---|---|---|
| Scene patch | `scene.json` + config → `scene.json` | `p2911/appl_scene_patch.py` + `appliances.json` |
| Materials patch | `materials.json` + tex dir + config → both | `p2811/pn3t1_mat_patch.py` + `pn3t1.json` (see materials-library.md) |
| Index patch | `index.html` → `index.html` (one marker block) | `p2911/p2911_patch_index.py`, `walk_patch_index.py` |
| Config generator | live scene (read only) → config JSON (`--write`) + report | `p3011/gen_doors3011.py` → `walls3011.json` |
| Texture generator | → `tex/*.jpg` (deterministic) | `wc5/tools/make_tile_60415.py` |

Every patch follows the same contract:

- Usage: `<patch> <in> <out> [--cfg file]`; the config defaults to the one next to the script.
- Strip first, then apply.
- Check the expected old values and exit non-zero with a reason when they don't match.
- Keep the input's format.
- Write `.tmp` and then `os.replace`.
- Print `patched <path> · <summary>`, or `unchanged <path>` when `in == out` and nothing changed.
- The docstring holds the owner quote, what the patch changes, its position in the chain, and the usage line.

## Scene patch template

```python
#!/usr/bin/env python3
"""Owner dd/mm/2026 HH:MMZ: "<exact quote>" → <what changes>. Config <name>.json. Runs AFTER <x>, BEFORE <y> (<why>).
Strip → patch; refuses if an object is missing or not the expected old box. Usage: <me>.py <in> <out> [--cfg <name>.json]"""
import json, os, sys
KEY, TAG = 'p0112_thing', 'p0112'                       # meta key, flag prefix
ID0, ID1 = 8910, 8999                                    # reserved id range, BELOW every auto-allocated range

def strip(S):
    meta = S.setdefault('meta', {})
    m = meta.pop(KEY, None) or {}                        # popped here, re-assigned at the end → key order = chain order
    S['furniture'] = [o for o in S['furniture'] if not o.get(TAG + '_new')]
    S['views'] = [v for v in S.get('views', []) if v.get('id') not in m.get('views', [])]   # views of the LAST run (cancel-safe)
    for idx, o in sorted(m.get('removed', []), key=lambda t: t[0]):
        S['furniture'].insert(min(idx, len(S['furniture'])), o)
    for o in S['furniture']:
        if TAG + '_b_old' in o:
            o['b'] = o.pop(TAG + '_b_old'); o['info'] = o.pop(TAG + '_info_old', o.get('info'))

def main():
    a = sys.argv[1:]; cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thing.json')
    if '--cfg' in a: i = a.index('--cfg'); cfg = a[i + 1]; a = a[:i] + a[i + 2:]
    src, out = a
    C = json.load(open(cfg, encoding='utf-8')); raw = open(src, encoding='utf-8').read(); S = json.loads(raw)
    strip(S)
    F = {o['id']: o for o in S['furniture']}
    done, removed = [], []
    for it in C['items']:                                # change: check identity AND the expected old box
        o = F.get(it['id'])
        if not o or (o['fl'], o['ref'], o['type']) != (it['fl'], it['ref'], it['type']):
            sys.exit('%s: object %s %s not found – scene changed, check %s' % (TAG, it['id'], it['ref'], cfg))
        if len(o['b']) != 1 or any(abs(x - y) > 1e-6 for x, y in zip(o['b'][0], it['old'])):
            sys.exit('%s: %s box %s is not the expected old box %s' % (TAG, it['ref'], o['b'], it['old']))
        o[TAG + '_b_old'], o[TAG + '_info_old'] = o['b'], o.get('info')
        o['b'] = [list(it['new'])]
        o['info'] = (o.get('info') or o['name']) + ' | %s' % it['note']     # e.g. "01/12 chủ nhà: …"
        done.append(it['ref'])
    for rid in C.get('remove', []):                      # remove: keep the object + its index for the strip
        i = next(i for i, o in enumerate(S['furniture']) if o['id'] == rid)
        removed.append([i, S['furniture'].pop(i)])
    used = {o['id'] for v in S.values() if isinstance(v, list) for o in v if isinstance(o, dict) and isinstance(o.get('id'), int)}
    for n in C.get('add', []):                           # add: fixed ids from the config, checked
        if not ID0 <= n['id'] <= ID1 or n['id'] in used: sys.exit('%s: id %s not free / out of range' % (TAG, n['id']))
        S['furniture'].append(dict(n['obj'], id=n['id'], **{TAG + '_new': True}))
    vids = [v['id'] for v in C.get('views', [])]          # views: replace by id
    S['views'] = [v for v in S.get('views', []) if v.get('id') not in vids] + [dict(v) for v in C.get('views', [])]
    S['meta'][KEY] = {'source': C['source'], 'read_as': C['read_as'], 'generator': '3d/work/p0112/thing_scene_patch.py',
                      'items': done, 'removed': removed, 'views': vids}    # lists only – never from set()
    s = json.dumps(S, ensure_ascii=False, separators=(',', ':')) if '\n' not in raw.strip() else json.dumps(S, ensure_ascii=False, indent=1) + '\n'
    if src == out and s == raw: print('unchanged', out); return
    with open(out + '.tmp', 'w', encoding='utf-8') as f: f.write(s)
    os.replace(out + '.tmp', out)
    print('patched', out, '·', ', '.join(done))

if __name__ == '__main__':
    main()
```

Notes:

- **Strip what the last run did, not what the current config says.** Read it from flags and `meta.<KEY>` (views, removed objects, old values). If the strip used the current config, cancelling a config (empty `items` / `views`) would leave the previous run's views and objects in live. `landing_scene_patch.py` was fixed for exactly this. The template above passes the test: patch, then a second run gives `unchanged`, then an emptied config restores live except for the tombstone meta key.
- **Restore order matters.** Put removed objects back at their recorded index, in ascending order, so the list order is identical after the strip.
- **Edit the record in place.** When a later patch may already have moved an object into its own `meta.<other>.removed`, look there too (`kitchen_scene_patch.find`) and change the record wherever it lives. Never resurrect it.
- **Text edits** use `info.replace(old, new)` pairs from the config plus a regex for `cao X m`. Keep owner-facing numbers with a decimal comma, and refresh `cao X m` from the new box.
- **Format small objects by hand when you can:** `fmt(v) = ('%.2f' % v).replace('.', ',')`.

## Index patch template (one marker block)

```python
MARK, END = '/* ---- THING:', '/* ---- /THING ---- */\n'
BEFORE = ['/* ---- WALK:', '/* ---- P2911:', '/* ---- PN3T1:', '/* ---- WALLNEW:', '/* ---- P2611:']   # newest first
ANCHOR = 'boot();\n})();\n</script>'
NEED = ('function parseHash(', 'function updateTitles(', 'function wc5SetView(', 'function furnEntry(')
JS = r"""/* ---- THING: 01/12 <owner quote short> · hash #thing-… · khối riêng, chỉ bọc hàm cũ (parseHash, updateTitles) ---- */
{ const baseH = parseHash; parseHash = () => {
    baseH();
    const h = decodeURIComponent((location.hash || '').slice(1)).toLowerCase(), m = h.match(/(?:^|-)thing-(a|b)(?=$|-)/);
    if (m && wc5SetView('thing-' + m[1])) auto = false;
  };
  const baseG = GEN.wardrobe; GEN.wardrobe = g => g.o && g.o.thing ? myWardrobe(g) : baseG(g);
}
/* ---- /THING ---- */
"""
def strip(H):
    i = H.find(MARK)
    if i < 0: return H
    j = H.find(END, i)
    if j < 0: sys.exit('THING end marker missing')
    return H[:i] + H[j + len(END):]
# main: raw → H = strip(raw) → every NEED in H, else sys.exit('anchor %r not found – viewer version not supported')
#       pos = first BEFORE marker found, else ANCHOR (must occur exactly once) → out = H[:pos] + JS + H[pos:]
#       out == raw → print('unchanged'); else node --check the main <script> body (temp file) → .tmp + os.replace → print('patched', path)
```

- **Insert the new block before the newest existing block, and add its marker to the front of every later patch's `BEFORE` list.** Blocks therefore sit newest-first above the oldest, and none of them lands inside the range another block strips.
- **Never write a block without an END marker.** The old P2611 block has none: it owns everything from its marker to `boot()`. That is why every block since then goes in front of it.
- **The other style, exact-text replacements** (`wc5_patch_index.py`): a list of `(name, anchor, replacement)`. An entry is `already` if its replacement is present, it fails if the anchor count ≠ 1, and the script prints `unchanged` when all entries are `already`. Use it only when wrapping is impossible, and never touch the text another patch matches.
- **Variables inside the IIFE are reachable from a block** (`state`, `DATA`, `GEN`, `KC_PART`, `PART_FB`, `PART_VI`, `auto`, `$`). Function declarations can be reassigned, which is what makes wrapping possible.

## Hooking a patch into the build script

```bash
# 01/12 owner: <quote> (p0112/thing.json) – after <x> because <reason>
python3 "$P01/thing_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -1
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P01/thing_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "thing scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"; echo "thing scene patch idempotent"
# index block: run it, then EVERY index patch must still print "unchanged"
python3 "$P01/thing_patch_index.py" "$TMP/index.html" | tail -1
for p in "$P01/thing_patch_index.py" "$P29/walk_patch_index.py" "$P29/p2911_patch_index.py" … ; do
  python3 "$p" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "$(basename "$p") NOT idempotent after THING"; exit 1; }
done
```

- Back up the build and promote scripts first (`wc5_build.before-<tag>.sh`).
- Update the header comment of the build script. It is the only written list of the chain.
- If the patch adds textures, add them to `TEX` in promote and to `need` and the texture printout in the build.

## Chain order in the worked example (`wc5_build.sh`)

1. Copy the live `index.html`, `scene.json`, `mat/materials.json` and `mat/tex/*.jpg` → `stage.tmp`. Record `SOURCE_MD5` from **before** the copy.
2. Textures and materials: `make_tile_60415` → `mat_terrazzo_patch` → `p2611_mat_patch`.
3. `wc5_scene_patch` (allocates ids from `max(id)+1`) + `wc5_patch_index` (exact-text style), with an idempotency check.
4. `p2911/kitchen_scene_patch`: BEFORE p2611, because the hoods and the upper-cabinet cuts are derived from the hobs and cabinets.
5. `p2611_scene_patch` (fixed ids from 9001) + `p2611_patch_index`.
6. `wallold2711_scene_patch` (walls the owner circled as existing) → `p3011/walls3011_scene_patch` (door standard 920/710, walls not built).
7. `wallnew_patch_index` (block WALLNEW, before P2611).
8. PN3 than tre: `pn3t1_mat_patch` / `pn3t1_scene_patch` / `pn3t1_patch_index` (block before WALLNEW).
9. `appl_scene_patch` → `landing_scene_patch` (cancelled, strips only) → `t1_dining_scene_patch` (last scene patch).
10. `p2911_patch_index` (block before PN3T1) → `walk_patch_index` (block before P2911). Every index patch re-checked as `unchanged` after each insert.
11. Materials idempotency (every mat patch prints `unchanged` on a copy, `cmp`), deterministic textures (md5), and every referenced texture and required id present.
12. Write `SOURCE_MD5`; replace the stage (`rm -rf stage; mv stage.tmp stage`); print the stage md5s. Warn if live changed during the build.

## Promote (`wc5_promote.sh`)

It refuses if:

- `SOURCE_MD5` is missing or has the wrong line count
- a stage file or texture is missing
- the live md5 ≠ `SOURCE_MD5`

Then:

1. Back up live to `backup/site_{scene,index,materials}.before-wc5[.N].*`, using one shared suffix N and never overwriting.
2. Copy the textures, then `materials.json`, then `index.html`, then `scene.json`, each as `.tmp` + `mv`. The index goes before the scene because a new index with the old scene renders like the old site.
3. Check the md5 of every file against the stage.
4. Apply the materials patches to the source library `web3d/mat/` (with its own backup) so `build_site.py` keeps them.

Test overrides: `WC5_STAGE`, `WC5_SITE`, `WC5_SRC_MAT`, `WC5_BK`. Never restart servers.

## Fixed point

After promote, run the build again. The `stage:` md5s must equal the `site:` md5s.

If they differ:

- a patch is not stable: meta key not popped, `set()` order, float formatting, a timestamp written on every run; or
- an object changed storage place once (e.g. a cabinet no longer cut moves from `meta.p2611.removed` back to `furniture`). That is legitimate: promote that stage too, then rebuild. It must now be equal.

Record the live md5s (scene, index, materials) and the backup suffix in PROGRESS.md.

## Cancel, supersede, roll back

- **Cancel** (the owner withdraws a change): set the config's `items` and `views` to `[]`, and keep the old content in the config under `cancelled_<HHMM>` with the owner quote. Keep the patch in the chain, because running it strips the old effect. Example: `p2911/landings.json`.
- **Supersede** (the owner changes their mind): edit the config and keep the old block under `superseded_<HHMM>` / `before_<ddmm>`. Back up the file first as `name.before-<HHMM>.json`, where HHMM is the UTC time of the owner message that caused the edit.
- **Roll back the site:** copy the `backup/site_*.before-wc5.N.*` files back with `.tmp` + `mv`. Then revert the configs, otherwise the next build reintroduces the change.

## Config generators

When the config itself needs geometry work (re-splitting walls for 18 doors, checking leaf sweeps against furniture), write a generator. Pattern: `p3011/gen_doors3011.py`.

- It reads the live scene read-only and strips its own patch in memory (imports `strip` and `patch` from the scene patch), so it sees exactly what the chain hands to that patch.
- It computes the config entries, applies them in memory with the real `patch()`, and checks clearances. Examples: jambs ≥ 100 mm from wall ends and columns; leaf sweeps of 0–90° clear of walls, furniture, other leaves and M&E points.
- By default it only reports; `--write` rewrites the config. The patch still runs from the config file, which stays reviewable and diffable.

## 2D drawings from the same data

Drawings for the builders (`ban_ve_2d/alc_thi_cong_3011/`) read the live `scene.json` read-only: `alc_walls_3011.py` (+ a post-step `_ban2.py`) → `alc_walls_3011.json` → `ve_alc_T1_T2.py` → PDF, PNG and DXF. Keep old versions in `v1/`, `v2/` and so on.

- When an owner decision changes geometry, change the 3D patch config and the drawing data in the same turn, and check they agree (Hòa Quý: "khớp bản vẽ ALC T2 bản 7 (0 mm)").
- If only one side is updated, say which one in the report and in PROGRESS ("3D chưa bỏ T1-N04").
- Ask the owner for the drawing scope (floors, panel split, pipe holes, dimension rules) before a long run. On 30/11 the scope changed 4 times in 40 minutes.
- Quantities (khối lượng) and quotes (báo giá) that depend on the model are downstream. List them as "CHƯA sửa" until they are redone.
