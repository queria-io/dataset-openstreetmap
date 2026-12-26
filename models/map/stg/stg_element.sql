{# タグの付いた要素。主なタグを列にし、閉じたウェイのうち面を表すものを面にする #}

with elements as (
    select * exclude (wkb), st_geomfromwkb(wkb) as line
    from {{ ref('raw_element') }}
)

select
    osm_type,
    osm_id,
    {{ tag_columns(name_keys()) }},
    {{ tag_columns(kind_keys()) }},
    tags,
    version,
    updated_at,
    case
        when osm_type = 'way' and st_npoints(line) >= 4 and st_isclosed(line) and {{ is_area() }}
            then st_makepolygon(line)
        else line
    end as geometry
from elements
