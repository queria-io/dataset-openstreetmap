# ビルドと更新

データセットの概要は [README.md](README.md) にあります。ここにはこのリポジトリでデータセットをビルド・更新する手順を書きます。

```bash
git clone https://github.com/queria-io/dataset-shared.git shared  # 初回のみ。更新は git -C shared pull
uv sync
uv run pytest
scripts/build.sh   # 取得 → 変換 → dbt → 公開
```

- 毎月 4 日に GitHub Actions の Sync が全件を作り直します。同じ入力からは同じテーブルができます
- 取得するファイルは月に 1 回、1 つだけ（約 3GB）です。手元で何度も試すときは、取得済みのファイルを `OSM_PBF=<パス>` で渡します
- `pipelines/openstreetmap.py` が `.osm.pbf` を読んで Parquet にし、dbt がタグを列にして、面にするウェイを決めます
- 列にするタグのキーと、閉じたウェイを面とみなすタグは `macros/tags.sql` にあります。キーを足したときは `elements.tabledoc.yml` に列の説明も足します
- 編集した人の名前・ID と変更セットは収録しません
