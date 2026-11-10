# Cloud assets

Stage A `CloudVignette` (`extras.draw_clouds`) builds the cloud plate from
these photographs: luminance is used as a height field, tinted to the
measured ref slate palette, scaled so typical puff width matches the ref,
then multiplied by the clear-hole cover. Reference frames are never sampled.

| file | source | licence | notes |
|---|---|---|---|
| `noaa_cumulus_pd.jpg` | [NOAA fly00224 / Wikimedia](https://commons.wikimedia.org/wiki/File:Cumulus_clouds14_-_NOAA.jpg) original [photolib.noaa.gov fly00224](https://www.photolib.noaa.gov/flight/fly00224.htm) | US public domain (work of a NOAA employee) | Primary tile: overhead field of distinct lit cumulus. Airplane wing cropped at load. Image ID fly00224, Flying with NOAA Collection. |
| `airplane_cc0.jpg` | [Clouds-Airplane.jpg](https://commons.wikimedia.org/wiki/File:Clouds-Airplane.jpg) by Evan-Amos (Vanamo Media), 2006 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | Airplane-window deck of puffs; horizon band cropped. |
| `pexels_aerial_164172.jpg` | [Pexels 164172](https://www.pexels.com/photo/aerial-photography-of-clouds-164172/) (Pixabay origin, photographer via Pexels) | [Pexels License](https://www.pexels.com/license/) — free for commercial use, no attribution required | Aerial cumulus; empty blue sky cropped at load. |
| `drone_ocean_cc0.jpg` | [Clouds above ocean drone view](https://commons.wikimedia.org/wiki/File:Clouds_above_ocean_drone_view_(Unsplash).jpg) by Ben Duchac, Unsplash (published before 2017-06-05) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | Spare. Contains coastline/ocean, so it is not used as a primary tile. |

NASA Visible Earth “Blue Marble: Clouds” (public domain) was considered as a
large-scale weather mosaic; individual puffs in the Brazil refs are closer
to the NOAA / aerial photographs above, so the NASA mosaic is not shipped.
