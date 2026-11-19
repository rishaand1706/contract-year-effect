"""Extra measures beyond the deck's list.

1. Selection and conduct, from Transfermarkt lineups and event text (all
   leagues, 2013-14 on; lineups are empty for 2012-13):
   matchday-squad rate, start rate, unused-sub rate, subbed-off rate,
   captaincy, in-game injury substitutions, conduct cards (dissent, time
   wasting, diving and the like), non-penalty goals + assists.
2. Injury history, from the Kaggle scrape xfkzujqjvx97n/football-datasets,
   keyed on Transfermarkt player ids (scraped September 2025): days out
   injured and injury spells per season and half. Illness and Covid excluded.
3. FBref season stats, Kaggle emrey3lmaz/top-5-league-football-player-stats-2017-2025
   (big five, 2017-18 to 2024-25): tackles + interceptions, aerial duels,
   progressive actions, shot-creating actions, box touches, recoveries,
   touches. Mapped to Transfermarkt by league, season, minutes, goals, birth
   year and name.

Writes data/processed/extras_panel.parquet (club level, by half),
injury_panel.parquet (player level, by half) and fbref_panel.parquet
(club level, whole season), plus results/fbref_mapping_check.csv.
"""
import re

import numpy as np
import pandas as pd

import config as C
from understat import name_sim

EXT = C.ROOT / "data" / "ext"
INJ = EXT / "xfkzujqjvx97n_football-datasets"
FBREF = EXT / "emrey3lmaz_top-5-league-football-player-stats-2017-2025" / "Top5_League_Players_2017to2024_dataset.csv"
CONDUCT = ["Dissent", "Unsporting behaviour", "Time wasting", "Diving", "Violent conduct",
           "Mass confrontation", "Abuse", "Taking off shirt", "Taking of shirt", "Shooting ball",
           "Wall distance", "Climbing fence"]
ILLNESS = re.compile(r"\bill\b|corona|covid|quarantine|cold|flu|virus|fever|infection|tonsil", re.I)
FB_LEAGUE = {"ENG-Premier League": "GB1", "ESP-La Liga": "ES1", "GER-Bundesliga": "L1",
             "ITA-Serie A": "IT1", "FRA-Ligue 1": "FR1"}


def half_of(date, season):
    return np.where(date < pd.to_datetime((season + 1).astype(str) + "-01-01"), "H1", "H2")


