{# 列にして持つタグのキー。OpenStreetMap で地物の種類を表す主なキー（wiki の Map features）と、
   名称・ブランド・運営者・Wikidata。列の名前はキーと同じで、":" だけ "_" に替える #}
{% macro kind_keys() -%}
    {{ return([
        "amenity", "shop", "tourism", "leisure", "office", "craft", "healthcare", "emergency", "historic",
        "public_transport", "railway", "aeroway", "aerialway", "highway", "building", "landuse", "natural",
        "water", "waterway", "man_made", "power", "barrier", "boundary", "place", "route", "military",
    ]) }}
{%- endmacro %}

{% macro name_keys() -%}
    {{ return(["name", "name:en", "brand", "brand:wikidata", "operator", "wikidata"]) }}
{%- endmacro %}

{% macro tag_columns(keys) -%}
    {% for key in keys -%}
    tags['{{ key }}'] as "{{ key | replace(':', '_') }}"{{ "," if not loop.last }}
    {% endfor -%}
{%- endmacro %}

{# 閉じたウェイを面とみなすタグ。OpenStreetMap には線と面の区別が無いので、osm-polygon-features（CC0）の
   一覧に従う。all はどの値でも、only は挙げた値だけ、except は挙げた値を除いて面になる。値が no のものは除く #}
{% macro is_area() -%}
    {%- set rules = [
        ("building", "all", []),
        ("highway", "only", ["services", "rest_area", "escape", "elevator"]),
        ("natural", "except", ["coastline", "cliff", "ridge", "arete", "tree_row"]),
        ("landuse", "all", []),
        ("waterway", "only", ["riverbank", "dock", "boatyard", "dam"]),
        ("amenity", "all", []),
        ("leisure", "all", []),
        ("barrier", "only", ["city_wall", "ditch", "hedge", "retaining_wall", "wall", "spikes"]),
        ("railway", "only", ["station", "turntable", "roundhouse", "platform"]),
        ("area", "all", []),
        ("boundary", "all", []),
        ("man_made", "except", ["cutline", "embankment", "pipeline"]),
        ("power", "only", ["plant", "substation", "generator", "transformer"]),
        ("place", "all", []),
        ("shop", "all", []),
        ("aeroway", "except", ["taxiway"]),
        ("tourism", "all", []),
        ("historic", "all", []),
        ("public_transport", "all", []),
        ("office", "all", []),
        ("building:part", "all", []),
        ("military", "all", []),
        ("ruins", "all", []),
        ("area:highway", "all", []),
        ("craft", "all", []),
        ("golf", "all", []),
        ("indoor", "all", []),
    ] -%}
    coalesce(tags['area'], '') <> 'no' and (
    {%- for key, match, values in rules %}
        {% if match == "only" -%}
        coalesce(tags['{{ key }}'], '') in ('{{ values | join("', '") }}')
        {%- else -%}
        coalesce(tags['{{ key }}'], 'no') not in ('{{ (["no"] + values) | join("', '") }}')
        {%- endif %}{{ " or" if not loop.last }}
    {%- endfor %}
    )
{%- endmacro %}
