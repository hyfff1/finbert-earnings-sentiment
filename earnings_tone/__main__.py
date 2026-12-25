"""Command line: python -m earnings_tone {reproduce,charts,run}"""
import argparse
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m earnings_tone", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("reproduce", help="recompute the result tables from data/ (seconds, offline)")
    commands.add_parser("charts", help="redraw the charts in results/")
    live = commands.add_parser("run", help="download, score and test from scratch")
    live.add_argument("--tickers", nargs="+", help="default: all 514 tickers in data/universe.csv")
    live.add_argument("--since", default="2018-01-01", help="first filing date, YYYY-MM-DD")
    live.add_argument("--out", type=Path, default=Path("work"), help="folder for downloads and output")
    args = parser.parse_args()
    pd.set_option("display.width", 160, "display.max_columns", 20)

    if args.command == "reproduce":
        from .reproduce import run
        for name, table in run().items():
            print(f"\n== {name}\n{table.round(3).to_string(index=False)}")
    elif args.command == "charts":
        from .charts import draw
        for path in draw():
            print(path)
    else:
        from .pipeline import compare_with_study, run
        events = run(args.tickers, args.since, args.out)
        columns = ["ticker", "released_et", "n_sentences", "tone", "tone_change", "ret_gap", "ret_open_close", "ret_after20"]
        print(events[columns].tail(40).to_string(index=False, float_format="%.4f"))
        print(compare_with_study(events))


if __name__ == "__main__":
    main()
