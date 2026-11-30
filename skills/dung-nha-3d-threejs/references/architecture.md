# Architecture

## Components (worked example paths are relative to the workspace `3d/work/`)

| Piece | Worked example | Role |
|---|---|---|
| Viewer source | `web3d/index.html` (unwrapped) | One file: CSS, HTML, one IIFE script. three.js r128 from cdnjs plus `OrbitControls` from jsdelivr `three@0.128.0/examples/js/` (global `THREE`). No bundler, no modules. |
| Served viewer | `site/index.html` | The source wrapped by `build_site.py`: doctype, `<meta charset="utf-8">`, viewport, inline SVG favicon (avoids a favicon 404 console error). |
| Base scene | `web3d/scene.json` | Output of `web3d/build_scene.py`, built from the 2D JSON (`mat_bang_T1/T2/T3.json`, `kien_truc_2d.json`, `geom_walls`, steel frame JSON). It does not contain the later owner changes. |
| Live scene | `web3d/site/scene.json` | The base plus M&E layers plus every patch. **Source of truth.** |
| Materials | `web3d/mat/materials.json` + `mat/tex/*.jpg` (source), `site/mat/` (live) | Library for "Vật liệu" mode. See materials-library.md. |
| Site builder | `web3d/build_site.py <dir>` | Wraps the index and copies the scene, the materials and the used textures. Refuses to write the root unless given `--root` (the owner fixed the default variant). |
| M&E layers | `web3d/mep/tools/dx_integrate.py` (+ `web3d/mep/mep_merge.py`, `web3d/mep/mep_patch_index.py`) | Rebuilds the existing (2023) and proposed (`mep_dx`) M&E layers from a pre-M&E backup. **This replaces the site files, so every later patch is lost**; it prints a warning. Rerun the chain after it. |
| Patch chain | `wc5/tools/wc5_build.sh` → `wc5/stage/`; `wc5/tools/wc5_promote.sh` → `site/` | Every owner change since 25/11. |
| Patch folders | `p2611/`, `p2811/`, `p2911/`, `p3011/`, `wc5/tools/` | One folder per day of the request (`p<ddmm>`). Each holds config JSON, scene patch, materials patch, index patch, QA scripts and `.before-*` backups. |
| QA scripts | `wc5/tools/wc5_qa.cjs`, `p2611/wallnew_qa.cjs` | Playwright: screenshots, console errors, pixel probes. |
| History | `web3d/PROGRESS.md` | One section per change: owner quote, files, live md5, backup suffix, checks, what is pending. |
| 2D drawings | `ban_ve_2d/alc_thi_cong_3011/` | Read the live `scene.json` (read only) → data JSON → PDF, PNG and DXF. See patch-chain.md. |
| Servers | `web3d/serve_site.py` (127.0.0.1:8800, no auth), `web3d/serve_site_auth.py` (8801, password page) + tailscale funnel | 8800 is for agents and QA; the public HTTPS link (tunnel) proxies to the 8801 gate, which serves the same `site/` folder. |

## Why the live site is the base

The base generator's output predates most owner changes, so regenerating it would lose them. After the base, every change is a strip-first patch. That lets the chain take the live site as its input:

- each patch removes its previous effect and applies its current config;
- with unchanged configs, output = input (a fixed point);
- with one changed config, only that change appears.

The live site, the configs and the chain together are the source of truth. Never hand-edit `site/`. Never apply a patch to `web3d/scene.json` alone and redeploy with `build_site.py`, because that drops every patch the base does not contain. PROGRESS.md 27/11 says it plainly: "web3d/scene.json gốc chưa đổi → luôn deploy bằng wc5_build.sh + wc5_promote.sh".

The source library `web3d/mat/` is kept in step with live by `wc5_promote.sh` step 4, which applies the materials patches there too, so that `build_site.py` keeps them. Variant-specific patches, such as PN3 than tre, are applied to live only (there is a note in PROGRESS).

## Coordinates and levels

- The scene uses drawing / Blender coordinates: right-handed, Z up, metres rounded to mm. Write the meaning into `meta.coords` so every agent reads the same thing. In Hòa Quý:
  - `+x` = mặt tiền (south, the street); `x = 0` = rear wall (grid 1*); front of the lot `x = 20` (grid 5)
  - `y = 0` = east boundary (grid C); `y = −5` = grid B; `y = −10` = west boundary (grid A)
  - `z` absolute: ±0,000 = T1 floor; garden −0,60; T2 +3,60; T3 +7,20; roof steel +10,80
  - north = −x
