"""Contract end years from EA FIFA game files (Kaggle stefanoleone992/
fifa-22-complete-player-dataset, editions FIFA 15 to FIFA 22).

FIFA NN is released around September of year 20NN-1, so it describes season
20NN-1/NN. A player whose `club_contract_valid_until` equals the season's end
year is in his final contract year. Players are matched to Transfermarkt by
exact date of birth plus name similarity.

This is a lead, not part of the main analysis: it checks how often our free
agents really were in their final year, and how many "contracted" players
were also in their final year (and so must have renewed).

Writes results/fifa_contract_check.csv, and re-runs the main effect with
FIFA-flagged final-year seasons taken out of the contracted pool
(results/robustness_fifa_control.csv, results/test2_placebo_fifa_control.csv).
"""
import numpy as np
import pandas as pd

import config as C
from sample import build
from understat import name_sim

SRC = C.ROOT / "data" / "ext" / "stefanoleone992_fifa-22-complete-player-dataset"


def load_fifa():
    out = []
    for ed in range(15, 23):
        f = pd.read_csv(SRC / f"players_{ed}.csv", usecols=["sofifa_id", "short_name", "long_name", "dob",
                                                            "club_name", "club_contract_valid_until"],
                        low_memory=False)
        out.append(f.assign(season=2000 + ed - 1))
    f = pd.concat(out, ignore_index=True)
    f["dob"] = pd.to_datetime(f.dob, errors="coerce")
    return f


def match_fifa(rows, fifa):
    """{Transfermarkt player_id: sofifa_id}, matched on exact birth date and
    the better of short/long name similarity (at least 0.5), one to one."""
    pl = rows.drop_duplicates("player_id")[["player_id", "name", "date_of_birth"]]
    x = pl.merge(fifa[["sofifa_id", "short_name", "long_name", "dob"]].drop_duplicates("sofifa_id"),
                 left_on="date_of_birth", right_on="dob")
    x["sim"] = [max(name_sim(a, b), name_sim(a, c)) for a, b, c in zip(x.name, x.short_name, x.long_name)]
    x = x[x.sim >= 0.5].sort_values("sim", ascending=False).drop_duplicates("player_id").drop_duplicates("sofifa_id")
    return dict(zip(x.player_id, x.sofifa_id))


def fifa_final_year(rows, fifa=None):
    """True where FIFA lists the row's season as the player's final contract
    year; False where FIFA lists a later end; NaN where FIFA has no record."""
    fifa = load_fifa() if fifa is None else fifa
    sid = rows.player_id.map(match_fifa(rows, fifa))
    key = fifa.drop_duplicates(["sofifa_id", "season"]).set_index(["sofifa_id", "season"]).club_contract_valid_until
    until = pd.Series(list(zip(sid, rows.season)), index=rows.index).map(key)
    return (until == rows.season + 1).where(until.notna())


def control_variant():
    """Main effect with FIFA-flagged final-year seasons removed from the
    contracted pool (they renewed, so they are contract-year players too)."""
    import analysis as A
    rows, _ = build(verbose=False)
    flag = fifa_final_year(rows)
    drop = (rows.group == "contracted") & (flag == True)  # noqa: E712
    print(f"contracted seasons dropped as FIFA final-year: {int(drop.sum()):,}")
    rows = rows[~drop].reset_index(drop=True)
    rows["fold"] = A.assign_folds(rows)
    for c in A.CAT:
        rows[c] = rows[c].astype("category")
    mt, pt, _ = A.effect_tables(A.run_models(rows, C.USE_MARKET_VALUE))
    mt.assign(variant="contracted pool without FIFA final-year seasons").to_csv(
        C.RESULTS / "robustness_fifa_control.csv", index=False)
    pt.to_csv(C.RESULTS / "test2_placebo_fifa_control.csv", index=False)
    return mt


def main():
    rows, _ = build(verbose=False)
    rows = rows[rows.group.isin(["fa", "contracted"])]
    fifa = load_fifa()
    pl = rows.drop_duplicates("player_id")[["player_id", "name", "date_of_birth"]]
    x = pl.merge(fifa[["sofifa_id", "short_name", "long_name", "dob"]].drop_duplicates("sofifa_id"),
                 left_on="date_of_birth", right_on="dob")
    x["sim"] = [max(name_sim(a, b), name_sim(a, c)) for a, b, c in zip(x.name, x.short_name, x.long_name)]
    x = x[x.sim >= 0.5].sort_values("sim", ascending=False).drop_duplicates("player_id").drop_duplicates("sofifa_id")
    xmap = dict(zip(x.player_id, x.sofifa_id))
    rows = rows.assign(sofifa_id=rows.player_id.map(xmap))
    r = rows.merge(fifa[["sofifa_id", "season", "club_contract_valid_until"]], on=["sofifa_id", "season"], how="left")
    r = r[r.season.between(2014, 2021)]
    r["final_year_per_fifa"] = r.club_contract_valid_until == r.season + 1
    out = r.groupby("group").agg(rows=("player_id", "size"),
                                 with_fifa_contract=("club_contract_valid_until", lambda s: s.notna().sum()),
                                 final_year_per_fifa=("final_year_per_fifa", "sum")).reset_index()
    out["share_final_year"] = out.final_year_per_fifa / out.with_fifa_contract
    out.to_csv(C.RESULTS / "fifa_contract_check.csv", index=False)
    print(f"players matched to FIFA: {len(xmap):,} of {len(pl):,}")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
    control_variant()
