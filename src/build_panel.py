"""Build the player-season panel from the raw Transfermarkt CSVs.

One row per player x season x club x half ("all", "H1" = before 1 January,
"H2" = from 1 January), league games only. On-pitch goals are rebuilt from
substitution events, red cards and goal minutes, because the lineups table is
empty for 2012-13.

Writes data/processed/panel.parquet, club_season.parquet, valuations.parquet.
"""
import numpy as np
import pandas as pd

from config import CLEAN_SHEET_MIN_MINUTES, FIRST_SEASON, LEAGUES, PROCESSED, RAW


def load_league_games():
    g = pd.read_csv(RAW / "games.csv", usecols=[
        "game_id", "competition_id", "season", "date", "competition_type",
        "home_club_id", "away_club_id", "home_club_goals", "away_club_goals"])
    g = g[(g.competition_type == "domestic_league") & g.competition_id.isin(LEAGUES)
          & (g.season >= FIRST_SEASON)].drop(columns="competition_type")
    g["date"] = pd.to_datetime(g["date"])
    return g


def club_season_table(g):
    """League points per game and goal difference per game, per club-season."""
    home = pd.DataFrame({"club_id": g.home_club_id, "season": g.season,
                         "gf": g.home_club_goals, "ga": g.away_club_goals})
    away = pd.DataFrame({"club_id": g.away_club_id, "season": g.season,
                         "gf": g.away_club_goals, "ga": g.home_club_goals})
    x = pd.concat([home, away])
    x["pts"] = np.select([x.gf > x.ga, x.gf == x.ga], [3, 1], 0)
    out = x.groupby(["club_id", "season"]).agg(games=("pts", "size"), pts=("pts", "sum"),
                                               gf=("gf", "sum"), ga=("ga", "sum")).reset_index()
    out["team_ppg"] = out.pts / out.games
    out["team_gdpg"] = (out.gf - out.ga) / out.games
    return out[["club_id", "season", "team_ppg", "team_gdpg"]]


def on_off_minutes(apps, ev):
    """Minute each appearance started and ended. Unknown minutes (-1) are
    filled from minutes_played."""
    subs = ev[ev.type == "Substitutions"]
    on = (subs.dropna(subset=["player_in_id"])
          .assign(player_id=lambda d: d.player_in_id.astype("int64"))
          .groupby(["game_id", "player_id"]).minute.min().rename("on_min"))
    off = subs.groupby(["game_id", "player_id"]).minute.max().rename("off_min")
    desc = ev.description.fillna("")
    reds = ev[(ev.type == "Cards") & desc.str.contains("Red card|Second yellow")]
    red = reds.groupby(["game_id", "player_id"]).minute.min().rename("red_min")

    a = apps.join(on, on=["game_id", "player_id"]).join(off, on=["game_id", "player_id"]) \
            .join(red, on=["game_id", "player_id"])
    a["starter"] = a.on_min.isna()
    a["start"] = np.where(a.starter, 0.0, a.on_min)
    unknown_start = ~a.starter & (a.on_min < 0)
    a.loc[unknown_start, "start"] = (90 - a.minutes_played).clip(lower=0)
    end = np.fmin(a.off_min.where(a.off_min >= 0), a.red_min.where(a.red_min >= 0))
    # an off event recorded before the on event belongs to a different player record
    end = end.where(~(end <= a.start))
    a["end"] = end.fillna(np.inf)
    unknown_end = (a.off_min < 0) | (a.red_min < 0)
    a.loc[unknown_end, "end"] = a.start + a.minutes_played
    return a.drop(columns=["on_min", "off_min", "red_min"])


