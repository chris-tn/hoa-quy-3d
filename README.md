# Hòa Quý 3D – mô hình 3D cải tạo nhà lô 113-114 B2-135 Hòa Quý, Đà Nẵng

Repo riêng tư (private) chứa trang xem 3D trên web của dự án cải tạo nhà 2 tầng → 3 tầng (5 căn hộ + văn phòng),
cùng các script dựng / vá mô hình. Cấu trúc thư mục giữ đúng như thư mục làm việc gốc `3d/work/`, nên các script build
chạy được bằng đường dẫn tương đối (`wc5/tools/wc5_build.sh` dùng `WORK = tools/../..` và `SITE = $WORK/web3d/site`).

## Trang xem 3D gồm gì

- **`web3d/site/index.html`** – trình xem gói trong một file: three.js **r128** (cdnjs) + OrbitControls 0.128.0 (jsdelivr),
  toàn bộ giao diện và JS viết tay nằm trong file này. Các chế độ: 3D / mặt bằng / mặt tiền / mặt sau, Kết cấu / Vật liệu,
  điện nước hiện trạng + đề xuất, WC mới, tường mới / cũ, bếp các căn, "Người đi".
- **`web3d/site/scene.json`** – toàn bộ mô hình (tường, cửa, sàn, dầm, khung thép, nội thất, điện nước, góc nhìn…).
- **`web3d/site/mat/materials.json` + `mat/tex/*.jpg`** – thư viện vật liệu cho chế độ "Vật liệu" (88 vật liệu, 24 texture).
- **Chuỗi patch:** trang đang chạy = bản gốc + một chuỗi script vá theo từng quyết định của chủ nhà (WC5 25–26/11, bếp,
  hút mùi, tường mới / cũ, PN3 than tre, thiết bị, cửa 920/710…). Mỗi patch **idempotent** (chạy lần hai trên kết quả
  không đổi gì), nên build lại trên site hiện tại ra đúng cùng md5.
- Các bản phương án cũ (đóng băng, không vá nữa): `site/ban-truoc/`, `site/co-pn3/` (PA A – có PN3; bên trong có bản lưu
  `v18_truoc_hanh_lang_1m/`), `site/ko-pn3/` (PA B – không PN3), `site/pn3-pk/` (PA C – PN3 phía phòng khách), `site/pn3-giua/`.

## Sơ đồ thư mục

```
web3d/
  site/                     trang đang chạy (index.html, scene.json, mat/) + 5 bản phương án cũ
  index.html, scene.json    bản nguồn (chưa bọc) cho build_site.py – cây PA A từ build_scene.py (16/11)
  mat/                      thư viện vật liệu nguồn (materials.json + tex/) – build_site.py và bước 4 của wc5_promote.sh dùng
  build_scene.py            dựng scene.json từ dữ liệu bản vẽ 2D / khối lượng (dữ liệu đầu vào KHÔNG có trong repo)
  build_site.py             bọc index.html + chép scene/mat ra một thư mục site (chặn ghi đè site/ gốc nếu thiếu --root)
  serve_site.py             server tĩnh 127.0.0.1:8800, no-cache
  serve_site_auth.py        server có ô mật khẩu (cổng 8801) – đọc mật khẩu từ file web3d/.site_auth (KHÔNG có trong repo)
  mat_kimsa_patch.py        vá vật liệu đá đen kim sa bếp T1 (25/11, đã nằm sẵn trong site)
  plot_check.py             ảnh kiểm tra mặt bằng từ scene.json
  mep/                      điện nước: *.json (hiện trạng + đề xuất), mep_merge.py, mep_patch_index.py, tools/ (dựng / kiểm)
  mep/backup/               (trống, có .gitkeep) – wc5_promote.sh ghi bản lưu site cũ vào đây
  PROGRESS.md               nhật ký toàn bộ thay đổi 3D theo ngày giờ
wc5/                        WC 5 căn (FOTARI, gạch terrazzo): wc_layout.json, vanity_2611.json, wc_site.json, spec.*, tom_tat.md
  tools/                    wc5_build.sh, wc5_promote.sh, wc5_scene_patch.py, wc5_patch_index.py, mat_terrazzo_patch.py,
                            make_tile_*.py, wc_layout.py, wc_draw.py, QA *.cjs
p2611/                      26–27/11: hút mùi + hành lang (hoods.json), tường mới / cũ (wallnew), tường cũ giữ lại (wallold2711)
p2811/                      28/11: PN3 tầng 1 ốp than tre (pn3t1.json)
p2911/                      29/11: bếp (kitchens.json), tủ lạnh / máy giặt (appliances.json), chiếu thang (landings.json),
                            bàn ăn T1 (t1_dining.json), "Người đi" (walk_patch_index.py)
p3011/                      30/11: tường T1 + chuẩn cửa 920 / WC 710 (gen_doors3011.py → walls3011.json)
ban_ve_2d/
  cad2d.py                  thư viện vẽ 2D (ve_alc_T1_T2.py import)
  alc_thi_cong_3011/        bản vẽ vị trí lắp tường ALC T1 + T2 (30/11): script, alc_walls_3011.json, 3 file PDF
skills/dung-nha-3d-threejs/ skill Claude Code "dựng nhà 3D bằng three.js" (SKILL.md + references/*.md) – thêm riêng
```

