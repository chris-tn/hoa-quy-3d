# scene.json schema

`scene.json` is the single source of the drawn model. It is one JSON object made of lists of records, plus a few dicts. Write the schema into `meta.schema`, `meta.coords` and `meta.conventions` in the file itself, so it travels with the data.

## Common record fields

Every list item has these fields:

| Field | Meaning |
|---|---|
| `id` | int, unique across ALL lists (patches check collisions over every list) |
| `fl` | group: `MONG \| SITE \| T1 \| T2 \| T3 \| MAI` |
| `cat` | category (wall, window, door, slab, beam, column, steel, roof, stair, railing, room, furniture, equipment, site, foundation, demolition, mep, wctile) |
| `mat` | key of `scene.materials` (Kết cấu colour class), e.g. `existing_brick`, `alc_new`, `rc`, `glass`, `furn_wood` |
| `ref` | source code from the drawings (`T2-W04`, `D-PN3`, `S5a`, `T1-04`, `PN1-giuong`). **Find objects by `ref` (+`fl`), never by list index.** |
| `name` | short Vietnamese name |
| `info` | the tap-card text, Vietnamese, parts joined by `' \| '`. The usual order is name (type) \| room \| `cao X m` \| notes \| `dd/mm chủ nhà: …` |
| `st` | status: `hiện hữu – giữ`, `xây mới`, `xây bịt`, `phá dỡ` … |

## Geometry fields (scene coordinates)

| Field | Form |
|---|---|
| `b` | boxes `[[x0,y0,z0,x1,y1,z1], …]`, axis-aligned |
| `h` | hexahedra `[[a, s0, s1, p0, p1, zb0, zb1, zt0, zt1], …]`. With `a=0`, s runs along x and p along y; with `a=1`, s runs along y and p along x. The bottom goes linearly zb0→zb1 and the top zt0→zt1 from s0 to s1, which gives sloped wall tops, stair stringers and fascias. |
| `p` | prism `{o: [[x,y]…], i: [[[x,y]…]…], pl: [a, bx, by], t}`. The bottom surface is z = a + bx·x + by·y; the top is the bottom + t. Flat slabs have bx = by = 0; roof planes are sloped. |
| `c` | vertical cylinders `[[x, y, z0, z1, r], …]` |
| `ps` | a list of prisms (stair tread slats, winders) |

## Lists

| List | Notes |
|---|---|
| `walls` | Each wall is pre-split into solid `h` pieces with the openings already cut out. `op = [[s0, s1, z0, z1, class, id]]` lists the voids. Classes: D door, W window, V vent, G glazing, I infilled (a separate infill wall fills it), P passage, C parapet cut, L grille. `ax` / `run` / `across` give the wall axis, its run range and its thickness range; `t` is the thickness. The viewer layer comes from `wallLayer(o)`: `existing_brick` → `wall_old`, `glass` → `glasswall`, a `pipe_box` with "hiện hữu" in `st` → old, anything else → `wall_new` (orange in the "Tường mới / cũ" switch). |
| `doors` | The leaf is a thin box in the CLOSED position, with `hinge [x,y]` and `swing ±1` (sign of a counter-clockwise rotation about +z that opens it 90°). A sliding leaf has `slide [ds]` instead. Frames are separate records with `kind: "frame"` (3 boxes) and `wall`. |
| `windows` | Glass panes (`glass` / `glass_frosted`) plus a separate frame record with `kind: "frame"` and `part_of: <pane id>`; `wall` is the host wall ref. |
| `slabs`, `beams`, `columns` | Use `p` or `b`. RC beam tops = slab underside. Columns are grown by 3 mm per side so their faces don't coincide with walls (avoids z-fighting). |
| `steel` | `start` / `end` = centroid line (zoff applied); `bh = [b, h]` mm; `sec` is a key of `steel_sections`; `kind` is one of `I \| box \| C \| L \| rod`; plus `kg`, `L`, `role`, `group`, `status`. |
| `roof`, `roof_panels` | Roof planes. `roof_panels` (off by default) = the panel layout, `h` per piece plus `pi` per-piece info. |
| `stairs`, `railings` | Tread slats in `ps`, stringers in `h`, landings by `ref` (`TOI-T2` …). An optional `finish` (material id) draws a tile layer on top. |
| `rooms` | `poly` / `holes` at `z` (floor + 12 mm) give the floor tint `col`; `lp` = label point; `area` in m²; `flat` = flat name (`Căn A`, `Nhà chủ`, `Khu chung`, `Ngoài nhà` …). The material lookup goes by `ref`. |
| `flats` | `{fl, id, name, title, area, rooms[], lp, lbl: {t, a, xy, z}}`; `lbl` is the big flat label in plans. |
| `furniture` | `type` (picks the `GEN` generator), `room` (room ref: floor level, flat, material override), geometry in `b`, `c` or `p` (an L-shaped counter is `p`, split into rects). Optional: `back` (`x0 \| x1 \| y0 \| y1`, the side against the wall; **set it explicitly**, because inference from nearby walls is noisy), `vl` (per-record material entry), `card` (structured tap card: `kind`, `title`, `rows [[label, text, 1]]`, `notes`), and type-specific fields (hood `duct` / `fan` / `cowl` / `cap` / `end`; basin `trap`, `spout`, `reach`; counter `top_only` …). |
| `equipment`, `site`, `foundations`, `demolition` | Use `b` / `p` / `c`. `badge` = a short status tag on the card; `proposal: true` = not decided yet (shown with a hint). |
| `mep`, `mep_dx` | Existing (2023) and proposed M&E. Fields: `sys` (`dien`, `cap`, `thoat`, `dh`, plus `_dx`), `type`, `kind` (point / seg …), `b` / `c` / `seg`, `d`, `unc` (uncertain), `circuit`, `flat`. |
| `wc_tiles` | Generated tile pieces (`p3` polygon, `zb`, `cut`, `vl`) of the WC layer. |
| `views` | Named cameras. See below. |
| `layers`, `groups`, `levels`, `level_marks`, `stair_plan`, `site_info`, `flat_colors`, `materials`, `steel_sections` | Data for the viewer UI. |

