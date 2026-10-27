# `@GeoGlobeTales` Deep Frame-by-Frame Analysis, Fail-Safe Automated QC Pipeline & 12-Episode Expansion Blueprint (`GGT_MASTER_ANALYSIS_AND_EXPANSION_PIPELINE.md`)

**Prepared**: 2026-10-27 03:00 KST  
**Master Visual Sheet**: `/workspace/next6/GGT_PIPELINE_MASTER_SHEET.jpg` (`2400×1860`, side-by-side verification of `unabomber-mystery`, `nvidia-story`, `ai-story`, and the 5 Automated Preflight Gates)  
**Production Codebase**: `/workspace/next6/eng_test/geo_template/preflight.py`, `/workspace/next6/eng_test/geo_template/ggt_cinema_skills.py`, `/workspace/next6/eng_test/country/<slug>/ggt/ep_ggt.py`

---

## Part 1. Root-Cause Postmortem: Why Previous Renders Failed Visual Sense Checks & How We Eliminated Every Repeat Mistake

During our audit of `unabomber-mystery`, `nvidia-story`, and `ai-story`, the user identified 4 structural flaws that previously slipped past automated checks:

| # | Flaw Caught by User | Root Cause in Legacy Code | Permanent Pipeline Fix & Automated Gate in `preflight.py` |
|---:|---|---|---|
| **1** | **Meaningless continuous 2x–3x zoom-ins during stationary explanation holds** (*"한장면에서 뭐 변하는 것도 없이 설명하면서 계속 줌인되는 의미없는 것도 있네"*) | Legacy `preflight.py` had a misguided rule (`longest_still > 1.5s -> FAIL`) that penalized steady holds and forced episodes to zoom `15.5 -> 8.8 km` or `2,650 -> 880 km` during explanations. | Removed `longest_still > 1.5s` and replaced it with **`[camera-hold-zoom]` (`lesson ah`)**: any destination `drift` segment after `t >= 1.4s` that changes `w_km` by `> 22%` (`max_w / min_w > 1.22`) **automatically FAILS preflight**. Holds now use a calm `5–10%` breathing drift (`12.5 -> 11.6 km`). |
| **2** | **Zooming in on wide multi-state / multi-hub scenes so peripheral hubs clip off-screen** (*"넓게 보여져야 할 부분에 줌인을 때리는 바보같은 짓"*) | `unabomber-mystery` L03 zoomed from `6,350 -> 4,480 km` (clipping CA/CT), L04 zoomed `2,250 -> 1,220 km`, and L05–L06 zoomed `980 -> 310 km` (pushing all 3 FBI spoke cities off-screen). | Added **`[wide-framing-clip]` (`lesson ai`)**: every `StateFillFX` (`>= 2` states) and every multi-hub actor (`wide_pts`) is tested at `t_start`, `t_mid`, and `t_end` of the beat. If any state polygon or hub falls outside `x in [65..1015]` or `y in [180..1360]`, **preflight FAILS**. |
| **3** | **Static icons sitting frozen on screen after popping in** (*"설명할 때 아이콘이 그대로 있는 상태로 쭉이어지는 그런게 GeoGlobeTales에는 없자나 뭔가 움직여지자나"*) | Actors used a single `u = GS._spring(dt)` at `dt = 0`, reaching `1.0` at `0.30s` and sitting completely motionless for the remaining `3.5–5.5s` of the beat. | Added **`[living-motion]` (`lesson al`)**: `preflight.py` renders the isolated actor layer at `t0 + 0.45s`, `t_mid`, and `t1 - 0.20s` at a fixed camera view and measures pixel MAD (`diff1`, `diff2`). Any key actor with `diff < 0.05` **FAILS preflight**. Every actor now combines **word-synced multi-stage reveals** with **continuous living motion** (floating/bobbing, travelling pulses along lines, rotating radar/cleanroom rings, sweeping highlighters, sequential counters/bars). |
| **4** | **Text clipping & misleading bar chart lengths in `ai-story` L08** (*"글자 짤림 + 기간에 비한 성과라고 안내없으면 chatgpt가 가장 오래걸린걸로 볼수도 있는 오해"*) | `"Netflix · 10 Yrs"` (`237 px`) was drawn inside a `185 px` pill, and ChatGPT (`2 Months`) had the longest bar (`640 px`) without a metric title. | Added **`[text-pill-fit]` (`lesson am`)**: `preflight.py` audits `font.measureText(txt) + pad <= pill_width` for every declared bar/pill. In `ai-story` L08, added bold header **`"Time to Reach 100M Users (Shorter = Faster!)"`** and made bar lengths proportional to time (`Netflix · 10 Years` = `540 px` red bar, `Instagram · 2.5 Years` = `345 px` magenta bar, `ChatGPT` = `95 px` glowing emerald sprint bar + `"ChatGPT · 2 Months! (50x Faster)"` callout). |

