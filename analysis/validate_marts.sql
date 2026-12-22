-- Checks the README numbers against the dbt marts in BigQuery (2024, R$/MWh).
-- `expected` was computed from the public ONS files by validate_findings.py.
-- Reads dbt_ci, the dataset that CI builds. Change it to check another target.

with daily as (

    select * from `ons-energy-pipeline.dbt_ci.mart_ons__daily_subsystem_balance`

),

hourly as (

    select * from `ons-energy-pipeline.dbt_ci.mart_ons__hourly_subsystem_balance`

),

checks as (

    select 'SE, October' as metric, 516.0 as expected,
           avg(if(subsystem_code = 'SE' and extract(month from reading_date) = 10, avg_marginal_cost_per_mwh, null)) as actual
    from daily
    union all
    select 'SE, November', 152.2,
           avg(if(subsystem_code = 'SE' and extract(month from reading_date) = 11, avg_marginal_cost_per_mwh, null))
    from daily
    union all
    select 'SE, 05-13h', 87.5,
           avg(if(subsystem_code = 'SE' and hour_of_day between 5 and 13, marginal_cost_per_mwh, null))
    from hourly
    union all
    select 'SE, other hours', 119.6,
           avg(if(subsystem_code = 'SE' and hour_of_day not between 5 and 13, marginal_cost_per_mwh, null))
    from hourly
    union all
    select 'SE, 17-21h', 148.0,
           avg(if(subsystem_code = 'SE' and hour_of_day between 17 and 21, marginal_cost_per_mwh, null))
    from hourly
    union all
    select 'SE, Sundays', 75.7,
           avg(if(subsystem_code = 'SE' and weekday_number = 1, marginal_cost_per_mwh, null))
    from hourly
    union all
    select 'SE, other days', 112.8,
           avg(if(subsystem_code = 'SE' and weekday_number <> 1, marginal_cost_per_mwh, null))
    from hourly
    union all
    select 'N, year', 166.9, avg(if(subsystem_code = 'N', marginal_cost_per_mwh, null)) from hourly
    union all
    select 'NE, year', 89.7, avg(if(subsystem_code = 'NE', marginal_cost_per_mwh, null)) from hourly

)

select
    metric,
    expected,
    round(actual, 1)                    as actual,
    abs(actual - expected) <= 0.1       as matches
from checks
order by metric
