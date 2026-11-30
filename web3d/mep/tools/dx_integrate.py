#!/usr/bin/env python3
"""MEP-DX integrate (24/11/2026): rebuild the DEFAULT viewer (site/scene.json + site/index.html) from the pre-MEP backups
with the 2023 layer AND the proposal for the new T2–T3 (mep_merge.py + mep_patch_index.py), validate, then replace both
site files atomically (.tmp in site/ + os.replace). Other site versions and web3d/index.html are not touched.

Usage:  dx_integrate.py [--dry-run]

Checks before anything is replaced:
  * scene JSON parses, integer ids unique over every list, mep (2023) + mep_dx (proposal) present, dx ids above the 2023 ids;
  * the 2023 part is unchanged: the same build with --only-2023 equals the 2023 baseline (mep/backup/site_*.mep2023-before-dx.*,
    i.e. the site files as they were before MEP-DX), and stripping the dx additions from the full scene gives that baseline;
  * idempotent: running mep_merge.py / mep_patch_index.py again on their own output changes nothing;
  * node --check on the main inline script (done by mep_patch_index.py; it aborts on a syntax error).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
SITE = os.path.join(WEB, 'site')
BK = os.path.join(MEP, 'backup')
SRC_SCENE, SRC_INDEX = os.path.join(BK, 'site_scene.before-mep.json'), os.path.join(BK, 'site_index.before-mep.html')
BASE_SCENE, BASE_INDEX = os.path.join(BK, 'site_scene.mep2023-before-dx.json'), os.path.join(BK, 'site_index.mep2023-before-dx.html')
PY = sys.executable


def run(*args):
    r = subprocess.run([PY] + list(args), capture_output=True, text=True)
    if r.returncode:
        sys.exit('FAILED: %s\n%s%s' % (' '.join(args), r.stdout, r.stderr))
    return r.stdout


def read(p, mode='r'):
    with open(p, mode, **({} if 'b' in mode else {'encoding': 'utf-8'})) as f:
        return f.read()


def strip_dx(S):
    S = json.loads(json.dumps(S))
    S.pop('mep_dx', None)
    S['layers'] = [l for l in S.get('layers', []) if not (isinstance(l, dict) and l.get('id') == 'mep_dx')]
    for k in [k for k in S.get('materials', {}) if k.startswith('mep_') and (k.endswith('_dx') or '_dx_' in k)]:
        del S['materials'][k]
    S.get('meta', {}).pop('mep_dx', None)
    return S


def main():
    tmp = tempfile.mkdtemp(prefix='dx_integrate_')
    try:
        sc, ix = os.path.join(tmp, 'scene.json'), os.path.join(tmp, 'index.html')
        sc23, ix23 = os.path.join(tmp, 'scene23.json'), os.path.join(tmp, 'index23.html')
        for a, b in ((SRC_SCENE, sc), (SRC_INDEX, ix), (SRC_SCENE, sc23), (SRC_INDEX, ix23)):
            shutil.copyfile(a, b)
        print(run(os.path.join(MEP, 'mep_merge.py'), sc).strip())
        print(run(os.path.join(MEP, 'mep_patch_index.py'), ix).splitlines()[-2])
        run(os.path.join(MEP, 'mep_merge.py'), sc23, '--only-2023')
        run(os.path.join(MEP, 'mep_patch_index.py'), ix23, '--only-2023')

        # 1. JSON + ids
        S = json.loads(read(sc))
        ids = [o['id'] for v in S.values() if isinstance(v, list) for o in v if isinstance(o, dict) and isinstance(o.get('id'), int)]
        assert len(ids) == len(set(ids)), 'duplicate integer ids'
        assert S.get('mep') and S.get('mep_dx'), 'mep / mep_dx missing'
        assert min(o['id'] for o in S['mep_dx']) > max(o['id'] for o in S['mep']), 'dx ids not above the 2023 range'
        print('scene: %d objects with int ids, unique; mep %d (ids %d–%d), mep_dx %d (ids %d–%d)' % (
            len(ids), len(S['mep']), S['mep'][0]['id'], S['mep'][-1]['id'], len(S['mep_dx']), S['mep_dx'][0]['id'], S['mep_dx'][-1]['id']))

        # 2. 2023 part unchanged
        if os.path.exists(BASE_SCENE):
            assert read(sc23, 'rb') == read(BASE_SCENE, 'rb'), '--only-2023 scene differs from the 2023 baseline'
            assert json.dumps(strip_dx(S), ensure_ascii=False, separators=(',', ':')) == read(BASE_SCENE), 'stripped scene differs from 2023 baseline'
            print('2023 scene: --only-2023 build == baseline, full build minus mep_dx == baseline')
        if os.path.exists(BASE_INDEX):
            assert read(ix23, 'rb') == read(BASE_INDEX, 'rb'), '--only-2023 index differs from the 2023 baseline'
            print('2023 viewer: --only-2023 patch == baseline')

        # 3. idempotent
        a, b = read(sc, 'rb'), read(ix, 'rb')
        run(os.path.join(MEP, 'mep_merge.py'), sc)
        out = run(os.path.join(MEP, 'mep_patch_index.py'), ix)
        assert read(sc, 'rb') == a and read(ix, 'rb') == b and 'unchanged' in out, 'second run changed the output'
        print('idempotent: second run unchanged (scene %d B, index %d B)' % (len(a), len(b)))

        if '--dry-run' in sys.argv:
            print('dry run – site not touched')
            return
        # WC5 (25/11): the live site carries the new WC layout on top of this build – it is NOT in the backups used here
        if b'"wc_tiles"' in read(os.path.join(SITE, 'scene.json'), 'rb'):
            print('CHÚ Ý: site đang có WC5 (bố trí WC 25/11) – sau bước này chạy 3d/work/wc5/tools/wc5_build.sh rồi wc5_promote.sh')
        # 4. atomic replace
        for src, dst in ((sc, os.path.join(SITE, 'scene.json')), (ix, os.path.join(SITE, 'index.html'))):
            t = dst + '.tmp'
            shutil.copyfile(src, t)
            os.replace(t, dst)
            print('replaced', dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
