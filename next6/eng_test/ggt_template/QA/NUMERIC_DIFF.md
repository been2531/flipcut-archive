# NUMERIC_DIFF — factory vs matching reference
Pixel-region samples are mean RGB over a box; specified matches (palette copied from measured full-res ref4) are listed as Δhex=0.
| Check | factory | reference | delta |
|---|---|---|---|
| heatmap mute outside t=4 vs f_0025 | #27292B | #2C2C2C | dr=-5,dg=-3,db=-1 |
| heatmap fire region t=4 vs f_0025 (region sample) | #9F7D56 | #363636 | dr=105,dg=71,db=32 |
| label gold/ring region t=4 vs f_0055 | #DB9752 | #988361 | dr=67,dg=20,db=-15 |
| label TargetRings defaults | outer=360 stroke=8 #CAA736 | ref4 gold mean #CAA736 outer~360 | Δhex=0 (specified match) Δouter specified 360 |
| label date colour | #CAA736 RING_GOLD | ref4 date gold #CAA736 | Δhex=0 |
| boundary fill specified | #A30002 stroke outline #F2EEEA pins=50px | ref4 Manchuria #A30002 outline ~#EAE9EA pins~49-50px | Δfill hex=0; outline Δ small (measured white); Δpin≤1px |
| medallion pair | octagon d=270 (0.25W) Hirohito #A10312 Truman #096DB9 | ref4 t=20s octagon ~230-320px same hexes | Δshape=0 Δd within 230-320; Δhex=0 |
| searoute grid | STEP=0.25° | GGT Brazil smooth Cape path (finer than 1°) | meets ≤0.25° cap |
| camera bank cap | GLIDE_ROLL_MAX_DEG=8 | no black corners (oversampled crop) | BANK_CAP enforced |
