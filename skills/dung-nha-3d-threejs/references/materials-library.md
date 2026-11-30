# materials.json – finish library for "Vật liệu" mode

"Kết cấu" mode colours each object by class: `scene.materials[o.mat]` plus `KC_PART` for furniture parts. "Vật liệu" mode instead looks every face up in `mat/materials.json`.

The library and its textures are fetched only on the first switch to Vật liệu. A test that never switches modes never loads them.

Source of truth:

- live copy: `site/mat/`
- source copy: `web3d/mat/`, kept in step by the promote step that also applies the materials patches there

## Materials

```json
{"id": "than_tre_sage", "name_vi": "Tấm ốp than tre màu trơn xanh sage …", "cat": "wall",
 "color": "#8F9888", "roughness": 0.55, "metalness": 0.0, "opacity": 1.0,
 "texture": "tex/than_tre_sage.jpg", "texture_scale_m": [1.22, 1.22], "texture_color": "#ffffff",
 "source": [{"owner": "chủ nhà 28/11/2026 05:31Z …", "note": "màu hiển thị là ước – chốt theo mẫu thật"}], "tag": "p2811"}
```

Field rules:

- `color` is the sRGB hex of the albedo. For a textured material, `color` is the average colour (used for swatches and the flat look), and `texture_color` (`#ffffff`) multiplies the map.
- `texture` is a seamless 512–1024 px JPG. `texture_scale_m` is the real size of one image tile along u and v. The viewer sets repeat = face size / scale.
- `opacity < 1` makes the material transparent with `depthWrite: false`.
- `metalness > 0` needs the environment map. In WC views the PMREM env must be generated with the clipping planes temporarily removed. Otherwise mirrors turn black and the scene goes dark (this was review item B1 in Hòa Quý).
- Don't "fix" colours in the library to match a render. Blender renders use AgX tone mapping with about +0,5 EV exposure, so neutrals look 2–3× lighter there. The library holds the true albedo.
- `source` must say where the colour came from: a render material, a brand code, or a colour measured on the owner's photo. Mark guesses ("màu ước – chốt theo mẫu thật").
- UV axes: floors and ceilings use u = +x and v = +y; walls use u along the wall and v = +z.

## Mapping and lookup order (`mapping`, `conventions.lookup_order`)

| What | Lookup order |
|---|---|
| Furniture part | `furniture_item[ref]` → `furniture_override[flat or storey][type]` → `furniture_type[type]`. Each entry is COMPLETE: an override replaces the type entry, it is not merged. A part key resolves through `PART_CHAIN` (e.g. `doors → doors, body`), then `PART_FB` (fallback by part), then `body` / `box_sides`. A scene record can carry its own entry in `o.vl` once an index block wraps `furnEntry`. |
| Room faces | `rooms[ref]`: `floor`, `walls`, `skirting`, `ceiling`, `backsplash`, `feature_walls: [{material, where, tag}]`, `wall_tile_*`. Then `room_finish_rules` (regex on the room `info`, first match wins), then the default `spc_soi`. |
| Wall faces | Probe 0,12 m in front of each face → room → that room's `walls`. With no room behind it, the face is exterior → `facade`, chosen by direction and height (e.g. rear and party walls get tôn sóng up to +8,20, painted grey above). |
| Doors / windows | `doors[ref].materials {leaf, frame, handle}` → `door_rules` (regex on the text); `windows[ref]` → `window_rules`. |
| Everything else | `scene_json.by_scene_mat[o.mat]`, plus `roof`, `railing`, `steel` and `site` entries. |
| Flats | `flats[flat]` gives the kitchen set (`body`, `base_doors`, `top`, `backsplash`), sofa, rug and feature wall, used as context and on cards. |

Regex rules use `new RegExp(match)` with no flags, on NFC text.

## Adding or changing a finish (materials patch)

Pattern: `p2811/pn3t1_mat_patch.py`, `p2611/p2611_mat_patch.py`, `wc5/tools/mat_terrazzo_patch.py`.

1. Put the material definitions and the mapping targets in the config JSON (`pn3t1.json`), with the owner's quote in `source`.
2. The patch upserts each material by `id`, inserting new ones after a related material so the order stays stable. Every entry gets a `tag`.
3. Before changing a mapping entry, save the old values once in the mapping itself: `rooms[ref].before_<ddmm> = {…}` (only if not already present). Then set the new values. Feature walls are filtered by `tag` and appended again, so a rerun does not duplicate them.
4. Generate textures with a fixed seed and write them only if the bytes differ (`write_if_changed`). After that, recompute `counts.materials`, `counts.textures` and `counts.texture_bytes`.
5. Dump with `json.dumps(L, ensure_ascii=False, indent=1) + '\n'`, write `.tmp` + `os.replace`, and print `patched` or `unchanged <path>`. The build greps `^unchanged ` on a second run.
6. Register the texture file names in the promote script's `TEX` list, or promote won't copy them. Add the new ids to the build's "materials check" `need` set, so a missing texture or id fails the build.
7. Decide whether the patch also goes to the source library (`web3d/mat/`). It does only if it is right for every variant.

Colours the owner calls "màu bếp", "màu hiện trạng" or "giống cái này" come from the owner's real photo (measure the hex on it), never from an old model. In Hòa Quý, the T1 kitchen was sage in the Blender model and white with grey glass in reality, and the owner had to correct it.
