"""Paths and the rules of the study in one place."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"

# Text
MAX_SENTENCES = 20          # FinBERT reads the first 20 narrative sentences
MIN_SENTENCES = 5           # releases with fewer sentences are dropped
TONE_HISTORY = 4            # tone change = tone minus the firm's mean over its last 4 releases
TONE_HISTORY_MIN = 2        # ... or over at least 2

# Returns
BENCHMARK = "SPY"
HORIZONS = (5, 20, 60)      # trading days after the reaction day
EPS_MATCH_DAYS = 100        # quarter end may be at most this many days before the reaction day

# Monthly statistics
MIN_RELEASES_IC = 30        # a month needs this many releases to count
MIN_RELEASES_FM = 40

# Long-short portfolios: thresholds come only from the previous 365 days of releases
THRESHOLD_WINDOW_DAYS = 365
THRESHOLD_MIN_RELEASES = 300
COMMISSION = 0.00037        # per side, US stocks
HEDGE_COST = 0.0002         # per side, benchmark ETF
BORROW_PER_YEAR = 0.005
SPREADS = (0.0002, 0.0005)  # per side: base case, stress case

# After-hours entry
ENTRY_DELAY_MIN = 15        # first bar that starts at least 15 minutes after the filing
ENTRY_LATEST_MIN = 120
AFTER_HOURS_HALF_SPREAD = 0.0010
AFTER_HOURS_COST = AFTER_HOURS_HALF_SPREAD + 0.0002 + 2 * 0.000037
HOLDOUT_START = "2026-04-01"
