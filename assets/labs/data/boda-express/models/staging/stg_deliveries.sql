-- One clean row per delivery: proper types, consistent status text.
select
    delivery_id,
    rider_id,
    zone,
    cast(promised_at as timestamp) as promised_at,
    cast(delivered_at as timestamp) as delivered_at,
    lower(trim(status)) as status,
    cast(loaded_at as timestamp) as loaded_at
from {{ source('raw', 'deliveries') }}
