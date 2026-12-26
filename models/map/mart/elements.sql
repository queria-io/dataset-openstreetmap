{# 日本の地物。1 行が、タグの付いたノード・ウェイ・リレーションの 1 要素。
   店や施設、道路だけの行、建物だけの行の順に並べ、その中を 3 次メッシュの順に並べる。
   建物と道路が行の 8 割を占めるので、店や施設を探すクエリが読む行グループを減らすため #}

with elements as (
    select stg_element.* exclude (geometry), coalesce(stg_element.geometry, stg_area.geometry) as geometry
    from {{ ref('stg_element') }} as stg_element
    left join {{ ref('stg_area') }} as stg_area
        on stg_element.osm_type = 'relation' and stg_element.osm_id = stg_area.relation_id
),

located as (
    select *, st_pointonsurface(geometry) as point
    from elements
)

select
    located.* exclude (tags, version, updated_at, geometry, point),
    tags,
    st_geometrytype(geometry)::varchar as geometry_type,
    st_x(point) as longitude,
    st_y(point) as latitude,
    {{ jis_mesh1('st_x(point)', 'st_y(point)') }} as mesh_80km_code,
    {{ jis_mesh2('st_x(point)', 'st_y(point)') }} as mesh_10km_code,
    {{ jis_mesh3('st_x(point)', 'st_y(point)') }} as mesh_1km_code,
    geometry,
    version,
    updated_at,
    'https://www.openstreetmap.org/' || osm_type || '/' || osm_id as source_url
from located
order by
    case
        when coalesce({{ kind_keys() | reject('in', ['highway', 'building']) | map('tojson') | join(', ') }}) is not null then 0
        when highway is not null then 1
        when building is not null then 2
        else 0
    end,
    mesh_1km_code,
    osm_type,
    osm_id
