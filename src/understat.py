"""Understat extras (deck slide 6), mapped onto Transfermarkt players.

Source: understat.com has been offline since early November 2026, so this
uses the Kaggle mirror codytipton/player-stats-per-game-understat (scraped
September 2024): every match of the six Understat leagues from 2014-15 to
2023-24, with each player's per-match line and every shot with its minute.

Steps
1. Understat team -> Transfermarkt club, by voting on games with the same
   league, date (+/- 1 day) and score.
2. Understat match -> Transfermarkt game.
3. Understat player -> Transfermarkt player: pairs who play for the same club in
   the same games with near-equal minutes, scored by how often that happens
   and by name similarity, then assigned one-to-one.
4. Per appearance: the player's own Understat numbers, plus opponent shots
   taken while he was on the pitch (on/off minutes from build_panel.py).
5. Sums per player x season x club x half -> data/processed/understat_panel.parquet

Writes results/understat_mapping_check.csv (the weakest name matches) for a
look by hand.
"""
import difflib
import re
import unicodedata

import numpy as np
import pandas as pd

import config as C

SRC = C.ROOT / "data" / "ext" / "codytipton_player-stats-per-game-understat"
LEAGUE = {"EPL": "GB1", "La liga": "ES1", "Bundesliga": "L1", "Serie A": "IT1", "Ligue 1": "FR1", "RFPL": "RU1"}
SUMS = ["us_minutes", "us_apps", "xg", "npxg", "shots_us", "key_passes", "xa", "xgchain", "xgbuildup",
        "xga_on", "sot_faced_on", "saves_on", "shot_goals_on"]


def norm(name):
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", " ", s).split()


def name_sim(a, b):
    ta, tb = norm(a), norm(b)
    if not ta or not tb:
        return 0.0
    full = difflib.SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio()
    overlap = len(set(ta) & set(tb)) / min(len(ta), len(tb))
    return max(full, overlap)


def load():
    m = pd.read_csv(SRC / "general_game_stats.csv")
    m = m[m.league.isin(LEAGUE)].copy()
    m["competition_id"] = m.league.map(LEAGUE)
    m["date"] = pd.to_datetime(m.date).dt.normalize()
    lu = pd.read_csv(SRC / "lineup_stats.csv")
    sh = pd.read_csv(SRC / "game_events.csv")
    return m, lu, sh


def map_matches(m):
    g = pd.read_csv(C.RAW / "games.csv", usecols=["game_id", "competition_id", "date", "home_club_id",
                                                   "away_club_id", "home_club_goals", "away_club_goals"])
    g = g[g.competition_id.isin(LEAGUE.values())].copy()
    g["date"] = pd.to_datetime(g.date)
    cands = []
    for shift in (-1, 0, 1):
        x = m.assign(date=m.date + pd.Timedelta(days=shift)).merge(
            g, left_on=["competition_id", "date", "h_goals", "a_goals"],
            right_on=["competition_id", "date", "home_club_goals", "away_club_goals"])
        cands.append(x)
    x = pd.concat(cands)
    votes = pd.concat([
        x[["competition_id", "h_id", "home_club_id"]].set_axis(["competition_id", "us_team", "club_id"], axis=1),
        x[["competition_id", "a_id", "away_club_id"]].set_axis(["competition_id", "us_team", "club_id"], axis=1)])
    v = votes.value_counts().rename("n").reset_index()
    v["share"] = v.n / v.groupby(["competition_id", "us_team"]).n.transform("sum")
    teams = v.sort_values("n", ascending=False).drop_duplicates(["competition_id", "us_team"])
    tmap = dict(zip(zip(teams.competition_id, teams.us_team), teams.club_id))
    m = m.copy()
    m["h_club"] = [tmap.get(k) for k in zip(m.competition_id, m.h_id)]
    m["a_club"] = [tmap.get(k) for k in zip(m.competition_id, m.a_id)]
    best = []
    for shift in (0, -1, 1):
        y = m.assign(d2=m.date + pd.Timedelta(days=shift)).merge(
            g, left_on=["competition_id", "d2", "h_club", "a_club"],
            right_on=["competition_id", "date", "home_club_id", "away_club_id"], suffixes=("", "_tm"))
        best.append(y[["id", "game_id"]].assign(pref=abs(shift)))
    mm = pd.concat(best).sort_values("pref").drop_duplicates("id")
    m = m.merge(mm[["id", "game_id"]], on="id", how="left")
    print(f"teams mapped: {len(teams)}, median vote share {teams.share.median():.3f}, "
          f"lowest {teams.share.min():.3f}")
    print(f"matches mapped to a Transfermarkt game: {m.game_id.notna().mean():.4f} of {len(m):,}")
    return m, tmap


