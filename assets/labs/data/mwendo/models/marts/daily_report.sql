-- The 6 AM report: yesterday's deliveries per zone.
select
    cast(promised_at as date) as delivery_date,
    zone,
    count(*) as deliveries,
    count(*) filter (where status = 'delivered') as delivered,
    count(*) filter (where status = 'failed') as failed,
    round(100.0 * count(*) filter (where on_time)
          / nullif(count(*) filter (where status = 'delivered'), 0), 1) as on_time_pct
from {{ ref('fct_deliveries') }}
group by all
order by all
