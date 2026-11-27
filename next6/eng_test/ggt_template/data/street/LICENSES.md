# Street-level basemap sources

- `s2_urakami_z14.jpg` — EOX Sentinel-2 cloudless 2016 (`s2cloudless_3857`), CC BY 4.0.
  Credit: Sentinel-2 cloudless 2016 by EOX IT Services GmbH
  (Contains modified Copernicus Sentinel data 2016).
- `osm_urakami.json.gz` — OpenStreetMap building, highway, waterway and leisure
  ways around Urakami, Nagasaki. © OpenStreetMap contributors, ODbL.
  Retrieved from overpass.openstreetmap.fr.

Esri / Google tiles are not used.

## Japan GSI seamlessphoto (primary street plate as of 2026-11-10)

See `assets/gsi/LICENSES.md` for the full quoted terms.

- Layer: 全国最新写真（シームレス） `seamlessphoto` z17–18
  `https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg`
- Licence: 国土地理院コンテンツ利用規約 = 公共データ利用規約 PDL 1.0.
  商用利用も可能. Category 2 photo tiles: 出典の記載のみ、申請不要.
- Credit: 出典：国土地理院（地理院タイル 全国最新写真（シームレス）
  https://maps.gsi.go.jp/development/ichiran.html ）を加工して作成
- GRUS / Axelspace extra credit does not apply (Nagasaki is outside the GRUS box).
- Cached under `data/street/gsi_seamless/`.
- Cached under `data/street/gsi_urakami_z18.jpg` (+ sidecar json).
