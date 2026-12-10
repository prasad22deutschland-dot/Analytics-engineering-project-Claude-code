-- One row per study airport and local day (5 x 31): flight performance next to that day's weather.
with spine as (
    -- Every airport-day exists, even if a day had no flights.
    select a.airport_code, a.role as airport_role, d::date as local_date
    from {{ ref('seed_elliott_airports') }} as a
    cross join generate_series(date '2022-12-01', date '2022-12-31', interval '1 day') as d
),

flights as (
    select
        origin_airport                                                   as airport_code,
        flight_date                                                      as local_date,
        count(*)                                                         as flights_scheduled,
        count(*) filter (where is_cancelled)                             as flights_cancelled,
        count(*) filter (where is_operated)                              as flights_operated,
        count(*) filter (where cancellation_reason = 'carrier')          as cancelled_carrier,
        count(*) filter (where cancellation_reason = 'weather')          as cancelled_weather,
        count(*) filter (where cancellation_reason = 'national_air_system') as cancelled_nas,
        count(*) filter (where cancellation_reason = 'security')         as cancelled_security,
        count(*) filter (where is_cancelled and is_southwest)            as cancelled_southwest,
        avg(dep_delay_min) filter (where is_operated)                    as avg_dep_delay_min,
        avg(is_dep_delayed_15::int) filter (where is_operated)           as share_dep_delayed_15
    from {{ ref('prep_elliott_flights') }}
    group by 1, 2
),

weather as (
    select
        airport_code,
        local_date,
        count(*)                                     as weather_hours,
        min(temp_c)                                  as min_temp_c,
        avg(temp_c)                                  as avg_temp_c,
        max(temp_c)                                  as max_temp_c,
        avg(wind_speed_kmh)                          as avg_wind_kmh,
        max(wind_speed_kmh)                          as max_wind_kmh,
        min(pressure_hpa)                            as min_pressure_hpa,
        sum(precip_mm)                               as precip_mm,
        count(*) filter (where is_snow)              as snow_hours,
        count(*) filter (where is_freezing_precip)   as freezing_precip_hours
    from {{ ref('prep_elliott_weather_hourly') }}
    group by 1, 2
)

select
    s.airport_code || '|' || s.local_date                              as airport_day_id,
    s.airport_code,
    s.airport_role,
    s.local_date,
    {{ period_of('s.local_date') }}                                    as period,

    coalesce(f.flights_scheduled, 0)                                   as flights_scheduled,
    coalesce(f.flights_cancelled, 0)                                   as flights_cancelled,
    coalesce(f.flights_operated, 0)                                    as flights_operated,
    f.flights_cancelled::numeric / nullif(f.flights_scheduled, 0)      as cancel_rate,
    coalesce(f.cancelled_carrier, 0)                                   as cancelled_carrier,
    coalesce(f.cancelled_weather, 0)                                   as cancelled_weather,
    coalesce(f.cancelled_nas, 0)                                       as cancelled_nas,
    coalesce(f.cancelled_security, 0)                                  as cancelled_security,
    coalesce(f.cancelled_southwest, 0)                                 as cancelled_southwest,
    round(f.avg_dep_delay_min, 1)                                      as avg_dep_delay_min,
    f.share_dep_delayed_15,

    coalesce(w.weather_hours, 0)                                       as weather_hours,
    w.min_temp_c,
    round(w.avg_temp_c, 1)                                             as avg_temp_c,
    w.max_temp_c,
    round(w.avg_wind_kmh, 1)                                           as avg_wind_kmh,
    w.max_wind_kmh,
    w.min_pressure_hpa,
    w.precip_mm,
    coalesce(w.snow_hours, 0)                                          as snow_hours,
    coalesce(w.freezing_precip_hours, 0)                               as freezing_precip_hours
from spine as s
left join flights as f
    on s.airport_code = f.airport_code and s.local_date = f.local_date
left join weather as w
    on s.airport_code = w.airport_code and s.local_date = w.local_date
