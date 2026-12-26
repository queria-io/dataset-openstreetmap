select relation_id, position, member_type, member_id, nullif(role, '') as role
from {{ ref('raw_member') }}
