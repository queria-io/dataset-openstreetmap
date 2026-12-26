"""OpenStreetMap の日本の抽出（.osm.pbf）を、表に読める Parquet にする。

- elements.parquet: タグの付いたノード・ウェイ・リレーション。1 行が 1 要素。ウェイの形は線のまま書く
- areas.parquet: マルチポリゴンと境界のリレーションから組み立てた面
- members.parquet: リレーションのメンバー
- source_file.parquet: 読んだファイルの記録

編集した人の名前・ID と変更セットは読まない。
"""

import logging
import tempfile
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import osmium
import pyarrow as pa
import pyarrow.parquet as pq

from shared.fetch import fetch_file, replacing

SOURCE_URL = "https://download.geofabrik.de/asia/japan-latest.osm.pbf"
PAGE_URL = "https://download.geofabrik.de/asia/japan.html"
USER_AGENT = "queria-build (+https://queria.io)"
BATCH_ROWS = 100_000

ELEMENTS = pa.schema([
    ("osm_type", pa.string()),
    ("osm_id", pa.int64()),
    ("version", pa.int32()),
    ("updated_at", pa.timestamp("s")),
    ("tags", pa.map_(pa.string(), pa.string())),
    ("wkb", pa.binary()),
])
AREAS = pa.schema([("relation_id", pa.int64()), ("wkb", pa.binary())])
MEMBERS = pa.schema([
    ("relation_id", pa.int64()),
    ("position", pa.int32()),
    ("member_type", pa.string()),
    ("member_id", pa.int64()),
    ("role", pa.string()),
])
SOURCE_FILE = pa.schema([
    ("url", pa.string()),
    ("page_url", pa.string()),
    ("sha256", pa.string()),
    ("bytes", pa.int64()),
    ("media_type", pa.string()),
    ("retrieved_at", pa.string()),
    ("etag", pa.string()),
    ("last_modified", pa.string()),
    ("data_updated_at", pa.string()),
])
MEMBER_TYPES = {"n": "node", "w": "way", "r": "relation"}

logger = logging.getLogger("pipelines")


class Table:
    """行をためて、BATCH_ROWS 行ごとに Parquet へ書く。"""

    def __init__(self, path: Path, schema: pa.Schema):
        self.schema = schema
        self.writer = pq.ParquetWriter(path, schema, compression="zstd")
        self.rows: list[tuple] = []
        self.count = 0

    def add(self, row: tuple) -> None:
        self.rows.append(row)
        if len(self.rows) >= BATCH_ROWS:
            self.flush()

    def flush(self) -> None:
        if self.rows:
            columns = [pa.array(values, field.type) for values, field in zip(zip(*self.rows), self.schema)]
            self.writer.write_table(pa.table(columns, schema=self.schema))
            self.count += len(self.rows)
            self.rows.clear()

    def close(self) -> None:
        self.flush()
        self.writer.close()


def data_updated_at(pbf: Path) -> str:
    """抽出が何時点の OpenStreetMap かを、ファイルのヘッダーから読む（UTC）。"""
    with osmium.io.Reader(str(pbf), osmium.osm.osm_entity_bits.NOTHING) as reader:
        value = reader.header().get("osmosis_replication_timestamp")
    if not value:
        raise RuntimeError(f"{pbf} has no replication timestamp")
    return datetime.fromisoformat(value).astimezone(timezone.utc).isoformat()


def geometry(create: Callable[..., str], source) -> bytes | None:
    """形を WKB にする。位置の無いノードを含むウェイなど、形にできないものは None。"""
    try:
        return bytes.fromhex(create(source))
    except (RuntimeError, osmium.InvalidLocationError):
        return None


def row(kind: str, element, wkb: bytes | None) -> tuple:
    return (
        kind,
        element.id,
        element.version,
        element.timestamp.replace(tzinfo=None),
        [(tag.k, tag.v) for tag in element.tags],
        wkb,
    )


def convert(pbf: Path, out: Path) -> dict[str, int]:
    """pbf を読み、out に elements・areas・members の Parquet を書く。行数を返す。"""
    factory = osmium.geom.WKBFactory()
    with (
        replacing(out / "elements.parquet") as elements_path,
        replacing(out / "areas.parquet") as areas_path,
        replacing(out / "members.parquet") as members_path,
        tempfile.NamedTemporaryFile(dir=out, suffix=".locations") as index,
    ):
        elements = Table(elements_path, ELEMENTS)
        areas = Table(areas_path, AREAS)
        members = Table(members_path, MEMBERS)
        # ノードの位置は手元のファイルに置く。日本全体で約 3 億点あり、メモリには載せない
        processor = (
            osmium.FileProcessor(str(pbf))
            .with_locations(f"sparse_file_array,{index.name}")
            .with_areas()
            .with_filter(osmium.filter.EmptyTagFilter())
        )
        for element in processor:
            if element.is_node():
                elements.add(row("node", element, geometry(factory.create_point, element)))
            elif element.is_way():
                elements.add(row("way", element, geometry(factory.create_linestring, element)))
            elif element.is_relation():
                elements.add(row("relation", element, None))
                for position, member in enumerate(element.members, start=1):
                    members.add((element.id, position, MEMBER_TYPES[member.type], member.ref, member.role))
            elif not element.from_way():
                areas.add((element.orig_id(), geometry(factory.create_multipolygon, element)))
        for table in (elements, areas, members):
            table.close()
    return {"elements": elements.count, "areas": areas.count, "members": members.count}


def download(out: Path, local: Path | None = None) -> None:
    """日本の抽出を取得して Parquet にする。local を渡すと、取得せずにそのファイルを読む。"""
    out.mkdir(parents=True, exist_ok=True)
    pbf = local or out / "japan.osm.pbf"
    source = {} if local else fetch_file(SOURCE_URL, pbf, user_agent=USER_AGENT, backoff=15)
    record = {**source, "url": SOURCE_URL, "page_url": PAGE_URL, "data_updated_at": data_updated_at(pbf)}
    logger.info("%s の OpenStreetMap を読む", record["data_updated_at"])
    logger.info("%s", convert(pbf, out))
    with replacing(out / "source_file.parquet") as path:
        pq.write_table(pa.Table.from_pylist([record], schema=SOURCE_FILE), path)
    if not local:
        # ビルドの一時ファイルの置き場所を空ける
        pbf.unlink()
