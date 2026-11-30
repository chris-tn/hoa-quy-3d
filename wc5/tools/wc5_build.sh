#!/bin/bash
# WC5 – build the STAGE copy of the live 3D site with the 25/11 WC layout (never writes to web3d/site/).
#   stage/ = web3d/site/{index.html, scene.json, mat/materials.json, mat/tex/*.jpg}
#            + mat/tex/tile_60415.jpg (make_tile_60415.py) + wc5_scene_patch.py + wc5_patch_index.py
#            + 26/11 terrazzo: mat_terrazzo_patch.py on the stage mat/materials.json + mat/tex
#              (gach_terrazzo_san_3060 / gach_terrazzo_tuong_3060 + their 2 textures, WC rooms re-mapped, no shower glass)
#            + 26/11 owner decisions (3d/work/p2611/, applied LAST): p2611_mat_patch.py (corridor T2/T3 floor terrazzo AD65077 600),
#              p2611_scene_patch.py (range hoods Nefa 70×40 in the 6 kitchens, upper cabinets cut, corridor room info, fixed ids 9001…),
#              p2611_patch_index.py (GEN.range_hood block before the final boot() of the viewer)
#            + 26/11 wallnew_patch_index.py (3d/work/p2611/, after p2611): switch "Tường mới / cũ" – new walls orange, old walls grey,
#              legend, #tuong-moi hash (block "WALLNEW" right before the P2611 block)
#            + 27/11 wallold2711_scene_patch.py (3d/work/p2611/, after p2611_scene_patch.py): owner photo_2566 "tường đã sẵn có" –
#              T2-W04 (sills under the Căn A front windows) + T2-W06-B (old door Đ5 infill) alc_new → existing_brick (grey, kept)
#            + 28/11 PN3 tầng 1 ốp than tre (3d/work/p2811/, LAST): pn3t1_mat_patch.py (2 than tre materials + textures, T1-06 walls navy,
#              hall feature sage), pn3t1_scene_patch.py (views pn3-t1 / pn3-t1-bep), pn3t1_patch_index.py (block "PN3T1" before WALLNEW)
#              29/11: inside sage, hall face grey than_tre_xam, T1 kitchen as photo (white doors, grey glass kinh_op_bep_xam) – same patches;
#              corridor floor AD65077 also on T3-12 (p2611/hoods.json corridor.rooms)
#            + 29/11 p2911/appl_scene_patch.py (after pn3t1): apartment fridges 55×55×155 + washers 85×60×55 (p2911/appliances.json)
#              07:47Z "nâng hết các căn + bố trí máy giặt, tủ lạnh đầy đủ": new washer A + fridge D, D washer moved, M&E points that serve them,
#              kitchen views bep-a … bep-g + p2911/p2911_patch_index.py (block "P2911" before PN3T1: hash #bep-a … #bep-g, caption)
#              08:47Z stair landings TOI-T2, TOI-T2-MOI, TOI-T3 tiled AD65077 – CANCELLED 11:47Z (landings.json items empty → the patch only strips): p2911/landing_scene_patch.py (landings.json, last scene
#              patch before the T1 dining one) + the P2911 block (tile layer on stairs[].finish in "Vật liệu", #vat-lieu-chieu-toi-t2 / -t3)
#            + 29/11 p2911/kitchen_scene_patch.py (BEFORE p2611_scene_patch.py, so the hoods / cut upper cabinets follow): T2 counters A, B
#              0,85 → 0,90 (sinks, hobs), A hob +0,12 m (washer niche), D counter + upper cabinet shortened to x 4,97 (p2911/kitchens.json)
#            + 30/11 p3011/walls3011_scene_patch.py (after wallold2711): T1-N04, T1-N07 not built (window S6-PN3 back), T1-N06 confirmed,
#              doors D-PN3 920, D-T2-11 710 + 13:42Z door standard "cửa đi 920 – cửa vệ sinh 710" on every NEW hinged door T1–T3
#              (D-WC1; D-T2-01/-03/-04/-07/-08 as the ALC drawings bản 7: T2-W12b demolished, T2-W12c 1 200, T2-W07b-B dropped;
#              T3 cu_0/1/2/3/5, T3-03/-07/-08/-10/-15) with the WC5 thresholds, demolition boxes, latch-side switches, TV shelf D,
#              wardrobes D/E and the K-DIEN duct + riser that follow them (p3011/walls3011.json written by p3011/gen_doors3011.py);
#              T2-W05c-B → existing wall is in wallold2711
#            + 29/11 10:59Z–11:27Z p2911/t1_dining_scene_patch.py (LAST scene patch, after the landings): T1 dining table moved onto the
#              kitchen peninsula (perpendicular, stone top at counter height 0,85, oak end shelf 8903), 6 chairs → counter stools, bar stools +
#              hall sideboard / bench removed, views ban-an-t1 / hanh-lang-t1 (p2911/t1_dining.json; drawn by the P2911 index block)
#            + 29/11 14:34Z p2911/walk_patch_index.py (block "WALK" before P2911): "Người đi" – person walking in the model + its view, #nguoi-di
# Every patch is checked for idempotency (a second run on the result must change nothing).
# stage/SOURCE_MD5 = md5 of the live scene.json, index.html, mat/materials.json (wc5_promote.sh refuses if any changed).
# Usage: wc5_build.sh            (python3 + node on PATH)
#   test only: WC5_STAGE=<dir> builds into <dir> instead of wc5/stage (the live site is only read).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(cd "$HERE/../.." && pwd)"
P26="$WORK/p2611"
P28="$WORK/p2811"
P29="$WORK/p2911"
SITE="$WORK/web3d/site"
STAGE="${WC5_STAGE:-$WORK/wc5/stage}"
TMP="$STAGE.tmp"

