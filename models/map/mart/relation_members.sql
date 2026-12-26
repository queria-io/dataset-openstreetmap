{# リレーションのメンバー。1 行が、1 つのリレーションの 1 つのメンバー #}

select * from {{ ref('stg_member') }}
order by relation_id, position
