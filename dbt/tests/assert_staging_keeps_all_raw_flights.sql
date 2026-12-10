-- #1 Staging must not lose or duplicate flights: raw rows = staging rows.
with counts as (
    select
        (select count(*) from {{ source('raw', 'raw_flights') }})  as raw_rows,
        (select count(*) from {{ ref('stg_elliott_flights') }})    as stg_rows
)
select * from counts where raw_rows <> stg_rows
