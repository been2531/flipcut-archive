"""Run the factory demos in chunks and append the QC result to one JSON.

    python3 QA/demos_v10.py --json QA/run_demos_v10.json network flow
    python3 QA/demos_v10.py --json QA/run_demos_v10.json heatmap timeline
    python3 QA/demos_v10.py --json QA/run_demos_v10.json boundary label camera

`qc.run_demos(only=...)` exists because a full pass renders every demo clip and
does not fit a short shell budget; the sheet (`QA/stage3_v10.py`) reads the
merged JSON.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', default='QA/run_demos_v10.json')
    ap.add_argument('names', nargs='+')
    a = ap.parse_args()
    from modules import qc
    out_p = Path(a.json)
    data = json.loads(out_p.read_text()) if out_p.is_file() else {}
    rep = qc.run_demos(only=a.names)
    for k, v in rep.items():
        data[k] = {'n_block': v.get('n_block'),
                   'blocking': v.get('blocking'),
                   'findings': v.get('findings'),
                   'cam': {kk: vv for kk, vv in (v.get('cam') or {}).items()
                           if kk in ('dives', 'jitter', 'max_pan', 'max_zoom')}}
        heads = [str(f)[:80] for f in (v.get('blocking') or [])][:3]
        print(f"{k}: blocking {v.get('n_block')} {heads}")
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    print('wrote', out_p)


if __name__ == '__main__':
    main()
