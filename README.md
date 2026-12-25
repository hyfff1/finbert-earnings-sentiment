# FinBERT earnings sentiment

**Does the tone of an earnings release, read by an AI language model, predict the stock's return?
It explains the jump at the next open, and nothing after it.**

[中文说明](#中文说明)

![Rank correlation of tone with returns by window](results/where_tone_is_priced.png)

- **Tone carries real information.** When a company sounds better than in its last four releases, its stock
  opens higher: average monthly rank correlation 0.104 (t = 10.3), about as strong as the EPS surprise (0.096).
- **It is gone by the open.** From the open to the close the correlation is −0.007 (t = −0.7), and over the next
  20 trading days −0.005 (t = −0.5).
- **Trading on it loses money.** Buying the best third and shorting the worst third at the open gives a Sharpe
  ratio of −0.56 after costs (−0.25 for the tone level).

Sample: 18,561 earnings releases of 514 large US companies, January 2018 to December 2026.

## How it works

1. **Collect.** Every 8-K filing with item 2.02 (quarterly results) from SEC EDGAR, with its press release and
   the time the SEC accepted it.
2. **Clean.** Drop tables and legal boilerplate, keep the first 20 narrative sentences.
3. **Score.** [FinBERT](https://huggingface.co/ProsusAI/finbert), a BERT model trained on financial text, gives each
   sentence a probability of being positive and of being negative. The tone of release $i$ is the average difference:

$$\text{Tone}_i=\frac{1}{N_i}\sum_{k=1}^{N_i}\left(p^{+}_{ik}-p^{-}_{ik}\right),\qquad N_i\le 20$$

4. **Test.** Line up each release with the first trading day that can react to it, and split that day at the open.
   Returns are in excess of SPY. Each month, rank the releases by tone and by return, and correlate the ranks.

## Results

Average monthly rank correlation, t-statistic in brackets.

| Return window | Tone change | Tone level | EPS surprise |
|---|---|---|---|
| Overnight gap (last close to open) | **0.104 (10.3)** | **0.059 (5.6)** | **0.096 (8.1)** |
| Reaction day, open to close | −0.007 (−0.7) | 0.005 (0.4) | 0.008 (0.9) |
| Next 20 days | −0.005 (−0.5) | −0.008 (−0.6) | 0.028 (1.9) |
| Next 60 days | −0.004 (−0.3) | −0.010 (−0.8) | **0.031 (2.8)** |
| Intraday long-short, Sharpe after costs | −0.56 | −0.25 | −0.40 |

EPS surprise is the change from the same quarter a year earlier, scaled by its usual size. It is not a surprise
against analyst forecasts. Costs are 0.037% commission and 2 bp of spread per side; with 5 bp every version is
worse. The gap result holds in 2018 to 2021 and in 2022 to 2026
([robustness table](results/us_robustness.csv)).

### Can you be faster than the open?

Not with this signal. With minute bars and an entry 15 minutes or more after the filing (median 18), the long-short
on tone change had already moved 73 bp by the time of entry. Only 7 bp were left until the close, less than the 13 bp
of assumed costs ([table](results/from_original_run/after_hours_minute_bars.csv)).

### A false lead, and how it was checked

Splitting the after-hours test by year showed something exciting: 52 bp a day since 2024, t = 3.0. The split was
found *after* looking at the data, so it proves nothing. The rule was then
[written down](docs/holdout_rules.md) and applied once to April to December 2026, a period the after-hours test had
not used. Result: 1.6 bp a day, t = 0.04, and −11 bp after costs.

![After-hours long-short before and in the holdout](results/after_hours_false_lead.png)

The holdout has only 129 trading days, so its interval is wide (−72 to +75 bp). It does not prove that the effect
is zero. It does mean there is no evidence to trade on.

### Side study: Hong Kong profit warnings

Here the price does keep moving. After a profit warning, Hong Kong stocks trailed stocks of similar turnover by
another 3.9% over 60 trading days (1,874 warnings, t = −4.4 with errors clustered by month), in each year from 2020
to 2026. This part does not use FinBERT: announcements are classified by title. A hedged short portfolio of the most
liquid names had a Sharpe ratio of only about 0.35 after costs in the original run.

## Run it

Python 3.11 or newer.

```bash
pip install -r requirements.txt
python -m earnings_tone reproduce      # recomputes the tables in results/ from data/, offline, about 10 seconds
python -m earnings_tone charts
```

The full path from SEC filings, on five companies and about two years. It downloads the model (about 440 MB) and runs on a CPU:

```bash
pip install -r requirements-pipeline.txt
export SEC_USER_AGENT="Your Name your.email@example.com"    # the SEC asks scripts to say who runs them
python -m earnings_tone run --tickers AAPL MSFT JPM WMT KO --since 2025-01-01
```

It ends by comparing its scores with the ones in `data/`. In a trial run on 25 December 2026, all 40 releases had the same
tone (to four decimals) and the same opening gap (to 0.1 bp) as in `data/`.

Leave out `--tickers` for all 514 companies; that takes hours.
Windows PowerShell: `$env:SEC_USER_AGENT="..."` instead of `export`.

| Path | What is in it |
|---|---|
| `earnings_tone/` | The code: `edgar.py` download, `text.py` cleaning, `finbert.py` scoring, `events.py` returns, `stats.py` and `portfolios.py` tests |
| `data/` | One row per release: scores and returns ([columns](data/README.md)) |
| `results/` | Tables and charts written by the two commands above |
| `results/from_original_run/` | Numbers that need price data which is not in this repository |
| `tests/` | `pip install -r requirements-dev.txt`, then `python -m pytest`; also checks that key numbers above follow from `data/` |

## Limits

- **The filing is not the news.** Times are when the SEC accepted the filing. The press release often reaches news wires
  earlier, so part of the move before entry happened before the filing existed.
- **Survivors only.** The 514 companies are still listed today and were among the 300 largest at some point since 2018.
- **Prices.** Yahoo Finance; opening prices are noisy. The after-hours half-spread (10 bp) is an assumption, not a
  measurement.
- **Text.** Only the first 20 narrative sentences count, each cut at 96 tokens. Numbers in tables are ignored.
- **Model.** FinBERT was tuned on Reuters news from 2008 to 2010 and a labeled data set from 2014
  ([paper](https://arxiv.org/abs/1908.10063)), both older than the test period. A larger language model might score better, but it would face the same
  problem: the price has moved by the open.
- **EPS surprise.** Matched by quarter end, not by publication. Leaving out releases within 14 days of quarter end
  changes nothing.
- **Test rules** were fixed before the full results were seen, but there is no public time stamp to prove it.
- **Not everything can be recomputed here.** The minute bars come from a public data set that states no license, so the
  repository holds only the summary tables. The Sharpe ratios of the 20-day and Hong Kong portfolios
  ([list](results/from_original_run/portfolios_needing_daily_prices.csv)) need daily prices and were copied from the
  original run of December 2026. The holdout used hourly bars, which Yahoo keeps for only about two years. For the
  holdout and for Hong Kong, only the event tables are included, not the download code.

## Sources and license

Filings and EPS: [SEC EDGAR](https://www.sec.gov/os/accessing-edgar-data). Model:
[ProsusAI/finBERT](https://github.com/ProsusAI/finBERT) (Araci, 2019). Prices: Yahoo Finance through `yfinance`, which each
user downloads under Yahoo's terms. Hong Kong announcements: HKEXnews. This is research, not investment advice.

Code written with the help of an AI assistant.

[MIT license](LICENSE) for the code. Filings, prices and the FinBERT model keep their owners' terms.

---

## 中文说明

**业绩公告的语气能不能预测股价？能解释下一次开盘的跳空，之后就没有用了。**

用 FinBERT（专门读财经文字的 AI 语言模型）给 514 家美国大公司的 18,561 份业绩公告打分，时间是 2018 年 1 月到
2026 年 12 月，再看分数和股价的关系。

- **语气有信息：** 公司说话比前四次更乐观，开盘就跳得更高，月度秩相关平均 0.104（t = 10.3），跟盈利意外（0.096）差不多。
- **开盘时已经反映完：** 开盘到收盘的相关是 −0.007，之后 20 个交易日是 −0.005，跟零没有明显差别。
- **拿来交易会亏：** 开盘买最乐观的三分之一、卖空最悲观的三分之一，扣掉费用后夏普比率是 −0.56。
- **差点看错的地方：** 盘后交易在 2024 年以后看起来每天赚 52 个基点（t = 3.0），但这是看过数据才发现的。先写定规则，
  再用没用过的 2026 年 4 月到 12 月去验，只剩 1.6 个基点，扣费后是 −11 个基点。

重跑结果只要两行，不用联网下载数据：

```bash
pip install -r requirements.txt
python -m earnings_tone reproduce
```

局限：时间用的是 SEC 收到文件的时间，新闻稿往往更早发出；公司都是现在还在上市的；盘后价差是假设值；
分钟数据的来源没有写明授权，所以只放汇总结果。

程序有 AI 助手帮忙写。程序用 MIT 授权。
