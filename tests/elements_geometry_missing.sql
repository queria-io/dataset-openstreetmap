-- ノードには必ず形があり、ウェイで形にできないものは 0.1% より少ない
select osm_type, count(*) as elements, count(*) filter (where geometry is null) as missing
from {{ ref('elements') }}
where osm_type <> 'relation'
group by osm_type
having missing > case osm_type when 'node' then 0 else elements * 0.001 end
