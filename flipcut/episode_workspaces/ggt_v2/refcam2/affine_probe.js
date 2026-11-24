// Per-move pan/zoom estimator (runs inside the YouTube page).
// For each [tA, tB] pair it seeks to both times, grabs a 96x170 grey frame,
// down-samples to 48x85 and fits  A(x,y) ~= B(CX+(x+dx-CX)*s, CY+(y+dy-CY)*s).
//   dx,dy  : content displacement in half-res px (pan). dx>0 => content moved right in B.
//   s > 1  : B is zoomed IN relative to A (same object appears bigger later).
//   resid  : mean |A-B| after best transform, divided by A's mean abs deviation.
//            0.2-0.45 typical for a real camera move, >0.7 means the content changed
//            (hard cut / panel switch), not a camera move.
// Paste the pairs list, then poll window.__aff / window.__done.
(() => {
  const v = document.querySelector('video');
  v.pause();
  const W = 96, H = 170, DW = 48, DH = 85;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const ctx = c.getContext('2d', {willReadFrequently: true});
  const grab = () => {
    ctx.drawImage(v, 0, 0, W, H);
    const d = ctx.getImageData(0, 0, W, H).data;
    const g = new Float32Array(W * H);
    for (let i = 0, j = 0; i < d.length; i += 4, j++) g[j] = 0.299*d[i] + 0.587*d[i+1] + 0.114*d[i+2];
    const o = new Float32Array(DW * DH);
    for (let y = 0; y < DH; y++) for (let x = 0; x < DW; x++) {
      const p = (2*y)*W + 2*x;
      o[y*DW+x] = 0.25 * (g[p] + g[p+1] + g[p+W] + g[p+W+1]);
    }
    return o;
  };
  const seek = (t) => new Promise(res => {
    let done = false;
    const fin = () => { if (done) return; done = true; v.removeEventListener('seeked', fin); setTimeout(res, 40); };
    v.addEventListener('seeked', fin);
    try { v.currentTime = t; } catch (e) { fin(); }
    setTimeout(fin, 2500);
  });
  const CX = (DW - 1) / 2, CY = (DH - 1) / 2;
  const R = {x0: 8, x1: 39, y0: 12, y1: 72};
  const bill = (B, X, Y) => {
    if (X < 0 || Y < 0 || X > DW - 1 || Y > DH - 1) return NaN;
    const x0 = Math.floor(X), y0 = Math.floor(Y), fx = X - x0, fy = Y - y0;
    const x1 = Math.min(x0 + 1, DW - 1), y1 = Math.min(y0 + 1, DH - 1);
    return B[y0*DW+x0]*(1-fx)*(1-fy) + B[y0*DW+x1]*fx*(1-fy)
         + B[y1*DW+x0]*(1-fx)*fy + B[y1*DW+x1]*fx*fy;
  };
  const sad = (A, B, dx, dy, s) => {
    let sum = 0, n = 0;
    for (let y = R.y0; y <= R.y1; y++) for (let x = R.x0; x <= R.x1; x++) {
      const X = CX + (x + dx - CX) * s, Y = CY + (y + dy - CY) * s;
      if (X < 0 || Y < 0 || X > DW - 1 || Y > DH - 1) continue;
      const b = bill(B, X, Y);
      if (isNaN(b)) continue;
      sum += Math.abs(A[y*DW+x] - b); n++;
    }
    return n > 200 ? sum / n : 1e9;
  };
  const mad = (A) => {
    let s = 0, n = 0;
    for (let y = R.y0; y <= R.y1; y++) for (let x = R.x0; x <= R.x1; x++) { s += A[y*DW+x]; n++; }
    const m = s / n; let d = 0;
    for (let y = R.y0; y <= R.y1; y++) for (let x = R.x0; x <= R.x1; x++) d += Math.abs(A[y*DW+x] - m);
    return d / n;
  };
  const fit = (A, B) => {
    let best = {e: 1e9, dx: 0, dy: 0, s: 1};
    for (let dx = -20; dx <= 20; dx += 2) for (let dy = -20; dy <= 20; dy += 2) {
      const e = sad(A, B, dx, dy, 1);
      if (e < best.e) best = {e, dx, dy, s: 1};
    }
    for (let dx = best.dx - 2; dx <= best.dx + 2; dx++) for (let dy = best.dy - 2; dy <= best.dy + 2; dy++) {
      const e = sad(A, B, dx, dy, 1);
      if (e < best.e) best = {e, dx, dy, s: 1};
    }
    let b2 = best;
    for (let s = 0.70; s <= 1.421; s += 0.03) {
      const e = sad(A, B, best.dx, best.dy, s);
      if (e < b2.e || b2 === best) { if (e < b2.e) b2 = {e, dx: best.dx, dy: best.dy, s}; }
    }
    for (let dx = b2.dx - 2; dx <= b2.dx + 2; dx++) for (let dy = b2.dy - 2; dy <= b2.dy + 2; dy++) {
      const e = sad(A, B, dx, dy, b2.s);
      if (e < b2.e) b2 = {e, dx, dy, s: b2.s};
    }
    const m = mad(A);
    return {dx: b2.dx, dy: b2.dy, s: Math.round(b2.s * 1000) / 1000,
            sad: Math.round(b2.e * 100) / 100,
            resid: Math.round(1000 * (m > 0 ? b2.e / m : 9)) / 1000};
  };
  window.__aff = [];
  window.__done = false;
  window.__go = (list) => {
    (async () => {
      for (const p of list) {
        await seek(p[0]); const A = grab();
        await seek(p[1]); const B = grab();
        const r = fit(A, B);
        window.__aff.push([p[0], p[1], p[2] || '', r.dx, r.dy, r.s, r.resid]);
      }
      window.__done = true;
    })();
  };
  return 'ready';
})()
