-- One row per study airport and local hour: scheduled departures in that hour
-- next to the weather observed in that same hour at the airport.
with weather as (
    select * from {{ ref('prep_elliott_weather_hourly') }}
),

flights as (
    select
        origin_airport                                         as airport_code,
        sched_dep_hour_local                                   as observed_at_local,
        count(*)                                               as departures_scheduled,
        count(*) filter (where is_cancelled)                   as departures_cancelled,
        count(*) filter (where cancellation_reason = 'weather') as cancelled_weather,
        avg(dep_delay_min) filter (where is_operated)          as avg_dep_delay_min
    from {{ ref('prep_elliott_flights') }}
    group by 1, 2
)

select
    w.airport_hour_id,
    w.airport_code,
    w.airport_role,
    w.observed_at_local,
    w.local_date,
    w.local_hour_of_day,
    w.period,

    coalesce(f.departures_scheduled, 0)                                   as departures_scheduled,
    coalesce(f.departures_cancelled, 0)                                   as departures_cancelled,
    coalesce(f.cancelled_weather, 0)                                      as cancelled_weather,
    f.departures_cancelled::numeric / nullif(f.departures_scheduled, 0)   as cancel_rate,
    round(f.avg_dep_delay_min, 1)                                         as avg_dep_delay_min,

    w.temp_c,
    w.wind_speed_kmh,
    w.pressure_hpa,
    w.precip_mm,
    w.humidity_pct,
    w.weather_code,
    w.condition,
    w.is_snow,
    w.is_freezing_precip
from weather as w
left join flights as f
    on w.airport_code = f.airport_code
   and w.observed_at_local = f.observed_at_local
