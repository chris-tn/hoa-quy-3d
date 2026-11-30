#!/bin/bash
# WC5 – deploy the STAGE (wc5/stage, built by wc5_build.sh) to the live viewer web3d/site/.
#   1. refuses if web3d/site/{scene.json,index.html,mat/materials.json} changed since the stage was built (stage/SOURCE_MD5)
#   2. backs up the live files to web3d/mep/backup/site_scene.before-wc5[.N].json / site_index.before-wc5[.N].html /
#      site_materials.before-wc5[.N].json (one common suffix N)
#   3. copies the textures (tile_60415 + 26/11 terrazzo floor/wall), then mat/materials.json, then index.html
#      (stage index + old scene renders like live), then scene.json – each via a .tmp file in site/ + mv (atomic rename
#      on the same file system) – and verifies every md5 against the stage. Never touches the servers.
#   4. applies mat_terrazzo_patch.py to the SOURCE library web3d/mat/materials.json + web3d/mat/tex (backup
#      web3d/mep/backup/mat_materials.before-terrazzo2611[.N].json first; skipped if already patched) so that
#      web3d/build_site.py keeps the 26/11 change; same for the 26/11 corridor tile (3d/work/p2611/p2611_mat_patch.py,
#      backup mat_materials.before-p2611[.N].json).
# Usage: wc5_promote.sh
#   test only: WC5_STAGE / WC5_SITE / WC5_SRC_MAT / WC5_BK point the stage / site / source mat dir / backup dir elsewhere.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(cd "$HERE/../.." && pwd)"
SITE="${WC5_SITE:-$WORK/web3d/site}"
STAGE="${WC5_STAGE:-$WORK/wc5/stage}"
BK="${WC5_BK:-$WORK/web3d/mep/backup}"
SRC_MAT="${WC5_SRC_MAT:-$WORK/web3d/mat}"
TEX="tile_60415.jpg gach_terrazzo_san_3060.jpg gach_terrazzo_tuong_3060.jpg gach_terrazzo_ad65077.jpg than_tre_xanh_dam.jpg than_tre_sage.jpg than_tre_xam.jpg"   # + 28/11 PN3 than tre (p2811) + 29/11 grey
[ -f "$STAGE/SOURCE_MD5" ] || { echo "stage/SOURCE_MD5 missing – run wc5_build.sh first"; exit 1; }
[ "$(wc -l < "$STAGE/SOURCE_MD5" | tr -d ' ')" = 3 ] || { echo "stage/SOURCE_MD5 is from an older build (no materials.json) – run wc5_build.sh again"; exit 1; }
for f in scene.json index.html mat/materials.json; do [ -s "$STAGE/$f" ] || { echo "stage/$f missing"; exit 1; }; done
for t in $TEX; do [ -s "$STAGE/mat/tex/$t" ] || { echo "stage/mat/tex/$t missing"; exit 1; }; done
now="$(md5 -q "$SITE/scene.json" "$SITE/index.html" "$SITE/mat/materials.json")"
if [ "$now" != "$(cat "$STAGE/SOURCE_MD5")" ]; then
  echo "site changed since the stage was built – run wc5_build.sh again"; exit 1
fi
sfx=""; n=1
while [ -e "$BK/site_scene.before-wc5$sfx.json" ] || [ -e "$BK/site_index.before-wc5$sfx.html" ] || [ -e "$BK/site_materials.before-wc5$sfx.json" ]; do
  sfx=".$n"; n=$((n+1))
done
cp -p "$SITE/scene.json" "$BK/site_scene.before-wc5$sfx.json"
cp -p "$SITE/index.html" "$BK/site_index.before-wc5$sfx.html"
cp -p "$SITE/mat/materials.json" "$BK/site_materials.before-wc5$sfx.json"
echo "backup: $BK/site_scene.before-wc5$sfx.json · site_index.before-wc5$sfx.html · site_materials.before-wc5$sfx.json"
for t in $TEX; do
  cp "$STAGE/mat/tex/$t" "$SITE/mat/tex/$t.tmp" && mv "$SITE/mat/tex/$t.tmp" "$SITE/mat/tex/$t"