def selection_and_conduct():
    g = pd.read_csv(C.RAW / "games.csv", usecols=["game_id", "competition_id", "competition_type", "season",
                                                   "date", "home_club_id", "away_club_id"])
    g = g[(g.competition_type == "domestic_league") & g.competition_id.isin(C.LEAGUES)
          & (g.season >= C.FIRST_SEASON)].drop(columns="competition_type")
    g["date"] = pd.to_datetime(g.date)
    g["half"] = half_of(g.date, g.season)
    lu = pd.read_csv(C.RAW / "game_lineups.csv", usecols=["game_id", "player_id", "club_id", "type", "team_captain"])
    lu = lu.merge(g[["game_id", "competition_id", "season", "half"]], on="game_id")
    lu = lu.drop_duplicates(["game_id", "player_id"])

    # club games that have lineups: the denominator for squad and start rates
    with_lu = g[g.game_id.isin(set(lu.game_id))]
    tg = pd.concat([with_lu[["game_id", "season", "half", "home_club_id"]].rename(columns={"home_club_id": "club_id"}),
                    with_lu[["game_id", "season", "half", "away_club_id"]].rename(columns={"away_club_id": "club_id"})])

    apps = pd.read_parquet(C.PROCESSED / "appearances.parquet")
    played = apps[apps.minutes_played > 0][["game_id", "player_id"]].assign(played=True)
    lu = lu.merge(played, on=["game_id", "player_id"], how="left")
    lu["unused_sub"] = (lu.type == "substitutes") & lu.played.isna()
    lu["captain_start"] = (lu.type == "starting_lineup") & (lu.team_captain == 1)

    ev = pd.read_csv(C.RAW / "game_events.csv", usecols=["game_id", "type", "player_id", "description"])
    ev = ev[ev.game_id.isin(set(g.game_id))]
    desc = ev.description.fillna("")
    parts = desc.str.split(",").apply(lambda p: [s.strip() for s in p])
    inj_off = ev[(ev.type == "Substitutions") & desc.str.contains("Injury")].groupby(["game_id", "player_id"]).size()
    conduct = ev[(ev.type == "Cards") & parts.apply(lambda p: any(s in CONDUCT for s in p))] \
        .groupby(["game_id", "player_id"]).size()
    pens = ev[(ev.type == "Goals") & parts.apply(lambda p: "Penalty" in p)].groupby(["game_id", "player_id"]).size()

    a = apps.join(inj_off.rename("injury_off"), on=["game_id", "player_id"]) \
            .join(conduct.rename("conduct_cards"), on=["game_id", "player_id"]) \
            .join(pens.rename("pen_goals"), on=["game_id", "player_id"])
    a[["injury_off", "conduct_cards", "pen_goals"]] = a[["injury_off", "conduct_cards", "pen_goals"]].fillna(0)
    a["subbed_off_start"] = a.starter & np.isfinite(a.end) & (a.end < 90)
    a = a.rename(columns={"player_club_id": "club_id"})

    keys = ["player_id", "season", "club_id", "competition_id"]
    out = []
    for half in ["all", "H1", "H2"]:
        ah = a if half == "all" else a[a.half == half]
        lh = lu if half == "all" else lu[lu.half == half]
        th = tg if half == "all" else tg[tg.half == half]
        x = ah.groupby(keys).agg(injury_off=("injury_off", "sum"), conduct_cards=("conduct_cards", "sum"),
                                 pen_goals=("pen_goals", "sum"), subbed_off_start=("subbed_off_start", "sum"))
        y = lh.groupby(keys).agg(squad_games=("game_id", "size"), unused_subs=("unused_sub", "sum"),
                                 captain_starts=("captain_start", "sum"))
        z = x.join(y, how="outer").reset_index()
        tgc = th.groupby(["club_id", "season"]).size().rename("team_games_lu").reset_index()
        z = z.merge(tgc, on=["club_id", "season"], how="left").assign(half=half)
        out.append(z)
    out = pd.concat(out, ignore_index=True)
    out.loc[out.season < 2013, ["squad_games", "unused_subs", "captain_starts", "team_games_lu"]] = np.nan
    return out


def injuries():
    inj = pd.read_csv(INJ / "player_injuries" / "player_injuries.csv")
    prof = pd.read_csv(INJ / "player_profiles" / "player_profiles.csv", usecols=["player_id"])
    inj["from_date"] = pd.to_datetime(inj.from_date, errors="coerce")
    inj["end_date"] = pd.to_datetime(inj.end_date, errors="coerce")
    inj = inj.dropna(subset=["from_date"])
    inj = inj[~inj.injury_reason.fillna("").str.contains(ILLNESS)]
    inj["end_date"] = inj.end_date.fillna(inj.from_date + pd.to_timedelta(inj.days_missed.fillna(1), unit="D"))
    rows = []
    for s in range(C.FIRST_SEASON, C.FINAL_SEASONS[1]):      # 2025-26 not fully scraped
        for half, lo, hi in [("all", f"{s}-07-01", f"{s + 1}-06-30"), ("H1", f"{s}-07-01", f"{s}-12-31"),
                             ("H2", f"{s + 1}-01-01", f"{s + 1}-06-30")]:
            lo, hi = pd.Timestamp(lo), pd.Timestamp(hi)
            start = inj.from_date.clip(lower=lo)
            end = inj.end_date.clip(upper=hi)
            days = ((end - start).dt.days + 1).clip(lower=0)
            began = inj.from_date.between(lo, hi)
            d = pd.DataFrame({"player_id": inj.player_id, "days": days, "began": began})
            d = d.groupby("player_id").agg(days_injured=("days", "sum"), injury_spells=("began", "sum"))
            d = d.reindex(prof.player_id.unique(), fill_value=0).rename_axis("player_id").reset_index()
            rows.append(d.assign(season=s, half=half))
    return pd.concat(rows, ignore_index=True)


