# Korean TTS comparison (2026-10-16). Samples in /workspace/xshorts/tts_test/
| Option | Tested | Naturalness / news tone (from waveform and pitch metrics; not listened to by a person) | Commercial and X use | Verdict |
|---|---|---|---|---|
| Supertonic-3 (current, local) M1–M5, F1–F2, 20 steps | yes | M1 has the widest pitch range among the male voices (5.1 semitones); M2/M3/M5 are flatter (2.4–3.4). Robotic edges remain | **BigScience OpenRAIL-M**: commercial use allowed, with use-based restrictions | **Chosen (M1, 20 steps, speed 1.15)** |
| Edge neural via edge-tts: InJoon, HyunsuMultilingual, SunHi | yes | Azure neural quality, generally the most natural; InJoon has the widest pitch range (6.4 semitones) | Uses an unofficial Edge "Read Aloud" endpoint; **no commercial licence**. The same voices are legal through an Azure Speech key (F0 free tier, about 0.5M characters a month), which needs the user's Azure account | Best quality, but not usable until there's an Azure key |
| gTTS (Google Translate) | yes | Flat, translator-style, slow (18s vs 13–15s) | Unofficial endpoint, no commercial licence | Rejected |
| Google Cloud TTS | no | Good (WaveNet/Neural2 ko-KR) | Commercial OK, needs a billing account | Not available |
| Higgsfield TTS (seed_audio, text2speech_v2 ElevenLabs/MiniMax/…, inworld ko) | no | Probably the best (ElevenLabs/MiniMax) | Paid platform | Unlimited audio is **not available** on this account, so every call costs credits. Not tested. Balance 19.18 before and after |
| MeloTTS-KR (MIT) | install failed | — | MIT, commercial OK | MeCab build fails on Python 3.13; would need a py3.11 environment |
ASR round-trip scoring with faster-whisper was unreliable in this environment (empty or truncated transcripts), so I didn't use it for ranking.