Furniture types in Hòa Quý (each maps to a `GEN` key; anything unknown draws as `GEN._box`):

bed, wardrobe, desk, chair, dining_chair, office_chair, sofa, armchair, coffee_table, dining_table, dining, meeting_table, kitchen_counter, counter, upper_cabinet, sink, hob, range_hood, fridge, washer, dryer, dishwasher, toilet, toilet_1pc, basin, vanity, vanity_basin, vessel_basin, mirror_cabinet, round_mirror, shower, shower_area, shower_column, shower_head, floor_drain, bidet_spray, basin_mixer, towel_rack2, water_heater, ac_indoor, ac_cassette, tv, shelf, bookshelf, tall_shelf, nightstand, dresser, sideboard, low_cabinet, shoe_cabinet, window_bench, bay_seat, step, plant, planter_builtin, rug, basket, piano, piano_bench, stool, drying_rack, air_fryer, utility_sink, bathtub, outdoor_table.

Default heights per type are in `meta.furniture_heights`, e.g. `kitchen_counter [0, 0.9]`, `upper_cabinet [1.5, 2.2]`, `washer [0, 0.85]`.

## Views (camera records, opened by hash)

```json
{"id": "wc-a", "name": "WC A (Căn A)", "pos": [3.725, -4.774, 8.318], "target": [1.45, -4.433, 4.45],
 "show_up_to": "T2", "layers_on": ["wc5"], "cut": {"mode": "cross", "at": 2.74, "flip": false},
 "clip_z": 6.35, "bb": [0.1, -5.025, 3.6, 2.8, -3.84, 5.9], "wc": "A", "room": "T2-04",
 "note": "sàn WC bằng sàn phòng, ngạch đá ở cửa +10 mm"}
```

- `pos` and `target` are scene coordinates.
- `show_up_to` sets the floor filter.
- `cut` is `none`, `long` (y = at) or `cross` (x = at).
- `clip_z` hides everything above that height.
- `bb` is the framing box. WC views also hide everything below `bb[2] − 0.4`.
- `note` is the subtitle.
- A flag (`p2911`, `pn3`, `wc`) lets an index block take over the title.

A patch adds views from its config and replaces any record with the same id: `S['views'] = [v for v in S['views'] if v['id'] not in ids] + cfg_views`.

## Bookkeeping fields written by patches

| Field | Meaning |
|---|---|
| `<tag>_new: true` | Object added by patch `<tag>`; dropped on strip. |
| `<tag>_old: true` (e.g. `wc5_old`) | Object superseded while a toggleable proposal layer is on. It is hidden when the layer is on and shown when it is off, so "layer off" gives exactly the old layout. Don't delete superseded objects when the owner may want to compare. |
| `<tag>_b_old`, `<tag>_info_old`, `p2611_name_old` | Original values of a changed object; restored on strip. |
| `<field>_before_<ddmm>` (e.g. `mat_before_2711`) | Same idea, per field. |
| `meta.<KEY>` | Per-patch record: `source` (owner quote), `read_as`, `generator`, `items` (with `b_old` / `where`), `removed: [[index, object], …]`, `views`. Popped on strip and re-appended at the end. |
| `meta.generated` | Build stamp shown in the caption. A patch that changes it keeps the old value (e.g. `meta.wc5.generated_before`) and restores it on strip. |

## Query snippets

```python
import json
S = json.load(open('3d/work/web3d/site/scene.json', encoding='utf-8'))
F = {(o['fl'], o['ref']): o for o in S['furniture']}
[(o['id'], o['type'], o['b']) for o in S['furniture'] if o['room'] == 'T2-02']          # everything in a room
[(o['id'], o['ref'], o['st']) for o in S['walls'] if o['fl'] == 'T2' and o['mat'] == 'alc_new']
[o for o in S['views'] if o['id'].startswith('bep-')]
used = {o['id'] for v in S.values() if isinstance(v, list) for o in v if isinstance(o, dict) and isinstance(o.get('id'), int)}
[k for k in S['meta'] if k not in ('title', 'units', 'coords', 'schema')]                  # which patches are in live
```

An object that a later patch removed lives in `meta.<that patch>.removed`. For example, a cut upper cabinet sits in `meta.p2611.removed`, and `kitchen_scene_patch.find()` looks there too. When such an object moves between `furniture` and `removed`, the md5 changes once; build and promote twice.
