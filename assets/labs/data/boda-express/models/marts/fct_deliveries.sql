-- Every delivery with its rider and whether it was on time.
-- Incremental: after the first build, only rows loaded since the last run are
-- processed, and a row with an existing delivery_id replaces the old one.
{{ config(materialized='incremental', unique_key='delivery_id') }}

select
    d.delivery_id,
    d.rider_id,
    r.rider_name,
    d.zone,
    d.promised_at,
    d.delivered_at,
    d.status,
    d.status = 'delivered'
        and d.delivered_at <= d.promised_at + interval 30 minute as on_time,
    d.loaded_at
from {{ ref('stg_deliveries') }} as d
left join {{ ref('stg_riders') }} as r using (rider_id)
{% if is_incremental() %}
where d.loaded_at > (select max(loaded_at) from {{ this }})
{% endif %}