---

## Part 2. Six-Dimensional `@GeoGlobeTales` Reference Analysis (`57 Dissected Shorts`)

### Dimension A — Camera Architecture (`Hold vs Glide Grammar`)
1. **Strict Separation of `Glide` (Travel) and `Hold` (Explanation)**:
   - In `@GeoGlobeTales` (`PPe8yNfztYc`, `oGrW_SVy-UI`, `9Xvc6tkRSVc`, `zM5dsxZucKM`), the camera **never** mixes travel and explanation.
   - **Inter-Region Glide (`0.75s – 1.85s`)**: Starts `0.05s–0.12s` *after* the previous sentence finishes (`b(prev_L, 0.08)`), follows a minimum-jerk S-curve pan (`EaseCam`) with a smooth bell-curve altitude (`arc` peaking at `0.45 * D` for distances `> 500 km`), and lands **before** the new place name is spoken (`max_zoom_v <= 8.5/s`).
   - **Destination Hold (`3.5s – 9.0s`)**: Once landed, the camera locks onto the target at a rock-steady scale (`w_start / w_end <= 1.12`, i.e., `< 10%` gentle breathing drift). All visual storytelling happens via **on-map choreography**, never via meaningless camera zooming.
2. **Canonical Framing Altitudes (`w_km`) by Beat Function**:
   - **Continental / Multi-State Network (`w_km = 5,450 – 5,850 km`)**: Fits WA/CA to ME/CT/NJ inside `x = 85..995` (`unabomber-mystery` L03, `ai-story` L04).
   - **Regional Multi-Hub Triangulation / Corridor (`w_km = 1,750 – 2,280 km`)**: Frames 2–4 regional states/cities (`Utah + California` in L04; `Salt Lake + SF Bay + Denver + Montana` in L05–L06).
   - **City / Campus / Foundry Close-Up (`w_km = 5.5 – 12.5 km`, `z14–z15` HR mosaic)**: Crisp satellite roads & roofs (`Dartmouth Hall`, `Berryessa Denny's`, `TSMC Fab 12`, `Four Seasons Seoul`, `OpenAI Pioneer Building`, `Lincoln Cabin`).
   - **Architectural Roof Close-Up (`w_km = 2.9 – 3.2 km`, `z16` HR mosaic)**: Individual building geometry (`Endeavor HQ` & `Voyager HQ` triangles in `nvidia-story` L09).

### Dimension B — Living Icon & Cutout Choreography (`Zero Frozen Stickers`)
Every visual element in `@GeoGlobeTales` obeys a **3-Phase Living Lifecycle**:
1. **Phase 1 — Word-Synced Staged Entrance (`t = on(L, word_idx)`)**:
   - Multi-element beats never dump all graphics at `dt = 0.0s`.
   - Sub-elements enter on their exact spoken nouns (`Stage 1 -> Stage 2 -> Stage 3`, spaced `0.55s–1.40s` apart).
2. **Phase 2 — Continuous Active Motion During the Hold**:
   - **Stickers / Archival Photos / Logo Cards**: Continuous sinusoidal floating (`dy = 6.0 * sin(dt * 3.0 + phase)`), gentle tilt oscillation (`rot = base_rot + 2.0 * cos(dt * 2.3)`), and subtle scale breathing (`1.0 + 0.025 * sin(dt * 3.6)`).
   - **Paths / Corridors / Neural Trees**: Progressive path drawing (`CS.draw_progressive_path`) followed immediately by **continuous travelling signal pulses / data packets** (`ph = (dt * speed) % 1.0`) racing from origin to destination.
   - **Target Reticles & Cleanroom/Forensic Rings**: Continuous rotation (`rot_deg = dt * 50.0`) or concentric shockwave expansion (`r = 22 + 110 * ph`, `alpha = 1 - ph`).
   - **Quantitative Graphics**: Live counters climbing (`0B -> 80B Transistors`, `100,000 -> 1,000,000 HOMES`), sequential bars/pillars growing (`stagger = 0.45s–0.65s`), or highlighters sweeping across text (`u_hl = clamp((t - t_phr)/1.10)`).
