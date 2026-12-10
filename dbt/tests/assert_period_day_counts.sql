-- #4 Guards the period_of macro: per airport 21 normal, 6 storm and 4 aftermath days.
select airport_code, period, count(*) as days
from {{ ref('mart_elliott_airport_daily') }}
group by airport_code, period
having count(*) <> case period
                       when 'normal'    then 21
                       when 'storm'     then 6
                       when 'aftermath' then 4
                   end
