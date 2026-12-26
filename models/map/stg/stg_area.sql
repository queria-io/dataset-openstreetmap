{# マルチポリゴンと境界のリレーションの面 #}

select relation_id, st_geomfromwkb(wkb) as geometry
from {{ ref('raw_area') }}
where wkb is not null