3. **Phase 3 — Post-Speech Hold & Clean Exit (`b(L) + 0.10s`)**:
   - Holds the completed state for `0.35s–0.55s` after the last word of the sentence so the viewer absorbs the full meaning before the camera glides away.

### Dimension C — Narration-to-Visual Synchronization Grammar (`Millisecond Beat Timeline`)
Within every single beat `L`:
- `t = a(L) - 0.35s .. a(L) + 0.10s`: Camera completes its glide and settles into steady hold (`< 10%` drift).
- `t = a(L) + 0.05s .. a(L) + 0.55s`: Geographic boundary traces progressively (`StateFillFX` or `ProgressivePerimeterFX`).
- `t = on(L, place_word)`: Curved leader arrow + Mixed-Case place label (`CountryLabel`) draws onto the map.
- `t = on(L, noun_1)`: **Stage 1 Hero Visual** springs in (e.g., `Denny's` logo, `Washington Post` card, `Salt Lake` envelope, `IBM 704` Polaroid).
- `t = on(L, noun_2)`: **Stage 2 Hero Visual** animates in (e.g., `Jensen Huang` + `1993 NV1 Chip`, `Brother David's Letter` + yellow highlighter sweep, `Oakland` envelope, `John McCarthy` + `"Artificial Intelligence"` highlighter).
- `t = b(L) .. b(L) + 0.12s`: Visuals remain active while narration pauses (`TLK` gap `0.40s–1.15s`), then fade cleanly as the next glide begins.

### Dimension D — Information Design & Clarity Rules
1. **Self-Explanatory Metric Headers**: Every chart or comparison must have an explicit 1-line title above it (`"Time to Reach 100M Users (Shorter = Faster!)"`, `"CPU · 1x Serial"` vs `"NVIDIA GPU · 1,000x Parallel!"`, `"100% PHRASE MATCH"`).
2. **Visual Magnitude Must Match Semantic Meaning**:
   - When comparing **speed/time** (`10 Years` vs `2.5 Years` vs `2 Months`), a shorter time must have a **shorter bar** (`540 px -> 345 px -> 95 px`) + a high-contrast callout (`"(50x Faster)"`) so nobody misreads a long bar as "took longer".
   - When comparing **valuation/power growth** (`$40K -> $1B -> $1T -> $4T`), bar height grows monotonically (`54 px -> 102 px -> 172 px -> 255 px`) with a progressive golden trendline connecting the tops.
3. **Zero Text-in-Pill Clipping**: If a bar is narrower than its label (`w_bar < text_w + 56 px`), place the label **outside to the right of the bar** with a dark outline, never crammed inside.

### Dimension E — Sound Design & Loudness Standards (`ggt_cinema_skills.build_ggt_sfx`)
- **Loudness**: Integrated `-17.0 to -17.1 LUFS`, True Peak `-2.8 to -2.9 dBFS`, BGM ducked `-4 dB` under voiceover (`loop75-b.wav` / `loop75-c.wav`).
- **Event SFX**: Soft `whoosh` on long inter-region glides, tactile `popb` on staged card/medallion entrances, `stamp` on forensic seals (`100% PHRASE MATCH`, `ARRESTED`), and `ding` on the final payoff word (`PAYOFF`).

---

## Part 3. Concrete Beat-by-Beat Application Matrix for Our Next 12 Viral Expansion Shorts

Every episode below is designed to run through our hardened `preflight.py` (`EPJ=3` single-episode sequential render, `< 4 GiB` RAM footprint):

