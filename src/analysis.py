"""Final-year effect: model, checks, January split, robustness.

Every prediction is cross-fitted: players are split into folds, and a player's
rows are always predicted by a model that never saw that player. That one
mechanism gives Test 1 (cross-validation on contracted players), the main
effect and Test 2 (placebo) without leakage, which matters because a free
agent's earlier seasons are themselves contracted seasons.

Usage: python analysis.py               (everything, ~20 min)
       python analysis.py --quick       (main effect and checks only, ~2 min)
       python analysis.py --robustness  (robustness runs only, against the saved
                                         results/effect_main.csv, ~15 min)
"""
import sys
import zlib

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score

import config as C
from sample import BASE_MEASURES, build

NUM = (["age", "team_ppg_prev", "team_gdpg_prev"]
       + [f"lag{k}_{c}" for k in (1, 2) for c in BASE_MEASURES])
MV = ["log_mv", "log_mv_prev"]
CAT = ["sub_position", "competition_id"]
FAMILY_OF = {m: fam for fam, by_pos in C.FAMILIES.items() for ms in by_pos.values() for m in ms}


def family_lags(family):
    if family == "Transfermarkt":
        return []
    ms = sorted({m for ms in C.FAMILIES[family].values() for m in ms})
    return [f"lag{k}_{c}" for k in (1, 2) for c in ms]


def features(use_mv, family="Transfermarkt"):
    """Transfermarkt models use the deck's inputs; every other family also
    gets the player's earlier values of its own measures."""
    return NUM + family_lags(family) + (MV if use_mv else []) + CAT


def make_model():
    return HistGradientBoostingRegressor(
        learning_rate=0.05, max_iter=1000, max_leaf_nodes=15, min_samples_leaf=30,
        l2_regularization=1.0, early_stopping=True, validation_fraction=0.15,
        n_iter_no_change=30, categorical_features="from_dtype", random_state=C.SEED)


def assign_folds(rows):
    rng = np.random.default_rng(C.SEED)
    players = rows.player_id.unique()
    fold = dict(zip(players, rng.permutation(len(players)) % C.N_FOLDS))
    return rows.player_id.map(fold).to_numpy()


def cross_fit(rows, target, feats, train_mask):
    """Out-of-fold prediction of `target` for every row; models train only on
    rows where train_mask is true and the target is observed."""
    X = rows[feats]
    y = rows[target].to_numpy()
    pred = np.full(len(rows), np.nan)
    folds = rows["fold"].to_numpy()
    for k in range(C.N_FOLDS):
        tr = train_mask & (folds != k) & ~np.isnan(y)
        te = folds == k
        m = make_model().fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    return pred


def cluster_ci(values, clusters, key, b=C.N_BOOT):
    """95% bootstrap CI of the mean, resampling players (a player can have
    more than one final season). Each table cell gets its own seed from
    `key`, so adding a measure never shifts another cell's interval."""
    rng = np.random.default_rng([C.SEED, zlib.crc32(key.encode())])
    ok = ~np.isnan(values)
    values, clusters = values[ok], clusters[ok]
    codes, uniq = pd.factorize(clusters)
    sums = np.bincount(codes, weights=values)
    cnt = np.bincount(codes)
    n = len(uniq)
    w = rng.multinomial(n, np.full(n, 1 / n), size=b)
    means = (w @ sums) / (w @ cnt)
    return np.percentile(means, [2.5, 97.5])


def summarise(df, label_cols, key):
    df = df.dropna(subset=["actual", "predicted"])
    if len(df) < 2:
        return {**label_cols, "n": len(df), "players": df.player_id.nunique(), "mean_actual": np.nan,
                "mean_predicted": np.nan, "effect": np.nan, "ci_low": np.nan, "ci_high": np.nan}
    gap = (df.actual - df.predicted).to_numpy()
    lo, hi = cluster_ci(gap, df.player_id.to_numpy(), key)
    return {**label_cols, "n": int((~np.isnan(gap)).sum()), "players": df.player_id.nunique(),
            "mean_actual": df.actual.mean(), "mean_predicted": df.predicted.mean(),
            "effect": np.nanmean(gap), "ci_low": lo, "ci_high": hi}


