# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:benchmark_rates` - Benchmark rates


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T13:22:29+00:00" title="2026-12-10 13:22 UTC">2026-12-10</time></p>
```


Long format, one row per date x source x tenor_m, with column `rate`: a decimal,
continuously compounded, on ACT/365. `tenor_m` is in months (0 for overnight rates).
Sources: `gsw`, `libor_om`, `tbill`, `cmt`, `sofr`, `effr`, and `ois_bbg` and `gc_repo`
when the Bloomberg exports are present. The conversions are in the
`src/calc_benchmarks.py` docstring.



## DataFrame Glimpse

```text
Rows: 121495
Columns: 4
$ date    <datetime[ns]> 2004-01-02 00:00:00, 2004-01-05 00:00:00, 2004-01-06 00:00:00, 2004-01-07 00:00:00, 2004-01-08 00:00:00
$ source           <str> 'cmt', 'cmt', 'cmt', 'cmt', 'cmt'
$ tenor_m          <i64> 3, 3, 3, 3, 3
$ rate             <f64> 0.00927844429685, 0.00907936008406367, 0.00907936008406367, 0.00907936008406367, 0.00878069660258579


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:benchmark_rates`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/benchmark_rates.parquet`                                                                 |
| Content                        | `sha256:c1308e6fd624b12ddaafd76041b1e4d88e2337eb7095b231e8ae4f09ea26a509` · 1,116,437 bytes · 121,495 rows · 4 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 3 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Benchmark rates                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [benchmark_rates](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/benchmark_rates.md)                                       |
| Sources                        | Federal Reserve (GSW), FRED, OptionMetrics zerocd (WRDS), Bloomberg (optional)                                          |
| Tags                           | Rates, Treasury, Libor, Sofr, Benchmarks                                             |
| How is data pulled?            | src/pull_gsw.py, src/pull_fred.py, src/pull_zerocd.py; built by src/calc_benchmarks.py                                                   |
| Data available up to (min)     | 2025-08-29 00:00:00                                                             |
| Data available up to (max)     | 2025-08-29 00:00:00                                                             |
| Dataframe Path                 | `./_data/benchmark_rates.parquet`                                                        |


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