| # | Episode Slug & Track | Opening Hook (`0–3s`, `w_km`) | Key Wide Multi-Hub Beat (`w_km`, `wide_pts`) | Key Close-Up HR Beat (`w_km`, `z14–z16` Layer) | Staged Living Choreography (`Stage 1 -> Stage 2 -> Continuous Motion`) | Required Real Archival / Official Logo Assets |
|---:|---|---|---|---|---|---|
| **1** | `tibet-nofly`<br>*(Track A: Bottleneck)* | **H3 Red Hatch Dive**: Asia `4,500 -> 2,400 km`, Tibetan Plateau red cross-hatch polygon + yellow flight paths curving around it | `w = 3,800 -> 3,550 km`: Europe-to-Asia flight corridors splitting north & south around Tibet (`wide_pts`: Delhi, Chengdu, Lhasa, Kunming) | `w = 14.0 -> 12.8 km` (`lhasa14_hr`): Lhasa Gonggar Airport in narrow river valley | **Stage 1**: 3D Boeing 787 at `35,000 ft` drops oxygen mask (`10 min timer` counting down). **Stage 2**: Green `10,000 ft` safe-descent line slams into `14,800 ft` red plateau profile (`CRASH` warning pulse). | `Flightradar24` plane icons, Boeing 787 cutout, `ICAO` logo, real Himalayan cockpit photo |
| **2** | `undersea-cables`<br>*(Track A: Bottleneck)* | **H4 Global Network Ignite**: World ocean floor `550,000 mi` cyan subsea fiber web + red `X` on satellite (`1%`) | `w = 2,600 -> 2,400 km`: Red Sea / Suez / Bab el-Mandeb corridor linking Europe & Asia (`wide_pts`: Marseille, Suez, Bab el-Mandeb, Mumbai) | `w = 28.0 -> 25.5 km` (`babel13_hr`): `29 km` Bab el-Mandeb strait pinch point with 17 parallel cables | **Stage 1**: 17 cyan subsea cables thread through the `29 km` strait with travelling light pulses. **Stage 2**: Cargo ship drops dragging steel anchor that severs 4 cables (`2024 Red Sea Cut` shockwave). | Official `Google`, `Meta`, `AWS`, `Microsoft` logos, real armored subsea fiber cross-section photo |
| **3** | `gibraltar-bridge`<br>*(Track A: Bottleneck)* | **H2 Rival Territory Contrast**: Orange Spain vs Green Morocco (`w = 950 -> 650 km`) + `14 km` white measurement line & red `No Bridge` badge | `w = 420 -> 390 km`: Strait of Gibraltar Atlantic-to-Mediterranean current exchange (`wide_pts`: Tangier, Tarifa, Gibraltar, Ceuta) | `w = 16.0 -> 14.5 km` (`gib14_hr`): `14 km` narrows between Point Marroquí & Tangier | **Stage 1**: Side-by-side depth chart (`50 m` normal bridge vs `900 m` Gibraltar abyss). **Stage 2**: Eiffel Tower (`330 m`) + Burj Khalifa (`828 m`) silhouettes sink below the `900 m` seafloor while two-way currents flow! | Spain & Morocco 3D shields, Eiffel Tower & Burj Khalifa scale cutouts, `FIFA 2030` logo |
| **4** | `asml-monopoly`<br>*(Track B: Tech Empire)* | **H1 Country Glow Dive**: Orange Netherlands polygon (`w = 580 -> 320 km`) -> dives into Veldhoven (`ASML` HQ) | `w = 680 -> 630 km`: European EUV optical link (`wide_pts`: Veldhoven NL, Oberkochen DE, Eindhoven NL) | `w = 4.8 -> 4.4 km` (`veld15_hr`): ASML Veldhoven cleanroom campus & twin glass towers | **Stage 1**: `Philips` 1984 leaky shed Polaroid -> `Carl Zeiss` mirror beam from Oberkochen. **Stage 2**: Live EUV laser fires at `50,000 droplets/sec` tin stream -> 3 Boeing 747 cargo jets fly to TSMC, Intel, Samsung! | Official `ASML`, `Carl Zeiss`, `TSMC`, `Philips` logos, real `$380M` Twinscan EXE EUV machine photo |
| **5** | `tsmc-shield`<br>*(Track B: Tech Empire)* | **H3 Target Ring Dive**: Western Pacific (`w = 2,200 -> 480 km`) -> cyan shield dome over Taiwan (`"92% of Advanced Chips"`) | `w = 380 -> 355 km`: Taiwan West Coast "Silicon Shield" corridor (`wide_pts`: Hsinchu, Taichung, Tainan, Kaohsiung) | `w = 8.8 -> 8.0 km` (`hsin15_hr`): Hsinchu Science Park Fab 12 & Fab 20 (`2 nm` megasite) | **Stage 1**: Hsinchu -> Taichung -> Tainan fabs light up sequentially along Taiwan's west coast rail. **Stage 2**: Global tech dependency wheel (`Apple`, `NVIDIA`, `AMD`, `Qualcomm`) tethered to Hsinchu with live wafer pulses! | Official `TSMC`, `Apple`, `NVIDIA`, `AMD` logos, Morris Chang archival portrait medallion, real `300mm` wafer |
| **6** | `starlink-orbit`<br>*(Track B: Tech Empire)* | **H4 Orbital Grid Ignite**: Earth view (`w = 6,200 -> 5,800 km`) with `7,000+` low-Earth-orbit cyan nodes streaming at `550 km` altitude | `w = 4,200 -> 3,950 km`: US-to-Europe trans-Atlantic laser mesh (`wide_pts`: Redmond WA, Boca Chica TX, Cape Canaveral FL, London UK) | `w = 7.5 -> 6.8 km` (`redm15_hr`): SpaceX Starlink factory in Redmond, Washington | **Stage 1**: Altitude bar comparison (`Geostationary 35,786 km / 600ms lag` vs `Starlink 550 km / 25ms` — shorter bar = closer/faster!). **Stage 2**: Inter-satellite laser mesh routes packet faster than subsea glass! | Official `SpaceX` & `Starlink` logos, Falcon 9 fairing cutout, real Starlink v2 Mini satellite photo |
| **7** | `alcatraz-escape`<br>*(Track C: Mystery)* | **H3 Island Lockdown**: SF Bay (`w = 42 -> 18 km`) -> crimson searchlight sweep over Alcatraz Island (`June 1962`) | `w = 14.5 -> 13.5 km`: Full San Francisco Bay tidal current map (`wide_pts`: Alcatraz, Angel Island, Golden Gate Bridge, Marin Headlands) | `w = 1.8 -> 1.6 km` (`alc16_hr`): Alcatraz main cellhouse & north shoreline launch point | **Stage 1**: Papier-mâché dummy heads Polaroid + raincoats raft launch at `10:00 PM`. **Stage 2**: `11:30 PM` slack-tide vs outgoing-tide hydrographic vectors carry the raft north to Angel Island + `1979 FBI Case Closed` vs `US Marshals Open`! | Real `FBI` dummy head evidence photo, Frank Morris & Anglin brothers mugshots, official `FBI` & `US Marshals` seals |
| **8** | `db-cooper`<br>*(Track C: Mystery)* | **H4 Flight Corridor Hijack**: Pacific Northwest (`w = 850 -> 780 km`) -> Boeing 727 red trajectory from Portland to Seattle (`Nov 24, 1971`) | `w = 320 -> 295 km`: Victor 23 airway corridor (`wide_pts`: Portland OR, Mount St. Helens, Ariel WA / Lake Merwin, Tena Bar Columbia River) | `w = 9.5 -> 8.6 km` (`tena14_hr`): Tena Bar sandbar on the Columbia River where `$5,800` in `$20` bills surfaced | **Stage 1**: Boeing 727 aft airstair drops open over SW Washington rainstorm at `8:13 PM` + red parachute drop zone ellipse. **Stage 2**: `1980` Tena Bar discovery of 3 rotting bundles of serial-matched `$20` bills + upstream dredge flow arrows! | Real `1972 FBI D.B. Cooper Sketch`, real photographed `1980 Tena Bar $20 bills`, Boeing 727 aft stairs diagram, `FBI` seal |
| **9** | `kal007-gps`<br>*(Track C: Mystery)* | **H4 Diverging Flight Paths**: North Pacific (`w = 4,400 -> 4,100 km`) -> Green planned route `R-20` vs Red actual magnetic-heading drift into Kamchatka & Sakhalin | `w = 2,800 -> 2,600 km`: Anchorage -> Kamchatka -> Sea of Japan -> Sakhalin (`wide_pts`: Anchorage, Bethel beacon, Kamchatka, Moneron Island) | `w = 18.0 -> 16.5 km` (`mon13_hr`): Moneron Island / Sakhalin intercept point | **Stage 1**: Cockpit autopilot switch stuck in `HEADING (HDG)` instead of `INS` causes `560 km` drift into Soviet restricted radar zones. **Stage 2**: Ronald Reagan signs `1983 Declassification Directive` opening military `GPS` (24 satellites) to civilian aviation! | Real `1983 White House / Reagan GPS Directive` archival card, Boeing 747 cutout, `FAA` & `US Space Force GPS` emblems |
| **10** | `panama-drought`<br>*(Track D: Megaproject)* | **H1 Country Glow Dive**: Panama green polygon (`w = 650 -> 180 km`) -> `82 km` canal cut linking Atlantic & Pacific | `w = 88 -> 82 km`: Full Panama Canal lock-and-lake system (`wide_pts`: Colón Atlantic Locks, Gatun Lake, Culebra Cut, Panama City Pacific Locks) | `w = 11.0 -> 10.0 km` (`gatun14_hr`): Gatun Locks & Gatun Lake freshwater reservoir | **Stage 1**: 2D elevation profile showing ships lifted `26 m` up into **freshwater Gatun Lake** (not sea-level saltwater!). **Stage 2**: Each ship flush drains `200 Million Liters` of freshwater into the ocean -> drought ship queue & `$4M` auction bid! | Official `Panama Canal Authority (ACP)` logo, Neopanamax container ship cutout, real Gatun Locks aerial photo |
| **11** | `chernobyl-sarcophagus`<br>*(Track D: Megaproject)* | **H3 Exclusion Zone Ring**: Ukraine/Belarus border (`w = 650 -> 120 km`) -> `30 km` crimson radioactive exclusion zone ring | `w = 75 -> 68 km`: Pripyat River -> Kyiv Reservoir watershed threat (`wide_pts`: Reactor 4, Pripyat, Chernobyl town, Kyiv Reservoir) | `w = 3.8 -> 3.4 km` (`chorn16_hr`): Reactor 4 & the `36,000-ton` New Safe Confinement arch | **Stage 1**: `1986` decaying concrete Sarcophagus cracks with red radiation pulses. **Stage 2**: Giant `108 m` tall, `36,000-ton` steel arch built `300 m` to the west **slides on Teflon rails** right over Reactor 4 on the satellite map! | Real `1986 Reactor 4` archival photo, real `New Safe Confinement` arch photo, `IAEA` & `EU / EBRD` logos |
| **12** | `berlin-airlift`<br>*(Track D: Megaproject)* | **H2 Divided Territory + Corridors**: East Germany red polygon surrounding West Berlin blue enclave (`w = 520 -> 440 km`) + 3 narrow `32 km` air corridors | `w = 440 -> 410 km`: The 3 Allied air corridors from Frankfurt, Hanover, and Hamburg into Berlin (`wide_pts`: Frankfurt, Bückeburg/Hanover, Hamburg, Tempelhof Berlin) | `w = 5.5 -> 5.0 km` (`temp15_hr`): Iconic curved crescent terminal of Berlin Tempelhof Airport | **Stage 1**: Soviet rail/road/canal blockade locks 3 red prohibition badges around West Berlin (`June 1948`). **Stage 2**: Continuous stream of C-54 Skymaster planes flying down the 3 corridors (`1 plane lands every 45 seconds!`) delivering `2.3 Million Tons` of coal & flour! | Real `1948 Tempelhof C-54` archival photo, Gail Halvorsen ("Candy Bomber") portrait medallion, US/UK/French Allied shields |

