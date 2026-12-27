# OpenStreetMap

[OpenStreetMap](https://www.openstreetmap.org/) に登録された日本の店・施設・建物・道路・土地利用・境界などを、SQL で検索・集計できるデータセットです。元のタグをすべて持ち、毎月、全件を取得し直します。

## 出典と利用条件

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)

OpenStreetMap のデータは [Open Database License（ODbL）1.0](https://opendatacommons.org/licenses/odbl/1-0/) で公開されています。このデータセットも同じ ODbL 1.0 で提供します。

- このデータを使った地図や資料を公開するときは、「© OpenStreetMap contributors」と表示し、ODbL で提供されていることが分かるようにします（<https://www.openstreetmap.org/copyright> へのリンクなど）
- このデータを変更したり、ほかのデータと混ぜたりして作ったデータベースを公開するときは、そのデータベースも ODbL で提供する必要があることがあります。条件は [OpenStreetMap Foundation のガイドライン](https://osmfoundation.org/wiki/Licence/Community_Guidelines)で確認してください

データは [Geofabrik](https://download.geofabrik.de/asia/japan.html) が配布する日本の抽出から取得します。編集した人の名前と ID は収録しません。

## テーブル

| テーブル | 内容 |
| --- | --- |
| `map.elements` | タグの付いた地物。1 行が 1 つのノード・ウェイ・リレーション。タグ、形、代表点、メッシュコード、最終更新日時 |
| `map.relation_members` | バス路線や行政界などのリレーションを構成する要素。1 行が 1 メンバー |
| `map.source_files` | 読んだファイルの URL・ハッシュ値・データの時点 |

## 使い方

東京駅のまわり（2 次メッシュ 533946）のカフェを、名称と料理の種類つきで取り出す:

```sql
SELECT name, brand, tags['cuisine'] AS cuisine, tags['opening_hours'] AS opening_hours, source_url
FROM openstreetmap.map.elements
WHERE mesh_10km_code = 533946 AND amenity = 'cafe';
```

全国のコンビニを、ブランドごとに数える:

```sql
SELECT brand_wikidata, mode(brand) AS brand, count(*) AS stores
FROM openstreetmap.map.elements
WHERE shop = 'convenience'
GROUP BY brand_wikidata
ORDER BY stores DESC;
```

同じブランドが「7-ELEVEN」「セブン-イレブン」のように違う表記で登録されているので、`brand_wikidata` でまとめます。`brand_wikidata` の無い店は NULL の行に入ります。

バス路線の停留所を、路線の中の順に並べる:

```sql
SELECT route.name AS route_name, member.position, stop.name AS stop_name
FROM openstreetmap.map.elements AS route
JOIN openstreetmap.map.relation_members AS member ON member.relation_id = route.osm_id
JOIN openstreetmap.map.elements AS stop
    ON stop.osm_type = member.member_type AND stop.osm_id = member.member_id
WHERE route.osm_type = 'relation' AND route.route = 'bus' AND member.role LIKE 'platform%'
ORDER BY route.osm_id, member.position
LIMIT 100;
```

## 注意

- 1 つの地物を表すのは `osm_type` と `osm_id` の組です。`osm_id` だけでは、ノードとウェイで同じ番号が重なります
- 種類は、タグのキーと同じ名前の列（`amenity`・`shop`・`building` など）で絞ります。値の意味は [OpenStreetMap Wiki の Map features](https://wiki.openstreetmap.org/wiki/Map_features) にあります。`"natural"` は SQL の予約語なので、二重引用符で囲みます
- 列に無いタグは `tags['キー']` で取り出します。無いキーは NULL になります
- 閉じたウェイは、タグが面を表すときだけ POLYGON にしています。判定は [osm-polygon-features](https://github.com/tyrasd/osm-polygon-features) の一覧に従います。環状交差点のように閉じた道路は LINESTRING です
- マルチポリゴンと境界のリレーションは MULTIPOLYGON です。バス路線・右左折の規制などのリレーションと、面を組み立てられなかったリレーションは `geometry` が NULL です。路線の形は、`relation_members` のメンバーを `elements` と結合して取り出します
- タグの無いノードとウェイ（線の頂点や、面を構成する線）は収録しません
- 登録の網羅の度合いは地域と種類によって違います。件数を地域で比べるときは注意してください

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。
