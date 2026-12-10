# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises_overlap` - FOMC surprises, intraday against daily


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T13:54:37+00:00" title="2026-12-10 13:54 UTC">2026-12-10</time></p>
```


`date, surprise_intraday, surprise_daily, contract_used`. The correlation of the two
versions between 2010-06 and 2018 is the validation exhibit of issue #21.



## DataFrame Glimpse

```text
Rows: 115
Columns: 4
$ date              <datetime[ns]> 2010-06-23 00:00:00, 2010-08-10 00:00:00, 2010-09-21 00:00:00, 2010-11-03 00:00:00, 2010-12-14 00:00:00
$ surprise_intraday          <f64> 0.010714285714275969, 0.003690476190493812, 0.00833333333332575, 0.00833333333332575, 0.00455882352940762
$ surprise_daily             <f64> 0.0, -0.0036904761904728344, 0.0, 0.005555555555550503, 0.0
$ contract_used              <str> 'ZQM0', 'ZQQ0', 'ZQU0', 'ZQX0', 'ZQZ0'


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises_overlap`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/fomc_surprises_overlap.parquet`                                                                 |
| Content                        | `sha256:58c5981842c31d719a4c4345efe13c15a15c7f692e3fffa430aa5981aa039a6a` · 5,575 bytes · 115 rows · 4 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 3 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | FOMC surprises, intraday against daily                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [fomc_surprises_overlap](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises_overlap.md)                                       |
| Sources                        | Databento (CME Globex, GLBX.MDP3)                                          |
| Tags                           | Fed Funds, Fomc, Validation                                             |
| How is data pulled?            | built by src/calc_fomc_surprises.py                                                   |
| Data available up to (min)     | 2025-07-30 00:00:00                                                             |
| Data available up to (max)     | 2025-07-30 00:00:00                                                             |
| Dataframe Path                 | `./_data/fomc_surprises_overlap.parquet`                                                        |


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

