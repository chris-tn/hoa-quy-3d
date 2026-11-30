# Viewer map (index.html) and extension hooks

The viewer is one non-module `<script>` holding a single IIFE. Its sections appear in this order: formatting → constants → state → vector helpers → buckets → geometry emitters → walls/steel/M&E → furniture (`prepFurniture`, `furnPrims`, `GEN`) → WC5 blocks → materials (Kết cấu) → `build()` → doors → "Vật liệu" (`loadMatLib`, `buildVL`, `setMode`) → grid, labels, legend → clip, camera, fit → pick, cards (`showInfo`) → UI (`bindUI`) → WC5 views → `parseHash` → `boot()` → the extension blocks (WALK, P2911, PN3T1, WALLNEW, P2611) → the final `boot();`.

Search by function name. Line numbers move with every patch.

## Core globals

| Name | What |
|---|---|
| `V(x, y, z) => [x, z, -y]` | Scene (drawing) coordinates → three.js. Everything in data is in scene coordinates. |
| `state` | `{floor: 'all'\|'T1'..'MAI', view: '3d'\|'plan'\|'front'\|'rear', layers: {id: bool}, cut: {mode: 'none'\|'long'\|'cross', long, cross, flip}, roofX, panels, doors, shadow, mepX, mode: 'kc'\|'vl', wcView}` |
| `DATA` | The loaded scene. `OBJ` maps id → `{o, cat}` (for pick and cards). `roomByRef` maps ref → room. |
| `FURN` | Map id → `{o, type, bb, fz, zr, room, flat, parts: [{bb, back}], prims}`, built by `prepFurniture(S)`. |
| `buckets`, `ebuckets`, `MB` | Merged geometry: one draw call per `fl\|layer[\|mat\|t][\|w<tag>]` (Kết cấu), and per floor × layer × material for Vật liệu (`MB`, built once on the first switch). `bkt(fl, layer, tr, mat)` gets a bucket, `begin(b, id, sub)` starts an object's triangle range (picking), and `setCol(hex)` sets the vertex colour. |
| `LAYERS`, `UI_OF` | Layer chips (`{id, name, sw, on, main, mep, dx, wc5}`) and the map from bucket layer → chip id. Layer visibility comes from `groupState` / `layerOn` / `refresh()`. |
| `FLOOR_Z`, `ORDER`, `FLOOR_NAME`, `CUT_H` (1,2) | Levels, display order and names; the plan cut height above the floor. |
| `KC_PART`, `PART_FB`, `PART_CHAIN`, `PART_VI` | Per furniture part name: Kết cấu colour, Vật liệu fallback material, Vật liệu lookup chain, Vietnamese label for cards. Extend them with `Object.assign(KC_PART, {...})` inside a block. |
| `BACK_KIND` | Which side of a footprint is the back for each type (`long`, `short`, `any`, `face`). |
| `auto`, `dirty` | Auto-rotate flag (set `auto = false` when a hash opens a view); `dirty = true` requests a render. |
| `cam`, `persp`, `controls`, `renderer` | Camera and OrbitControls. `renderer.clippingPlanes` is set by `updateClip()`. |

## Parametric furniture: `GEN`

`furnPrims(M)` builds a local frame for each part of the footprint, then calls `(GEN[M.type] || GEN._box)(g)`. The `g` object holds:

| Member | Meaning |
|---|---|
| `W, D, H` | Width along the back wall, depth away from it, height |
| `B(part, u0, u1, v0, v1, z0, z1, edges?)` | Box in local u (along W), v (from the back, 0..D) and z (from the base) |
| `C(part, u, v, z0, z1, r, n, e)` | Vertical cylinder |
| `E(part, u, v, ru, rv, z0, z1, n, e)` | Elliptic prism |
| `I(part, u, v, z, r, sz)` | Blob, e.g. foliage |
| `Dk(part, u, v, z, r, d, n)` | Disk facing forward |
| `F` | The frame: `F.map(u, v)` → `[x, y]` in scene coordinates, `F.box(...)`, `F.fwd`, `F.z0` |
| `M`, `o`, `part`, `out` | Furniture meta, scene record, current part, and the output list. Push raw prims like `{part, t: 'p', p: {o, i, pl, t}, e}`. |

The part name you pass picks the colour in Kết cấu (`KC_PART` or a shade of `o.mat`) and the material in Vật liệu (`furnEntry(o)` → `partMat(entry, part)`).

- **Add a new type** with `GEN.my_type = g => {...}` in a block.
- **Change an existing type** by wrapping it: `const base = GEN.dining_table; GEN.dining_table = g => g.o && g.o.top_only ? g.B('top', 0, g.W, 0, g.D, g.H - 0.03, g.H) : base(g);`. Drive the variant from a field in the scene record (`top_only`, `vl`, `thing`), so that records without it render exactly as before.
- `prepFurniture` links kitchen runs:
  - washers, dryers and dishwashers under a counter leave a gap in the doors;
  - sinks cut the worktop;
  - hobs and sinks take the run's back;
  - the backsplash rises to the upper cabinets, or 0,6 m when there are none.

  So boxes in the data must actually overlap the counter where an appliance sits inside it.

