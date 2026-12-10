-- #13 Plausibility: the control airport (PHX) should have no snow or freezing hours.
-- If this warns, the station mapping or the weather-code flags are probably wrong.
{{ config(severity='warn') }}
select airport_hour_id, condition
from {{ ref('prep_elliott_weather_hourly') }}
where airport_role = 'control'
  and (is_snow or is_freezing_precip)
