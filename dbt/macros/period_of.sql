{#- Storm periods for Winter Storm Elliott, defined once for every model.
    normal = 1-20 and 31 Dec, storm = 21-26 Dec, aftermath = 27-30 Dec (local dates). -#}
{% macro period_of(date_expr) -%}
    case
        when {{ date_expr }} between date '2022-12-21' and date '2022-12-26' then 'storm'
        when {{ date_expr }} between date '2022-12-27' and date '2022-12-30' then 'aftermath'
        else 'normal'
    end
{%- endmacro %}