## Xem tại máy

```bash
cd web3d/site && python3 -m http.server 8000
# mở http://localhost:8000/   (bản phương án cũ: http://localhost:8000/ko-pn3/ …)
# hoặc: python3 web3d/serve_site.py 8800   (no-cache, chỉ 127.0.0.1)
```

Cần mạng để tải three.js từ cdnjs / jsdelivr.

## Build lại

Cần `python3` (numpy, Pillow; vài tool cần thêm shapely, matplotlib) và `node` (các patch index chạy `node --check`).

```bash
WC5_STAGE=/tmp/stage bash wc5/tools/wc5_build.sh      # chỉ ĐỌC web3d/site, ghi ra /tmp/stage (+ /tmp/stage.tmp lúc chạy)
WC5_STAGE=/tmp/stage bash wc5/tools/wc5_promote.sh    # đưa stage lên web3d/site (lưu bản cũ vào web3d/mep/backup/)
```

- Bỏ `WC5_STAGE` thì stage nằm ở `wc5/stage/` (đã có trong .gitignore).
- `wc5_build.sh` lấy chính `web3d/site` làm gốc rồi chạy cả chuỗi patch + kiểm idempotent; `stage/SOURCE_MD5` ghi md5 của
  site lúc build – `wc5_promote.sh` từ chối nếu site đã đổi sau đó.
- Đổi một quyết định = sửa file json cấu hình của patch đó (vd. `p2911/kitchens.json`) → build → kiểm → promote.
- `wc5_promote.sh` bước 4 còn vá thư viện nguồn `web3d/mat/` (terrazzo + gạch hành lang) để `build_site.py` giữ thay đổi.

### Thứ tự chuỗi patch (theo `wc5/tools/wc5_build.sh`)