## Modes

- **Kết cấu** (`mode 'kc'`, the default): drafting class colours. In plans it draws a poché (cut cap) for walls, columns, stairs and furniture.
- **Vật liệu** (`mode 'vl'`): `setMode('vl')` loads `mat/materials.json` and the textures, builds `MB` (`buildVL`), and sets up a PMREM env and lights. Faces are mapped by `vlWall`, `roomFloor`, `vlSimple` and `addFurnM`. Cards list the materials per face through `finAdd(id, label, matId)` and `finishRows`. `window.__hqDebug.info().matReady` turns true when it is done.

## Views, hashes, titles, clip

- `setView('3d'|'plan'|'front'|'rear')` and `setFloor(fl)` both call `wc5Leave()`, which drops a named view's camera, clip and cut. `applyCamera(animate)` frames with `fit3D` / `fitOrtho` around the sheet or panel.
- `wc5SetView(id)` opens a `scene.views` record. It sets `state.view = '3d'`, the floor from `show_up_to`, the cut, `layers_on` and `state.wcView`, then returns `true`. A later `applyCamera` frames the view.
  - **To add a named view:** add the record with a scene patch, and add a hash word with an index block that wraps `parseHash`.
- `parseHash()` lowercases the hash and splits it into words joined by `-`:
  - the floor suffix comes last: `t1 | t2 | t3 | mai | tat-ca`;
  - the view prefix comes first: `mat-bang | mat-tien | mat-sau | 3d`;
  - `vat-lieu` anywhere means Vật liệu after boot;
  - feature words are matched by the blocks: `wc-a`, `bep-a`, `tuong-moi`, `de-xuat`, `dien-nuoc`, `nguoi-di`, `mat-nguoi`, `vat-lieu-pn3-bep` …

  Match whole words, `/(?:^|-)word(?=$|-)/`, so that `bep-t1` and `pn3-bep` can't collide.
- `updateClip()` builds `renderer.clippingPlanes` from:
  - the long or cross cut;
  - the plan cut at `FLOOR_Z[fl] + planCutH()` (1,2 m, or the M&E cut);
  - `wcView.clip_z`;
  - for WC views, a plane hiding everything below the WC floor − 0,4.

  Wrap it to add your own plane. **Never place a plane exactly at a height where many elements end.** 2,40 and 6,00 (wall and window tops) speckle; 2,43 is clean. Also keep cut planes off door handles.
- `updateTitles()` writes `#vtName` (title) and `#vtSub` (subtitle). A block that owns a view flag overrides them: `if (wv && wv.p2911 && state.view === '3d') { $('#vtName').textContent = wv.name; $('#vtSub').textContent = wv.note || ''; }`.
- `showInfo(id)` builds the tap card from `o.name`, `o.info` (split on `' | '`) and `o.card`. Use `card` for structured rows.
- **Plans and elevations** are orthographic views of the same buckets (`fitOrtho`); text labels come from `buildLabels` / `updateLabels`. A new object shows in plans automatically if it is in a bucket of a visible layer and crosses the cut height.

## Walk mode (block WALK, `p2911/walk_patch_index.py`)

- A person 1,65 m tall. Tap the floor to walk there, using A* on a 0,1 m grid built once per floor from:
  - the wall `h` pieces, glass, railings, columns and steel posts;
  - furniture 0,25–1,6 m above the floor, grown by a body radius of 0,21 m (chairs and plants block only their own footprint);
  - steps of at most 0,5 m.

  Doors open while walking. There is a joystick and W A S D / arrow keys.
- Two cameras:
  - "Theo sau": behind the person, with a clip plane at floor + **2,43**;
  - "Mắt người": eye at 1,55 m, near plane 0,05, every floor shown so the slab above reads as the ceiling.
- Hashes: `#nguoi-di`, `#nguoi-di-t2`, `#nguoi-di-t3-mat-nguoi`; they combine with `vat-lieu`.
- Known limits: no stairs, and the follow camera is steep in small rooms. Tell the owner what the mode cannot do.

## Debug and QA hooks (only with `?debug`)

- `window.__hqDebug`:
  - `look(pos, target)` places the camera in scene coordinates;
  - `info()` returns mode, `matReady`, bucket counts, camera, target;
  - `labels(kind)`;
  - `matAreas()` returns the visible Vật liệu buckets with their areas.
- A block can add its own hook. For example, `window.__hqWN.probe(x, y, z)` maps a scene point to screen px and reports what a tap there hits; QA uses it for pixel colour checks. Never expose hooks without `?debug`.

## Block checklist

1. Define a marker and an end marker, and use the `BEFORE` list (see patch-chain.md).
2. Put a short comment in the block's first line: date, owner quote, hashes, and "chỉ bọc hàm cũ (…)" listing the functions it wraps.
3. Make sure every function you wrap is in the `NEED` anchor list.
4. Keep it self-contained in a `{ … }` block scope. Use no new globals, except `?debug` hooks.
5. Make the block tolerate scene data without its fields, since index is promoted before scene: missing view → `wc5SetView` returns false; missing field → base behaviour.
6. Run `node --check` before writing, and confirm every other index patch still prints `unchanged`.
