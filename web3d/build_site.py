# Build a served copy of the viewer: wrapper (+ inline favicon) + unwrapped source, plus scene.json and mat/ runtime files.
import sys, os, shutil, json
W = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d'
out = sys.argv[1]
# 16/11 chủ nhà: "phương án bản trước hãy để mặc định url" → site/ gốc = bản /ban-truoc/ (scene 0dec9982); cây chính (PA A) chỉ deploy vào site/co-pn3.
if os.path.realpath(out) == os.path.realpath(os.path.join(W, 'site')) and '--root' not in sys.argv:
    sys.exit('DỪNG: site/ gốc đang là bản trước (mặc định theo chủ nhà 16/11). Deploy PA A: python3 build_site.py site/co-pn3 (thêm --root nếu chủ nhà đổi lại mặc định).')
os.makedirs(os.path.join(out, 'mat', 'tex'), exist_ok=True)
src = open(os.path.join(W, 'index.html'), encoding='utf-8').read()
ico = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 26 26'%3E%3Crect width='26' height='26' rx='5' fill='%23EEF0EC'/%3E"
       "%3Cpath d='M3 23V12.5L13 4l10 8.5V23M3 23h20M8 23v-6.5h4V23' fill='none' stroke='%231E2A2F' stroke-width='1.8' stroke-linejoin='round'/%3E"
       "%3Ccircle cx='13' cy='4.2' r='1.8' fill='%23D9822B'/%3E%3C/svg%3E")
head = ('<!doctype html>\n<html lang="vi"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<link rel="icon" href="' + ico + '">'
        '<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
        'body{margin:0;font:14px system-ui,-apple-system,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style></head><body>\n')
html = head + src + '\n</body></html>\n'
tmp = os.path.join(out, 'index.html.tmp'); open(tmp, 'w', encoding='utf-8').write(html); os.replace(tmp, os.path.join(out, 'index.html'))
shutil.copyfile(os.path.join(W, 'scene.json'), os.path.join(out, 'scene.json'))
shutil.copyfile(os.path.join(W, 'mat', 'materials.json'), os.path.join(out, 'mat', 'materials.json'))
lib = json.load(open(os.path.join(W, 'mat', 'materials.json'), encoding='utf-8'))
texs = sorted({m['texture'] for m in lib['materials'] if m.get('texture')})
for t in texs: shutil.copyfile(os.path.join(W, 'mat', t), os.path.join(out, 'mat', t))
print(len(html.encode()), 'bytes index;', len(texs), 'textures')