def on_pitch_goals(a, ev, games):
    goals = ev[ev.type == "Goals"][["game_id", "club_id", "minute"]].rename(
        columns={"club_id": "scoring_club"})
    x = a[["app_key", "game_id", "player_club_id", "start", "end", "starter"]].merge(goals, on="game_id")
    known = x.minute >= 0
    on_pitch = np.where(
        known,
        ((x.minute > x.start) | x.starter) & (x.minute <= x.end),
        x.starter & np.isinf(x.end),          # unknown minute: only full-game players
    )
    x = x[on_pitch]
    x["for"] = x.scoring_club == x.player_club_id
    agg = x.groupby("app_key")["for"].agg(gf_on="sum", n="size")
    agg["ga_on"] = agg.n - agg.gf_on
    return agg[["gf_on", "ga_on"]]


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    g = load_league_games()
    print(f"league games: {len(g):,}")
    club_season_table(g).to_parquet(PROCESSED / "club_season.parquet")

    apps = pd.read_csv(RAW / "appearances.csv", usecols=[
        "game_id", "player_id", "player_club_id", "yellow_cards", "red_cards",
        "goals", "assists", "minutes_played"])
    apps = apps.merge(g[["game_id", "competition_id", "season", "date"]], on="game_id")
    apps = apps.reset_index(drop=True)
    apps["app_key"] = apps.index
    print(f"league appearances: {len(apps):,}")

    ev = pd.read_csv(RAW / "game_events.csv", usecols=[
        "game_id", "minute", "type", "club_id", "player_id", "description", "player_in_id"])
    ev = ev[ev.game_id.isin(set(g.game_id))]

    a = on_off_minutes(apps, ev)
    og = on_pitch_goals(a, ev, g)
    a = a.join(og, on="app_key")
    a[["gf_on", "ga_on"]] = a[["gf_on", "ga_on"]].fillna(0)

    # sanity check: rebuilt on-pitch time vs recorded minutes
    span = (np.minimum(a.end, 90) - a.start).clip(lower=0)
    ok = (span - a.minutes_played).abs() <= 3
    print(f"on-pitch span within 3 min of minutes_played: {ok.mean():.3f}")

    a["cs"] = (a.minutes_played >= CLEAN_SHEET_MIN_MINUTES) & (a.ga_on == 0)
    a["g60"] = a.minutes_played >= CLEAN_SHEET_MIN_MINUTES
    a["half"] = np.where(a.date < pd.to_datetime((a.season + 1).astype(str) + "-01-01"), "H1", "H2")
    # appearance-level table with on/off minutes, used by understat.py
    a[["game_id", "player_id", "player_club_id", "competition_id", "season", "date", "half",
       "minutes_played", "goals", "start", "end", "starter"]].to_parquet(PROCESSED / "appearances.parquet")

    keys = ["player_id", "season", "player_club_id", "competition_id"]
    agg = dict(apps=("game_id", "size"), minutes=("minutes_played", "sum"),
               starts=("starter", "sum"), goals=("goals", "sum"), assists=("assists", "sum"),
               yellows=("yellow_cards", "sum"), reds=("red_cards", "sum"),
               gf_on=("gf_on", "sum"), ga_on=("ga_on", "sum"), cs=("cs", "sum"), g60=("g60", "sum"))
    full = a.groupby(keys).agg(**agg).reset_index().assign(half="all")
    halves = a.groupby(keys + ["half"]).agg(**agg).reset_index()
    panel = pd.concat([full, halves], ignore_index=True).rename(columns={"player_club_id": "club_id"})

    m90 = panel.minutes / 90
    panel["ga90"] = (panel.goals + panel.assists) / m90
    panel["conceded90_on"] = panel.ga_on / m90
    panel["gd90_on"] = (panel.gf_on - panel.ga_on) / m90
    panel["clean_sheet_rate"] = panel.cs / panel.g60.where(panel.g60 > 0)
    panel["cards90"] = (panel.yellows + panel.reds) / m90
    panel.to_parquet(PROCESSED / "panel.parquet")
    print(f"panel rows: {len(panel):,} (all-season rows {len(full):,})")

    v = pd.read_csv(RAW / "player_valuations.csv", usecols=["player_id", "date", "market_value_in_eur"])
    v["date"] = pd.to_datetime(v["date"])
    v.to_parquet(PROCESSED / "valuations.parquet")


if __name__ == "__main__":
    main()
