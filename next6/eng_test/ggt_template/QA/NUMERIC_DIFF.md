# NUMERIC_DIFF — two-stage factory vs matching reference

Stage A (`copy`) must match specified / measured ref numbers.
Stage B (`ours`) may diverge on house tokens (date gold, medallion rim, network colours, light fill).

## Measured regions

| Check | factory | reference | delta |
|---|---|---|---|
| label date-band gold copy vs f_0055 | #CBBD57 (203, 189, 87) (n=40712) | #D0BC43 (208, 188, 67) (n=22043) | dr=-5, dg=1, db=20 |
| label date-band gold ours vs f_0055 | #C6AB58 (198, 171, 88) (n=40732) | #D0BC43 (208, 188, 67) (n=22043) | dr=-10, dg=-17, db=21 (house RING_GOLD, intentional) |
| label rings bbox copy vs f_0055 | w=1070 h=1279 cx=544 cy=1279 | w=793 h=735 cx=493 cy=1007 | Δw=277, Δh=544 |
| heatmap mute-outside mean RGB | #26282A (38, 40, 42) | #303030 (48, 48, 48) | dr=-10, dg=-8, db=-6 |
| heatmap blast-core note | procedural hot core r=150 (~100 px) + smoke/embers; auto-bbox over-captures sparks | mute_4.0 cores ~98–100 px | specified match; see harvest_proof/heatmap_copy_t4.0.jpg |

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