---

## Part 4. Memory-Safe Automated Production Pipeline Standard (`EPJ=3` Single-Worker Protocol)

To guarantee zero OOM crashes on the `15 GiB` Linux box while maintaining rapid turnaround:
1. **Pre-Render Gate (`< 22s`, `< 1.2 GiB` RAM)**:
   ```bash
   /workspace/venv-map/bin/python /workspace/next6/eng_test/geo_template/preflight.py <episode_dir>/ggt/ep_ggt.py --release --no-stills
   ```
   Verifies all 12 automated gates including `[camera-hold-zoom]`, `[wide-framing-clip]`, `[glide-smoothness]`, `[living-motion]`, and `[text-pill-fit]`.
2. **Sequential Single-Episode Render (`EPJ=3`, `~140–160s`, `< 3.5 GiB` RAM)**:
   ```bash
   rm -rf <episode_dir>/ggt/build_ggt/parts <episode_dir>/ggt/build_ggt/video.mp4
   EPJ=3 /workspace/venv-map/bin/python <episode_dir>/ggt/ep_ggt.py all
   rm -rf <episode_dir>/ggt/build_ggt/parts <episode_dir>/ggt/build_ggt/video.mp4
   ```
3. **Post-Render 12-Frame Visual Contact Sheet & SRT Sync (`~8s`)**:
   ```bash
   /workspace/venv-map/bin/python /workspace/next6/eng_test/country/upload/gen_srt.py <episode_dir>/ggt /workspace/next6/eng_test/country/upload/<slug>.en.srt
   /workspace/venv-map/bin/python /tmp/make_qc_12up.py <slug>
   ```

