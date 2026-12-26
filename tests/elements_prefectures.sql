-- 47 都道府県の行政界が 1 つずつあり、面を組み立てられないものは 2 つまで。
-- 抽出の範囲の外にある島を含む都道府県は、境界の線が欠けるので面にならない
select count(*) as prefectures, count(geometry) as with_geometry
from {{ ref('elements') }}
where osm_type = 'relation' and boundary = 'administrative' and tags['admin_level'] = '4'
    and regexp_matches(name, '^(北海道|東京都|京都府|大阪府|.{2,3}県)$')
having prefectures <> 47 or with_geometry < 45
