-- Flights departing our 5 study airports, with period, hour and readable cancellation reason.
with flights as (
    select * from {{ ref('stg_elliott_flights') }}
),

airports as (
    select airport_code, role from {{ ref('seed_elliott_airports') }}
)

select
    f.flight_id,
    f.flight_date,
    {{ period_of('f.flight_date') }}                       as period,
    f.origin_airport,
    a.role                                                 as airport_role,
    f.dest_airport,
    f.airline_code,
    (f.airline_code = 'WN')                                as is_southwest,
    f.flight_number,
    f.tail_number,

    f.sched_dep_local,
    -- Hour bucket used to join the flight to that hour's weather at the origin.
    date_trunc('hour', f.sched_dep_local)                  as sched_dep_hour_local,
    extract(hour from f.sched_dep_local)::int              as sched_dep_hour_of_day,
    f.actual_dep_local,

    f.is_cancelled,
    f.cancellation_code,
    case f.cancellation_code
        when 'A' then 'carrier'
        when 'B' then 'weather'
        when 'C' then 'national_air_system'
        when 'D' then 'security'
    end                                                    as cancellation_reason,
    f.is_diverted,
    -- Operated = actually flew (not cancelled). Delay metrics use only these flights.
    (not f.is_cancelled)                                   as is_operated,

    f.dep_delay_min,
    f.arr_delay_min,
    f.is_dep_delayed_15,
    f.is_arr_delayed_15,
    f.carrier_delay_min,
    f.weather_delay_min,
    f.nas_delay_min,
    f.security_delay_min,
    f.late_aircraft_delay_min,
    f.distance_miles
from flights as f
inner join airports as a
    on f.origin_airport = a.airport_code
