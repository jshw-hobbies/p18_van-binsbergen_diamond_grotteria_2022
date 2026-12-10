# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises` - FOMC surprises


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T13:54:37+00:00" title="2026-12-10 13:54 UTC">2026-12-10</time></p>
```


One row per event: `date, time_et, scheduled, surprise, contract_used, method, source`.
`surprise` is in percentage points (+0.05 is a surprise rate rise of 5 bp): the change
in 100 - price of the current-month contract, scaled by D / (D - d), or, in the last
7 days of the month, of the next-month contract, unscaled. `method` is `intraday`
(last trade 10+ minutes before to first trade 20+ minutes after) or `daily` (close
to close). Events before 2010-06 need the Bloomberg `FF1` and `FF2` export.



## DataFrame Glimpse

```text
Rows: 123
Columns: 7
$ date          <datetime[ns]> 2010-06-23 00:00:00, 2010-08-10 00:00:00, 2010-09-21 00:00:00, 2010-11-03 00:00:00, 2010-12-14 00:00:00
$ time_et                <str> '14:15', '14:15', '14:15', '14:15', '14:15'
$ scheduled             <bool> True, True, True, True, True
$ surprise               <f64> 0.010714285714275969, 0.003690476190493812, 0.00833333333332575, 0.00833333333332575, 0.00455882352940762
$ contract_used          <str> 'ZQM0', 'ZQQ0', 'ZQU0', 'ZQX0', 'ZQZ0'
$ method                 <str> 'intraday', 'intraday', 'intraday', 'intraday', 'intraday'
$ source                 <str> 'databento', 'databento', 'databento', 'databento', 'databento'


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/fomc_surprises.parquet`                                                                 |
| Content                        | `sha256:cd384d23a2a05be52ca04145e7f568327e48a6fe02d1befa7a43be9d5d36a008` · 6,581 bytes · 123 rows · 7 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 6 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | FOMC surprises                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [fomc_surprises](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises.md)                                       |
| Sources                        | Databento (CME Globex, GLBX.MDP3), Bloomberg (optional, before 2010-06), Federal Reserve (announcement times, hand-built)                                          |
| Tags                           | Fed Funds, Fomc, Surprises, Table 9                                             |
| How is data pulled?            | built by src/calc_fomc_surprises.py from zq_event_trades and futures_daily                                                   |
| Data available up to (min)     | 2025-07-30 00:00:00                                                             |
| Data available up to (max)     | 2025-07-30 00:00:00                                                             |
| Dataframe Path                 | `./_data/fomc_surprises.parquet`                                                        |


**Linked Charts:**

- None


## Pipeline Manifest

| Pipeline Name                   | finm32800_p18 Risk-Free Interest Rates                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022](../../../index.md)              |
| Maintainer                      | Joe, Leila, Adam, Lamiya               |
| Contributors                    | Joe, Leila, Adam, Lamiya |
| Repository                     | https://github.com/jshw-hobbies/p18_van-binsbergen_diamond_grotteria_2022                  |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:benchmark_rates](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/benchmark_rates.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:bidask_daily](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/bidask_daily.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_executable_by_expiry](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_executable_by_expiry.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_by_expiry](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_by_expiry.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_fixed_tenor](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_fixed_tenor.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises_overlap](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises_overlap.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:treasury_spreads](../../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/treasury_spreads.md)<br>  |


**Build Commands:**
```
doit
```

