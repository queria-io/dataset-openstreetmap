-- 閉じた道路は線、閉じた建物は面、リレーションは面か形なし
select osm_type, osm_id, geometry_type
from {{ ref('elements') }}
where (highway = 'residential' and osm_type = 'way' and geometry_type = 'POLYGON'
        and coalesce({{ kind_keys() | reject('equalto', 'highway') | map('tojson') | join(', ') }}) is null
        and tags['area'] is null and tags['building:part'] is null and tags['area:highway'] is null
        and tags['indoor'] is null and tags['ruins'] is null and tags['golf'] is null)
    or (building = 'yes' and osm_type = 'way' and geometry_type = 'LINESTRING'
        and st_isclosed(geometry) and st_npoints(geometry) >= 4 and tags['area'] is null)
    or (osm_type = 'relation' and geometry_type <> 'MULTIPOLYGON')
