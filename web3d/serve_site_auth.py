# -*- coding: utf-8 -*-
"""Server tĩnh cho web3d/site/ CÓ mật khẩu – dùng cho link public qua Tailscale Funnel.
Chủ nhà 09/11 21:47: "public <link Tailscale Funnel> với pass basic đc ko";
21:52 "cần mật khẩu thôi: <mật khẩu – xem web3d/.site_auth, không có trong repo>"; 21:53 "dùng 1 ô <mật khẩu – xem web3d/.site_auth, không có trong repo>" → trang đăng nhập 1 ô mật khẩu (không dùng hộp Basic 2 ô).
  python3 serve_site_auth.py [port=8801]
Mật khẩu: web3d/.site_auth (dòng "user:password" – chỉ lấy phần mật khẩu; chmod 600, KHÔNG nằm trong site/).
Khoá ký cookie: web3d/.site_secret (tự tạo, chmod 600) → khởi động lại không bị đăng xuất; đổi mật khẩu = mọi cookie cũ mất hiệu lực.
Server 8800 (không mật khẩu, chỉ 127.0.0.1) giữ nguyên cho việc kiểm tra nội bộ."""
import hashlib, hmac, html, http.server, os, secrets, socketserver, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, 'site')
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8801
with open(os.path.join(HERE, '.site_auth'), encoding='utf-8') as f:
    PASSWORD = f.read().strip().split(':', 1)[-1].encode('utf-8')
SECRET_PATH = os.path.join(HERE, '.site_secret')
if not os.path.exists(SECRET_PATH):
    old = os.umask(0o077)
    with open(SECRET_PATH, 'w') as f:
        f.write(secrets.token_hex(32))
    os.umask(old)
with open(SECRET_PATH) as f:
    SECRET = f.read().strip().encode()
TOKEN = hmac.new(SECRET, b'hq-site:' + PASSWORD, hashlib.sha256).hexdigest()
COOKIE = 'hq_auth'
MAX_AGE = 30 * 24 * 3600

LOGIN_HTML = '''<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><title>Nhà Hòa Quý</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M3 11 12 4l9 7v9H3z' fill='none' stroke='%23222' stroke-width='2'/%3E%3C/svg%3E">
<style>
:root{--bg:#f4f3ef;--card:#fff;--ink:#1d2327;--mute:#6b7177;--line:#d9d6cf;--acc:#1d2327;--accInk:#fff;--err:#b3261e}
@media (prefers-color-scheme:dark){:root{--bg:#15181b;--card:#1f2327;--ink:#eceae4;--mute:#9aa0a6;--line:#343a40;--acc:#eceae4;--accInk:#15181b;--err:#f2b8b5}}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{background:var(--bg);color:var(--ink);font:16px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
display:flex;align-items:center;justify-content:center;padding:16px}
form{width:100%;max-width:340px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:24px 20px}
h1{font-size:20px;margin:0 0 4px}p{margin:0 0 18px;color:var(--mute);font-size:14px}
input{width:100%;font-size:17px;padding:12px 14px;border:1px solid var(--line);border-radius:10px;background:transparent;color:var(--ink);outline:none}
input:focus{border-color:var(--ink)}
button{width:100%;margin-top:12px;font-size:16px;font-weight:600;padding:12px;border:0;border-radius:10px;background:var(--acc);color:var(--accInk);cursor:pointer}
.err{color:var(--err);font-size:14px;margin:10px 0 0}
</style></head><body>
<form method="post" action="/__login" autocomplete="on">
<h1>Nhà Hòa Quý</h1><p>lô 113-114 B2-135 · mô hình 3D</p>
<input type="password" name="pw" placeholder="Mật khẩu" autofocus autocomplete="current-password" aria-label="Mật khẩu">
<input type="hidden" name="next" value="%NEXT%">
<button type="submit">Vào xem</button>%ERR%
</form></body></html>'''


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.html': 'text/html; charset=utf-8', '.json': 'application/json; charset=utf-8',
                      '.js': 'text/javascript; charset=utf-8', '.jpg': 'image/jpeg', '.webp': 'image/webp'}

    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('X-Robots-Tag', 'noindex, nofollow')
        self.send_header('X-Content-Type-Options', 'nosniff')
        super().end_headers()

    def _authorized(self):
        for part in self.headers.get('Cookie', '').split(';'):
            k, _, v = part.strip().partition('=')
            if k == COOKIE and hmac.compare_digest(v.encode(), TOKEN.encode()):
                return True
        return False

    def _send(self, code, body, ctype='text/html; charset=utf-8', extra=()):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def _login_page(self, err=False, nxt='/'):
        page = LOGIN_HTML.replace('%NEXT%', html.escape(nxt, quote=True)).replace(
            '%ERR%', '<div class="err">Sai mật khẩu, anh/chị thử lại.</div>' if err else '')
        self._send(401 if err else 200, page.encode('utf-8'), extra=(('Cache-Control', 'no-store'),))

    def _gate(self):
        path = urllib.parse.urlsplit(self.path).path
        if path == '/robots.txt':
            self._send(200, b'User-agent: *\nDisallow: /\n', 'text/plain'); return False
        if self._authorized():
            return True
        last = path.rsplit('/', 1)[-1]
        if last == '' or last.endswith('.html') or '.' not in last:   # cả link phương án /ko-pn3/… (12/11) → hiện ô mật khẩu, đăng nhập xong quay lại đúng link
            self._login_page(nxt=self.path)
        else:
            self._send(401, 'Cần mật khẩu.'.encode('utf-8'), 'text/plain; charset=utf-8')
        return False

    def do_GET(self):
        if self._gate():
            super().do_GET()

    def do_HEAD(self):
        if self._gate():
            super().do_HEAD()

    def do_POST(self):
        if urllib.parse.urlsplit(self.path).path != '/__login':
            return self._send(404, b'')
        n = min(int(self.headers.get('Content-Length') or 0), 4096)
        form = urllib.parse.parse_qs(self.rfile.read(n).decode('utf-8', 'replace'))
        pw = (form.get('pw') or [''])[0].encode('utf-8')
        nxt = (form.get('next') or ['/'])[0]
        if not nxt.startswith('/') or nxt.startswith('//'):
            nxt = '/'
        if hmac.compare_digest(pw, PASSWORD):
            cookie = f'{COOKIE}={TOKEN}; Max-Age={MAX_AGE}; Path=/; HttpOnly; Secure; SameSite=Lax'
            return self._send(303, b'', extra=(('Location', nxt), ('Set-Cookie', cookie)))
        time.sleep(1.0)                      # làm chậm dò mật khẩu
        self._login_page(err=True, nxt=nxt)

    def list_directory(self, path):          # không liệt kê thư mục
        self.send_error(404)
        return None


socketserver.TCPServer.allow_reuse_address = True
with socketserver.ThreadingTCPServer(('127.0.0.1', PORT), H) as s:
    s.serve_forever()
