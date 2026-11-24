// Aggregation over the v3 capture (window.__s) for a window list W.
// Returns per window: [label, n, panX, panY, zoomK, rRatio, dcx, dcy, eMean, ratioMed, massRatio]
//   panX/panY : summed frame-to-frame translation, in frame widths (half-res px / 48)
//   zoomK     : radial edge-profile match between the window's first and last 3 samples
//               (>1 = content magnified = zoom IN, <1 = zoom OUT)
//   rRatio    : radius-of-gyration of edge mass, end / start (independent zoom check)
//   dcx/dcy   : edge-mass centroid drift in frame widths
//   ratioMed  : median of (residual after translation fit / residual without it); low = coherent motion
(() => {
  const S = window.__s, NB = 12;
  const W = WINDOWS_PLACEHOLDER;
  const med = (a) => { const b = [...a].sort((p, q) => p - q); return b.length ? b[Math.floor(b.length / 2)] : null; };
  const prof = (rows) => {
    const out = new Array(NB).fill(0);
    for (const r of rows) for (let k = 0; k < NB; k++) out[k] += r[9 + k];
    return out.map(x => x / Math.max(1, rows.length));
  };
  const costProf = (A, B, k) => {
    let s = 0, n = 0;
    for (let i = 1; i < NB; i++) {
      const j = i / k;
      if (j < 0.5 || j > NB - 1) continue;
      const j0 = Math.floor(j), j1 = Math.min(NB - 1, j0 + 1), f = j - j0;
      const b = B[j0] * (1 - f) + B[j1] * f;
      const w = A[i] + 0.5;
      s += w * (A[i] - b) * (A[i] - b); n += w;
    }
    return n > 4 ? s / n : 1e9;
  };
  const out = W.map(w => {
    const rows = S.filter(x => x[0] >= w[0] && x[0] <= w[1]);
    if (rows.length < 3) return [w[2], rows.length];
    const head = rows.slice(0, 3), tail = rows.slice(-3);
    const PA = prof(head), PB = prof(tail);
    let bk = 1, bc = 1e9;
    for (let k = 0.80; k <= 1.2501; k += 0.01) {
      const cc = costProf(PA, PB, k);
      if (cc < bc) { bc = cc; bk = k; }
    }
    const px = rows.reduce((a, r) => a + r[2], 0) / 48;
    const py = rows.reduce((a, r) => a + r[3], 0) / 48;
    return [w[2], rows.length, +px.toFixed(3), +py.toFixed(3), +bk.toFixed(2),
            +(med(tail.map(r => r[8])) / Math.max(0.01, med(head.map(r => r[8])))).toFixed(2),
            +((med(tail.map(r => r[6])) - med(head.map(r => r[6]))) / 48).toFixed(3),
            +((med(tail.map(r => r[7])) - med(head.map(r => r[7]))) / 85).toFixed(3),
            +(rows.reduce((a, r) => a + r[1], 0) / rows.length).toFixed(1),
            +med(rows.map(r => r[5])).toFixed(2),
            +(med(tail.map(r => r[5])) / Math.max(1e-6, med(head.map(r => r[5])))).toFixed(2)];
  });
  return JSON.stringify(out);
})()
