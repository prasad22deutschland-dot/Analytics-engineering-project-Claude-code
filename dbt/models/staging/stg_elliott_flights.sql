-- One row per flight, all US flights (no filtering here): cast text to types, rename.
with source as (
    select * from {{ source('raw', 'raw_flights') }}
),

typed as (
    select
        -- Surrogate key: this combination is unique in the BTS file (checked in Stage 3 planning).
        md5(concat_ws('|', flightdate, reporting_airline, flight_number_reporting_airline,
                      origin, crsdeptime))                          as flight_id,
        flightdate::date                                             as flight_date,
        reporting_airline                                            as airline_code,
        nullif(tail_number, '')                                      as tail_number,
        flight_number_reporting_airline::int                         as flight_number,

        origin                                                       as origin_airport,
        origincityname                                               as origin_city,
        originstate                                                  as origin_state,
        dest                                                         as dest_airport,
        destcityname                                                 as dest_city,
        deststate                                                    as dest_state,

        -- Times are local to the origin (departure) or destination (arrival) airport.
        crsdeptime                                                   as sched_dep_hhmm,
        deptime                                                      as dep_hhmm,
        crsarrtime                                                   as sched_arr_hhmm,
        arrtime                                                      as arr_hhmm,
        depdelay::numeric                                            as dep_delay_min,
        arrdelay::numeric                                            as arr_delay_min,
        (depdel15::numeric = 1)                                      as is_dep_delayed_15,
        (arrdel15::numeric = 1)                                      as is_arr_delayed_15,
        deptimeblk                                                   as dep_time_block,
        taxiout::numeric                                             as taxi_out_min,
        taxiin::numeric                                              as taxi_in_min,

        (cancelled::numeric = 1)                                     as is_cancelled,
        nullif(cancellationcode, '')                                 as cancellation_code,
        (diverted::numeric = 1)                                      as is_diverted,

        crselapsedtime::numeric                                      as sched_elapsed_min,
        actualelapsedtime::numeric                                   as actual_elapsed_min,
        airtime::numeric                                             as air_time_min,
        distance::numeric                                            as distance_miles,

        -- Delay causes (minutes), only filled for flights arriving 15+ min late.
        carrierdelay::numeric                                        as carrier_delay_min,
        weatherdelay::numeric                                        as weather_delay_min,
        nasdelay::numeric                                            as nas_delay_min,
        securitydelay::numeric                                       as security_delay_min,
        lateaircraftdelay::numeric                                   as late_aircraft_delay_min,

        _source_file,
        _loaded_at
    from source
)

select
    *,
    {{ hhmm_to_timestamp('flight_date', 'sched_dep_hhmm') }}         as sched_dep_local,
    -- Actual departure = scheduled + delay. Safer than DepTime, which has no date
    -- and wraps past midnight for late flights.
    {{ hhmm_to_timestamp('flight_date', 'sched_dep_hhmm') }}
        + dep_delay_min * interval '1 minute'                        as actual_dep_local
from typed
