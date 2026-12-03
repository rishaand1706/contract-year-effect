"""League and age splits of the final-season gap (deck slides 16 and 17).

Reads a saved predictions file (results/predictions_all_rows.csv.gz, written by
analysis.py) and splits the free agents' actual-minus-predicted gap by

  league: big five (GB1, ES1, IT1, L1, FR1) against the other leagues
  age:    under 26, 26 to 29, 30 and over (age in the final season)

for the five measures on the slides: goals conceded while on the pitch
(defenders, keepers), team goal difference while on the pitch (midfielders),
goals + assists (forwards) and league minutes (all positions together).
Per-90 measures are shown per 10 games (x 10), as on the slides.

For each group it gives the mean gap, n and a 95% bootstrap interval
(players resampled, same method and seed as analysis.py); the same for the
season before (placebo), which is the dagger on the slides; and for every
pair of groups the difference in mean gap with its own interval. No model is
refitted: this only regroups predictions that already exist.

Usage:
  python splits.py                      current results (999 final seasons)
  python splits.py PRED.csv.gz OUT.csv  any other predictions file

The slides were made from the 18 November 2026 predictions (1,014 final
seasons), in a separate session whose code was not kept. This file rebuilds
them. Run on those predictions it gives back every group's gap and n, every
dagger, and the same pairs under "gaps that clear zero" on both slides (the
forwards' under 26 vs 26 to 29 gap is +1.10 here, +1.11 on the slide). The 95% intervals come from a fresh
bootstrap, so a few ends differ from the slides by 0.01 to 0.1 per 10 games
(1 to 5 minutes). Two cells sit at zero and change colour with the draw:
keepers in the big five and forwards 30 and over. To rerun on that sample:
  git show 5657b7c:results/predictions_all_rows.csv.gz > /tmp/pred_1014.csv.gz
  python splits.py /tmp/pred_1014.csv.gz ../results/splits_league_age_1014.csv
"""
import sys
import zlib
from itertools import combinations

import numpy as np
import pandas as pd

import config as C

BIG_FIVE = C.LEAGUES[:5]

# (slide row, position or None for everyone, measure, scale shown on the slide)
ROWS = [
    ("Defenders: goals conceded", "Defender", "conceded90_on", 10),
    ("Keepers: goals conceded", "Goalkeeper", "conceded90_on", 10),
    ("Midfielders: goal difference", "Midfield", "gd90_on", 10),
    ("Forwards: goals + assists", "Attack", "ga90", 10),
    ("League minutes, all positions", None, "minutes", 1),
]

SPLITS = {
    "league": (["Big five", "Other leagues"],
               lambda d: np.where(d.competition_id.isin(BIG_FIVE), "Big five", "Other leagues")),
    "age": (["Under 26", "26 to 29", "30 and over"],
            lambda d: np.select([d.age < 26, d.age < 30], ["Under 26", "26 to 29"], "30 and over")),
}


def boot_means(gap, players, key):
    """2,000 bootstrap means of `gap`, resampling players (a player can have
    more than one final season). Same resampling as analysis.cluster_ci."""
    rng = np.random.default_rng([C.SEED, zlib.crc32(key.encode())])
    codes, uniq = pd.factorize(players)
    sums = np.bincount(codes, weights=gap)
    cnt = np.bincount(codes)
    n = len(uniq)
    w = rng.multinomial(n, np.full(n, 1 / n), size=C.N_BOOT)
    return (w @ sums) / (w @ cnt)


def run(pred_path, out_path):
    d = pd.read_csv(pred_path).dropna(subset=["actual", "predicted"])
    d["gap"] = d.actual - d.predicted
    out = []
    for split, (groups, assign) in SPLITS.items():
        d["grp"] = assign(d)
        for label, pos, m, scale in ROWS:
            r = d[(d.measure == m) & ((d.position == pos) if pos else True)]
            boots = {}
            for test in ["fa", "fa_placebo"]:
                t = r[r.group == test]
                rec = {"split": split, "row": label, "position": pos or "All", "measure": m,
                       "scale": scale, "test": "final season" if test == "fa" else "placebo (season before)",
                       "all_effect": t.gap.mean() * scale, "all_n": len(t)}
                for g in groups:
                    s = t[t.grp == g]
                    b = boot_means(s.gap.to_numpy(), s.player_id.to_numpy(), f"{split}|{label}|{test}|{g}") * scale
                    boots[(test, g)] = b
                    lo, hi = np.percentile(b, [2.5, 97.5])
                    rec.update({f"{g}|effect": s.gap.mean() * scale, f"{g}|n": len(s),
                                f"{g}|ci_low": lo, f"{g}|ci_high": hi, f"{g}|clear": not (lo <= 0 <= hi)})
                for g1, g2 in combinations(groups, 2):
                    diff = boots[(test, g1)] - boots[(test, g2)]
                    lo, hi = np.percentile(diff, [2.5, 97.5])
                    rec.update({f"{g1} vs {g2}|diff": rec[f"{g1}|effect"] - rec[f"{g2}|effect"],
                                f"{g1} vs {g2}|ci_low": lo, f"{g1} vs {g2}|ci_high": hi,
                                f"{g1} vs {g2}|clear": not (lo <= 0 <= hi)})
                out.append(rec)
    res = pd.DataFrame(out)
    res.to_csv(out_path, index=False)
    return res


def show(res):
    """Print the tables the way the slides lay them out."""
    for split, (groups, _) in SPLITS.items():
        print(f"\n=== By {split} (actual minus predicted; per 10 games unless minutes)")
        fa = res[(res.split == split) & (res.test == "final season")]
        pl = res[(res.split == split) & (res.test != "final season")].set_index("row")
        for _, r in fa.iterrows():
            dec = 2 if r.measure == "ga90" else (0 if r.measure == "minutes" else 1)
            fmt = lambda x: f"{x:+.{dec}f}"
            cells = []
            for g in groups:
                dagger = "+" if pl.loc[r.row, f"{g}|clear"] else ""
                star = "*" if r[f"{g}|clear"] else ""
                cells.append(f"{g}: {fmt(r[f'{g}|effect'])}{star}{dagger} n {int(r[f'{g}|n'])} "
                             f"[{fmt(r[f'{g}|ci_low'])}, {fmt(r[f'{g}|ci_high'])}]")
            gaps = [f"{a} vs {b}: {fmt(r[f'{a} vs {b}|diff'])}" for a, b in combinations(groups, 2)
                    if r[f"{a} vs {b}|clear"]]
            print(f"{r.row} (all {fmt(r.all_effect)}, n {int(r.all_n)})")
            print("   " + " | ".join(cells))
            print("   gaps that clear zero: " + ("; ".join(gaps) or "none"))
    print("\n* = 95% interval excludes zero   + = season before (placebo) also clear")


if __name__ == "__main__":
    pred = sys.argv[1] if len(sys.argv) > 1 else C.RESULTS / "predictions_all_rows.csv.gz"
    out = sys.argv[2] if len(sys.argv) > 2 else C.RESULTS / "splits_league_age.csv"
    show(run(pred, out))
    print(f"\nwrote {out}")
