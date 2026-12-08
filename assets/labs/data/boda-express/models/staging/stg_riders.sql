select
    rider_id,
    rider_name,
    home_zone
from {{ source('raw', 'riders') }}
