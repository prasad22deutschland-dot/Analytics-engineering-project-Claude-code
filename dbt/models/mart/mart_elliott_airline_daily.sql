-- One row per airline and day, NATIONWIDE (all US airports): shows whether an airline
-- (e.g. Southwest) broke down beyond what the weather explains (H4).
select
    airline_code || '|' || flight_date                                    as airline_day_id,
    airline_code,
    (airline_code = 'WN')                                                 as is_southwest,
    flight_date,
    {{ period_of('flight_date') }}                                        as period,
    count(*)                                                              as flights_scheduled,
    count(*) filter (where is_cancelled)                                  as flights_cancelled,
    count(*) filter (where is_cancelled)::numeric / count(*)              as cancel_rate,
    count(*) filter (where cancellation_code = 'A')                       as cancelled_carrier,
    count(*) filter (where cancellation_code = 'B')                       as cancelled_weather,
    count(*) filter (where cancellation_code = 'C')                       as cancelled_nas,
    count(*) filter (where cancellation_code = 'D')                       as cancelled_security,
    round(avg(dep_delay_min) filter (where not is_cancelled), 1)          as avg_dep_delay_min,
    avg(is_dep_delayed_15::int) filter (where not is_cancelled)           as share_dep_delayed_15
from {{ ref('stg_elliott_flights') }}
group by airline_code, flight_date
