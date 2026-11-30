"""Shared helpers for MEP digitising of 'HO SO THI CONG 20.5.2023.pdf'.
- VNI / TCVN3 legacy text decoding
- page text spans (decoded) and vector drawings
- affine fitting (pt -> scene metres)
"""
import unicodedata, json, math
import numpy as np
import pymupdf

PDF = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
MEP = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep'
DPI = 220
PX_PER_PT = DPI / 72.0

_ACU, _GRA, _HOOK, _TIL, _DOT = '́', '̀', '̉', '̃', '̣'
_CIR, _BRE = '̂', '̆'
_VNI_COMB = {
    'ù': _ACU, 'ø': _GRA, 'û': _HOOK, 'õ': _TIL, 'ï': _DOT,
    'â': _CIR, 'ê': _BRE,
    'á': _CIR + _ACU, 'à': _CIR + _GRA, 'å': _CIR + _HOOK, 'ã': _CIR + _TIL, 'ä': _CIR + _DOT,
    'é': _BRE + _ACU, 'è': _BRE + _GRA, 'ú': _BRE + _HOOK, 'ü': _BRE + _TIL, 'ë': _BRE + _DOT,
}
_VNI_COMB.update({k.upper(): v for k, v in list(_VNI_COMB.items())})
_VNI_SINGLE = {'ô': 'ơ', 'ö': 'ư', 'ñ': 'đ', 'ì': 'ì', 'í': 'í', 'æ': 'ỉ', 'ó': 'ĩ', 'ò': 'ị', 'î': 'ỵ',
               'Ô': 'Ơ', 'Ö': 'Ư', 'Ñ': 'Đ', 'Ì': 'Ì', 'Í': 'Í', 'Æ': 'Ỉ', 'Ó': 'Ĩ', 'Ò': 'Ị', 'Î': 'Ỵ'}


def vni(s):
    out = []
    for ch in s:
        if ch in _VNI_COMB and out and out[-1][-1:].isalpha():
            out[-1] = unicodedata.normalize('NFC', unicodedata.normalize('NFD', out[-1]) + _VNI_COMB[ch])
        elif ch in _VNI_SINGLE:
            out.append(_VNI_SINGLE[ch])
        else:
            out.append(ch)
    return unicodedata.normalize('NFC', ''.join(out))


_TCVN3 = dict(zip(
    '¸µ¶·¹¨¾»¼½Æ©ÊÇÈÉË®ÐÌÎÏÑªÕÒÓÔÖÝ×ØÜÞãßáâä«èåæçé¬íêëìîóïñòô\xadøõö÷ùýúûüþ¡¢£¤¥¦§',
    'áàảãạăắằẳẵặâấầẩẫậđéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵĂÂÊÔƠƯĐ'))


def tcvn3(s, upper=False):
    r = ''.join(_TCVN3.get(c, c) for c in s)
    return r.upper() if upper else r


def decode_span(text, font):
    f = font.lower()
    if f.startswith('vni'):
        return vni(text)
    if '.vn' in f or f.startswith('vn'):
        return tcvn3(text, upper=f.rstrip('-bold').endswith('h'))
    return text


def open_page(p):
    doc = pymupdf.open(PDF)
    return doc, doc[p - 1]


def spans(page):
    res = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                t = decode_span(s['text'], s['font'])
                if t.strip():
                    res.append(dict(text=t, raw=s['text'], font=s['font'], size=s['size'], bbox=s['bbox'], dir=l['dir']))
    return res


def fit_affine(src, dst):
    """src: Nx2 (pt), dst: Nx2 (m). returns 2x3 matrix M with dst = M @ [x,y,1]."""
    src = np.asarray(src, float); dst = np.asarray(dst, float)
    A = np.hstack([src, np.ones((len(src), 1))])
    M, *_ = np.linalg.lstsq(A, dst, rcond=None)
    M = M.T
    res = A @ M.T - dst
    return M, float(np.sqrt((res ** 2).sum(1)).max()), res


def apply(M, x, y):
    return (M[0][0] * x + M[0][1] * y + M[0][2], M[1][0] * x + M[1][1] * y + M[1][2])


def inverse(M):
    M = np.asarray(M, float)
    A = M[:, :2]; t = M[:, 2]
    Ai = np.linalg.inv(A)
    return np.hstack([Ai, (-Ai @ t)[:, None]])


def item_segments(it):
    """Return list of (x0,y0,x1,y1) segments (pt) for a drawing item."""
    k = it[0]
    if k == 'l':
        return [(it[1].x, it[1].y, it[2].x, it[2].y)]
    if k == 'c':
        p = [it[1], it[2], it[3], it[4]]
        out = []; prev = p[0]
        for i in range(1, 9):
            t = i / 8
            x = (1 - t) ** 3 * p[0].x + 3 * (1 - t) ** 2 * t * p[1].x + 3 * (1 - t) * t * t * p[2].x + t ** 3 * p[3].x
            y = (1 - t) ** 3 * p[0].y + 3 * (1 - t) ** 2 * t * p[1].y + 3 * (1 - t) * t * t * p[2].y + t ** 3 * p[3].y
            out.append((prev.x if hasattr(prev, 'x') else prev[0], prev.y if hasattr(prev, 'y') else prev[1], x, y)); prev = (x, y)
        return out
    if k == 're':
        r = it[1]; c = [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
        return [(*c[i], *c[(i + 1) % 4]) for i in range(4)]
    if k == 'qu':
        q = it[1]; c = [(q.ul.x, q.ul.y), (q.ur.x, q.ur.y), (q.lr.x, q.lr.y), (q.ll.x, q.ll.y)]
        return [(*c[i], *c[(i + 1) % 4]) for i in range(4)]
    return []


def drawing_segments(d):
    out = []
    for it in d['items']:
        out += item_segments(it)
    return out
