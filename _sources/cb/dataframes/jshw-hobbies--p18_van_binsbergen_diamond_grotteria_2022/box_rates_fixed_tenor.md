# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_fixed_tenor` - Box rates at fixed tenors


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T18:58:22+00:00" title="2026-12-10 18:58 UTC">2026-12-10</time></p>
```


One row per date x index x tenor (`tenor_m`, months): `rate_ts` interpolated
linearly between the two closest expiries around the tenor (WP footnote 7),
at most 371 days (53 weeks) apart, never extrapolated. The robustness version after the
paper's 1.5x quote rule is `box_rates_fixed_tenor_quote_rule.parquet`.



## DataFrame Glimpse

```text
Rows: 48140
Columns: 4
$ date    <datetime[ns]> 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-05 00:00:00
$ index            <str> 'DJX', 'DJX', 'DJX', 'DJX', 'DJX'
$ tenor_m          <i64> 3, 6, 12, 18, 3
$ rate             <f64> 0.01979122557676666, 0.015552412894275221, 0.015228203563826113, 0.01829077164676351, 0.010975675473756392


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_fixed_tenor`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/box_rates_fixed_tenor.parquet`                                                                 |
| Content                        | `sha256:5ca02796263444efacbf2439fc26b604ed6342417069556ff1a4a9a26204d681` · 594,410 bytes · 48,140 rows · 4 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 3 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Box rates at fixed tenors                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [box_rates_fixed_tenor](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_fixed_tenor.md)                                       |
| Sources                        | OptionMetrics IvyDB US (WRDS)                                          |
| Tags                           | Options, Spx, Djx, Box Spreads, Interest Rates                                             |
| How is data pulled?            | src/pull_optionmetrics.py; computed by src/calc_box_rates.py                                                   |
| Data available up to (min)     | 2025-08-29 00:00:00                                                             |
| Data available up to (max)     | 2025-08-29 00:00:00                                                             |
| Dataframe Path                 | `./_data/box_rates_fixed_tenor.parquet`                                                        |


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

