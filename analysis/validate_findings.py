"""Rebuild the README findings from the public ONS files, without BigQuery.

Applies the same rules as the dbt models: SIN excluded, CMO averaged from
half-hourly to hourly, left join on subsystem and hour.

    pip install -q duckdb pandas requests
    python analysis/validate_findings.py
"""

from pathlib import Path

import duckdb
import requests

BASE = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset"
FILES = {
    "balance": "balanco_energia_subsistema_ho/BALANCO_ENERGIA_SUBSISTEMA_{year}.csv",
    "cmo": "cmo_tm/CMO_SEMIHORARIO_{year}.csv",
    "storage": "ear_subsistema_di/EAR_DIARIO_SUBSISTEMA_{year}.csv",
    "inflow": "ena_subsistema_di/ENA_DIARIO_SUBSISTEMA_{year}.csv",
}
YEARS = range(2021, 2026)
CACHE = Path("data/validation")  # data/ is git-ignored

# 2024 PLD floor and hourly cap set by ANEEL (R$/MWh). The daily structural cap
# (716.80) is not applied, so the PLD proxy is an approximation.
PLD_FLOOR, PLD_HOURLY_CAP = 61.07, 1470.57


def download() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, path in FILES.items():
        for year in YEARS:
            target = CACHE / f"{name}_{year}.csv"
            if target.exists():
                continue
            response = requests.get(f"{BASE}/{path.format(year=year)}", timeout=120)
            response.raise_for_status()
            target.write_bytes(response.content)


def build(con: duckdb.DuckDBPyConnection) -> None:
    def source(name: str) -> str:
        return f"read_csv('{CACHE.as_posix()}/{name}_*.csv', delim=';')"

    con.execute(f"""
        create table hourly as
        with cmo as (
            select trim(id_subsistema) as subsystem,
                   date_trunc('hour', din_instante) as reading_at,
                   avg(val_cmo) as cmo
            from {source('cmo')} group by 1, 2
        )
        select trim(b.id_subsistema) as subsystem, b.din_instante as reading_at,
               year(b.din_instante) as y, month(b.din_instante) as m,
               hour(b.din_instante) as h, dayofweek(b.din_instante) = 0 as is_sunday,
               b.val_gertermica as thermal,
               b.val_gerhidraulica + b.val_gertermica + b.val_gereolica + b.val_gersolar as total,
               c.cmo,
               case when c.cmo is not null
                    then greatest({PLD_FLOOR}, least({PLD_HOURLY_CAP}, c.cmo)) end as pld_proxy
        from {source('balance')} b
        left join cmo c on c.subsystem = trim(b.id_subsistema) and c.reading_at = b.din_instante
        where trim(b.id_subsistema) <> 'SIN'
    """)
    con.execute(f"""
        create table storage as
        select year(ear_data) as y, month(ear_data) as m,
               100 * sum(ear_verif_subsistema_mwmes) / sum(ear_max_subsistema) as sin_storage_pct
        from {source('storage')} group by 1, 2
    """)
    con.execute(f"""
        create table inflow as
        select year(ena_data) as y, month(ena_data) as m,
               avg(ena_bruta_regiao_percentualmlt) as se_inflow_pct_mlt
        from {source('inflow')} where trim(id_subsistema) = 'SE' group by 1, 2
    """)


QUERIES = {
    "1. Monthly CMO in SE vs. hydrology, 2024": """
        select m, avg(cmo) filter (subsystem = 'SE') as se_cmo, avg(cmo) as avg_4_subsystems,
               100 * sum(thermal) / sum(total) as thermal_share_pct,
               any_value(sin_storage_pct) as sin_storage_pct,
               any_value(se_inflow_pct_mlt) as se_inflow_pct_mlt
        from hourly join storage using (y, m) join inflow using (y, m)
        where y = 2024 group by m order by m""",
    "2. Hour window and Sunday effect by subsystem, 2024": """
        select coalesce(subsystem, 'AVG') as subsystem, avg(cmo) as year_avg,
               avg(cmo) filter (h between 5 and 13) as h05_13,
               avg(cmo) filter (h not between 5 and 13) as other_hours,
               avg(cmo) filter (h between 17 and 21) as h17_21,
               avg(cmo) filter (is_sunday) as sunday,
               avg(cmo) filter (not is_sunday) as other_days
        from hourly where y = 2024 group by rollup (subsystem) order by 1""",
    "3. Do the patterns hold in other years? (SE)": """
        with by_month as (select y, m, avg(cmo) as v from hourly where subsystem = 'SE' group by 1, 2),
        peak as (select y, arg_max(m, v) as peak_month, max(v) as peak_value from by_month group by 1)
        select y, any_value(peak_month) as peak_month, any_value(peak_value) as peak_value,
               avg(cmo) as year_avg,
               avg(cmo) filter (h between 5 and 13) as h05_13,
               avg(cmo) filter (h not between 5 and 13) as other_hours,
               avg(cmo) filter (is_sunday) as sunday,
               avg(cmo) filter (not is_sunday) as other_days
        from hourly join peak using (y) where subsystem = 'SE' group by y order by y""",
    "4. Value of moving 1 MWh from 17-21h to 05-13h in SE, 2024 (PLD proxy, R$/MWh)": """
        select case when m <= 6 then 'Jan-Jun' when m <= 8 then 'Jul-Aug'
                    when m <= 10 then 'Sep-Oct' else 'Nov-Dec' end as period,
               avg(pld_proxy) filter (h between 17 and 21) as h17_21,
               avg(pld_proxy) filter (h between 5 and 13) as h05_13,
               h17_21 - h05_13 as gap
        from hourly where y = 2024 and subsystem = 'SE' group by 1 order by min(m)""",
}


if __name__ == "__main__":
    download()
    connection = duckdb.connect()
    build(connection)
    for title, sql in QUERIES.items():
        print(f"\n{title}")
        print(connection.sql(sql).df().round(1).to_string(index=False))
