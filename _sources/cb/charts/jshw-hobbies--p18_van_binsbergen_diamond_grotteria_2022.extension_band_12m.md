---
date: "2026-12-10 07:22:48"
tags: "OptionMetrics IvyDB US (WRDS)"
category: "Box Spreads, Interest Rates, Bid-Ask Spreads, Extension"
---

# Chart: Executable box rates, 12 months (extension)
SPX and DJX 12-month box rates at the asks (lending), mids and bids (borrowing)


```{raw} html
<p class="cb-freshness">Chart updated <time class="cb-relative-time" datetime="2026-12-10T13:22:48+00:00" title="2026-12-10 13:22 UTC">2026-12-10</time> · Data updated <time class="cb-relative-time" datetime="2026-12-10T13:15:36+00:00" title="2026-12-10 13:15 UTC">2026-12-10</time></p>
```


## Chart
```{raw} html
<iframe src="../../_static/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/extension_band_12m.html" height="500px" width="100%"></iframe>

<p style="text-align: center;">Sources: OptionMetrics IvyDB US (WRDS)</p>
```
[Full Screen Chart](../download_chart/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/extension_band_12m.html)




The extension. The paper prices box spreads at mid quotes, which nobody trades
at. Here each box is also priced at executable quotes: a lender buys it at the
asks, a borrower sells it at the bids. Each rate is the median over strike pairs
at least 20% wide (about Cboe's 1000-point SPX boxes), interpolated to 12 months
as the mid rates are. The shaded band is the cost of trading; if the Treasury
yield sits below even the lending rate, the convenience yield survives trading
costs. The table of mean spreads by sample and width threshold is
`extension.tex`.




## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Chart `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:chart/extension_band_12m`, of pipeline `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`     |
| Where                          | `./_output/extension_band_12m.html`                                                                 |
| Content                        | `sha256:8ce541b68c0c298e527da71078429d83b4f6483a25659a88ba67f6244435c09c` · 1,775,566 bytes                                                               |
| Built by                       | `doit` in `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022`                                 |


**Made from:**

- `jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_executable_by_expiry`: now at `sha256:0d6caed1d178…`





## Chart Specs

| Chart Name             | Executable box rates, 12 months (extension)                                                   |
|------------------------|------------------------------------------------------------|
| Chart ID               | extension_band_12m                                               |
| Tags                   | Box Spreads, Interest Rates, Bid-Ask Spreads, Extension                                      |
| Data Frequency         | Daily                                              |
| Units                  | Percent, continuously compounded                                                  |
| Data Series            | borrow, mid, lend                                            |
| HTML Chart             | [HTML](../download_chart/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/extension_band_12m.html)    |


## Dataframe Manifest

| Dataframe Name                 | Executable box rates (extension)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [box_executable_by_expiry](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_executable_by_expiry.md)                                       |
| Sources                        | OptionMetrics IvyDB US (WRDS)                                          |
| Tags                           | Options, Spx, Djx, Box Spreads, Interest Rates, Extension                                             |
| How is data pulled?            | src/pull_optionmetrics.py; computed by src/calc_box_executable.py                                                   |
| Dataframe Path                 | `./_data/box_executable_by_expiry.parquet`                                                        |


**Linked Charts:**


- [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:chart/extension_band_12m](../charts/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022.extension_band_12m.md)



## Pipeline Manifest

| Pipeline Name                   | finm32800_p18 Risk-Free Interest Rates                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022](../../index.md)              |
| Maintainer                      | Joe, Leila, Adam, Lamiya               |
| Contributors                    | Joe, Leila, Adam, Lamiya |
| Repository                     | https://github.com/jshw-hobbies/p18_van-binsbergen_diamond_grotteria_2022                  |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:benchmark_rates](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/benchmark_rates.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:bidask_daily](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/bidask_daily.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_executable_by_expiry](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_executable_by_expiry.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_by_expiry](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_by_expiry.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_fixed_tenor](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_fixed_tenor.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises_overlap](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises_overlap.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:treasury_spreads](../dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/treasury_spreads.md)<br>  |


**Build Commands:**
```
doit
```
