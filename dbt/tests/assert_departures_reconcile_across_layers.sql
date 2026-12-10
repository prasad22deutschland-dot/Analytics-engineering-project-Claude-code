-- #2 Departures from the study airports are the same in raw, prep, daily mart and hourly mart.
with counts as (
    select
        (select count(*) from {{ source('raw', 'raw_flights') }}
          where origin in (select airport_code from {{ ref('seed_elliott_airports') }}))  as raw_n,
        (select count(*) from {{ ref('prep_elliott_flights') }})                         as prep_n,
        (select sum(flights_scheduled) from {{ ref('mart_elliott_airport_daily') }})     as daily_n,
        (select sum(departures_scheduled) from {{ ref('mart_elliott_airport_hourly') }}) as hourly_n
)
select * from counts
where not (raw_n = prep_n and prep_n = daily_n and daily_n = hourly_n)
