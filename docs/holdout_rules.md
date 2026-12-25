# Rules for the holdout test

Written on 2026-12-22, before any holdout data was downloaded. Kept here as written, apart from
formatting and file names. There is no public time stamp that proves the order.

**The hint.** Minute data, January 2018 to March 2026. Sort releases into terciles by tone, enter about
15 to 20 minutes after an out-of-hours earnings release, exit at the regular close of the reaction day.
Gross 13.9 bp per trading day overall (daily t 1.5), but 52 bp since 2024 (t 3.0) and about -2 bp in
2018 to 2023. This split was found after looking at the data, so it does not count as evidence.

**Holdout.** Reaction days from 2026-04-01 to 2026-12-21, never used for the after-hours test (the minute
data ends in March 2026). Yahoo 60-minute bars with pre- and post-market.

**Entry.** Open of the first hourly bar that starts 15 to 120 minutes after the release and before 09:30 of
the reaction day.

**Exit.** Open of the 09:30 bar, or close of the 15:30 bar. Returns are minus SPY over the same bars.

**Signal.** Tercile thresholds from the previous 365 days of out-of-hours releases (at least 300).
Primary test: tone, exit at the close.

**Pass** = daily mean gross return above 0 with daily t above 2, and net return above 0 after a 10 bp
after-hours half-spread, 2 bp at the exit and commission.

**Calibration.** The same hourly method on 2025-01-15 to 2026-03-31 must roughly match the minute-data result.

## Outcome

| | Trades | Days | Gross, bp per day | t | Net, bp per day |
|---|---|---|---|---|---|
| Calibration, tone, exit at close | 1,575 | 221 | 39.4 | 1.70 | 26.6 |
| **Holdout, tone, exit at close** | **924** | **129** | **1.6** | **0.04** | **-11.1** |

The test failed: neither condition was met. One caveat: these dates were already part of the daily study,
so only the after-hours entry was new.
