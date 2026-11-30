"""Decode legacy Vietnamese font encodings found in the APE 2023 PDF.

VNI (fonts VNI-*):   base letter followed by mark characters, e.g. 'THOAÙT NÖÔÙC' -> 'THOÁT NƯỚC'
TCVN3/ABC (fonts .Vn*): one byte per precomposed letter, e.g. 'THO¸T N¦íC' -> 'THOÁT NƯỚC'
Fonts whose name ends in 'H' (VnArialNarrowH, VnAvantH ...) are the upper-case TCVN3 faces:
lower-case code points render as capitals, so decode then .upper().
"""
import unicodedata

ACUTE, GRAVE, HOOK, TILDE, DOT = '́', '̀', '̉', '̃', '̣'
CIRC, BREVE, HORN = '̂', '̆', '̛'

# ---- VNI ---------------------------------------------------------------
_VNI_MARK = {  # trailing char -> combining marks (applied to the previous base letter)
    'ù': ACUTE, 'ø': GRAVE, 'û': HOOK, 'õ': TILDE, 'ï': DOT,
    'â': CIRC, 'ê': BREVE,
    'á': CIRC + ACUTE, 'à': CIRC + GRAVE, 'å': CIRC + HOOK, 'ã': CIRC + TILDE, 'ä': CIRC + DOT,
    'é': BREVE + ACUTE, 'è': BREVE + GRAVE, 'ú': BREVE + HOOK, 'ü': BREVE + TILDE, 'ë': BREVE + DOT,
}
_VNI_STANDALONE = {'ô': 'ơ', 'ö': 'ư', 'ñ': 'đ', 'æ': 'ỉ', 'ó': 'ĩ', 'ò': 'ị'}


def decode_vni(s):
    out = []
    for ch in s:
        lo = ch.lower()
        up = ch != lo
        if lo in _VNI_MARK and out and out[-1][-1:].isalpha():
            out[-1] = out[-1] + _VNI_MARK[lo]
            continue
        if lo in _VNI_STANDALONE:
            c = _VNI_STANDALONE[lo]
            out.append(c.upper() if up else c)
            continue
        out.append(ch)
    return unicodedata.normalize('NFC', ''.join(out))


# ---- TCVN3 (ABC) -------------------------------------------------------
_TCVN3 = {
    0xA1: 'Ă', 0xA2: 'Â', 0xA3: 'Ê', 0xA4: 'Ô', 0xA5: 'Ơ', 0xA6: 'Ư', 0xA7: 'Đ',
    0xA8: 'ă', 0xA9: 'â', 0xAA: 'ê', 0xAB: 'ô', 0xAC: 'ơ', 0xAD: 'ư', 0xAE: 'đ',
    0xB5: 'à', 0xB6: 'ả', 0xB7: 'ã', 0xB8: 'á', 0xB9: 'ạ',
    0xBB: 'ằ', 0xBC: 'ẳ', 0xBD: 'ẵ', 0xBE: 'ắ', 0xC6: 'ặ',
    0xC7: 'ầ', 0xC8: 'ẩ', 0xC9: 'ẫ', 0xCA: 'ấ', 0xCB: 'ậ',
    0xCC: 'è', 0xCE: 'ẻ', 0xCF: 'ẽ', 0xD0: 'é', 0xD1: 'ẹ',
    0xD2: 'ề', 0xD3: 'ể', 0xD4: 'ễ', 0xD5: 'ế', 0xD6: 'ệ',
    0xD7: 'ì', 0xD8: 'ỉ', 0xDC: 'ĩ', 0xDD: 'í', 0xDE: 'ị',
    0xDF: 'ò', 0xE1: 'ỏ', 0xE2: 'õ', 0xE3: 'ó', 0xE4: 'ọ',
    0xE5: 'ồ', 0xE6: 'ổ', 0xE7: 'ỗ', 0xE8: 'ố', 0xE9: 'ộ',
    0xEA: 'ờ', 0xEB: 'ở', 0xEC: 'ỡ', 0xED: 'ớ', 0xEE: 'ợ',
    0xEF: 'ù', 0xF1: 'ủ', 0xF2: 'ũ', 0xF3: 'ú', 0xF4: 'ụ',
    0xF5: 'ừ', 0xF6: 'ử', 0xF7: 'ữ', 0xF8: 'ứ', 0xF9: 'ự',
    0xFA: 'ỳ', 0xFB: 'ỷ', 0xFC: 'ỹ', 0xFD: 'ý', 0xFE: 'ỵ',
}


def decode_tcvn3(s, upper=False):
    r = ''.join(_TCVN3.get(ord(c), c) if ord(c) < 256 else c for c in s)
    return r.upper() if upper else r


def decode_span(text, font):
    """Decode a PyMuPDF span according to its font name."""
    f = font or ''
    if f.startswith('VNI'):
        return decode_vni(text)
    if f.startswith('Vn') or f.startswith('.Vn'):
        return decode_tcvn3(text, upper=f.rstrip().endswith('H'))
    return text


if __name__ == '__main__':
    for t, f in [('THOAÙT NÖÔÙC', 'VNI-Helve'), ('èNG THO¸T N¦íC NG¦NG', 'VnArialNarrowH'),
                 ('Thi coâng theo kích thöôùc ñaõ ñöôïc', 'VNI-Helve-Condense'),
                 ('xaùc  ñònh ôû BV,khi khoâng  hôïp lyù', 'VNI-Helve-Condense'),
                 ('phaûi  thoâng  baùo ñeå kòp  thay ñoåi', 'VNI-Helve-Condense'),
                 ('QUAÛN LÍ KÓ THUAÄT', 'VNI-Helve-Condense'), ('NHAØ ÔÛ GIA ÑÌNH', 'VNI-Helve-Condense')]:
        print(t, '->', decode_span(t, f))
