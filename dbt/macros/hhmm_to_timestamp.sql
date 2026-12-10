{#- Turn a BTS 'HHMM' text time plus a date into a timestamp.
    Adding hours and minutes as intervals makes '2400' become 00:00 of the next day. -#}
{% macro hhmm_to_timestamp(date_expr, hhmm_expr) -%}
    case
        when nullif({{ hhmm_expr }}, '') is null then null
        else {{ date_expr }}
            + left(lpad({{ hhmm_expr }}, 4, '0'), 2)::int * interval '1 hour'
            + right(lpad({{ hhmm_expr }}, 4, '0'), 2)::int * interval '1 minute'
    end
{%- endmacro %}
