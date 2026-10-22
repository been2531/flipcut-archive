# saemangeum-seawall GGT map build (2026-10-22 KST) — checkpoint log
Rules: MAP_FORMAT.md + GGT_PLAYBOOK A–L + PRERENDER_CHECKLIST (§13) ; preflight --release PASS before ONE render (EPJ=2, nohup); no comparison sheets; doNotUpload until user approval; sync once at end.
- [x] facts (official): 새만금개발청 방조제 page, korea.kr 2010-04-26 briefing (농식품부), Guinness "Longest sea dam", 새만금개발공사 사업개요
- [x] OSM: seawall crest road (새만금로/새만금북로) -> data/seawall.json; sluice gates 신시 (35.8155,126.4790), 가력 (35.7316,126.5245)
- [x] map layers: EOX s2cloudless 2016 z11/z13/z14 raw mosaics (maps3/mosaic_raw.py: DEM mask would erase the dyke) -> vivid sm11_v/sm13_v/sm14_v
- [ ] TTS (Supertonic M1, best-of-5 by Whisper)
- [x] TTS Supertonic M1 (best-of-5, WER<=0.17), atempo 1.03 (originals in tts/orig), 58.1->56.4 s speech
- [x] preflight --no-stills PASS (still 1.53 s, moving 0.80, layout 0, share 0.433); layers reduced (sm12_v = sm13_v/2, sm13c_v crop) after OOM at 9.9 GB
- 10-22 13:08 stills polished (newland colour, Buan label, gate arrows), thumbnail thumb/thumb_saemangeum-seawall.jpg, preflight --release PASS; render started
- 10-22 13:22 render done (59.333333s), QC done (see QC_SUMMARY.md), upload.json + UPLOAD_QUEUE pending approval (10/25 18:00 KST proposed). NOT uploaded.
- 10-22 13:37 t2 fixes: L02 respelled Seh-mahn-gum (heard 'Semangam'), WallErase (dyke painted to sea in L08-L10), RockFill replaces rock prop, L15 old route fades before new road, Gunsan exit earlier; preflight --release PASS; render t2 started
- 10-22 14:01 t2 rendered + QC pass; uploaded zYeZfTQqVSw private, publishAt 2026-10-25T09:00:00Z, thumb set, captions, playlist PLWJKaXrmHH34 (13-char id is the real full id), pending comment queued; build intermediates removed
