# FlipCut icon library (free 3D icons, commercial use OK)

1,825 trimmed transparent PNGs in one glossy 3D style, for map Shorts props and badges.
Built by `geo_template/tools_icon_lib.py` (re-runnable; raw downloads in `/workspace/iconsrc`, not in git).

| source | icons | licence | official licence | notes |
|---|---|---|---|---|
| `fluent/` Microsoft Fluent UI Emoji, **3D** variant only (skin-tone "Default" only) | 1,595 | **MIT** | https://github.com/microsoft/fluentui-emoji/blob/main/LICENSE | native 256px, about 224px after trim. Use at about 300px or smaller on 1080×1920 |
| `3dicons/` 3dicons v1 by Vijay Verma (@realvjy), "dynamic" camera angle, styles `premium` (bare name) and `color` (`_color` suffix) | 230 | **CC0-1.0** (public domain, no attribution) | https://github.com/realvjy/3dicons/blob/develop/LICENSE · https://3dicons.co/about | 400px source. Brand logos (Blender, Figma, Minecraft, ETH) and "3d" text were excluded |

Full licence texts: `licences/`.

Evaluated and **not** included:
- Kenney 3D packs (CC0): they are 3D models (glb/fbx), not rendered icons.
- Google Noto Emoji (OFL/Apache): flat, not 3D.
- 3dicons.co v2 "premium" tier and IconScout: these are paid or under custom licences.

## Layout
`<source>/<category>/<name>.png`. Categories: activities animals buildings documents emergency faces flags food money nature objects people symbols tech transport water weather.
`catalog.json` → `icons[]`: `name, category, tags, source, licence, path (relative to icon_lib), size [w,h], style, pick` (fluent entries also have `glyph`, `group`).
`picks.json`: 58 FlipCut picks for map episodes (label → ref).
`sheets/<category>[_pN]_{grey,sat}.jpg`: contact sheets on mid-grey and on satellite. `sheets/flipcut_picks.jpg` (`_grey`/`_sat` too).

## Find
```
python3 find.py siren            # fluent/police_car_light ...
python3 find.py wave --cat water
python3 find.py clock --source 3dicons
python3 find.py --picks          # picks with paths
python3 find.py --cats
```
Python: `find.find("money bag")`, `find.path("money_bag")`, `find.path("3dicons/clock_color")`. A bare name prefers fluent.

## Use in the template (opt-in)
```python
import ggt_kit as K, icons_hf
icons_hf.enable_lib()                                   # K.ICONS["lib:<name>"], K.ICONS["lib:<source>/<name>"]
K.Icon(2.0, 5.0, "lib:police_car_light", pos, size=120) # same kw as hf: icons: shadow, shadow_a, anchor, tilt, glow
icons_hf.enable_lib(override={"siren": "police_car_light"})   # swap an existing vector prop for a library PNG
```
Render with `/workspace/venv-map/bin/python` (skia).

## Licence / attribution
- **Fluent (MIT):** commercial use, modification and redistribution in a private repo are allowed. MIT asks you to keep the copyright notice with copies of the *Software*. We keep `licences/fluent_MIT_LICENSE.txt` in this repo. Rendered videos need no on-screen credit. An optional line for the video description:
  `Some icons: Microsoft Fluent Emoji (MIT License) — github.com/microsoft/fluentui-emoji`
- **3dicons (CC0):** no attribution is required. Optional credit: `3D icons: 3dicons.co by Vijay Verma (CC0)`.
- Do not use the icons as a logo or trademark, and do not imply that Microsoft endorses FlipCut.