def fbref():
    f = pd.read_csv(FBREF, sep=";", decimal=",", low_memory=False)
    f["competition_id"] = f.league.map(FB_LEAGUE)
    f["season"] = 2000 + (f.season // 100)
    f = f.rename(columns={"Playing Time_Min": "fb_min", "Performance_Gls": "fb_goals", "born_": "born"})
    f = f[f.fb_min.fillna(0) > 0].reset_index(drop=True)
    f["fb_row"] = f.index

    panel = pd.read_parquet(C.PROCESSED / "panel.parquet")
    tm = panel[(panel.half == "all") & panel.competition_id.isin(FB_LEAGUE.values())][
        ["player_id", "season", "club_id", "competition_id", "minutes", "goals"]]
    pl = pd.read_csv(C.RAW / "players.csv", usecols=["player_id", "name", "date_of_birth"])
    pl["byear"] = pd.to_datetime(pl.date_of_birth).dt.year
    tm = tm.merge(pl[["player_id", "name", "byear"]], on="player_id", how="left")

    x = f[["fb_row", "competition_id", "season", "player", "born", "fb_min", "fb_goals"]].merge(
        tm, on=["competition_id", "season"])
    tol = np.maximum(90, 0.1 * x.fb_min)
    x = x[((x.fb_min - x.minutes).abs() <= tol)]
    x["name_sim"] = [name_sim(a, b) for a, b in zip(x.player, x.name)]
    x["born_ok"] = x.born == x.byear
    x["score"] = x.name_sim + 0.3 * x.born_ok + 0.2 * (x.fb_goals == x.goals) - (x.fb_min - x.minutes).abs() / 1000
    close_min = (x.fb_min - x.minutes).abs() <= np.maximum(30, 0.03 * x.fb_min)
    x = x[(x.name_sim >= 0.5) | (x.born_ok & (x.name_sim >= 0.3) & close_min & (x.fb_min >= 450))] \
        .sort_values("score", ascending=False)
    taken_fb, taken_tm, keep = set(), set(), []
    for r in x.itertuples():
        k = (r.player_id, r.season, r.club_id)
        if r.fb_row in taken_fb or k in taken_tm:
            continue
        taken_fb.add(r.fb_row)
        taken_tm.add(k)
        keep.append(r.Index)
    m = x.loc[keep]
    big = f.fb_min >= 900
    print(f"FBref rows (900+ min) mapped: {f[big].fb_row.isin(m.fb_row).mean():.4f}; "
          f"birth year agrees {m.born_ok.mean():.3f}; name sim < 0.6: {(m.name_sim < 0.6).sum()}")
    m.sort_values("name_sim").head(60)[["player", "name", "born", "byear", "fb_min", "minutes", "name_sim"]] \
        .to_csv(C.RESULTS / "fbref_mapping_check.csv", index=False)

    c = lambda col: pd.to_numeric(f[col], errors="coerce")
    stats = pd.DataFrame({
        "fb_row": f.fb_row, "fb_90s": c("Playing Time_90s"), "tkl_int": c("Tkl+Int_"),
        "aer_won": c("Aerial Duels_Won"), "aer_lost": c("Aerial Duels_Lost"),
        "prog": c("Progression_PrgC") + c("Progression_PrgP"), "sca": c("SCA_SCA"),
        "box_touches": c("Touches_Att Pen"), "recov": c("Performance_Recov"), "touches": c("Touches_Touches")})
    out = m[["fb_row", "player_id", "season", "club_id", "competition_id"]].merge(stats, on="fb_row")
    return out.drop(columns="fb_row").assign(half="all")


def main():
    sel = selection_and_conduct()
    sel.to_parquet(C.PROCESSED / "extras_panel.parquet")
    print(f"selection/conduct rows: {len(sel):,}")
    inj = injuries()
    inj.to_parquet(C.PROCESSED / "injury_panel.parquet")
    print(f"injury rows: {len(inj):,}")
    fb = fbref()
    fb.to_parquet(C.PROCESSED / "fbref_panel.parquet")
    print(f"fbref rows mapped: {len(fb):,}")


if __name__ == "__main__":
    main()
