-- Custom test: flags any date/subsystem where the daily mart has fewer than
-- 24 hours of CMO cost data. Four full days are missing from the ONS CMO
-- source in 2024 (2024-02-08, 2024-02-17, 2024-07-13, 2024-12-29), in all 4
-- subsystems. The cause is not confirmed. Those dates are excluded below, so
-- any row returned is a new gap and fails the build.

select
    subsystem_code,
    reading_date,
    hours_with_cost_data,
    hours_total

from {{ ref('mart_ons__daily_subsystem_balance') }}
where hours_with_cost_data < hours_total
    -- exclude the 4 known gap dates -- anything else showing up here is new/unexpected
    and reading_date not in ('2024-02-08', '2024-02-17', '2024-07-13', '2024-12-29')
