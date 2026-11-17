# Regression audit (pre-PR _bak/*.pre_pr1/2 vs now, 2026-11-03 KST)
Code diffs are additive. Lines removed or replaced:
- make_bgm.py: now writes bgm-*.wav + loop75-*.wav (same mix)
- fc_post.py: credit text (Esri -> commercial sources)
- mosaic_hr.py: default src esri -> usgs+s2y16 (licence rule). unsharp_pct=115 / vivid_k=1.18 / green_push kept.
- preflight: sharpness message text only
- fc_keepout: pill branch extended
- epkit / fc_spec: refactors with the same behaviour
Unchanged: BGM mix/ducking (mixer v2, duck), captions, SFX (auto_sfx), camera/zoomfit, ship sprites/heading/wakes, sea_match, SeaSurfaceFX.

## Restored as defaults
1. Land de-seam (BMNG preclean v5) was silently skipped after regen. RESTORED: deseam.ensure_bmng in the runner and fc_mapfetch; z>9 land_hz_m; preflight [land-seam]; lesson L057.
2. The bulk regen path ignored GSI (Japan) / PDOK (NL). Variants were rebuilt from raw usgs+s2y16. RESTORED (code): the bulk path uses pick_src (GSI/PDOK first), with exact MAP_SOURCES credits. Backup: _bak/tools_regen_commercial_runner.py.pre_regional.
3. preflight [camera-smooth] pan speed was not antimeridian-aware, giving a false 2π snap. FIXED with np.unwrap (backup _bak/preflight.py.pre_unwrap).

## Still missing (data, not code). Needs a rebuild run plus a visual check
- Japan/NL derived variants. Today they are raw s2y16 and have lost GSI/PDOK, vivid.py, seamfix.py and gsifix.
  - tokyo-gcans: gc16_c_v3, gc16_lo_v3, gc16_sf, gc17w_sf, gc18_sf, gsi12k_v3, gsi13k_v3, kanto11_v2
  - kansai-airport: kx10_v, kx12_v
  - netherlands-maeslant: ms14_ng_v2, ms16c_ng_v2
  - naro: nr11_v
  - saemangeum: sm11_v, sm13c_v (Korea: no regional commercial-OK source, so s2y16 only)
  - Per-variant vivid/seamfix params are not recorded in the metas. Restore = runner bulk on the base names (now GSI/PDOK), then vivid.py/seamfix.py with the defaults. Not run: heavy z16-18 fetch, and none of these episodes renders this week.
- Sentinel 10 m is soft at z15+: the [y] sharpness gate will flag such layers outside US/JP/NL. This is a licence ceiling; use sharp_ok with a reason.
- EOX ocean no-data navy blocks: seen in the Bab proxy (pale/navy rectangle SW of the strait). sea_match tuned on old imagery. Mitigate per layer (sea_match / SeaSurfaceFX); check on the next proxy.