| # | Script | Ghi vào | Cấu hình |
|---|--------|---------|----------|
| 1 | `wc5/tools/make_tile_60415.py` | `mat/tex/tile_60415.jpg` | – |
| 2 | `wc5/tools/mat_terrazzo_patch.py` | materials + texture terrazzo sàn / tường 30×60 | (dùng `make_tile_terrazzo.py`) |
| 3 | `p2611/p2611_mat_patch.py` | materials + gạch hành lang AD65077 | `p2611/hoods.json` |
| 4 | `wc5/tools/wc5_scene_patch.py` | scene | `wc5/wc_layout.json`, `wc5/vanity_2611.json` |
| 5 | `wc5/tools/wc5_patch_index.py` | index (khối WC5) | – |
| 6 | `p2911/kitchen_scene_patch.py` | scene (quầy 0,90, bếp A, D) – trước p2611 | `p2911/kitchens.json` |
| 7 | `p2611/p2611_scene_patch.py` + `p2611/p2611_patch_index.py` | scene (hút mùi 6 bếp, hành lang) + index (khối P2611) | `p2611/hoods.json` |
| 8 | `p2611/wallold2711_scene_patch.py` | scene (tường cũ giữ lại) | trong script |
| 9 | `p3011/walls3011_scene_patch.py` | scene (tường T1, cửa 920 / 710) | `p3011/walls3011.json` |
| 10 | `p2611/wallnew_patch_index.py` | index (khối WALLNEW, trước P2611) | – |
| 11 | `p2811/pn3t1_mat_patch.py`, `pn3t1_scene_patch.py`, `pn3t1_patch_index.py` | materials + 3 texture than tre, scene (2 view), index (khối PN3T1, trước WALLNEW) | `p2811/pn3t1.json` |
| 12 | `p2911/appl_scene_patch.py` | scene (tủ lạnh, máy giặt) | `p2911/appliances.json` |
| 13 | `p2911/landing_scene_patch.py` | scene (chiếu thang – đã huỷ, danh sách trống nên chỉ gỡ) | `p2911/landings.json` |
| 14 | `p2911/t1_dining_scene_patch.py` | scene (bàn ăn T1 lên bán đảo bếp) – patch scene CUỐI | `p2911/t1_dining.json` |
| 15 | `p2911/p2911_patch_index.py` | index (khối P2911, trước PN3T1) | – |
| 16 | `p2911/walk_patch_index.py` | index (khối WALK, trước P2911) | – |

Sau đó: kiểm idempotent cả 3 patch vật liệu, kiểm mọi texture có mặt, ghi `SOURCE_MD5`.
Thứ tự khối trong `index.html`: … WC5 … `WALK` → `P2911` → `PN3T1` → `WALLNEW` → `P2611` → `boot()`.
Các khối MEP-2023 / MEP-DX (từ `web3d/mep/mep_patch_index.py`, `mep/tools/dx_integrate.py`) và vật liệu đá kim sa
(`web3d/mat_kimsa_patch.py`) đã nằm sẵn trong site, không chạy lại trong chuỗi này.

## Link nhanh (hash)

Hash ghép được với tầng (`-t1`, `-t2`, `-t3`, `-mai`, `-tat-ca`) và kiểu xem (`mat-bang-`, `mat-tien-`, `mat-sau-`, `3d-`):

- Vật liệu: `#vat-lieu`, `#mat-bang-vat-lieu-t3`, `#vat-lieu-pn3`, `#vat-lieu-pn3-bep`, `#vat-lieu-bep-t1`, `#vat-lieu-hanh-lang-t1`
- Bếp các căn: `#bep-a`, `#bep-b`, `#bep-d`, `#bep-e`, `#bep-g`, `#bep-t1`, `#hanh-lang-t1` (`#ban-an-t1` → `#bep-t1`)
- WC: `#wc-a`, `#wc-b`, `#wc-d`, `#wc-e`, `#wc-g`, `#wc-moi` (T3), `#wc-moi-t2`, `#mat-bang-wc-moi-t2`
- PN3 tầng 1: `#pn3`, `#pn3-bep`
- Người đi: `#nguoi-di`, `#nguoi-di-t2`, `#nguoi-di-t3-mat-nguoi`, `#nguoi-di-vat-lieu`
- Tường mới / cũ: `#tuong-moi`, `#tuong-moi-t3`, `#mat-bang-tuong-moi-t2`, `#vat-lieu-tuong-moi`, `#wc-moi-tuong-moi`
- Mặt đứng / mặt bằng: `#mat-sau`, `#mat-tien`, `#mat-bang-t1`, `#3d-t2`
- Điện nước: `#dien-nuoc`, `#mat-bang-dien-nuoc-t1`, `#de-xuat-dien-nuoc`, `#mat-bang-de-xuat-t2`, `#mat-bang-de-xuat-t3`
- Chiếu thang: `#chieu-toi-t2`, `#chieu-toi-t3` (đã huỷ lát, view vẫn còn)

## Riêng tư