---

## 9. Lesson AN (2026-10-27 12:50 KST) — 지형 밀착형 수로·해협·케이블 그래픽 표준 & 최대 2회 집중 이터레이션 원칙

1. **지형 밀착형(Terrain-Aware / Bathymetric Curve) 그래픽 원칙 (`lesson an`)**:
   - 해협(바브엘만데브, 호르무즈 등), 운하, 강줄기, 산맥 우회 항로, 해저 광케이블 다발을 시각화할 때 **절대 육지를 가로지르는 뻣뻣한 직선이나 단순 사각형 테두리로 처리하지 않는다.**
   - 모든 해저 케이블·선박 항로·물류 라인은 실제 바닷길/수로의 중심선(Catmull-Rom / Bezier 다중 제어점 곡선)을 따라 자연스럽게 휘어지며 통과해야 하며, 해안선·반도(예: 호르무즈 해협의 무산담 반도, 바브엘만데브의 페림섬·예멘 해안)를 침범하지 않아야 한다.
   - 병목(Chokepoint) 구간에서는 양안 해안선 핀치 브래킷(Pinch Brackets)과 레이저 거리 캘리퍼(`29 km`, `39 km`), 그리고 사건 발생 지점(선박 닻 끌림 궤적, 케이블 절단 스파크 및 신호 소실 점멸)의 물리적 인과관계를 한눈에 읽히도록 계층화한다.
