"""Free agents, contracted players and model inputs.

Row = player x season x club. Groups:
  fa          a free agent's final season (contract ran out, left on a free)
  fa_placebo  the same free agent's season before, when his contract was not ending
  contracted  a player under contract who stayed at his club the next season
"""
import numpy as np
import pandas as pd

import config as C

BASE_MEASURES = ["minutes", "starts", "ga90", "conceded90_on", "gd90_on", "clean_sheet_rate", "cards90"]
US_COLS = sorted({m for ms in C.US_MEASURES.values() for m in ms})
MEASURE_COLS = BASE_MEASURES + US_COLS
SUM_COLS = ["apps", "minutes", "starts", "goals", "assists", "yellows", "reds", "gf_on", "ga_on", "cs", "g60"]
US_SUMS = ["us_minutes", "us_apps", "xg", "npxg", "shots_us", "key_passes", "xa", "xgchain", "xgbuildup",
           "xga_on", "sot_faced_on", "saves_on", "shot_goals_on"]


def add_rates(df):
    m90 = df.minutes / 90
    df["ga90"] = (df.goals + df.assists) / m90
    df["conceded90_on"] = df.ga_on / m90
    df["gd90_on"] = (df.gf_on - df.ga_on) / m90
    df["clean_sheet_rate"] = df.cs / df.g60.where(df.g60 > 0)
    df["cards90"] = (df.yellows + df.reds) / m90
    # Understat: only where it covers most of the season's minutes
    covered = df.us_minutes >= C.US_MIN_COVERAGE * df.minutes
    u90 = (df.us_minutes / 90).where(covered)
    df["xga90_on"] = df.xga_on / u90
    df["xgbuildup90"] = df.xgbuildup / u90
    df["xa90"] = df.xa / u90
    df["key_passes90"] = df.key_passes / u90
    df["xgchain90"] = df.xgchain / u90
    df["npxg90"] = df.npxg / u90
    df["shots90"] = df.shots_us / u90
    df["save_rate"] = (df.saves_on / df.sot_faced_on.where(df.sot_faced_on > 0)).where(covered)
    df["goals_prevented90"] = (df.xga_on - df.shot_goals_on) / u90
    return df


def load_panel():
    """Transfermarkt panel with Understat sums joined where they exist."""
    panel = pd.read_parquet(C.PROCESSED / "panel.parquet")
    us_path = C.PROCESSED / "understat_panel.parquet"
    if us_path.exists():
        us = pd.read_parquet(us_path)
        panel = panel.merge(us, on=["player_id", "season", "club_id", "competition_id", "half"], how="left")
    else:
        for c in US_SUMS:
            panel[c] = np.nan
    return add_rates(panel)


def loan_flags(t, window_days):
    """Flag both legs of a loan: the move out (player goes back to the old club
    within the window) and the move back (player returns to a club he left
    within the window)."""
    t = t.reset_index(drop=True)
    t["row"] = t.index
    pairs = t[["player_id", "row", "transfer_date", "from_club_id", "to_club_id"]]
    x = pairs.merge(pairs, on="player_id", suffixes=("_i", "_j"))
    gap = (x.transfer_date_j - x.transfer_date_i).dt.days
    later = (x.row_j != x.row_i) & (gap >= 0) & (gap <= window_days)
    out_leg = x[later & (x.to_club_id_j == x.from_club_id_i)].row_i.unique()
    back_leg = x[later & (x.from_club_id_j == x.to_club_id_i) & (x.to_club_id_j == x.from_club_id_i)].row_j.unique()
    t["loan_out"] = t.row.isin(out_leg)
    t["loan_back"] = t.row.isin(back_leg)
    return t.drop(columns="row")


def load_transfers():
    t = pd.read_csv(C.RAW / "transfers.csv", parse_dates=["transfer_date"])
    t = loan_flags(t, C.LOAN_WINDOW_DAYS)
    t["loan"] = t.loan_out | t.loan_back
    t["summer"] = t.transfer_date.dt.month.isin(C.SUMMER_MONTHS)
    t["after_season"] = t.transfer_date.dt.year - 1   # summer move after season (year - 1)
    return t


def presence(raw_dir):
    """(player, season, club) seen in any game: appearances in any competition
    or named in a lineup, including the bench."""
    g = pd.read_csv(raw_dir / "games.csv", usecols=["game_id", "season"])
    a = pd.read_csv(raw_dir / "appearances.csv", usecols=["game_id", "player_id", "player_club_id"]) \
          .rename(columns={"player_club_id": "club_id"})
    lu = pd.read_csv(raw_dir / "game_lineups.csv", usecols=["game_id", "player_id", "club_id"])
    p = pd.concat([a, lu]).merge(g, on="game_id")
    return p[["player_id", "season", "club_id"]].drop_duplicates()


def player_season_totals(panel):
    """Per player and season, summed over clubs (used for earlier-season output)."""
    full = panel[panel.half == "all"]
    tot = full.groupby(["player_id", "season"])[SUM_COLS + US_SUMS].sum(min_count=1).reset_index()
    return add_rates(tot)


def lag_features(rows, totals, k):
    lag = totals[["player_id", "season"] + MEASURE_COLS].copy()
    lag["season"] = lag.season + k
    lag = lag.rename(columns={c: f"lag{k}_{c}" for c in MEASURE_COLS})
    return rows.merge(lag, on=["player_id", "season"], how="left")


