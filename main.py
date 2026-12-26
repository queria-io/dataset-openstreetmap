"""OpenStreetMap のデータパイプライン。

1. openstreetmap: 日本の抽出を取得して Parquet にする。OSM_PBF に手元のファイルを渡すと取得しない
2. dbt:           dbt ビルド
"""

import logging
import os
from pathlib import Path

from dbt.cli.main import dbtRunner

from pipelines.openstreetmap import download

# dbt を import した時点でルートロガーにハンドラが付くので、force で付け直す。付け直さないと INFO が出ない
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", force=True)
logger = logging.getLogger("pipelines")


def dbt_build():
    dbt = dbtRunner()
    for command in (["deps"], ["build"]):
        if not dbt.invoke(command).success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def main():
    logger.info("1/2: openstreetmap")
    local = os.environ.get("OSM_PBF")
    download(Path("data/openstreetmap"), Path(local) if local else None)

    logger.info("2/2: dbt build")
    dbt_build()


if __name__ == "__main__":
    main()