2. **자체 개선 최대 2회 이터레이션 캡 (`Max 2 Iterations Cap`)**:
   - 에피소드 제작 후 개선 작업은 **최대 2회 이터레이션(1차 구조·그래픽 업그레이드 ➔ 2차 정밀 프레임 검수 및 마감)**으로 엄격히 제한해 메모리·시간 낭비 없이 한 번에 높은 밀도로 완성한다.

---

## 10. Lesson AO (2026-10-27 14:46 KST) — 모바일 쇼츠 최소 폰트 크기 및 고가독성 타이포그래피 표준 (`lesson ao`)

중현 님 피드백(`t608u`: *"그리고 다음 영상부터 폰트 크기 고려해야할듯?"*)을 바탕으로, 1080×1920 세로 쇼츠를 스마트폰(약 6인치 화면)에서 볼 때 작은 서브 라벨·케이블 태그·캘리퍼 부연 설명이 깨알같이 작아 읽히지 않는 문제를 원천 차단하기 위해 **다음 영상부터 모든 텍스트 요소에 모바일 최소 폰트 크기(Minimum Font Size Floor) 및 텍스트 압축률 제한**을 강제한다:

1. **모바일 쇼츠 최소 폰트 크기 기준 (`1080×1920` 캔버스 기준)**:
   - **빅 넘버 / 히어로 스탯 (`BigNum` / `Stat Pill` 메인 수치)**: **최소 `56–88 px`** (`Fredoka 700`, 두꺼운 외곽선 `outline_w >= 8px`).
   - **국가명 / 주요 지명 / 초크포인트 배너 (`CountryLabel` / `Pinch Caliper` 거리 수치 `29 km`, `39 km`)**: **최소 `42–56 px`** (기존 `30–34 px` 금지).
   - **정보 카드 / 비교 차트 제목 (`Card Title` / `Bar Chart Header`)**: **최소 `34–40 px`** (기존 `23–26 px` 금지).
   - **정보 카드 본문 / 막대 라벨 / 주요 태그 (`Bar Label` / `Pill Tag` / `Callout Label`)**: **최소 `28–34 px`** (기존 `17–21 px` 절대 금지!).
   - **보조 캡션 / 서브 노트 (`Sub-label` / `Footer Note`)**: **절대 최소 하한선 `26 px` 이상** (`26 px` 미만의 마이크로 텍스트 `15–22 px`는 모바일에서 가독성이 급격히 떨어지므로 아예 쓰지 않는다).

