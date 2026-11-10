# NUMERIC_DIFF — two-stage factory vs matching reference

Stage A (`copy`) must match specified / measured ref numbers.
Stage B (`ours`) may diverge on house tokens (date gold, medallion rim, network colours, light fill).

## Measured regions

| Check | factory | reference | delta |
|---|---|---|---|
| label gold/rings copy vs f_0055 | #C0AA5E (192, 170, 94) | #CAB03F (202, 176, 63) | dr=-10, dg=-6, db=31 |
| label gold/rings ours vs f_0055 | #BEA25F (190, 162, 95) | #CAB03F (202, 176, 63) | dr=-12, dg=-14, db=32 |
| heatmap mute-outside mean RGB | #1D1E20 (29, 30, 32) | #303030 (48, 48, 48) | dr=-19, dg=-18, db=-16 |
| heatmap blast-core copy vs f_0025 | {'w': 1068, 'h': 1074, 'cx': 534, 'cy': 1012, 'bbox': (0, 475, 1068, 1549)} | {'w': 488, 'h': 327, 'cx': 561, 'cy': 948, 'bbox': (317, 785, 805, 1112)} | Δw=580, Δh=747 |

## Specified matches

| Check | factory | reference | delta |
|---|---|---|---|
| TargetRings outer default | 450 px (clamp 240–480) | ref4 measured 436–468 px | within band |
| TargetRings stroke | 8 px | ref4 ~8 px | Δ=0 |
| date gold COPY | #D3CB33 (211,203,51) | rings_9.0 measured mean (211,203,51) | Δhex=0 specified |
| date gold OURS | #CAA736 (202,167,54) RING_GOLD | house token | house style (intentional) |
| date size | fs=80, centred over rings (cy ≈ gy-outer/2-h/2-16) | f_0055 date y=661–700, rings cy≈964 | placement copied |
| medallion pair | octagon d=0.28W (~302 px), copy=faction rim, ours=thin grey | f_0121 ~230–320 px, Hirohito red / Truman blue rims | size in band; ours rim is house |
| faction fill | #A30002 outline #F2EEEA | Manchuria #A30002 | Δhex=0 |
| pins | marker_d=50 | ref4 ~49–50 px | Δ≤1 px |
| caliper offset | 72 px perpendicular, side away from avoid | must not collide with Hormuz label | avoid wired |
| network copy colour | all live segs (255,224,17) | GGT 6yqQ yellow corridor | Δhex=0 specified |
| network ours colour | E–W cyan / N–S amber +0.80 s | house orthogonal | house style |
| blast core | hot core ~100 px at r=150–160 | mute_4.0 cores ~98–100 px | specified match |
| camera bank | GLIDE_ROLL_MAX_DEG=8 + oversample crop | no black corners | BANK_CAP |
| searoute grid | STEP=0.25° | fine sea path | meets cap |