done
cp "$STAGE/mat/materials.json" "$SITE/mat/materials.json.tmp" && mv "$SITE/mat/materials.json.tmp" "$SITE/mat/materials.json"
cp "$STAGE/index.html" "$SITE/index.html.tmp" && mv "$SITE/index.html.tmp" "$SITE/index.html"
cp "$STAGE/scene.json" "$SITE/scene.json.tmp" && mv "$SITE/scene.json.tmp" "$SITE/scene.json"
for f in scene.json index.html mat/materials.json $(for t in $TEX; do echo "mat/tex/$t"; done); do
  a="$(md5 -q "$STAGE/$f")"; b="$(md5 -q "$SITE/$f")"
  [ "$a" = "$b" ] && echo "live $f $b" || { echo "MISMATCH $f stage $a live $b"; exit 1; }
done
# 4. source library for web3d/build_site.py (site/ is already live at this point)
chk="$SRC_MAT/materials.json.check.tmp"
cp "$SRC_MAT/materials.json" "$chk"
python3 "$HERE/mat_terrazzo_patch.py" "$chk" "$SRC_MAT/tex" >/dev/null   # also (re)writes the 2 textures in $SRC_MAT/tex
if cmp -s "$SRC_MAT/materials.json" "$chk"; then
  rm -f "$chk"
  echo "source $SRC_MAT/materials.json already patched"
else
  rm -f "$chk"
  s2=""; n=1
  while [ -e "$BK/mat_materials.before-terrazzo2611$s2.json" ]; do s2=".$n"; n=$((n+1)); done
  cp -p "$SRC_MAT/materials.json" "$BK/mat_materials.before-terrazzo2611$s2.json"
  echo "backup: $BK/mat_materials.before-terrazzo2611$s2.json"
  python3 "$HERE/mat_terrazzo_patch.py" "$SRC_MAT/materials.json" "$SRC_MAT/tex"
fi
# 26/11 corridor tile (p2611_mat_patch.py) on the source library too
chk="$SRC_MAT/materials.json.check.tmp"
cp "$SRC_MAT/materials.json" "$chk"
python3 "$WORK/p2611/p2611_mat_patch.py" "$chk" "$SRC_MAT/tex" >/dev/null
if cmp -s "$SRC_MAT/materials.json" "$chk"; then
  rm -f "$chk"; echo "source $SRC_MAT/materials.json already has the p2611 corridor tile"
else
  rm -f "$chk"
  s3=""; n=1
  while [ -e "$BK/mat_materials.before-p2611$s3.json" ]; do s3=".$n"; n=$((n+1)); done
  cp -p "$SRC_MAT/materials.json" "$BK/mat_materials.before-p2611$s3.json"
  echo "backup: $BK/mat_materials.before-p2611$s3.json"
  python3 "$WORK/p2611/p2611_mat_patch.py" "$SRC_MAT/materials.json" "$SRC_MAT/tex"
fi
for t in gach_terrazzo_san_3060.jpg gach_terrazzo_tuong_3060.jpg gach_terrazzo_ad65077.jpg; do
  [ "$(md5 -q "$STAGE/mat/tex/$t")" = "$(md5 -q "$SRC_MAT/tex/$t")" ] && echo "source tex/$t = live" || echo "NOTE: source tex/$t differs from live"
done
[ "$(md5 -q "$SRC_MAT/materials.json")" = "$(md5 -q "$SITE/mat/materials.json")" ] \
  && echo "source materials.json = live ($(md5 -q "$SITE/mat/materials.json"))" \
  || echo "NOTE: source materials.json differs from live (source had other changes) – both carry the terrazzo patch"
