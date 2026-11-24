// v2 edge-weighted pan/zoom fit. Regional grey thumbnails 48x85 from a 96x170 canvas.
// Fit: E_A(x,y) ~ E_B(CX+(x+dx-CX)*s, CY+(y+dy-CY)*s), on gradient-magnitude maps.
// returns [tA,tB,label, dx, dy, s, e0, e, ratio]  (dx,dy in half-res px, s>1 = zoom-in)
(() => {
  const v = document.querySelector('video');
  v.pause(); v.muted = true;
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
  const edges = (g) => {
    const e = new Float32Array(DW * DH);
    for (let y = 0; y < DH; y++) for (let x = 0; x < DW; x++) {
      const xm = x > 0 ? g[y*DW+x-1] : g[y*DW+x], xp = x < DW-1 ? g[y*DW+x+1] : g[y*DW+x];
      const ym = y > 0 ? g[(y-1)*DW+x] : g[y*DW+x], yp = y < DH-1 ? g[(y+1)*DW+x] : g[y*DW+x];
      e[y*DW+x] = Math.abs(xp - xm) + Math.abs(yp - ym);
    }
    return e;
  };
  const seek = (t) => new Promise(res => {
    let done = false;
    const fin = () => { if (done) return; done = true; v.removeEventListener('seeked', fin); setTimeout(res, 40); };
    v.addEventListener('seeked', fin);
    try { v.currentTime = t; } catch (err) { fin(); }
    setTimeout(fin, 2500);
  });
  const CX = (DW - 1) / 2, CY = (DH - 1) / 2;
  const X0 = 8, X1 = 39, Y0 = 12, Y1 = 72;
  const bill = (B, X, Y) => {
    const x0 = Math.floor(X), y0 = Math.floor(Y), fx = X - x0, fy = Y - y0;
    const x1 = Math.min(x0 + 1, DW - 1), y1 = Math.min(y0 + 1, DH - 1);
    return B[y0*DW+x0]*(1-fx)*(1-fy) + B[y0*DW+x1]*fx*(1-fy) + B[y1*DW+x0]*(1-fx)*fy + B[y1*DW+x1]*fx*fy;
  };
  const cost = (A, B, dx, dy, s) => {
    let sum = 0, wsum = 0, n = 0;
    for (let y = Y0; y <= Y1; y++) for (let x = X0; x <= X1; x++) {
      const X = CX + (x + dx - CX) * s, Y = CY + (y + dy - CY) * s;
      if (X < 1 || Y < 1 || X > DW - 2 || Y > DH - 2) continue;
      const wa = A[y*DW+x] + 4;
      sum += wa * Math.abs(A[y*DW+x] - bill(B, X, Y)); wsum += wa; n++;
    }
    if (n < 1500) return {c: 1e9, n};
    return {c: sum / wsum, n};
  };
  const fit = (A, B) => {
    const e0 = cost(A, B, 0, 0, 1).c;
    let bx = 0, by = 0, bs = 1, be = e0;
    for (let dx = -16; dx <= 16; dx += 2) for (let dy = -16; dy <= 16; dy += 2) {
      const r = cost(A, B, dx, dy, 1);
      if (r.c < be) { be = r.c; bx = dx; by = dy; }
    }
    const cx0 = bx, cy0 = by;
    for (let dx = cx0 - 2; dx <= cx0 + 2; dx++) for (let dy = cy0 - 2; dy <= cy0 + 2; dy++) {
      const r = cost(A, B, dx, dy, 1);
      if (r.c < be) { be = r.c; bx = dx; by = dy; }
    }
    let sx = bx, sy = by, ss = 1;
    for (let s = 0.85; s <= 1.181; s += 0.02) {
      const r = cost(A, B, bx, by, s);
      if (r.c < be * 0.995) { be = r.c; ss = s; }
    }
    const fx0 = sx, fy0 = sy, fs0 = ss;
    let be2 = be, bx2 = sx, by2 = sy, bs2 = ss;
    for (let dx = fx0 - 2; dx <= fx0 + 2; dx++) for (let dy = fy0 - 2; dy <= fy0 + 2; dy++) {
      const r = cost(A, B, dx, dy, fs0);
      if (r.c < be2) { be2 = r.c; bx2 = dx; by2 = dy; bs2 = fs0; }
    }
    return [bx2, by2, Math.round(bs2 * 1000) / 1000, Math.round(e0 * 100) / 100,
            Math.round(be2 * 100) / 100, Math.round(1000 * be2 / Math.max(e0, 1e-6)) / 1000];
  };
  window.__aff = []; window.__done = false;
  window.__go = (LIST) => {
    window.__aff = []; window.__done = false;
    (async () => {
      for (const p of LIST) {
        v.pause();
        await seek(p[0]); const A = edges(grab());
        await seek(p[1]); const B = edges(grab());
        const r = fit(A, B);
        window.__aff.push([p[0], p[1], p[2]].concat(r));
      }
      window.__done = true;
    })();
  };
  return 'ready';
})()