- three.js is `(X, Y, Z) = (x, z, −y)`. The viewer helper is `V(x, y, z) => [x, z, -y]`. It is a proper rotation, so handedness is kept.
- Levels in the viewer: `FLOOR_Z = {T1: 0, T2: 3.6, T3: 7.2, MAI: 10.8}`.
  - groups (`fl`): `MONG | SITE | T1 | T2 | T3 | MAI`
  - display order: `ORDER`; names: `FLOOR_NAME`
  - grid names for card texts: `gridRef()`
- Room floor overlays sit 12 mm above the slab. Furniture stands on `room.z − 0.012`.

## Patch folder layout (example `p2911/`)

```
kitchens.json            + kitchen_scene_patch.py     (runs BEFORE p2611: hoods are derived from hobs)
appliances.json          + appl_scene_patch.py        (fridges/washers, new ids 8901/8902, M&E points, views bep-a…g)
landings.json            + landing_scene_patch.py     (cancelled 11:47Z → empty items, still strips)
t1_dining.json           + t1_dining_scene_patch.py   (last scene patch)
p2911_patch_index.py     (index block "P2911": hashes #bep-x, GEN.table_shelf / air_fryer / tall_shelf, stair finish layer)
walk_patch_index.py      (index block "WALK": walk mode, inserted before P2911)
*.before-1158.json / *.before-1350.py …              (backups named after the UTC time of the owner message that changed them)
```

## Variants (phương án)

- `site/<variant>/` subfolders (`ban-truoc`, `co-pn3`, `ko-pn3`, `pn3-giua`, `pn3-pk`) are each a full copy of the viewer for one layout option.
- The site root is the variant the owner chose as default (16/11 "phương án bản trước hãy để mặc định url"). `build_site.py` refuses to write the root without `--root`. Main-option work went to `build_site.py site/co-pn3`.
- The patch chain targets the root only. Record in PROGRESS which variants lack which layers (for example, "M&E layer not applied to co-pn3").

## Serving and links

- Deploying means replacing files. Never restart a server to deploy.
- 8800 is the no-auth server for agents. 8801 is the public gate: a one-field password page (the owner rejected a two-field Basic auth prompt) that sets an HttpOnly, Secure HMAC cookie. It shows the password page for every page path, and `next` returns the visitor to the deep link.
- The password lives in a chmod-600 file. It is sent to the owner once, in chat. It never goes into a skill, PROGRESS or memory.
- After the host reboots: restart both servers and `nohup caffeinate -s -i -m &` (keeps the machine awake with the lid closed, but only on AC power). Then curl 8800, 8801 and the public link before telling the owner it is back.
- When the owner says the link is down, check that the host is awake first (`pmset -g log`, lid state, battery), then the servers, then the tunnel.

## Starting a new house (bootstrap)

1. Collect the owner's plans per floor (PDF mặt bằng, kết cấu) and the site photos. Extract per-floor JSON:
   - rooms: code, name, polygon, finish text, flat
   - walls: segments, thickness, status hiện hữu / xây mới, material
   - openings: doors (width, hinge side, swing), windows (sill, height)
   - furniture: type, box, room
   - stairs, steel frame
2. Fix the coordinate system and grids. Write `meta.coords`, `meta.schema` and `meta.conventions` (see scene-schema.md).
3. Write `build_scene.py` → `scene.json`. Split walls into `h` pieces with the openings already cut out (`op` lists the voids). Give doors hinge and swing. Glass panes and frames are separate objects.
4. Copy the viewer and adapt its constants:
   - `ORDER`, `FLOOR_Z`, `FLOOR_NAME`
   - grid names in `gridRef`
   - `LAYERS`, `MODEL_COL`
   - `flat_colors` (in the scene)
   - the default views and the `meta.coords` texts shown on cards
5. Write `materials.json` from the approved renders and the brands chosen (see materials-library.md).
6. Run `build_site.py` → `site/`; start the server, the tunnel and the password page.
7. Verify (verification.md) and send the link.
8. From then on every owner change is a patch in the chain. If you ever regenerate the base, rerun the whole chain immediately and check that each old feature's hash still works.
