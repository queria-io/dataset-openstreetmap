"""小さな地図を変換して、要素・面・メンバーの行を確かめる。"""

from datetime import datetime
from pathlib import Path

import pyarrow.parquet as pq

from pipelines.openstreetmap import convert

OSM = """<?xml version='1.0' encoding='UTF-8'?>
<osm version="0.6">
  <node id="1" version="3" timestamp="2026-01-02T03:04:05Z" uid="7" user="someone" changeset="9" lat="35.0" lon="139.0">
    <tag k="shop" v="convenience"/><tag k="name" v="テスト店"/>
  </node>
  <node id="2" version="1" timestamp="2026-01-01T00:00:00Z" lat="35.0" lon="139.1"/>
  <node id="3" version="1" timestamp="2026-01-01T00:00:00Z" lat="35.1" lon="139.1"/>
  <way id="1" version="1" timestamp="2026-01-01T00:00:00Z">
    <nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="1"/>
    <tag k="building" v="yes"/>
  </way>
  <way id="2" version="1" timestamp="2026-01-01T00:00:00Z"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="1"/></way>
  <way id="3" version="1" timestamp="2026-01-01T00:00:00Z"><nd ref="1"/><nd ref="99"/><tag k="highway" v="path"/></way>
  <relation id="1" version="1" timestamp="2026-01-01T00:00:00Z">
    <member type="way" ref="2" role="outer"/>
    <tag k="type" v="multipolygon"/><tag k="landuse" v="forest"/>
  </relation>
  <relation id="2" version="1" timestamp="2026-01-01T00:00:00Z">
    <member type="node" ref="1" role="stop"/><member type="way" ref="3" role=""/>
    <tag k="type" v="route"/><tag k="route" v="bus"/>
  </relation>
</osm>
"""


def rows(path: Path) -> list[dict]:
    return pq.read_table(path).to_pylist()


def test_convert(tmp_path):
    source = tmp_path / "map.osm"
    source.write_text(OSM)
    assert convert(source, tmp_path) == {"elements": 5, "areas": 1, "members": 3}

    elements = {(r["osm_type"], r["osm_id"]): r for r in rows(tmp_path / "elements.parquet")}
    # タグの無いノードとウェイは入れない
    assert set(elements) == {("node", 1), ("way", 1), ("way", 3), ("relation", 1), ("relation", 2)}
    shop = elements["node", 1]
    assert dict(shop["tags"]) == {"shop": "convenience", "name": "テスト店"}
    assert (shop["version"], shop["updated_at"]) == (3, datetime(2026, 1, 2, 3, 4, 5))
    # 編集した人の情報を持たない
    assert set(shop) == {"osm_type", "osm_id", "version", "updated_at", "tags", "wkb"}
    # 位置の無いノードを含むウェイは、行を残して形だけ空にする
    assert elements["way", 1]["wkb"] and elements["way", 3]["wkb"] is None

    assert [r["relation_id"] for r in rows(tmp_path / "areas.parquet")] == [1]
    assert [(r["relation_id"], r["position"], r["member_type"], r["member_id"]) for r in rows(tmp_path / "members.parquet")] == [
        (1, 1, "way", 2),
        (2, 1, "node", 1),
        (2, 2, "way", 3),
    ]
