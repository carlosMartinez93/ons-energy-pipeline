# Brazil Energy Case: what drove power costs in 2024, and who should react

![dbt CI](https://github.com/carlosMartinez93/ons-energy-pipeline/actions/workflows/dbt_ci.yml/badge.svg)

In 2024, Brazil's marginal operation cost (CMO) in the Southeast went from about R$ 7/MWh in January–June to R$ 516/MWh in October. This project traces that swing from public grid data to a set of recommendations for companies that buy power in the free market.

**Stack:** Python → BigQuery → dbt Core → GitHub Actions → Power BI

| Part of the case | Question | Where |
|---|---|---|
| Cost (this repo) | When and where was power expensive in 2024? | dbt marts + Power BI report |
| Context ([brazil-energy-matrix](https://github.com/carlosMartinez93/brazil-energy-matrix)) | How did the generation mix change from 2016 to 2025? | Plotly Dash app, fed by this repo's monthly mart |

![Power BI overview page](docs/img/01-overview.png)

## Problem

A company in the free market (*mercado livre*) chooses when to contract energy and, if it has flexible load, when to consume it. Both choices depend on how cost moves by month, hour, weekday and region. Public debate usually treats that cost as one national number.

This project answers three questions with 2024 data:

1. When does marginal cost peak, and what was happening in the grid at that time?
2. Which hours and days are cheaper?
3. Do those patterns hold in other years, or only in 2024?

## Data

All sources come from the [ONS open data portal](https://dados.ons.org.br). ONS is Brazil's grid operator.

| Dataset | Grain | Period | Used for |
|---|---|---|---|
| Balanço de Energia nos Subsistemas | Hourly, per subsystem | 2024 (cost marts), multi-year (monthly mart) | Load and generation by source |
| CMO Semi-Horário | Half-hourly, per subsystem | 2024 (marts), 2021–2025 (validation script) | Marginal cost, R$/MWh |
| EAR and ENA Diário por Subsistema | Daily, per subsystem | 2024 (validation script) | Reservoir storage and river inflow |

**CMO is not the price a company pays.** CCEE sets the spot price (PLD) from the CMO, after applying regulatory floors and caps. For 2024 the floor was R$ 61.07/MWh and the hourly cap R$ 1,470.57/MWh ([source](https://agenciagov.ebc.com.br/noticias/202312/agencia-define-tarifas-de-energia-de-otimizacao-de-servicos-ancilares-e-pld-para-2024)). This project uses CMO as the cost signal and says so wherever it matters.

## Findings

Values are simple averages of hourly CMO in R$/MWh. SE is the Southeast/Center-West subsystem, which carried 56% of 2024 load. Every number below can be rebuilt with [`analysis/validate_findings.py`](analysis/validate_findings.py).

### 1. Cost peaked in October 2024, after months of weak inflow

| 2024 | SE CMO | Reservoir storage (national) | SE river inflow (% of long-term mean) | Thermal share of generation |
|---|---|---|---|---|
| May | 1.3 | 75.3% | 60% | 10.4% |
| August | 110.5 | 61.8% | 58% | 15.4% |
| September | 366.4 | 53.1% | 49% | 18.3% |
| **October** | **516.0** | **45.9%** | **59%** | **19.4%** |
| November | 152.2 | 44.6% | 112% | 13.0% |

SE inflow stayed below its long-term mean in every month from January to October. In November storage was still at its lowest, but inflow recovered and cost fell 70%. The pattern is consistent with low hydrology driving the peak. It is an association, not a causal estimate.

### 2. In 2024, 05h–13h and Sundays were cheaper

| 2024 | 05h–13h | Other hours | Difference | Sundays | Other days | Difference |
|---|---|---|---|---|---|---|
| SE | 87.5 | 119.6 | −27% | 75.7 | 112.8 | −33% |
| S | 88.5 | 120.2 | −26% | 76.5 | 113.5 | −33% |
| NE | 52.6 | 111.9 | −53% | 63.4 | 94.0 | −32% |
| N | 90.9 | 212.5 | −57% | 118.1 | 174.9 | −33% |

The most expensive block was 17h–21h, at 148.0 in SE.

### 3. The hour and Sunday effects repeat in other years. The October peak does not.

| SE | Peak month | 05h–13h | Other hours | Sundays | Other days |
|---|---|---|---|---|---|
| 2021 | August (2,540.2) | 513.1 | 532.5 | 471.4 | 534.2 |
| 2022 | August (74.7) | 29.9 | 31.7 | 24.5 | 32.1 |
| 2023 | November (28.0) | 0.4 | 10.3 | 1.7 | 7.4 |
| 2024 | October (516.0) | 87.5 | 119.6 | 75.7 | 112.8 |
| 2025 | March (314.8) | 156.6 | 251.7 | 147.9 | 227.4 |

The direction of the hour and Sunday effects is the same in all five years, but the size varies: 05h–13h was 4% cheaper in 2021 and 38% cheaper in 2025.

## Recommendations

**Audience:** an energy manager at a company in the free market, in the SE subsystem, with some load that can move.

Each item separates what the data shows from what I infer.

**1. Decide contracting on hydrology, not on the calendar.**
- *Data:* the peak month changed every year except 2021–2022. In 2024, SE cost was close to zero until May and passed R$ 300 only in September.
- *Inference:* review uncovered volume at the end of the wet season (April–May), and track storage and inflow together after that. "Contract before October" would have been early enough in 2024, but too late for the March 2025 peak.
- *Not tested:* forward contract prices. They may already include the expected dry season, so this is not a savings estimate.

**2. Move flexible load from 17h–21h to 05h–13h, and prioritize it when the system is stressed.**
- *Data:* with the 2024 PLD floor and hourly cap applied to CMO, the gap between the two blocks in SE was about R$ 3/MWh in January–June and R$ 172/MWh in September–October.
- *Inference:* a permanent shift change is hard to justify on energy cost alone. A plan that is activated in dry months captures most of the value.
- *Condition:* this only pays if the company is exposed to the hourly spot price. If the contract volume follows the load hour by hour, the energy cost does not change. Check the modulation clause first.

**3. Schedule energy-intensive batches on Sundays when labor cost allows.**
- *Data:* Sundays were 33% cheaper than other days in SE in 2024, and cheaper in every year from 2021 to 2025.
- *Inference:* lower demand is the likely reason. Weekend labor cost is not in this data and may cancel the gain.

## Limitations

- **The cost marts and the Power BI report cover 2024 only.** One year cannot establish seasonality. The 2021–2025 check above runs outside the warehouse, in the validation script.
- **CMO is a proxy.** Real exposure depends on the PLD, the contract, grid tariffs, charges and taxes, none of which are modeled. The PLD approximation skips the daily structural cap.
- **Averages hide extremes.** September and October hold 69% of the sum of SE hourly CMO in 2024, so annual hour and weekday averages mostly describe those months.
- **Averages across hours are not weighted by load.**
- **The data does not identify the marginal plant.** It shows the generation mix next to the cost, not which source set it.
- **Four days of 2024 have no CMO data** (2024-02-08, 02-17, 07-13 and 12-29). The cause is not confirmed.

## Power BI report

Five pages: Home, Overview, Cost and Data Quality, Geography, Seasonal Patterns. Star schema with two fact tables (daily and hourly marts) and two shared dimensions (`dim_date`, `dim_subsystem`).

| Cost and Data Quality | Geography | Seasonal Patterns |
|---|---|---|
| ![Cost and Data Quality](docs/img/02-cost-data-quality.png) | ![Geography](docs/img/03-geography.png) | ![Seasonal Patterns](docs/img/04-seasonal-patterns.png) |

The renewable share vs. CMO chart on the Geography page shows October 2024, the peak cost month.

---

# How it is built

## Architecture

```
ONS open data
   └─► Python ingestion ─► BigQuery (raw_ons) ─► dbt staging ─► intermediate ─► marts
                                                                                 ├─► Power BI report (2024 cost)
                                                                                 └─► brazil-energy-matrix (2016–2025 mix)
```

**Ingestion** (`1_ons_energy_pipeline_data/`): plain Python scripts, no
orchestrator. `download_ons_data.py` and `load_to_bigquery.py` handle the 2024
cost scope; the `*_historico` scripts handle the multi-year energy balance.

**Transformation** (`2_ons_energy_cicd/`): dbt Core project with 3 layers:

- **staging**: renaming and typing of the raw sources, no business logic.
- **intermediate**: averages the half-hourly CMO to the hourly grain and joins
  it with generation and load per subsystem and hour.
- **marts**: daily and hourly balance with cost, monthly generation by source,
  and the date and subsystem dimensions. `hours_with_cost_data` vs.
  `hours_total` shows when a day has incomplete cost data.

## Key engineering decisions

- **"SIN" is not a 5th subsystem.** The source includes a `SIN` row that is a
  pre-aggregated national total. Staging flags it (`is_national_aggregate`)
  and the cost join excludes it, because CMO has no national row.
- **Grain mismatch resolved in dbt.** Energy balance is hourly and CMO is
  half-hourly. The intermediate layer averages the two readings per hour, so
  Power BI only sees one grain.
- **Known gap, documented and tested.** 768 half-hourly CMO rows are missing
  in 2024: 4 full days, in all 4 subsystems. `test_cmo_no_new_gaps` ignores
  those dates and fails if a new gap appears.

## Testing

21 dbt tests: 17 generic (`not_null`, `accepted_values`) and 4 singular (CMO
gaps, complete months, SIN reconciliation, unique hour per subsystem).

## CI/CD

GitHub Actions (`.github/workflows/dbt_ci.yml`) runs `dbt build` on every
push/PR to `main`, authenticating to BigQuery via a dedicated service account
(least-privilege: `BigQuery Data Editor` + `BigQuery Job User` only) stored as
a repository secret. CI writes to a separate `dbt_ci` dataset, isolated from
local development (`dbt_dev`).

## Running locally

Requires Python 3.12 (dbt-core does not yet support 3.14) and a GCP project
with BigQuery enabled.

```bash
# 1. Ingest raw data
cd 1_ons_energy_pipeline_data
pip install -q requests google-cloud-bigquery
python download_ons_data.py
python load_to_bigquery.py
python download_balanco_historico.py --from 2015 --to 2025
python load_balanco_historico_to_bigquery.py

# 2. Set up dbt (Python 3.12 virtual environment)
cd ../2_ons_energy_cicd
py -3.12 -m venv venv_dbt
venv_dbt\Scripts\activate   # Windows
pip install -q dbt-bigquery

# 3. Authenticate and run
gcloud auth application-default login
dbt debug
dbt build
```

## Status / next steps

- [x] Ingestion, BigQuery load, dbt models (staging/intermediate/marts)
- [x] Data quality tests and documented CMO gap
- [x] CI/CD via GitHub Actions
- [x] Power BI report (5 pages) on the daily and hourly marts
- [x] Findings validated against the public ONS files
- [ ] Load CMO for 2021–2025 into the marts and extend the report
