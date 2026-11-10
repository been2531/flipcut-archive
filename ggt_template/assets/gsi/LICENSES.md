# Japan GSI 地理院タイル — 全国最新写真（シームレス）

Audit date: 2026-11-10 JST (Asia/Seoul). Layer used: `seamlessphoto`
`https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg` at zoom 17–18
for the Nagasaki / Urakami street plate (camera t9.2, label t4.0, heatmap t6.8).

**Commercial-OK verdict: YES**, with 出典明示 and a processing credit.
No Survey Act 申請 is required for this layer. Esri / Google tiles are not used.

The plate is cropped, colour-graded and composited (rings, captions). That is
編集・加工, so the on-frame and file credit must say the tiles were processed,
and must not present the result as unprocessed GSI work.

## Governing terms

GSI content terms (国土地理院コンテンツ利用規約) adopt the Japanese
government Public Data License 1.0 (公共データ利用規約 第1.0版 / PDL1.0):

- https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html
- https://www.digital.go.jp/resources/open_data/public_data_license_v1.0

### Commercial use (PDL 1.0 §1, fetched 2026-11-10)

> 当ウェブサイトで公開している情報（以下「コンテンツ」といいます。）は、別の利用ルールが適用されるコンテンツを除き、どなたでも以下の1.1.から1.7.に定める利用ルール（以下「本利用ルール」といいます。）に従って、複製、公衆送信、翻訳・変形等の翻案等、自由に利用できます（本利用ルールに従って利用できるコンテンツを、以下「本コンテンツ」といいます。）。商用利用も可能です。

PDL 1.0 is also compatible with CC BY 4.0 (PDL 1.0 §1.7.3).

### 出典明示 (PDL 1.0 §1.1)

> 本コンテンツを利用する際は出典を記載してください。

> 本コンテンツを編集・加工等して利用する場合は、上記出典とは別に、編集・加工等を行ったこと及びその主体を記載してください。[…]なお、編集・加工した情報を、あたかも国又は府省等[…]が作成した未加工のままであるかのような態様で公表・利用してはいけません。

Example form given by PDL 1.0: 「○○動向調査」（D庁）（当該ページのURL）を加工して作成.

On-frame / file credit used here:

`出典：国土地理院（地理院タイル 全国最新写真（シームレス） https://maps.gsi.go.jp/development/ichiran.html ）を加工して作成`

### 申請 threshold — photo tiles are category 2 (no 申請)

Tile catalogue (地理院タイル一覧), fetched 2026-11-10:
https://maps.gsi.go.jp/development/ichiran.html

GSI splits tiles into three buckets:

1. 基本測量成果 — Survey Act 申請 may be required (except realtime display, which is 出典 only).
2. **基本測量成果以外で出典の記載のみで利用可能なもの**
3. Other (third-party rules may apply).

Category 2 ご利用について (verbatim):

> 基本測量成果以外で出典の記載のみで利用可能なものは、出典を記載いただくことで、申請なくご利用いただけます。出典は「国土地理院」または「地理院タイル」等と記載してください。ただし、タイルによっては「国土地理院」または「地理院タイル」等の出所明示に加えて、個別の出所の明示が必要な場合があります。詳細は各情報の備考をご覧ください。

Realtime display (any GSI tile, including category 1) is also 申請不要 with 出典 plus a link to the catalogue:

> 地理院タイルをウェブサイトやソフトウェア、アプリケーション上でリアルタイムに読み込んで利用する場合、地理院タイルは出典の明示のみで申請不要でご利用いただけます。出典は、「国土地理院」または「地理院タイル」等と記載していただき、地理院タイル一覧ページ（ https://maps.gsi.go.jp/development/ichiran.html）へのリンクを付けてください。

`seamlessphoto` / 全国最新写真（シームレス） is listed under **写真**, which sits in category 2 (not under 標準地図 / 淡色地図, which are 基本測量成果). Zoom 14–18. Remarks (verbatim):

> この地理院タイルは「電子国土基本図（オルソ画像）」、「東日本大震災後正射画像」、「森林（国有林・民有林）の空中写真（林野庁）」、「地方公共団体等の空中写真」、「簡易空中写真」、「国土画像情報」から作成しております。
> 詳細については、「シームレス空中写真について」をご覧ください。
> なお、一部において、米国航空宇宙局（NASA）/米国地質調査所（USGS）の地球観測衛星Landsat-8の画像、Axelspace CorporationのGRUS画像を使用しております。GRUS画像を含むタイル画像を利用する場合は、「国土地理院コンテンツ利用規約」で定める方法での出所明示に加え、以下の出所もあわせて明示してください。
> 「GRUS画像（© Axelspace）」
> ※GRUS画像範囲： 北緯20度24分28秒～北緯20度27分21秒、 東経136度3分58秒～東経136度8分25秒

Nagasaki / Urakami (~32.77°N, 129.86°E) is far outside the GRUS box (Ogasawara / 20.4°N, 136.1°E), so the extra Axelspace credit is **not** required for this plate.

Survey-results procedure page (https://www.gsi.go.jp/LAW/2930-index.html) treats 写真タイル as 基本測量成果以外 — consistent with category 2.

### Nagasaki City ortho note (not a downstream 申請)

`seamlessphoto_precaution.pdf` (https://cyberjapandata.gsi.go.jp/legend/seamlessphoto_precaution.pdf)
states that the national mosaic includes local-government orthos GSI obtained
approval to use:

> 全国最新写真（シームレス）は、国土地理院が作成したオルソ画像の他、下記の地方公共団体等の承認を得て、当該地方公共団体等が作成したオルソ画像を使用し、調製したものである。

The Nagasaki City row (table of 地方公共団体等 / 承認権者 / 承認番号等 / 承認日):

> 長崎県長崎市　長崎市長　測量法に基づく長崎市長承認（令和７年11月25日　長都計第347号）　令和7年11月25日

That is GSI’s own clearance to incorporate Nagasaki City imagery into the
mosaic. Unlike the Mie fisheries-coop note in the same PDF (which tells
*third parties* they must re-apply before further copying that coop’s ortho),
the Nagasaki row has **no** additional 第三者 reproduction clause.

End-user use of the published `seamlessphoto` tiles covering Urakami therefore
stays under category 2 + PDL 1.0: 出典のみ, 申請不要, 商用利用も可能.

## Cache / server load

Tiles are fetched once and cached under `data/street/gsi_seamless/`. Do not
hammer `cyberjapandata.gsi.go.jp`.

## What this is not

- Not 標準地図 / 淡色地図 (those *are* 基本測量成果 and can need 申請 when
  downloaded or processed outside realtime display).
- Not Esri, Google, or EOX 2018+.
