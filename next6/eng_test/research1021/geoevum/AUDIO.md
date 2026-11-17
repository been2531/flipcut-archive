# Audio (plus the motion feel): GGT vs @geoevum vs korea-shelters
Data:
- `../audio/audio_metrics.json`: loudness, LRA, level percentiles, f0, onset rate and voice-band ratio for all 20 GGT, 13 geoevum and our video.
- `../audio/sync.json`: visual change events vs audio onsets/beats.
- `spectro_compare.jpg`: 10 s spectrograms of GGT xAi 0–10 s / 15–25 s, OOl 20–30 s, ours 0–10 s / 9–19 s.
- `../audio/voice_samples/`: the same 29-word hook read by Supertonic M1–M5 and 7 Kokoro male voices, plus GGT reference clips and our current 0–11 s, for listening.
Method caveat: these are 360p AAC mixes, so SFX cannot be separated from the bed. SFX statements combine spectrogram reading with visual sync points, and are marked as inferred where they are.

## 1. Narrator
| | GGT (20 videos) | ours (Supertonic M1, 0.90×, line-by-line) |
|---|---|---|
| gender / pitch | male, f0 median **121–139 Hz** (median 129) | male, f0 **117 Hz** |
| intonation range (SD of pitch in semitones) | 3.9–6.8 (median ≈5.0) | 5.9, which is fine |
| pace | 2.85–3.35 words/s overall | 2.93 overall, **3.26 inside lines** (fast lines, then gaps) |
| pauses >0.12 s | **≈22 per minute, median 0.24 s, max ≈0.5 s** | **32 per minute, median 0.33 s** |
| brightness (95% spectral roll-off on loud frames) | **4.0–5.5 kHz** | **3.7 kHz** (duller, "muffled") |
| spectral centroid | 1330–1530 Hz | 1415 Hz |
| delivery | one continuous read with sentence-level melody, friendly, small humorous asides | 12 separately synthesised lines joined by 0.25–0.30 s gaps. **Every line restarts its melody from neutral**, so it sounds like a list being read |
| TTS or human? | **Not determinable from the files.** The timbre is very consistent across 2024–26 with no audible breaths in the spectrograms, which is consistent with a premium neural TTS (ElevenLabs-class) or a heavily processed VO. Treat it as unverified. | TTS (Supertonic M1), mono (L/R correlation 1.0) |

## 2. Bed, SFX and the mix (⟲)
- **Bed:** GGT's music floor sits ≈16–20 dB under the speech median and ducks ≈4–6 dB under the voice. Ours is −18 dB with a −3 dB duck, but it is mono.
- **SFX (inferred):** GGT uses real recorded pops, whooshes and soft impacts. Each event varies slightly in pitch and level, and whooshes pan with the camera. Ours are numpy-synthesised sine/noise blips, identical every time, and mono, so they sound "cheap".
- **Mix:** GGT is stereo with the side signal about −16 to −22 dB under the mid. Ours is dual-mono.
- **Master:** both are around −14 to −17 LUFS. Ours is −17 LUFS with a limiter at −2.9 dBFS.

## 3. Why GGT's narrator sounds better (⟲)
- **One continuous read:** the melody spans the sentences, and pauses are short (median 0.24 s).
- **A brighter top end:** roll-off at 4–5.5 kHz vs our 3.7 kHz.
- **A slightly higher, friendlier pitch:** 129 Hz vs 117 Hz.

## 4. Upgrades, in order (⟲ items 1–5 rewritten)
1. **One continuous narration** read at 0.95–1.0×, cut into lines at word boundaries so captions and anchors stay word-synced.
2. **Voice EQ:** highpass 80 Hz, −2 dB at 300 Hz, +2.5 dB at 3.5 kHz, high shelf +2 dB at 10 kHz, a light de-esser, compressor 2.5:1.
3. **Real CC0 SFX** (Kenney packs, Wikimedia public-domain siren): ±2 st pitch and ±2 dB per event; pops panned ±0.15, whooshes panned ±0.4 following the camera.
4. **Stereo bed** at 18–20 dB under the voice, with a −4 to −6 dB duck.
5. **Levels relative to voice peaks:** pops 12–16 dB under, whooshes 10–14 dB under, impacts 6–8 dB under (at most 2 per video).
   - Master stays at −17 LUFS / ≤−1.8 dBTP.
6. **Beat-snap (S):** when a visual pop is within ±60 ms of a bed beat, snap both to the beat. Pick beds at 100–125 BPM with a light pulse. This adds geoevum's "edited to music" feel without dropping narration.
7. **Voice A/B (user decision):** have 중현 님 listen to `supertonic_M1.wav` vs `kokoro_am_fenrir.wav` / `kokoro_am_puck.wav` vs `ggt_ref_*.wav`. If he still wants "the GGT voice", the only step up is a paid premium TTS, which needs his approval.

## 5. Motion principles that read as premium (from GGT/geoevum frame timing)
- **Enter fast, then hold.** Entries take 0.20–0.35 s (easeOutCubic, or easeOutBack with ≤6% overshoot), then **≥0.8 s fully still**. The references are still 12–29% of the time; we are at 0%. Stillness is what lets the eye "read" a frame as clean.
- **One mover at a time.** While a label pops, the camera is still; while the camera moves, nothing new spawns (GGT spawns at the end of the move). At most 1 idle-animated element (pulse) on screen.
- **Camera:** 0.6–1.0 s easeInOutCubic with log-space zoom. The big dive uses easeOutExpo. **No constant drift during holds**; our 2.5%/s drift is the main reason no frame is ever still.
- **Exits are faster than entries** (0.12–0.18 s fade/scale-down) or are replaced by the next element taking the same slot (title-slot cross-fade 0.15 s).
- **Staggers:** 40–90 ms between items of one swarm; 0.25–0.4 s between words of a word-build title.
- **Settle to integer pixels / no wobble.** Avoid sine wobble on props and pins; GGT props drop, bounce once and stay.
- **Motion blur** only on moves faster than about 1 screen per second (dives, slam zooms); epkit `blurs` already supports this.
- **Sync:** every pop has a sound and every sound has a visual. Whooshes start about 0.15 s **before** the camera peak velocity, and pops land on the frame where the scale passes 1.0.
> Note: the box restart at ~14:58 KST lost this file. It was rebuilt at 15:4x KST: the start and end are recovered verbatim from the log, and the middle section (marked ⟲) was rewritten from the same measurements, so its wording may differ from the original.
