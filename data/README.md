# Data files

Small derived tables only. No price series, no filing texts and no model weights are included.
Returns are log returns in excess of the benchmark, in decimals (0.01 = 1%).

**`us_events.csv.gz`** · 18,561 earnings releases of 514 US companies, 2018-01-02 to 2026-12-09

| Column | Meaning |
|---|---|
| `ticker`, `accession` | Company and SEC accession number; the filing can be looked up on EDGAR by this number |
| `accepted_utc` | When the SEC accepted the filing (UTC) |
| `reaction_day` | First trading day whose close can reflect it: same day before 16:00 New York time, else the next |
| `outside_hours` | Filed before 09:30 or from 16:00 New York time |
| `n_sentences` | Sentences scored (at most 20) |
| `tone`, `tone_first5` | Mean of P(positive) − P(negative), over all scored sentences and over the first five |
| `share_positive`, `share_negative` | Share of sentences with probability above 0.5 |
| `tone_change` | Tone minus the firm's average over its previous 4 releases (at least 2) |
| `quarter_end`, `eps_surprise` | Latest quarter ended within 100 days before, and its standardized EPS change from a year earlier |
| `ret_before20` | 20 trading days before the reaction day |
| `ret_reaction` | Previous close to the close of the reaction day |
| `ret_gap`, `ret_open_close` | The same day split at the open (only for `outside_hours`) |
| `ret_after5`, `ret_after20`, `ret_after60` | From the close of the reaction day, over the next 5, 20 and 60 trading days |

**`after_hours_holdout.csv.gz`** · 3,808 after-hours entries, 2025-01-15 to 2026-12-09, from hourly bars.
`side_tone` and `side_tone_change` are +1 / 0 / −1 for the top, middle and bottom tercile, with thresholds from
the previous 365 days. `entry_delay_min` is the time from filing to entry.

**`hk_events.csv.gz`** · 3,638 profit alerts and warnings of Hong Kong stocks, 2020 to 2026, classified by
title. `direction` is +1 for a positive alert and −1 for a warning. `ret_after20_matched` and
`ret_after60_matched` are measured against stocks within 5 percentile points of the same turnover.

**`universe.csv`** · the 514 tickers.