def market_value_at(rows, vals, years_back, name):
    """Latest market value on or before 1 August of (season - years_back)."""
    r = rows[["player_id", "season"]].drop_duplicates().copy()
    r["cut"] = pd.to_datetime((r.season - years_back).astype(str) + "-08-01")
    r = r.sort_values("cut")
    v = vals.sort_values("date")
    out = pd.merge_asof(r, v.rename(columns={"date": "cut"}), on="cut", by="player_id", direction="backward")
    out[name] = np.log1p(out.market_value_in_eur)
    return rows.merge(out[["player_id", "season", name]], on=["player_id", "season"], how="left")


def build(min_minutes=C.MIN_MINUTES, contracted_definition=C.CONTRACTED_DEFINITION, verbose=True):
    panel = load_panel()
    full = panel[panel.half == "all"]
    keys = ["player_id", "season", "club_id"]

    # same club, enough minutes this season and the one before
    cur = full[keys + ["competition_id", "minutes"]].rename(columns={"minutes": "min_t"})
    prev = full[keys + ["minutes"]].rename(columns={"minutes": "min_prev"})
    prev["season"] = prev.season + 1
    base = cur.merge(prev, on=keys, how="left")
    base = base[(base.min_t >= min_minutes) & (base.min_prev >= min_minutes)]

    t = load_transfers()
    free = t[t.summer & (t.transfer_fee == 0) & ~t.loan]
    free_keys = free[["player_id", "after_season", "from_club_id"]].drop_duplicates() \
        .rename(columns={"after_season": "season", "from_club_id": "club_id"})

    lo, hi = C.FINAL_SEASONS
    fa = base.merge(free_keys, on=keys)
    fa = fa[fa.season.between(lo, hi)].assign(group="fa")

    # contracted: still at the club next season, no summer move out
    pres = presence(C.RAW)
    pres["season"] = pres.season - 1        # present next season
    pres["present_next"] = True
    moved = t[t.summer][["player_id", "after_season", "from_club_id", "transfer_fee", "loan"]] \
        .rename(columns={"after_season": "season", "from_club_id": "club_id"})
    any_move = moved[keys].drop_duplicates().assign(moved=True)
    sold = moved[(moved.transfer_fee > 0) & ~moved.loan][keys].drop_duplicates().assign(sold=True)
    ct = base[base.season.between(lo, hi - 1)] \
        .merge(pres.drop_duplicates(), on=keys, how="left") \
        .merge(any_move, on=keys, how="left").merge(sold, on=keys, how="left")
    stayed = ct.present_next.fillna(False).astype(bool) & ~ct.moved.fillna(False).astype(bool)
    keep = stayed | ct.sold.fillna(False).astype(bool) if contracted_definition == "stayed_or_sold" else stayed
    ct = ct[keep].drop(columns=["present_next", "moved", "sold"]).assign(group="contracted")
    ct = ct.merge(fa[keys], on=keys, how="left", indicator=True)
    ct = ct[ct._merge == "left_only"].drop(columns="_merge")

    # placebo: free agent's season before, held to the same rule as contracted rows
    fp = fa[keys].copy()
    fp["season"] = fp.season - 1
    fp = fp.merge(base, on=keys).assign(group="fa_placebo")
    fp["final_season"] = fp.season + 1

    rows = pd.concat([fa, ct, fp], ignore_index=True)

    # outcomes for the row's own club and season, whole season and each half
    for half in ["all", "H1", "H2"]:
        h = panel[panel.half == half][keys + MEASURE_COLS]
        suffix = "" if half == "all" else f"_{half}"
        rows = rows.merge(h.rename(columns={c: c + suffix for c in MEASURE_COLS}), on=keys, how="left")
    same_club_prev = full[keys + MEASURE_COLS].copy()
    same_club_prev["season"] = same_club_prev.season + 1
    rows = rows.merge(same_club_prev.rename(columns={c: f"prev_{c}" for c in MEASURE_COLS}), on=keys, how="left")

    # inputs, all from before the season being predicted
    totals = player_season_totals(panel)
    rows = lag_features(rows, totals, 1)
    rows = lag_features(rows, totals, 2)
    club = pd.read_parquet(C.PROCESSED / "club_season.parquet")
    club["season"] = club.season + 1
    rows = rows.merge(club.rename(columns={"team_ppg": "team_ppg_prev", "team_gdpg": "team_gdpg_prev"}),
                      on=["club_id", "season"], how="left")
    players = pd.read_csv(C.RAW / "players.csv", usecols=["player_id", "name", "date_of_birth", "position",
                                                           "sub_position", "url"])
    players["date_of_birth"] = pd.to_datetime(players.date_of_birth)
    rows = rows.merge(players, on="player_id", how="left")
    start = pd.to_datetime(rows.season.astype(str) + "-08-01")
    rows["age"] = (start - rows.date_of_birth).dt.days / 365.25
    vals = pd.read_parquet(C.PROCESSED / "valuations.parquet")
    rows = market_value_at(rows, vals, 0, "log_mv")
    rows = market_value_at(rows, vals, 1, "log_mv_prev")
    rows = rows[rows.position.isin(C.MEASURES.keys())].reset_index(drop=True)

    if verbose:
        print(f"min minutes {min_minutes}, contracted = {contracted_definition}")
        print(rows.groupby(["group", "position"]).size().unstack().to_string())
    return rows, free


if __name__ == "__main__":
    rows, free = build()
    fa = rows[rows.group == "fa"]
    print(f"\nsummer free moves (not loans), all years: {len(free):,}")
    print(f"free agents: {len(fa):,} final seasons, {fa.player_id.nunique():,} players")
