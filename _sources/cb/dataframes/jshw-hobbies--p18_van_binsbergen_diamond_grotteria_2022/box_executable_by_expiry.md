# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_executable_by_expiry` - Executable box rates (extension)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T19:14:37+00:00" title="2026-12-10 19:14 UTC">2026-12-10</time></p>
```


One row per date x index x expiry x `min_rel_width` (0.10, 0.20 or 0.30; 0.20 is
the main threshold). `rate_lend` is the rate from buying the box at the asks,
`rate_borrow` from selling it at the bids, and `rate_mid` from the mids, each the
median over strike pairs at least `min_rel_width` wide relative to their strike
level, so `rate_lend <= rate_mid <= rate_borrow` on a normal day. A pair whose
price is not positive counts as +inf; a median that is infinite is missing.
Continuously compounded, ACT/365. The method is in the
`src/calc_box_executable.py` docstring.



## DataFrame Glimpse

```text
Rows: 293007
Columns: 10
$ date          <datetime[ns]> 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00
$ index                  <str> 'DJX', 'DJX', 'DJX', 'DJX', 'DJX'
$ exdate        <datetime[ns]> 2004-02-21 00:00:00, 2004-02-21 00:00:00, 2004-03-20 00:00:00, 2004-03-20 00:00:00, 2004-03-20 00:00:00
$ min_rel_width          <f64> 0.1, 0.2, 0.1, 0.2, 0.3
$ days                   <i64> 49, 49, 77, 77, 77
$ ttm                    <f64> 0.13424657534246576, 0.13424657534246576, 0.210958904109589, 0.210958904109589, 0.210958904109589
$ rate_mid               <f64> 0.018645765910474354, 0.02098013752930413, 0.02227220889957522, 0.0222722088995747, 0.024582214504069826
$ rate_lend              <f64> -0.27686520961958355, -0.1629718078251113, -0.13250834842518172, -0.0813410571848264, -0.0608358932677333
$ rate_borrow            <f64> 0.3140826016602873, 0.21701992954836552, 0.1813703155953698, 0.13353727393304055, 0.1103438102876991
$ n_pairs                <i64> 60, 10, 124, 53, 22


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_executable_by_expiry`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/box_executable_by_expiry.parquet`                                                                 |
| Content                        | `sha256:0d6caed1d17858332a8022219f1c9b37369169babd7e1bb09819d6d26a4885a7` · 8,847,761 bytes · 293,007 rows · 10 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 9 columns documented                                             |



**Used by:** `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:chart/extension_band_12m`



## Dataframe Manifest

| Dataframe Name                 | Executable box rates (extension)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [box_executable_by_expiry](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_executable_by_expiry.md)                                       |
| Sources                        | OptionMetrics IvyDB US (WRDS)                                          |
| Tags                           | Options, Spx, Djx, Box Spreads, Interest Rates, Extension                                             |
| How is data pulled?            | src/pull_optionmetrics.py; computed by src/calc_box_executable.py                                                   |
| Data available up to (min)     | 2025-08-29 00:00:00                                                             |
| Data available up to (max)     | 2025-08-29 00:00:00                                                             |
| Dataframe Path                 | `./_data/box_executable_by_expiry.parquet`                                                        |


**Linked Charts:**


- [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:chart/extension_band_12m](../../charts/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022.extension_band_12m.md)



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

