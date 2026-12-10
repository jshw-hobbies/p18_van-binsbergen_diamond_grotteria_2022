# Dataframe: `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:bidask_daily` - Daily bid-ask spreads


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T12:58:11+00:00" title="2026-12-10 12:58 UTC">2026-12-10</time></p>
```


One row per date x index x option type (`cp` is `C` or `P`): `med_rel_spread`, the
median of (ask - bid) / mid over every strike and expiry in `clean_option_pairs`.
A fraction, so 0.04 is a 4% spread. These are the regressors of Table 7. They come
from end-of-day quotes after the cleaning filters, so they sit below the paper's
spreads, which use all quotes.



## DataFrame Glimpse

```text
Rows: 21800
Columns: 4
$ date           <datetime[ns]> 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-02 00:00:00, 2004-01-05 00:00:00
$ index                   <str> 'DJX', 'DJX', 'SPX', 'SPX', 'DJX'
$ cp                      <str> 'C', 'P', 'C', 'P', 'C'
$ med_rel_spread          <f64> 0.04405286343612335, 0.12389380530973454, 0.019502681618722574, 0.0898876404494383, 0.0555555555555556


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:bidask_daily`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_data/bidask_daily.parquet`                                                                 |
| Content                        | `sha256:55d7cb323b24d243d51094e488d91330db7d33a898420e11078dfc6d35a0003d` · 260,337 bytes · 21,800 rows · 4 columns                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |
| Series                         | 3 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Daily bid-ask spreads                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [bidask_daily](../jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/bidask_daily.md)                                       |
| Sources                        | OptionMetrics IvyDB US (WRDS)                                          |
| Tags                           | Options, Spx, Djx, Bid-Ask Spreads, Liquidity                                             |
| How is data pulled?            | src/pull_optionmetrics.py; computed by src/calc_bidask.py                                                   |
| Data available up to (min)     | 2025-08-29 00:00:00                                                             |
| Data available up to (max)     | 2025-08-29 00:00:00                                                             |
| Dataframe Path                 | `./_data/bidask_daily.parquet`                                                        |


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

