-- One row per station-hour (UTC): unpack the Meteostat JSON responses and cast types.
with source as (
    select * from {{ source('raw', 'raw_weather_hourly') }}
),

hours as (
    select
        s.airport_code,
        s.station_id,
        (h ->> 'time')::timestamp      as observed_at_utc,
        (h ->> 'temp')::numeric        as temp_c,
        (h ->> 'dwpt')::numeric        as dew_point_c,
        (h ->> 'rhum')::numeric        as humidity_pct,
        (h ->> 'prcp')::numeric        as precip_mm,
        (h ->> 'snow')::numeric        as snow_depth_mm,   -- empty for our stations
        (h ->> 'wdir')::numeric        as wind_dir_deg,
        (h ->> 'wspd')::numeric        as wind_speed_kmh,
        (h ->> 'wpgt')::numeric        as wind_gust_kmh,   -- empty for our stations
        (h ->> 'pres')::numeric        as pressure_hpa,
        (h ->> 'tsun')::numeric        as sunshine_min,    -- empty for our stations
        (h ->> 'coco')::int            as weather_code,
        s._source_file,
        s._loaded_at
    from source as s
    cross join lateral jsonb_array_elements(s.response -> 'data') as h
)

select
    airport_code || '|' || to_char(observed_at_utc, 'YYYY-MM-DD"T"HH24:MI') as weather_hour_id,
    *
from hours
