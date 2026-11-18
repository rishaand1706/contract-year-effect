# Contract-year effect: analysis pipeline (BU3109)

Code for the method on the mid-sem deck (slides 5 to 8). It covers the sample, the
gradient-boosting counterfactual, the three model checks, the January split
and the robustness runs. It writes numbers only; reading them is the group's job
(course AI policy).

## Run

```
cd src
/opt/anaconda3/bin/python build_panel.py   # ~10 s, needs data/raw
/opt/anaconda3/bin/python understat.py     # ~10 s, needs data/ext (see Understat below)
/opt/anaconda3/bin/python analysis.py      # ~6 min (add --quick for main + checks only)
/opt/anaconda3/bin/python handcheck.py     # 50 free agents to check by hand
```

Data: Kaggle `davidcariboo/player-scores` **version 679** (5 Sep 2026), the
snapshot behind the mid-sem numbers (same 50,149 players, 1,894,350
appearances, 175,165 transfers). To re-download:
`curl -L -o ps.zip "https://www.kaggle.com/api/v1/datasets/download/davidcariboo/player-scores?datasetVersionNumber=679"`
and unzip it into `data/raw/`. Needs pandas, scikit-learn 1.8, pyarrow.

## Definitions as coded

| Thing | Rule |
|---|---|
| Leagues | 21 European leagues with August-to-May seasons (14 covered since 2012-13, 7 from 2024-25 only). Calendar-year leagues are left out. |
| Free agent | Transfer dated May to September, fee exactly 0, not a loan leg; final season = the season before the move, 2013-14 to 2025-26 |
| Loan filter | Drops the move out (player goes back to the old club within 2 years) **and** the move back (player returns to a club he left within 2 years) |
| Minutes rule | 900+ league minutes for the same club in the final season and the one before |
| Contracted player | Same 900-minute rule, still at the club the next season (appears or is named in a squad) and no summer move out |
| Placebo row | A free agent's season before his final one, under the same rule as contracted rows |
| On-pitch goals | Rebuilt from substitution events, red cards and goal minutes |
| Clean sheet | 60+ minutes played and nothing conceded while on the pitch |
| January split | H1 = league games before 1 January, H2 = from 1 January; a half needs 450+ minutes |
| Model inputs | Age, sub-position, league, minutes and all measures for the two earlier seasons, team points and goal difference per game the season before, market value at 1 August this season and last |
| Predictions | Cross-fitted: players split into 5 folds; each row is predicted by a model that never saw that player |
| Error bars | 95% bootstrap, 2,000 resamples of players (a player can have two final seasons), seeded per table cell. They leave out model-fitting uncertainty, and an edge close to zero can cross it under a different seed. |

## Changes from the mid-sem deck

1. **Sample is 1,014 final seasons (897 players), not 989.** The deck's filter
   code was lost, so it was rebuilt from the deck's description. The return leg
   of a loan is now also dropped, because those moves also show a €0 fee and the
   player is "returning to his old club". Position split: 421 defenders, 284
   midfielders, 202 forwards, 107 goalkeepers (deck: 415 / 272 / 197 / 105).
   Summer free moves: 23,873 (deck: 23,889).
2. Starters are identified from substitution events, not lineups, because
   lineups are empty for 2012-13.

## Checks on the data build

- Starter flag agrees with lineups on 100% of 1.49 million appearances (2013-14 on).
- Rebuilt on-pitch time is within 3 minutes of recorded minutes in 99.98% of appearances.
- Full-game starters' goals conceded match the final score in 99.94% of games.
- Goal events match final scores in 99.2% to 100% of league games, every season.

## Choices still open (marked DECIDE in `src/config.py`)

- Contracted = "stayed" (default) or "stayed or sold for a fee" (run as a robustness variant).
- Clean-sheet minimum minutes (60), January-half minimum minutes (450).
- Market value as an input: Transfermarkt values can drop when a contract is
  running down, which would lower a free agent's prediction. A run without it is
  in `robustness.csv`.
- DiD cell: two versions are reported. The strict one (same season, league,
  age within 1, at least 3 controls) matches only 8 of 107 goalkeepers and 55 of
  202 forwards; the loose one (same season, age within 2, any league) matches 97%+.
- Free agents per final season run from 18 (2013-14) to 162 (2023-24), and
  2025-26 has only 31 because the snapshot is from early summer 2026.

## Results files (`results/`)

| File | Contents |
|---|---|
| `effect_main.csv` | Final-year effect (actual − predicted) per position and measure |
| `test1_cross_validation.csv` | Test 1: held-out contracted players; mean gap, MAE, R² vs last-season-only R² |
| `test2_placebo.csv` | Test 2: same model on the season before the final one |
| `test3_did.csv` | Test 3: difference-in-differences, strict and loose cells |
| `january_split.csv` | Effect and placebo for each half of the season |
| `robustness.csv` | Main effect at 600 / 1,350 / 1,800 minutes, without market value, and with sold players as contracted |
| `predictions_all_rows.csv.gz` | Every row's actual and predicted value |
| `loan_filter_handcheck.csv` | 50 random free agents with Transfermarkt links, columns to fill in |
| `sample_counts.csv`, `free_agents_by_final_season.csv` | Sample sizes |

## Understat extras (`src/understat.py`)

understat.com has been offline since early November 2026, so the source is
the Kaggle mirror `codytipton/player-stats-per-game-understat` (scraped
September 2024). It has every match of the six Understat leagues from 2014-15 to
2023-24, with each player's line per match and every shot with its minute.
Download it into `data/ext/codytipton_player-stats-per-game-understat/` with
`curl -L -o u.zip https://www.kaggle.com/api/v1/datasets/download/codytipton/player-stats-per-game-understat`,
then run `python understat.py` after `build_panel.py` and before `analysis.py`.

| Position | Extra measures |
|---|---|
| Defenders | xG conceded per 90 while on the pitch, xGBuildup per 90 |
| Midfielders | xA, key passes, xGChain per 90 |
| Forwards | Non-penalty xG, shots per 90 |
| Goalkeepers | Save rate (shots on target), xG faced minus goals let in per 90 |

- **Coverage:** 314 free-agent final seasons (128 DEF, 81 MID, 69 FWD, 36 GK),
  final seasons 2014-15 to 2023-24. Seasons 2024-25 and 2025-26 have no
  match-level source until Understat returns. A season counts only if Understat
  covers 80%+ of its minutes.
- **Mapping:** Understat teams, matches and players are mapped to Transfermarkt
  by shared games, scores and minutes plus name similarity. 99.98% of 20,617
  matches and 9,712 of 9,927 players (99.83% of player-match rows) map. Goals
  agree in 99.97% of mapped appearances. The 60 weakest name matches are in
  `results/understat_mapping_check.csv`; most are nicknames (Cote, Bono, Papu Gómez).
- **On-pitch xG:** opponent shots (own goals excluded) between the player's
  on and off minutes. For full-game players it equals the team's xG against in
  99.99% of 307,000 appearances.
- Understat models get the player's earlier Understat numbers as extra inputs;
  the Transfermarkt models keep the deck's inputs unchanged.

## Not done yet

- Hand-check of the loan filter (sheet is ready).
- Understat 2024-25 and 2025-26, if the site comes back.
