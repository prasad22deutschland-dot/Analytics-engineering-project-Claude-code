-- #5 Counts are consistent: operated + cancelled = scheduled, per airport-day.
select airport_code, local_date, flights_scheduled, flights_operated, flights_cancelled
from {{ ref('mart_elliott_airport_daily') }}
where flights_operated + flights_cancelled <> flights_scheduled
