# Natural Earth Admin-1 Japan subset

This directory contains the 47 Japan prefecture features from **Natural Earth 10m Admin-1, version 5.1.1**. The records retain Natural Earth's `iso_3166_2` identifiers (`JP-01` through `JP-47`) and original polygon geometry. The global source archive is not vendored.

- Source page: https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/
- Source archive filename: `ne_10m_admin_1_states_provinces.zip`
- Pinned source archive SHA-256: `efc59726337323058f9446210adc96673179cd344e053666ee3d28cb58ba2b05`
- License: Natural Earth data is public domain.
- Extractor: `ggt_template/tools/extract_japan_admin1.py`

Reproduce the subset after obtaining the pinned source archive:

```bash
python3 ggt_template/tools/extract_japan_admin1.py /path/to/ne_10m_admin_1_states_provinces.zip
```

The extractor refuses a different archive hash and checks for exactly 47 distinct Japanese prefecture codes before writing. The repository's separate Japan satellite basemap remains `ggt_template/data/basemap_cache/regions/japan_bm8.jpg`; the video maps the Natural Earth outlines to this basemap through the existing camera projection.