def map_players(lu, m, tmap, apps):
    """One-to-one Understat player -> Transfermarkt player."""
    lu = lu.merge(m[["id", "game_id", "competition_id"]].rename(columns={"id": "match_id"}), on="match_id")
    lu = lu[lu.game_id.notna()].copy()
    lu["club_id"] = [tmap.get(k) for k in zip(lu.competition_id, lu.team_id)]
    tm = apps[["game_id", "player_id", "player_club_id", "minutes_played"]].rename(
        columns={"player_id": "tm_player", "player_club_id": "club_id"})
    x = lu[["game_id", "club_id", "player_id", "time"]].merge(tm, on=["game_id", "club_id"])
    x = x[(x.time - x.minutes_played).abs() <= 5]
    co = x.groupby(["player_id", "tm_player"]).size().rename("together").reset_index()
    n_us = lu.groupby("player_id").size().rename("us_games")
    co = co.join(n_us, on="player_id")
    co["frac"] = co.together / co.us_games
    co = co[co.frac >= 0.2]
    us_names = lu.drop_duplicates("player_id").set_index("player_id").player
    tm_names = pd.read_csv(C.RAW / "players.csv", usecols=["player_id", "name"]).set_index("player_id").name
    co["us_name"] = co.player_id.map(us_names)
    co["tm_name"] = co.tm_player.map(tm_names)
    co["name_sim"] = [name_sim(a, b) for a, b in zip(co.us_name, co.tm_name)]
    co["score"] = co.frac + co.name_sim
    co = co.sort_values("score", ascending=False)
    taken_us, taken_tm, keep = set(), set(), []
    for r in co.itertuples():
        if r.player_id in taken_us or r.tm_player in taken_tm:
            continue
        if r.name_sim < 0.5 and r.frac < 0.8:
            continue
        taken_us.add(r.player_id)
        taken_tm.add(r.tm_player)
        keep.append(r.Index)
    pm = co.loc[keep]
    share_rows = lu.player_id.isin(pm.player_id).mean()
    print(f"Understat players: {lu.player_id.nunique():,}, mapped {len(pm):,}; "
          f"player-match rows mapped {share_rows:.4f}")
    print(f"name similarity of mapped pairs: median {pm.name_sim.median():.2f}, "
          f"below 0.6: {(pm.name_sim < 0.6).sum()}")
    pm.sort_values("name_sim").head(60)[["us_name", "tm_name", "together", "us_games", "frac", "name_sim"]] \
        .to_csv(C.RESULTS / "understat_mapping_check.csv", index=False)
    return pm.set_index("player_id").tm_player, lu


def appearance_stats(lu, sh, pmap, apps, m):
    lu = lu[lu.player_id.isin(pmap.index)].drop_duplicates(["match_id", "player_id"]).copy()
    lu["tm_player"] = lu.player_id.map(pmap)
    pen = sh[sh.situation == "Penalty"].groupby(["match_id", "player_id"]).xG.sum().rename("pen_xg")
    lu = lu.join(pen, on=["match_id", "player_id"])
    lu["npxg"] = lu.xG - lu.pen_xg.fillna(0)
    own = lu[["game_id", "tm_player", "h_a", "xG", "npxg", "shots", "key_passes", "xA", "xGChain", "xGBuildup"]] \
        .rename(columns={"tm_player": "player_id", "xG": "xg", "shots": "shots_us", "xA": "xa",
                         "xGChain": "xgchain", "xGBuildup": "xgbuildup"})
    a = apps.merge(own, on=["game_id", "player_id"])

    # opponent shots while on the pitch (own goals excluded: no xG, not a shot faced)
    s = sh[sh.result != "OwnGoal"].merge(m[["id", "game_id"]].rename(columns={"id": "match_id"}), on="match_id")
    s = s[["game_id", "h_a", "minute", "xG", "result"]].rename(columns={"h_a": "shot_side"})
    x = a[["game_id", "player_id", "h_a", "start", "end", "starter"]].merge(s, on="game_id")
    x = x[(x.shot_side != x.h_a) & ((x.minute > x.start) | x.starter) & (x.minute <= x.end)]
    x["on_target"] = x.result.isin(["Goal", "SavedShot"])
    x["saved"] = x.result == "SavedShot"
    x["goal"] = x.result == "Goal"
    on = x.groupby(["game_id", "player_id"]).agg(xga_on=("xG", "sum"), sot_faced_on=("on_target", "sum"),
                                                 saves_on=("saved", "sum"), shot_goals_on=("goal", "sum"))
    a = a.join(on, on=["game_id", "player_id"])
    a[["xga_on", "sot_faced_on", "saves_on", "shot_goals_on"]] = \
        a[["xga_on", "sot_faced_on", "saves_on", "shot_goals_on"]].fillna(0)
    a["us_minutes"] = a.minutes_played
    a["us_apps"] = 1
    return a


def main():
    m, lu, sh = load()
    m, tmap = map_matches(m)
    apps = pd.read_parquet(C.PROCESSED / "appearances.parquet")
    pmap, lu = map_players(lu, m, tmap, apps)
    a = appearance_stats(lu, sh, pmap, apps, m)
    print(f"appearances with Understat numbers: {len(a):,}")
    keys = ["player_id", "season", "player_club_id", "competition_id"]
    full = a.groupby(keys)[SUMS].sum().reset_index().assign(half="all")
    halves = a.groupby(keys + ["half"])[SUMS].sum().reset_index()
    out = pd.concat([full, halves], ignore_index=True).rename(columns={"player_club_id": "club_id"})
    out.to_parquet(C.PROCESSED / "understat_panel.parquet")
    print(f"understat panel rows: {len(out):,}; seasons {sorted(full.season.unique())}")


if __name__ == "__main__":
    main()
