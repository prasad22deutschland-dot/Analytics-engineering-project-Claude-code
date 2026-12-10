-- #7 Guards against loading a wrong BTS file: all flights are dated 1-31 Dec 2022.
select flight_id, flight_date
from {{ ref('stg_elliott_flights') }}
where flight_date not between date '2022-12-01' and date '2022-12-31'
