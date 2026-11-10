# Cloud assets

Stage A `CloudVignette` (`extras.draw_clouds`) builds the cloud plate from
a commercial-OK video (preferred) or photograph: luminance is used as a
height field, tinted to the measured ref slate palette, scaled so the
formations read as large soft billows, then multiplied by the clear-hole
cover (550af7e compositor: plate + mirror mosaic + soft SDF hole). Frames
are sampled across the clip so the deck slowly billows over time.
Reference frames are never sampled. No procedural cells, Voronoi or noise.

Likely stock source used by CapCut/AE map-edit creators: a 'clouds overlay',
'flying through clouds', or 'aerial clouds from above' / 'sea of clouds'
drone clip. The primary plate below is a Pexels-licensed equivalent of that look.

| file | source | licence | notes |
|---|---|---|---|
| `pexels_38883211/f*.jpg` | [Pexels 38883211](https://www.pexels.com/video/aerial-view-of-majestic-cumulus-clouds-38883211/) “Aerial View of Majestic Cumulus Clouds” by Kay C (Aug 2026). Download `https://www.pexels.com/download/video/38883211/` | [Pexels License](https://www.pexels.com/license/) — free for commercial use, no attribution required | **Primary video plate (picked over B/C).** 1440×2560, ~24 fps, 8.93 s. Extracted 10 frames cropped to the densest heap band (y 0.40–0.74): packed cauliflower tops with lit rims and darker crevices. Sampled by t so the deck slowly billows. |
| `pexels_3129724` (tested, not shipped as primary) | [Pexels 3129724](https://www.pexels.com/video/video-footage-of-flying-over-the-clouds-in-the-air-3129724/) “Flying Over The Clouds In The Air” by Pressmaster | [Pexels License](https://www.pexels.com/license/) | Candidate B: rejected by eye as streaky/wispy in composite. |
| `pexels_38999459` (tested, not shipped as primary) | [Pexels 38999459](https://www.pexels.com/video/stunning-aerial-view-of-clouds-and-sea-38999459/) “Stunning Aerial View of Clouds and Sea” by C1 Superstar | [Pexels License](https://www.pexels.com/license/) | Candidate C: rejected by eye as a regular cell carpet. |
| `pexels_3084580/f*.jpg` | [Pexels 3084580](https://www.pexels.com/video/drone-flying-above-the-sea-of-clouds-3084580/) “Drone Flying Above The Sea Of Clouds” by Indigo Blackwood (2019). Download `https://www.pexels.com/download/video/3084580/` → `https://videos.pexels.com/video-files/3084580/3084580-hd_1920_1080_25fps.mp4` | [Pexels License](https://www.pexels.com/license/) — free for commercial use, no attribution required | Former primary (a8de35e). Rejected by eye as a flat haze sheet. 1920×1080, 25 fps, 45.42 s. Extracted 20 frames, sky cropped, width 1920. Large soft overlapping billows seen from above — the CapCut/AE 'sea of clouds' look. |
| `pexels_34659069/f*.jpg` | [Pexels 34659069](https://www.pexels.com/video/majestic-drone-view-above-rolling-clouds-34659069/) “Majestic Drone View Above Rolling Clouds” by Septimiu Lupea. Download `https://www.pexels.com/download/video/34659069/` | [Pexels License](https://www.pexels.com/license/) — free for commercial use, no attribution required | Alternate larger-scale overcast roll (4K, 29.97 fps, 26.53 s). Extracted 12 frames; sky and left pylon cropped. Not composited (a tower silhouette remains in some frames); kept as a spare overhead plate. |
| `noaa_cumulus_pd.jpg` | [NOAA fly00224 / Wikimedia](https://commons.wikimedia.org/wiki/File:Cumulus_clouds14_-_NOAA.jpg) original [photolib.noaa.gov fly00224](https://www.photolib.noaa.gov/flight/fly00224.htm) | US public domain (work of a NOAA employee) | Former primary still. Overhead field of distinct lit cumulus; its small orbital cells read as popcorn, so it is no longer composited. Airplane wing cropped at load. Image ID fly00224, Flying with NOAA Collection. |
| `airplane_cc0.jpg` | [Clouds-Airplane.jpg](https://commons.wikimedia.org/wiki/File:Clouds-Airplane.jpg) by Evan-Amos (Vanamo Media), 2006 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | Airplane-window deck of puffs; horizon band cropped. Spare. |
| `pexels_aerial_164172.jpg` | [Pexels 164172](https://www.pexels.com/photo/aerial-photography-of-clouds-164172/) (Pixabay origin, photographer via Pexels) | [Pexels License](https://www.pexels.com/license/) — free for commercial use, no attribution required | Aerial cumulus; empty blue sky cropped at load. Still-photo fallback if video frames are missing. |
| `drone_ocean_cc0.jpg` | [Clouds above ocean drone view](https://commons.wikimedia.org/wiki/File:Clouds_above_ocean_drone_view_(Unsplash).jpg) by Ben Duchac, Unsplash (published before 2017-06-05) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | Spare. Contains coastline/ocean, so it is not used as a primary tile. |

NASA Visible Earth “Blue Marble: Clouds” (public domain) was considered as a
large-scale weather mosaic; the Brazil refs match a sea-of-clouds overlay
more closely than a planetary cloud map, so the NASA mosaic is not shipped.

`tone_target.json` is not a pixel plate. It stores Lab luminance/chroma
CDFs measured from the flow-ref cloud regions so `draw_clouds` can
histogram-match the cloud layer's tone (lifted shadows, softer blue-grey)
without sampling ref pixels at render time.
