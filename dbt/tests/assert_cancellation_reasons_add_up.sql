-- #6 Every cancellation has exactly one reason: the reason columns add up to the total.
select 'airport_daily' as mart, airport_day_id as row_id, flights_cancelled,
       cancelled_carrier + cancelled_weather + cancelled_nas + cancelled_security as reasons_sum
from {{ ref('mart_elliott_airport_daily') }}
where cancelled_carrier + cancelled_weather + cancelled_nas + cancelled_security <> flights_cancelled

union all

select 'airline_daily', airline_day_id, flights_cancelled,
       cancelled_carrier + cancelled_weather + cancelled_nas + cancelled_security
from {{ ref('mart_elliott_airline_daily') }}
where cancelled_carrier + cancelled_weather + cancelled_nas + cancelled_security <> flights_cancelled