def measures_for(position, halves=False):
    ms = [m for fam in C.FAMILIES.values() for m in fam[position]]
    return [m for m in ms if not (halves and m in C.EVERYONE)]


def source(m):
    return FAMILY_OF[m]


def run_models(rows, use_mv, suffix="", min_half=None, extra=()):
    """Cross-fitted predictions for every position x measure. Returns long
    table of rows with actual and predicted. `extra` adds input columns to
    every model (used by national_team.py)."""
    out = []
    for pos in C.MEASURES:
        r = rows[rows.position == pos].reset_index(drop=True)
        for m in measures_for(pos, halves=bool(suffix)):
            target = m + suffix
            if target not in r or r[target].notna().sum() == 0:
                continue        # e.g. FBref has no half-season split
            feats = features(use_mv, FAMILY_OF[m]) + list(extra)
            r2 = r
            if min_half is not None:
                r2 = r[r[f"minutes{suffix}"] >= min_half].reset_index(drop=True)
            r2 = r2[r2[target].notna()].reset_index(drop=True)   # rows the source covers
            train = (r2.group == "contracted").to_numpy()
            if train.sum() < 200:
                continue
            pred = cross_fit(r2, target, feats, train)
            out.append(pd.DataFrame({
                "player_id": r2.player_id, "name": r2.name, "season": r2.season, "group": r2.group,
                "position": pos, "measure": m, "actual": r2[target], "predicted": pred,
                "prev_same_club": r2[f"prev_{m}"], "competition_id": r2.competition_id, "age": r2.age}))
    return pd.concat(out, ignore_index=True)


def effect_tables(long):
    main, placebo, cv = [], [], []
    for (pos, m), d in long.groupby(["position", "measure"], sort=False):
        lab = {"position": pos, "measure": m, "source": source(m), "label": C.LABELS[m],
               "higher_is_better": C.HIGHER_IS_BETTER[m]}
        main.append(summarise(d[d.group == "fa"], lab, f"{pos}|{m}|fa"))
        placebo.append(summarise(d[d.group == "fa_placebo"], lab, f"{pos}|{m}|fa_placebo"))
        c = d[(d.group == "contracted")].dropna(subset=["actual", "predicted"])
        base = c.dropna(subset=["prev_same_club"])
        cv.append({**lab, "n": len(c), "mean_actual_minus_predicted": (c.actual - c.predicted).mean(),
                   "mae": (c.actual - c.predicted).abs().mean(), "r2_model": r2_score(c.actual, c.predicted),
                   "r2_last_season_only": r2_score(base.actual, base.prev_same_club) if len(base) > 1 else np.nan})
    return pd.DataFrame(main), pd.DataFrame(placebo), pd.DataFrame(cv)


DID_CELLS = {
    # name: (match on league?, max age gap in years, min contracted players in the cell)
    "strict: season + league + age within 1": (True, 1, 3),
    "loose: season + age within 2, any league": (False, 2, 3),
}