2. **문구 압축(Copy Compression)으로 큰 폰트 확보**:
   - 긴 문장을 작은 폰트(`17–20 px`)로 구겨 넣거나 가로폭을 `0.65x`로 찌그러뜨리는 대신, **핵심 단어 2~4개로 문구를 압축**하여 **`28–38 px`의 큼직하고 또렷한 정배율(`scale_x >= 0.88`) 폰트**로 한눈에 꽂히게 만든다.
   - 예: `"17 Europe-Asia Subsea Fiber Trunks • Google / Meta / AWS"` (`19 px`) ➔ **`"17 SUBSEA CABLES"`** (`36 px`) + 공식 로고 배지 나란히 배치!
   - 예: `"SAFE BREATHING ALTITUDE: 3,000 m (10-MIN O2 LIMIT)"` (`17 px`) ➔ **`"SAFE AIR: 3,000 m"`** (`34 px`)!

3. **한 화면 최대 텍스트 밀도 제한 (`Max 3 Text Groups`)**:
   - 한 순간에 화면에 떠 있는 텍스트 그룹(상단 자막 제외)은 **최대 2~3개**로 제한하고, 각 요소가 등장할 때 큼직한 폰트로 시원하게 읽히도록 여백을 확보한다.

---

## 11. Lesson AP (2026-10-27 16:35 KST) — 조악한 도형/사다리꼴 박스 영구 금지(`[polygon-box-ban]`) & 오픈맵 실사 컷아웃 + 초거대 필 배지(`>= 38–68 px`) 표준

중현 님 검수 피드백(`t613u–t614u`: *"가운데에 왼쪽 2개 보면 박스 안에 퀄리티가 떨어지는것 같은데? QC 통과한거 맞아?"*)을 반영해, 다음 3가지 품질 게이트를 `preflight.py`와 `ggt_cinema_skills.py`에 영구 강제한다:

1. **조악한 절차적 다각형(노란 삼각형 빌딩·네모 블록 도표) 및 어두운 사각 다이어그램 박스 영구 금지**:
   - 빌딩(부르즈 할리파 `828m`), 갑문(가툰 갑문 `26m`), 선박, 섬 지형을 코드로 그린 엉성한 삼각형(`draw.polygon`)이나 단색 직사각형 블록(`drawRect`)으로 표현하는 것을 전면 금지한다.
   - 반드시 **실제 고해상도 위키미디어 실사 사진 카드(`410×265`, `CS.archival_sticker`)**와 지형 위에 직접 그려지는 **곡선 스플라인(`Catmull-Rom`)**으로 시각화하며, 위성 지도를 가리는 거대한 어두운 직사각형 컨테이너 박스를 쓰지 않고 `@GeoGlobeTales` 오픈맵 구도를 유지한다.
2. **지도 위 4점 직선 사다리꼴·평행사변형 폴리곤 금지 (`[polygon-box-ban]`)**:
   - `preflight.py`가 모든 `ProgressivePerimeterFX` 및 `HeroFocus` 폴리곤의 꼭짓점 개수를 전수 검사하여, **꼭짓점이 20개 미만인 각진 4점 박스/사다리꼴(`len(ring) < 20`)이 하나라도 있으면 즉시 `FAIL` 처리**한다.
   - 해안선 강조는 열린 자연 해안선 곡선(`ShorelineGlowFX`, `closed=False`) 또는 고해상도 위성 이미지에서 직접 추출한 65점 자연 해안선 윤곽선(`diomede_contours.json`, `panama_contours.json`)만 사용한다.
3. **단일 중앙 히어로 카드(`410×265`) + 초거대 필 배지(`48–68 px`, `CS.draw_pill_label`) 원칙**:
   - 화면 좌우에 작은 카드 2개를 나란히 쪼개 넣는 대신, 스테이지당 **단 하나의 큼직한 중앙 히어로 실사 카드(`410×265`)**와 **단 하나의 초거대 필 배지(`48–68 px` 볼드 + 반투명 다크글래스 알약 배경)**만 배치해 선과 글자의 충돌을 원천 차단하고 모바일 가독성을 극대화한다.