echo "site:  $(md5 -q "$SITE/scene.json") scene.json · $(md5 -q "$SITE/index.html") index.html · $(md5 -q "$SITE/mat/materials.json") mat/materials.json"
# the site files this stage is built from (taken BEFORE copying, so a change during the build makes promote refuse)
src_md5="$(md5 -q "$SITE/scene.json" "$SITE/index.html" "$SITE/mat/materials.json")"
rm -rf "$TMP"
mkdir -p "$TMP/mat/tex"
cp "$SITE/index.html" "$SITE/scene.json" "$TMP/"
cp "$SITE/mat/materials.json" "$TMP/mat/"
cp "$SITE"/mat/tex/*.jpg "$TMP/mat/tex/"
python3 "$HERE/make_tile_60415.py" "$TMP/mat/tex/tile_60415.jpg"
python3 "$HERE/mat_terrazzo_patch.py" "$TMP/mat/materials.json" "$TMP/mat/tex"
python3 "$P26/p2611_mat_patch.py" "$TMP/mat/materials.json" "$TMP/mat/tex"
python3 "$HERE/wc5_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" --layout "$WORK/wc5/wc_layout.json"
python3 "$HERE/wc5_patch_index.py" "$TMP/index.html"
# idempotency: a second run must change nothing
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$HERE/wc5_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" --layout "$WORK/wc5/wc_layout.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
python3 "$HERE/wc5_patch_index.py" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "index patch NOT idempotent"; exit 1; }
echo "index patch idempotent"
# 29/11 owner: kitchens (counters 0,90, A hob, D counter / upper cabinet) – BEFORE p2611, which recomputes the hoods from them
python3 "$P29/kitchen_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -1
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P29/kitchen_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "p2911 kitchen scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
echo "p2911 kitchen scene patch idempotent"
# 26/11 hoods + corridor (after the WC5 checks: its fixed ids 9001… never shift the WC5 ids)
python3 "$P26/p2611_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json"
python3 "$P26/p2611_patch_index.py" "$TMP/index.html" | tail -2
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P26/p2611_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "p2611 scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
python3 "$P26/p2611_patch_index.py" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "p2611 index patch NOT idempotent"; exit 1; }
echo "p2611 patches idempotent"
# 27/11 owner: the 2 walls circled in photo_2566 already exist → existing kept walls (after p2611; only mat / st / info of 2 walls)
python3 "$P26/wallold2711_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -3
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P26/wallold2711_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "wallold2711 scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
echo "wallold2711 scene patch idempotent"
# 30/11 owner: T1-N04 + T1-N07 not built (S6-PN3 window back), T1-N06 confirmed, door standard 920 / WC 710 on the new hinged doors
#   (D-PN3 920, D-T2-11 710, …; p3011/walls3011.json from gen_doors3011.py; also edits thresholds / switches / furniture / K-DIEN)
python3 "$WORK/p3011/walls3011_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -1
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$WORK/p3011/walls3011_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "p3011 walls scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
echo "p3011 walls scene patch idempotent"
# 26/11 walls new (orange) / old (grey): own block right before the P2611 block; the WC5 + P2611 index patches must stay unchanged on it
python3 "$P26/wallnew_patch_index.py" "$TMP/index.html" | tail -2
python3 "$P26/wallnew_patch_index.py" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "wallnew index patch NOT idempotent"; exit 1; }
python3 "$HERE/wc5_patch_index.py" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "index patch NOT idempotent after wallnew"; exit 1; }
python3 "$P26/p2611_patch_index.py" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "p2611 index patch NOT idempotent after wallnew"; exit 1; }
echo "wallnew patch idempotent (WC5 + P2611 index patches unchanged on it)"
# 28/11 owner: PN3 tầng 1 ốp than tre – materials (+ 2 textures), 2 views, index block PN3T1 right before WALLNEW
python3 "$P28/pn3t1_mat_patch.py" "$TMP/mat/materials.json" "$TMP/mat/tex" | tail -2
python3 "$P28/pn3t1_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -1
python3 "$P28/pn3t1_patch_index.py" "$TMP/index.html" | tail -1
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P28/pn3t1_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "pn3t1 scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
for p in "$P28/pn3t1_patch_index.py" "$P26/wallnew_patch_index.py" "$HERE/wc5_patch_index.py" "$P26/p2611_patch_index.py"; do
  python3 "$p" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "$(basename "$p") NOT idempotent after PN3T1"; exit 1; }
done
echo "pn3t1 patches idempotent (WC5 + P2611 + WALLNEW index patches unchanged on it)"
# 29/11 owner: apartment fridges 55×55×155 + washers 85×60×55 (p2911/appliances.json; only boxes / info of 8 objects)
python3 "$P29/appl_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -1
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P29/appl_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "p2911 appliances scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
echo "p2911 appliances scene patch idempotent"
# 29/11 08:47Z owner: stair landings T2/T3 tiled AD65077 (finish on 3 stairs records + views chieu-toi-t2/-t3)
python3 "$P29/landing_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -1
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P29/landing_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "p2911 landings scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
echo "p2911 landings scene patch idempotent"
# 29/11 10:59Z–11:27Z owner: T1 dining table on the kitchen peninsula, hall sideboard + bench out – LAST scene patch
python3 "$P29/t1_dining_scene_patch.py" "$TMP/scene.json" "$TMP/scene.json" | tail -1
cp "$TMP/scene.json" "$TMP/scene.check.json"
python3 "$P29/t1_dining_scene_patch.py" "$TMP/scene.check.json" "$TMP/scene.check.json" >/dev/null
cmp -s "$TMP/scene.json" "$TMP/scene.check.json" || { echo "p2911 t1 dining scene patch NOT idempotent"; exit 1; }
rm "$TMP/scene.check.json"
echo "p2911 t1 dining scene patch idempotent"
# 29/11 kitchen views #bep-a … #bep-g: index block P2911 right before PN3T1; every other index patch must stay unchanged on it
python3 "$P29/p2911_patch_index.py" "$TMP/index.html" | tail -1
for p in "$P29/p2911_patch_index.py" "$P28/pn3t1_patch_index.py" "$P26/wallnew_patch_index.py" "$HERE/wc5_patch_index.py" "$P26/p2611_patch_index.py"; do
  python3 "$p" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "$(basename "$p") NOT idempotent after P2911"; exit 1; }
done
echo "p2911 index patch idempotent (WC5 + P2611 + WALLNEW + PN3T1 index patches unchanged on it)"
# 29/11 14:34Z owner "thêm người đi trong khung và view của người đó": index block WALK right before P2911; every index patch must stay unchanged on it
python3 "$P29/walk_patch_index.py" "$TMP/index.html" | tail -1
for p in "$P29/walk_patch_index.py" "$P29/p2911_patch_index.py" "$P28/pn3t1_patch_index.py" "$P26/wallnew_patch_index.py" "$HERE/wc5_patch_index.py" "$P26/p2611_patch_index.py"; do
  python3 "$p" "$TMP/index.html" | tail -1 | grep -qx unchanged || { echo "$(basename "$p") NOT idempotent after WALK"; exit 1; }
done
echo "walk index patch idempotent (P2911 + PN3T1 + WALLNEW + WC5 + P2611 index patches unchanged on it)"
cp "$TMP/mat/materials.json" "$TMP/mat/materials.check.json"
tex_before="$(md5 -q "$TMP"/mat/tex/gach_terrazzo_*.jpg)"
python3 "$HERE/mat_terrazzo_patch.py" "$TMP/mat/materials.check.json" "$TMP/mat/tex" | tail -1 | grep -q '^unchanged ' \
  || { echo "materials patch NOT idempotent"; exit 1; }
python3 "$P26/p2611_mat_patch.py" "$TMP/mat/materials.check.json" "$TMP/mat/tex" | tail -1 | grep -q '^unchanged ' \
  || { echo "p2611 materials patch NOT idempotent"; exit 1; }
python3 "$P28/pn3t1_mat_patch.py" "$TMP/mat/materials.check.json" "$TMP/mat/tex" | tail -1 | grep -q '^unchanged ' \
  || { echo "pn3t1 materials patch NOT idempotent"; exit 1; }
cmp -s "$TMP/mat/materials.json" "$TMP/mat/materials.check.json" || { echo "materials patch NOT idempotent"; exit 1; }
[ "$tex_before" = "$(md5 -q "$TMP"/mat/tex/gach_terrazzo_*.jpg)" ] || { echo "terrazzo textures NOT deterministic"; exit 1; }
rm "$TMP/mat/materials.check.json"
# every texture the stage library references must be in the stage
python3 - "$TMP/mat" <<'PY'
import json, os, sys
d = sys.argv[1]
L = json.load(open(os.path.join(d, 'materials.json'), encoding='utf-8'))
ids = {m['id'] for m in L['materials']}
miss = [m['texture'] for m in L['materials'] if m.get('texture') and not os.path.exists(os.path.join(d, m['texture']))]
need = {'gach_terrazzo_san_3060', 'gach_terrazzo_tuong_3060', 'gach_terrazzo_ad65077', 'than_tre_xanh_dam', 'than_tre_sage', 'than_tre_xam', 'kinh_op_bep_xam'} - ids
if miss or need:
    sys.exit('materials check FAILED: missing textures %s, missing ids %s' % (miss, sorted(need)))
print('materials patch idempotent · %d materials · %d textures all present' % (len(L['materials']), L['counts']['textures']))
PY
echo "$src_md5" > "$TMP/SOURCE_MD5"
rm -rf "$STAGE"
mv "$TMP" "$STAGE"
echo "stage: $(md5 -q "$STAGE/scene.json") scene.json · $(md5 -q "$STAGE/index.html") index.html · $(md5 -q "$STAGE/mat/materials.json") mat/materials.json"
for t in tile_60415 gach_terrazzo_san_3060 gach_terrazzo_tuong_3060 gach_terrazzo_ad65077 than_tre_xanh_dam than_tre_sage than_tre_xam; do
  echo "       $(stat -f %z "$STAGE/mat/tex/$t.jpg") B $(md5 -q "$STAGE/mat/tex/$t.jpg") mat/tex/$t.jpg"
done
now="$(md5 -q "$SITE/scene.json" "$SITE/index.html" "$SITE/mat/materials.json")"
[ "$now" = "$src_md5" ] && echo "site unchanged during the build" || echo "WARNING: site changed during the build – run wc5_build.sh again"
