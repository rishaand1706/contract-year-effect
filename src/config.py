"""Shared settings for the contract-year pipeline.

Every choice that changes the numbers lives here, so the group can see and
change it in one place. Values marked DECIDE were not fixed by the mid-sem
deck and are defaults only.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"            # Kaggle davidcariboo/player-scores, version 679 (5 Sep 2026)
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"

# European leagues whose season runs August to May, so "summer free transfer"
# and "split at January" both make sense. Calendar-year leagues (MLS, Brazil,
# Norway, Sweden, Japan, ...) are left out.
LEAGUES = [
    "GB1", "ES1", "IT1", "L1", "FR1",            # big five
    "PO1", "NL1", "BE1", "TR1", "RU1", "UKR1",
    "GR1", "SC1", "DK1",                         # 14 leagues covered since 2012-13
    "A1", "C1", "PL1", "RO1", "SER1", "TS1", "KR1",  # covered from 2024-25 only
]

FIRST_SEASON = 2012      # 2012-13, earliest season with league appearances
FINAL_SEASONS = (2013, 2025)   # final seasons 2013-14 to 2025-26 (deck slide 5)

# Free-agent definition (deck slide 5)
SUMMER_MONTHS = (5, 6, 7, 8, 9)   # transfer dated May to September
LOAN_WINDOW_DAYS = 730            # "returns to his old club within two years"
MIN_MINUTES = 900                 # league minutes for the same club, final season and the one before

# Contracted players: "stayed" = still at the club the next season and no summer
# move out. "stayed_or_sold" also keeps players sold for a fee. DECIDE.
CONTRACTED_DEFINITION = "stayed"

# A clean sheet counts when the player was on the pitch 60+ minutes and his
# team conceded nothing while he was on. DECIDE.
CLEAN_SHEET_MIN_MINUTES = 60

# January split: league minutes needed in a half for that half to count. DECIDE.
HALF_MIN_MINUTES = 450

# Model inputs (deck slide 8): age, position, league, minutes, earlier output,
# team strength, market value. All from before the season being predicted.
USE_MARKET_VALUE = True

N_FOLDS = 5          # cross-fitting folds, grouped by player
N_BOOT = 2000        # bootstrap resamples of free agents, clustered by player
SEED = 20261212

# What "better" means for each position (deck slide 6). Everyone also gets
# minutes, starts and cards.
MEASURES = {
    "Defender":   ["conceded90_on", "clean_sheet_rate"],
    "Midfield":   ["ga90", "gd90_on"],
    "Attack":     ["ga90"],
    "Goalkeeper": ["conceded90_on", "clean_sheet_rate"],
}
EVERYONE = ["minutes", "starts", "cards90"]

# Understat extras (deck slide 6), 2014-15 to 2023-24, six leagues only.
# A season counts only if Understat covers at least this share of its minutes.
US_MIN_COVERAGE = 0.8
US_MEASURES = {
    "Defender":   ["xga90_on", "xgbuildup90"],
    "Midfield":   ["xa90", "key_passes90", "xgchain90"],
    "Attack":     ["npxg90", "shots90"],
    "Goalkeeper": ["save_rate", "goals_prevented90"],
}

# Direction, so a reader knows which sign is "better"
HIGHER_IS_BETTER = {
    "conceded90_on": False, "clean_sheet_rate": True, "ga90": True,
    "gd90_on": True, "minutes": True, "starts": True, "cards90": False,
    "xga90_on": False, "xgbuildup90": True, "xa90": True, "key_passes90": True,
    "xgchain90": True, "npxg90": True, "shots90": True, "save_rate": True,
    "goals_prevented90": True,
}

LABELS = {
    "conceded90_on": "Goals conceded per 90 while on the pitch",
    "clean_sheet_rate": "Clean sheet rate (games with 60+ min)",
    "ga90": "Goals + assists per 90",
    "gd90_on": "Goal difference per 90 while on the pitch",
    "minutes": "League minutes",
    "starts": "League starts",
    "cards90": "Cards per 90",
    "xga90_on": "xG conceded per 90 while on the pitch (Understat)",
    "xgbuildup90": "xGBuildup per 90 (Understat)",
    "xa90": "xA per 90 (Understat)",
    "key_passes90": "Key passes per 90 (Understat)",
    "xgchain90": "xGChain per 90 (Understat)",
    "npxg90": "Non-penalty xG per 90 (Understat)",
    "shots90": "Shots per 90 (Understat)",
    "save_rate": "Save rate, shots on target faced (Understat)",
    "goals_prevented90": "xG faced minus goals let in, per 90 (Understat)",
}
