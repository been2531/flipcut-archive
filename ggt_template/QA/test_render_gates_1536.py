"""The five rendered-output gates must FAIL on the 15:36 Red Sea render.

python3 QA/test_render_gates_1536.py [mp4] [plan.pkl]
Defaults: /workspace/review/pilot1_1536.mp4 and QA/fixtures/red_sea_1536_plan.pkl
(the plan recompiled at the 1536 commit; reproduces that mp4 frame-for-frame).
"""
import json, pickle, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules import render_gates as G  # noqa: E402

MP4 = sys.argv[1] if len(sys.argv) > 1 else '/workspace/review/pilot1_1536.mp4'
PKL = sys.argv[2] if len(sys.argv) > 2 else str(ROOT / 'QA/fixtures/red_sea_1536_plan.pkl')
EXPECT_FAIL = ('dup_number', 'flag_fill', 'label_density', 'route_on_land', 'label_overlap')


def main():
    plan = pickle.load(open(PKL, 'rb'))
    t0 = time.time()
    checks = G.run_render_gates(plan, mp4=MP4)
    res = {}
    for name in EXPECT_FAIL:
        cs = [c for c in checks if c['name'] == name]
        fails = [c for c in cs if not c['pass']]
        res[name] = {'failed': bool(fails), 'n_fail': len(fails),
                     'examples': [c['detail'] for c in fails[:4]] or [c['detail'] for c in cs[:1]]}
    print(json.dumps(res, indent=1, ensure_ascii=False))
    print(f'elapsed {time.time() - t0:.0f}s')
    bad = [n for n in EXPECT_FAIL if not res[n]['failed']]
    if bad:
        print('NOT CAUGHT on 1536:', bad)
        sys.exit(1)
    print('OK: every gate fails on the 1536 render')


if __name__ == '__main__':
    main()
