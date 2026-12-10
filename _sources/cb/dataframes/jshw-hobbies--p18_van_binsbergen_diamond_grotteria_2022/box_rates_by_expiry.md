# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_by_expiry` - Box rates by expiry


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T12:56:19+00:00" title="2026-12-10 12:56 UTC">2026-12-10</time></p>
```


One row per date x index x expiry. `rate_ts` is the paper's Estimator 2 (WP eqs.
9-10): the median, over every pair of strikes, of the box rate implied by
put-call parity. `rate_ols` is Estimator 1 (the slope of P - C on the strike),
with its R² (`r2_ols`) and the standard error of the rate (`se_ols`).
`n_strikes` is the number of strikes and `n_pairs` the number of strike pairs.
Rates are decimals, continuously compounded, on ACT/365.



## DataFrame Glimpse

```text
Rows: 99645
Columns: 11
$ date      <datetime[ns]> 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00
$ index              <str> 'DJX', 'DJX', 'DJX', 'DJX', 'DJX'
$ exdate    <datetime[ns]> 2004-02-21 00:00:00, 2004-03-20 00:00:00, 2004-06-19 00:00:00, 2004-09-18 00:00:00, 2004-12-18 00:00:00
$ rate_ts            <f64> 0.02331450914813411, 0.020654759216478854, 0.01514026369270274, 0.0177268552336059, 0.015005397628618343
$ rate_ols           <f64> 0.016071159614443078, 0.02279246261572798, 0.01581604741110599, 0.017432839499878568, 0.015127578767117232
$ r2_ols             <f64> 0.999969569599106, 0.999987023329286, 0.999995032094083, 0.9999936803260785, 0.999996366897878
$ se_ols             <f64> 0.00996627275404303, 0.003818313663284877, 0.0013979148542977212, 0.0010681825163455028, 0.00048210312997972534
$ n_strikes          <i64> 19, 22, 14, 13, 19
$ n_pairs            <i64> 171, 231, 91, 78, 171
$ days               <i64> 49, 77, 168, 259, 350
$ ttm                <f64> 0.13424657534246576, 0.210958904109589, 0.4602739726027397, 0.7095890410958904, 0.958904109589041


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_by_expiry`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/box_rates_by_expiry.parquet`                                                                 |
| Content                        | `sha256:a0b903d0c8f892d911b31bef88404561b11fb840da6ea481b684b94721e62e07` · 4,422,677 bytes · 99,645 rows · 11 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 10 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Box rates by expiry                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [box_rates_by_expiry](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_by_expiry.md)                                       |
| Sources                        | OptionMetrics IvyDB US (WRDS)                                          |
| Tags                           | Options, Spx, Djx, Box Spreads, Interest Rates                                             |
| How is data pulled?            | src/pull_optionmetrics.py; computed by src/calc_box_rates.py                                                   |
| Data available up to (min)     | 2025-08-29 00:00:00                                                             |
| Data available up to (max)     | 2025-08-29 00:00:00                                                             |
| Dataframe Path                 | `./_data/box_rates_by_expiry.parquet`                                                        |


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

