-- #3 Every airport-day has exactly 24 local weather hours (no gaps or doubles from UTC -> local).
select airport_code, local_date, weather_hours
from {{ ref('mart_elliott_airport_daily') }}
where weather_hours <> 24