def did(rows):
    """Test 3: (B - A) for each free agent minus the mean (D - C) of contracted
    players of the same position in his cell (see DID_CELLS)."""
    out = []
    for cell_name, (same_league, max_age_gap, min_controls) in DID_CELLS.items():
        on = ["season", "competition_id"] if same_league else ["season"]
        for pos in C.MEASURES:
            r = rows[rows.position == pos]
            for m in measures_for(pos):
                d = r.assign(change=r[m] - r[f"prev_{m}"]).dropna(subset=["change"])
                fa, ct = d[d.group == "fa"], d[d.group == "contracted"]
                cell = fa[["player_id", "season", "competition_id", "age", "change"]].reset_index() \
                    .merge(ct[on + ["age", "change"]], on=on, suffixes=("", "_c"))
                cell = cell[(cell.age - cell.age_c).abs() <= max_age_gap]
                g = cell.groupby("index").agg(change=("change", "first"), player_id=("player_id", "first"),
                                              control=("change_c", "mean"), n_controls=("change_c", "size"))
                g = g[g.n_controls >= min_controls]
                gap = (g.change - g.control).to_numpy()
                lo, hi = cluster_ci(gap, g.player_id.to_numpy(), f"did|{cell_name}|{pos}|{m}")
                out.append({"cell": cell_name, "position": pos, "measure": m, "source": source(m),
                            "label": C.LABELS[m],
                            "higher_is_better": C.HIGHER_IS_BETTER[m], "n_matched": len(g),
                            "n_free_agents": len(fa), "median_controls": g.n_controls.median(),
                            "fa_change": g.change.mean(), "control_change": g.control.mean(),
                            "did": gap.mean(), "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(out)


def main(quick=False):
    C.RESULTS.mkdir(exist_ok=True)
    rows, free = build()
    rows["fold"] = assign_folds(rows)
    for c in CAT:
        rows[c] = rows[c].astype("category")

    counts = rows.groupby(["group", "position"]).size().unstack().reset_index()
    counts.to_csv(C.RESULTS / "sample_counts.csv", index=False)
    rows[rows.group == "fa"].groupby("season").size().rename("free_agents") \
        .to_csv(C.RESULTS / "free_agents_by_final_season.csv")

    long = run_models(rows, C.USE_MARKET_VALUE)
    long.to_csv(C.RESULTS / "predictions_all_rows.csv.gz", index=False)
    main_t, placebo_t, cv_t = effect_tables(long)
    main_t.to_csv(C.RESULTS / "effect_main.csv", index=False)
    placebo_t.to_csv(C.RESULTS / "test2_placebo.csv", index=False)
    cv_t.to_csv(C.RESULTS / "test1_cross_validation.csv", index=False)
    did_t = did(rows)
    did_t.to_csv(C.RESULTS / "test3_did.csv", index=False)
    print("\nMAIN"); print(main_t.round(3).to_string(index=False))
    print("\nTEST 1"); print(cv_t.round(3).to_string(index=False))
    print("\nTEST 2"); print(placebo_t.round(3).to_string(index=False))
    print("\nTEST 3"); print(did_t.round(3).to_string(index=False))
    if quick:
        return

    # January split
    halves = []
    for h in ["H1", "H2"]:
        lh = run_models(rows, C.USE_MARKET_VALUE, suffix=f"_{h}", min_half=C.HALF_MIN_MINUTES)
        mt, pt, _ = effect_tables(lh)
        halves += [mt.assign(half=h, test="final season"), pt.assign(half=h, test="placebo (season before)")]
    jan = pd.concat(halves, ignore_index=True)
    jan.to_csv(C.RESULTS / "january_split.csv", index=False)
    print("\nJANUARY SPLIT"); print(jan.round(3).to_string(index=False))
    robustness(main_t)


def robustness(main_t):
    """Main effect under other sample and input choices."""
    variants = [("minutes 600", dict(min_minutes=600), True), ("minutes 1350", dict(min_minutes=1350), True),
                ("minutes 1800", dict(min_minutes=1800), True), ("no market value", {}, False),
                ("contracted = stayed or sold", dict(contracted_definition="stayed_or_sold"), True)]
    rob = [main_t.assign(variant="main (900 min, stayed, with market value)")]
    for name, kw, mv in variants:
        r, _ = build(verbose=False, **kw)
        r["fold"] = assign_folds(r)
        for c in CAT:
            r[c] = r[c].astype("category")
        mt, _, _ = effect_tables(run_models(r, mv))
        rob.append(mt.assign(variant=name))
        print(f"done: {name}")
    rob = pd.concat(rob, ignore_index=True)
    rob.to_csv(C.RESULTS / "robustness.csv", index=False)
    print("\nROBUSTNESS"); print(rob.pivot_table(index=["position", "measure"], columns="variant",
                                                 values="effect", sort=False).round(3).to_string())


if __name__ == "__main__":
    if "--robustness" in sys.argv:
        robustness(pd.read_csv(C.RESULTS / "effect_main.csv"))
    else:
        main(quick="--quick" in sys.argv)
