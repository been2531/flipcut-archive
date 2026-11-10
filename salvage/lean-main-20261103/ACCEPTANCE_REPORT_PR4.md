# PR #4 acceptance (cursor/lean-acceptance-fixes-4008 @ 937825d) - 2026-11-03 KST
Local branch pr4_test in /workspace/lean_main (not pushed). FLIPCUT_ROOT=/workspace/lean_main/next6, FC_CACHE separate.
Test-local tweaks: venv-{map,kokoro,supertonic} symlinks in clone next6/; 286 box maps3 files + 6 box bgm files symlinked into the clone;
sed of /workspace/next6/eng_test/{geo_template,remake,tools,country} -> clone in 38 .py files; fc_render ROOT -> clone; box pronunciations.json copied in;
stale PR3 qc/layout.json removed.

Timings (s): fastcheck 2.5 | thumb 2.6 | preflight 165.2 FAIL(21) | render 487.3 (EPJ=5) | mix 6.6 | qc 4.2 | package 0.1 | layout solve on cache miss ~30
tts reused (hash mismatch -> kept with WARN): 0 ; tts fresh (9 lines, 2 takes): 349.7 ; maps cached (52 cold)
Total reused ~699 s (11.6 min) ; fresh ~1049 s (17.5 min), ~18.4 min with cold maps.

Bugs:
1 fc_paths: VENV_MAP/KOKORO/SUPERTONIC = FLIPCUT_ROOT/venv-* but venvs live at /workspace/venv-* (default /workspace/next6/venv-map doesn't exist either). Add FLIPCUT_VENV_ROOT default /workspace.
2 Still hardcoded: gt.py (remake/geo3d sys.path), fc_render ROOT (code-sig of chunk cache -> ignores clone code), fc_spec, fc_assets ASSETS, ggt_cinema_skills, flipcut mix cache /workspace/next6/.fc_cache, epkit, mapr3 M3. Use fc_paths.
3 layout cache: apply_cached restores only off; the solver's t1 extension (min life 1.0 s) and cap shrink aren't persisted -> every cache-hit load has short-pops (DJIBOUTI 0.19 s, TRINIDAD 0.49, PNG 0.95, USA 0.99). Also the key ignores solver code -> stale PR3 layout.json was silently reused.
4 solver ignores non-placed graphics: BigNum 'ALMOST 1 DAY' (scr .5,.13, 63.3-64.6 s) vs DateLineFX overlap (fastcheck FAIL); line visibly crosses the text.
5 lean2d downgrades ALL text-occlusion to WARN regardless of % or duration (preflight.py ~1332): Cutout covers text 22-25% for 1.0 s (22.2-23.2 s, Venezuela/Trinidad flags). Keep FAIL for >=5% coverage or >=0.3 s.
6 Full preflight content fails remaining: camera-smooth zoom 2.93/s @45.6 s and snap 7.34/s^2 @12.3 s; L02->L03 zoom-out 2679 < 2700 km; ui DJIBOUTI/TRINIDAD/SWEDEN; overlap AUSTRALIA vs PAPUA NEW GUINEA/leader 43.85-44.75; DJIBOUTI flash 0.59 s; flag flash 54.88-55.47; meta (localizations, firstComment, playlistId).
7 PR4 pronunciations.json is the stale main version (8 'not STT-tested' fails) - take box version (Djibouti, Venezuela, ...). Check LESSONS.json / MAP_SOURCES.json too.
8 Render 487 s for 70 s with no photoreal actors in this episode (fc_lean_fx dropped 0 of 53) -> cost is elsewhere (likely 16 graded map layers per frame); profile fc_render per-actor/layer.
9 takes hash now includes speed: existing 1.10 takes all flagged 'text changed' (no migration). Fresh takes: L03 .24, L04 .16, L06 .29, L07 .35 WER > .15 shipped with WARN only.
Verified OK: [land-seam] gate active (fix_active true on all layers, no fail); arc2 x5 hops + camera_limits_arc (660 frames); tts speed=1.1 read from top-level; lean FX filter drops HeroShip/SeaSurface/TrueFleet/PhotoSeaIce (unit check); licence pass; fastcheck 2.5 s.
Visual: box-free labels OK (DENMARK/SWEDEN, INTERNATIONAL DATE LINE: no plate, legible but small; the yellow date line runs through it). 'AIT'/'MAINL' are mid-frame letter-stagger in/out animations, not clipping.