- Repo **riêng tư**, không công khai.
- **Không có mật khẩu hay khoá nào trong repo.** `web3d/serve_site_auth.py` đọc mật khẩu từ `web3d/.site_auth` và khoá ký
  cookie từ `web3d/.site_secret`; hai file này chỉ có trên máy chạy server và nằm trong `.gitignore`. Trong bản ở repo,
  docstring của `serve_site_auth.py` đã xoá mật khẩu và link Funnel (chủ nhà có trích dẫn trong docstring bản gốc).
- Không có ảnh / tài liệu của chủ nhà (`inbox/`, api key), file Blender, ảnh render, ảnh chụp màn hình.
  Một số script và json chỉ nhắc tên file trong `inbox/` (để ghi nguồn), không chứa nội dung.
- `web3d/PROGRESS.md`, `wc5/tom_tat.md`, `wc5/review_3d_log.md` có ghi tên máy Tailscale Funnel của trang (trang đó vẫn cần mật khẩu).

## Không có trong repo (và lý do)

- `*.blend`, ảnh render Blender, `_shots*/`, `shot_*.png`, `wc5/shots3d/`, `wc5/check/`, `wc5/ban_ve/*.png`, `mep/shots`,
  `mep/check`: ảnh lớn / tái tạo được.
- `wc5/stage*`, `web3d/mep/backup/*`, các bản lưu `*.before-*`, `web3d/v*_truoc_*` (bản lưu site cũ), `__pycache__`, `mep/.venv`.
- `wc5/ref_spec/*.jpg` (trang catalogue nhà cung cấp), `wc5/bo_tri_4_WC.pdf`, `web3d/mep/pdf/` (bản vẽ điện nước gốc).
- Dữ liệu đầu vào của `build_scene.py` và `alc_walls_3011.py` (`ban_ve_2d/mat_bang/data`, `ban_ve_2d/data/kien_truc_2d.json`,
  `khoi_luong/…`) – hai script này chỉ để tham khảo, chạy lại cần thư mục làm việc gốc.
- Đường dẫn tuyệt đối máy gốc còn trong: `web3d/build_site.py`, `web3d/build_scene.py`, `wc5/tools/extract_site.py`,
  `wc5/tools/plot_site.py`, các QA `*.cjs` / `*.js` (Playwright), nhiều file `web3d/mep/tools/*.py`. Chuỗi `wc5_build.sh` /
  `wc5_promote.sh` thì không – chỉ dùng đường dẫn tương đối.

---

## English summary

Private repo for the **3D web viewer of the Hòa Quý house renovation** (Da Nang; 2 → 3 storeys, 5 flats + office).
The viewer is a single-file **three.js r128** page (`web3d/site/index.html`) that loads `scene.json` (the whole model) and
`mat/materials.json` + `mat/tex/*.jpg` (material library). The live site is the base model plus a **chain of idempotent
patch scripts**, one per owner decision (`wc5/`, `p2611/`, `p2811/`, `p2911/`, `p3011/`); the folder layout mirrors the
original `3d/work/` so the build scripts' relative paths keep working.

- View: `cd web3d/site && python3 -m http.server 8000`, open `http://localhost:8000/`.
- Rebuild: `WC5_STAGE=/tmp/stage bash wc5/tools/wc5_build.sh` (reads `web3d/site` only, writes the stage), then
  `WC5_STAGE=/tmp/stage bash wc5/tools/wc5_promote.sh` (deploys the stage to `web3d/site`, backups in `web3d/mep/backup/`).
  Needs python3 (numpy, Pillow) and node. Rebuilding an unchanged site gives byte-identical files.
- Hash links: `#vat-lieu`, `#bep-a`…`#bep-g`, `#wc-a`…`#wc-g`, `#nguoi-di`, `#tuong-moi`, `#mat-sau`, … (see above).
- Privacy: no passwords or keys are committed. `serve_site_auth.py` reads its password from a local `web3d/.site_auth`
  file that is not in the repo (git-ignored, together with `.site_secret`, `inbox/`, `*.blend`, renders and stage dirs).
