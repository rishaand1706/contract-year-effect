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

# Drop free moves that the labelled transfer history (Kaggle
# xfkzujqjvx97n/football-datasets) calls a loan or a return from loan.
DROP_LABELLED_LOAN_MOVES = True

# Extra measures (src/extras.py). Each family is modelled with the deck's
# inputs plus the player's earlier values of that family's measures.
_ALL = ["Defender", "Midfield", "Attack", "Goalkeeper"]
TM_EXTRA = {p: ["squad_rate", "unused_sub_rate", "subbed_off_rate", "captain_rate",
                "conduct_cards90", "injury_off90"] + (["np_ga90"] if p in ("Midfield", "Attack") else [])
            for p in _ALL}
INJURY = {p: ["days_injured", "injury_spells"] for p in _ALL}
FBREF = {
    "Defender":   ["tkl_int90", "aerial_win_pct", "prog90", "recov90", "touches90"],
    "Midfield":   ["tkl_int90", "prog90", "sca90", "recov90", "touches90"],
    "Attack":     ["sca90", "box_touches90", "prog90", "touches90"],
    "Goalkeeper": [],
}

# Direction, so a reader knows which sign is "better"
HIGHER_IS_BETTER = {
    "conceded90_on": False, "clean_sheet_rate": True, "ga90": True,
    "gd90_on": True, "minutes": True, "starts": True, "cards90": False,
    "xga90_on": False, "xgbuildup90": True, "xa90": True, "key_passes90": True,
    "xgchain90": True, "npxg90": True, "shots90": True, "save_rate": True,
    "goals_prevented90": True,
    # None = no "better" direction, it describes what happened
    "squad_rate": None, "unused_sub_rate": None, "subbed_off_rate": None, "captain_rate": None,
    "conduct_cards90": False, "injury_off90": None, "np_ga90": True,
    "days_injured": None, "injury_spells": None,
    "tkl_int90": True, "aerial_win_pct": True, "prog90": True, "recov90": True,
    "touches90": True, "sca90": True, "box_touches90": True,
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
    "squad_rate": "Share of team league games in the matchday squad",
    "unused_sub_rate": "Share of squad games as an unused substitute",
    "subbed_off_rate": "Share of starts substituted off before 90",
    "captain_rate": "Share of starts as captain",
    "conduct_cards90": "Conduct cards per 90 (dissent, time wasting, diving, ...)",
    "injury_off90": "Substituted off injured, per 90",
    "np_ga90": "Non-penalty goals + assists per 90",
    "days_injured": "Days out injured (illness excluded)",
    "injury_spells": "Injury spells starting in the period",
    "tkl_int90": "Tackles + interceptions per 90 (FBref)",
    "aerial_win_pct": "Aerial duels won share (FBref)",
    "prog90": "Progressive carries + passes per 90 (FBref)",
    "recov90": "Ball recoveries per 90 (FBref)",
    "touches90": "Touches per 90 (FBref)",
    "sca90": "Shot-creating actions per 90 (FBref)",
    "box_touches90": "Touches in the opposition box per 90 (FBref)",
}

FAMILIES = {
    "Transfermarkt": {p: MEASURES[p] + EVERYONE for p in _ALL},
    "Understat": US_MEASURES,
    "Selection and conduct": TM_EXTRA,
    "Injuries": INJURY,
    "FBref": FBREF,
}
