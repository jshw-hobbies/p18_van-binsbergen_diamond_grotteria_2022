# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:treasury_spreads` - Treasury market spreads


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T13:38:25+00:00" title="2026-12-10 13:38 UTC">2026-12-10</time></p>
```


Long: one row per `date` x `spread`, with `value_bp` in basis points (10 is 0.10
percentage points). `six_month` is the daily median, over the notes and bonds with 30 to
180 days left that have a bill maturing on the same date, of the note or bond yield
minus the bill yield. Yields are continuously compounded, from the mid quote plus
accrued interest, and each of these securities has one cash flow left, so no model is
used. The on-the-run and notes-versus-bonds spreads need the GSW curve and are not here
yet; STRIPS are not in CRSP.



## DataFrame Glimpse

```text
Rows: 4934
Columns: 3
$ date     <datetime[ns]> 2004-04-05 00:00:00, 2004-04-06 00:00:00, 2004-04-07 00:00:00, 2004-04-08 00:00:00, 2004-04-12 00:00:00
$ spread            <str> 'six_month', 'six_month', 'six_month', 'six_month', 'six_month'
$ value_bp          <f64> 1.91462071075869, 2.4738637001126, 1.6693795968952645, 3.8781876807384914, 0.9428611428154154


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:treasury_spreads`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/treasury_spreads.parquet`                                                                 |
| Content                        | `sha256:db9348369b160b3c7a19f9135309fcbcebccb527fba4c4a4eba63800054d67d6` · 94,236 bytes · 4,934 rows · 3 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 2 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Treasury market spreads                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [treasury_spreads](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/treasury_spreads.md)                                       |
| Sources                        | CRSP US Treasury Database via WRDS (crspm.tfz_dly, crspm.tfz_iss)                                          |
| Tags                           | Treasuries, Crsp, Table 11                                             |
| How is data pulled?            | built by src/calc_treasury_arbitrage.py from crsp_tfz_dly and crsp_tfz_iss                                                   |
| Data available up to (min)     | 2025-08-29 00:00:00                                                             |
| Data available up to (max)     | 2025-08-29 00:00:00                                                             |
| Dataframe Path                 | `./_data/treasury_spreads.parquet`                                                        |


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

