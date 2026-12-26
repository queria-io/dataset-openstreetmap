select
    url as source_url,
    page_url,
    sha256,
    bytes,
    media_type,
    retrieved_at::timestamptz at time zone 'UTC' as retrieved_at,
    etag,
    last_modified,
    data_updated_at::timestamptz at time zone 'UTC' as data_updated_at
from {{ ref('raw_source_file') }}
