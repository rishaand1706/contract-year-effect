"""National-team status from EA FIFA game files (Kaggle stefanoleone992/
fifa-22-complete-player-dataset, editions FIFA 15 to FIFA 22), as a
robustness check on the main effect.

FIFA NN comes out around September of year 20NN-1, so the edition for a season
is fixed when that season starts. `nation_position` is filled when EA had the
player in his national squad; `international_reputation` runs 1 to 5. Neither
uses anything from later in the season.

On the rows FIFA covers (seasons 2014-15 to 2021-22, players matched by birth
date and name, as in fifa_contracts.py) the main effect is run twice on the
same rows: with the deck's inputs, and with the two national-team inputs
added. The second run's free agents (and placebo rows) are also split by squad
status.

Not used: Transfermarkt `international_caps` is a 2026 total (it counts caps
won after the final season), and tournament line-ups exist only from 2024.

Writes results/national_coverage.csv, robustness_national.csv,
test2_placebo_national.csv and national_split.csv.
"""
import pandas as pd

import analysis as A
import config as C
from fifa_contracts import SRC, match_fifa
from sample import build

EXTRA = ("fifa_squad", "fifa_intl_rep")
FIRST, LAST = 2014, 2021          # seasons FIFA 15 to FIFA 22 describe
VARIANTS = {"base": "FIFA-covered rows, deck inputs",
            "national": "FIFA-covered rows, deck inputs + national squad + international reputation"}


def load_national():
    out = []
    for ed in range(15, 23):
        f = pd.read_csv(SRC / f"players_{ed}.csv", usecols=["sofifa_id", "short_name", "long_name", "dob",
                                                            "nation_position", "international_reputation"],
                        low_memory=False)
        out.append(f.assign(season=2000 + ed - 1))
    f = pd.concat(out, ignore_index=True)
    f["dob"] = pd.to_datetime(f.dob, errors="coerce")
    f["fifa_squad"] = f.nation_position.notna().astype(float)
    f["fifa_intl_rep"] = f.international_reputation.astype(float)
    return f


def add_national(rows, fifa):
    """fifa_squad (1/0) and fifa_intl_rep for each row's season; NaN where
    FIFA has no record of the player that season."""
    sid = rows.player_id.map(match_fifa(rows, fifa)).astype(float)
    key = fifa.drop_duplicates(["sofifa_id", "season"])[["sofifa_id", "season", *EXTRA]] \
        .astype({"sofifa_id": float})
    out = rows.assign(sofifa_id=sid).merge(key, on=["sofifa_id", "season"], how="left")
    assert len(out) == len(rows)
    return out.drop(columns="sofifa_id")


def coverage(rows):
    r = rows[rows.season.between(FIRST, LAST)]
    return r.groupby("group").agg(
        rows=("player_id", "size"), with_fifa_record=("fifa_squad", "count"),
        in_national_squad=("fifa_squad", "sum"), share_in_squad=("fifa_squad", "mean"),
        mean_intl_reputation=("fifa_intl_rep", "mean")).reset_index()


def squad_split(long, rows):
    flag = rows.drop_duplicates(["player_id", "season"])[["player_id", "season", "fifa_squad"]]
    long = long.merge(flag, on=["player_id", "season"], how="left")
    out = []
    for (pos, m), d in long.groupby(["position", "measure"], sort=False):
        lab = {"position": pos, "measure": m, "source": A.source(m), "label": C.LABELS[m],
               "higher_is_better": C.HIGHER_IS_BETTER[m]}
        for grp, test in [("fa", "final season"), ("fa_placebo", "placebo (season before)")]:
            for sq, sq_name in [(1.0, "in national squad"), (0.0, "not in national squad")]:
                part = d[(d.group == grp) & (d.fifa_squad == sq)]
                out.append(A.summarise(part, {**lab, "test": test, "squad": sq_name},
                                       f"national|{pos}|{m}|{grp}|{sq_name}"))
    return pd.DataFrame(out)


def main():
    rows, _ = build(verbose=False)
    rows = add_national(rows, load_national())
    cov = coverage(rows)
    cov.to_csv(C.RESULTS / "national_coverage.csv", index=False)
    print(cov.to_string(index=False))

    rows = rows[rows.season.between(FIRST, LAST) & rows.fifa_squad.notna()].reset_index(drop=True)
    rows["fold"] = A.assign_folds(rows)
    for c in A.CAT:
        rows[c] = rows[c].astype("category")

    mains, placebos = [], []
    for key, extra in [("base", ()), ("national", EXTRA)]:
        long = A.run_models(rows, C.USE_MARKET_VALUE, extra=extra)
        mt, pt, _ = A.effect_tables(long)
        mains.append(mt.assign(variant=VARIANTS[key]))
        placebos.append(pt.assign(variant=VARIANTS[key]))
        print(f"done: {key}")
    pd.concat(mains, ignore_index=True).to_csv(C.RESULTS / "robustness_national.csv", index=False)
    pd.concat(placebos, ignore_index=True).to_csv(C.RESULTS / "test2_placebo_national.csv", index=False)

    split = squad_split(long, rows)          # `long` is the run with the national inputs
    split.to_csv(C.RESULTS / "national_split.csv", index=False)
    print(pd.concat(mains).pivot_table(index=["position", "measure"], columns="variant", values="effect",
                                       sort=False).round(3).to_string())


if __name__ == "__main__":
    main()
