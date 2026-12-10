-- Hourly weather per airport in LOCAL time (flights are local), December only,
-- with period and snow / freezing-precipitation flags.
with weather as (
    select * from {{ ref('stg_elliott_weather_hourly') }}
),

airports as (
    select airport_code, iana_tz, role from {{ ref('seed_elliott_airports') }}
),

codes as (
    select * from {{ ref('seed_elliott_weather_codes') }}
),

localised as (
    select
        w.*,
        a.role as airport_role,
        -- UTC (naive) -> timestamptz -> local wall-clock time of the airport.
        (w.observed_at_utc at time zone 'UTC') at time zone a.iana_tz as observed_at_local
    from weather as w
    inner join airports as a
        on w.airport_code = a.airport_code
)

select
    l.airport_code || '|' || to_char(l.observed_at_local, 'YYYY-MM-DD"T"HH24:MI') as airport_hour_id,
    l.airport_code,
    l.airport_role,
    l.observed_at_local,
    l.observed_at_local::date                                   as local_date,
    extract(hour from l.observed_at_local)::int                 as local_hour_of_day,
    {{ period_of('l.observed_at_local::date') }}                as period,
    l.observed_at_utc,
    l.temp_c,
    l.dew_point_c,
    l.humidity_pct,
    l.precip_mm,
    l.wind_dir_deg,
    l.wind_speed_kmh,
    l.pressure_hpa,
    l.weather_code,
    c.condition,
    c.is_snow,
    c.is_freezing_precip
from localised as l
left join codes as c
    on l.weather_code = c.weather_code
-- The API call ran to 1 Jan UTC so that every local hour of December is covered.
where l.observed_at_local >= timestamp '2022-12-01 00:00'
  and l.observed_at_local <  timestamp '2023-01-01 00:00'
