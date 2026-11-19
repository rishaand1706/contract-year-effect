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
/opt/anaconda3/bin/python extras.py        # ~30 s, needs data/ext (see Extra measures below)
/opt/anaconda3/bin/python analysis.py      # ~20 min (add --quick for main + checks only, ~2 min;
                                           #  --robustness reruns only robustness.csv, ~15 min)
/opt/anaconda3/bin/python fifa_contracts.py  # ~3 min, FIFA contract-year check
/opt/anaconda3/bin/python national_team.py   # FIFA national-squad check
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
| Free agent | Transfer dated May to September, fee exactly 0, not a loan leg, and not labelled a loan or loan return in the scraped transfer history; final season = the season before the move, 2013-14 to 2025-26 |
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

1. **Sample is 999 final seasons (885 players), not 989.** The deck's filter
   code was lost, so it was rebuilt from the deck's description. The return leg
   of a loan is now also dropped, because those moves also show a €0 fee and the
   player is "returning to his old club". That gave 1,014. A scraped transfer
   history with labelled move types (see Extra measures) then showed 15 of them
   were loan returns from loans longer than two years (e.g. Courtois, Chelsea
   2014), so those are dropped too: 416 defenders, 281 midfielders, 200
   forwards, 102 goalkeepers (deck: 415 / 272 / 197 / 105). Of the free agents
   the labelled history covers (942), every other one is a €0 permanent transfer.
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
  age within 1, at least 3 controls) matches only 8 of 102 goalkeepers and 54 of
  200 forwards; the loose one (same season, age within 2, any league) matches 96%+.
- Free agents per final season run from about 18 (2013-14) to about 160
  (2023-24), and 2025-26 has only about 30 because the snapshot is from early
  summer 2026.
- Injury window: days out between 1 July and 30 June; illness excluded. DECIDE.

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
| `fbref_mapping_check.csv`, `understat_mapping_check.csv` | Weakest name matches, for a look by hand |
| `fifa_contract_check.csv` | FIFA contract-year shares for free agents and contracted players |
| `robustness_fifa_control.csv`, `test2_placebo_fifa_control.csv` | Main effect and placebo without FIFA final-year seasons in the comparison group |
| `national_coverage.csv` | FIFA national-squad coverage and shares, free agents vs contracted |
| `robustness_national.csv`, `test2_placebo_national.csv` | Main effect and placebo on FIFA-covered rows, with and without the national-team inputs |
| `national_split.csv` | Effect and placebo split by national-squad status |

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

## Extra measures (`src/extras.py`)

Each family is modelled exactly like the deck's measures (same cross-fitting,
placebo and DiD), with the deck's inputs plus the player's earlier values of
that family's own measures.

| Family | Measures | Source and coverage |
|---|---|---|
| Selection and conduct | Matchday-squad rate, unused-sub rate, subbed-off rate, captaincy rate, conduct cards per 90 (dissent, time wasting, diving, unsporting behaviour, ...), substituted off injured per 90, non-penalty goals + assists per 90 (MID, FWD) | Transfermarkt lineups and event text already in `data/raw`; all 21 leagues, 2013-14 on (no lineups in 2012-13) |
| Injuries | Days out injured, injury spells (illness and Covid excluded) | Kaggle `xfkzujqjvx97n/football-datasets` (Transfermarkt scrape, Sept 2025), keyed on Transfermarkt player ids; ~90% of sample players are in its player list (no record = 0 days); seasons to 2024-25 |
| FBref | Tackles + interceptions, aerial duels won share, progressive carries + passes, ball recoveries, touches (DEF, MID); shot-creating actions (MID, FWD); box touches (FWD) | Kaggle `emrey3lmaz/top-5-league-football-player-stats-2017-2025`; big five, 2017-18 to 2024-25, season totals only (no January split); 99.6% of 900-minute FBref rows map to Transfermarkt, birth year agrees on 99.8% |

Downloads (each unzipped into its own folder under `data/ext/`, folder name =
`owner_slug`): `https://www.kaggle.com/api/v1/datasets/download/<owner>/<slug>`
for the two datasets above and `stefanoleone992/fifa-22-complete-player-dataset`.

Notes for reading these:
- The squad, injury and captaincy measures have no "better" direction
  (`higher_is_better` is blank); they describe what happened to the player.
- Squad rate is hard to predict (cross-validated R² about 0); for several FBref
  measures last season's value alone predicts held-out contracted players
  better than the model does (see `test1_cross_validation.csv`).
- FBref per-90 rates use FBref's own minutes. GK has no FBref measures (the
  keeper tables are not in the mirror).

## Contract dates from FIFA (`src/fifa_contracts.py`)

EA FIFA game files (FIFA 15 to 22, seasons 2014-15 to 2021-22) list each
player's contract end year. Matched to Transfermarkt by exact birth date and
name (5,224 of 5,903 sample players):
- 84% of free agents with a FIFA record (351 of 419) are listed as in their
  final contract year.
- 17.7% of contracted seasons (1,392 of 7,874) are also listed as final contract
  years, so those players renewed (or FIFA was out of date). They sit in the
  comparison group now. `robustness_fifa_control.csv` re-runs the main effect
  without them; whether renewers should become their own group is the deck's
  slide-10 question.

## National-team status from FIFA (`src/national_team.py`)

The same FIFA 15 to 22 files give `nation_position` (filled when EA had the
player in his national squad) and `international_reputation` (1 to 5). Each
edition comes out around September, so both are fixed before the season starts.
Players are matched as in `fifa_contracts.py`.
- Coverage, seasons 2014-15 to 2021-22: 421 of 516 free-agent rows and 7,923 of
  8,807 contracted rows have a FIFA record. In the national squad: 16.2% of
  free agents (68), 23.5% of contracted rows (1,862), 21.5% of placebo rows (62).
- On the FIFA-covered rows only (421 free agents: 175 DEF, 107 MID, 85 FWD,
  54 GK), the main effect is run twice: with the deck's inputs, and with the two
  national-team inputs added. `robustness_national.csv` holds both.
- `national_split.csv` splits that second run's free agents and placebo rows by
  squad status. The in-squad cells are small (9 to 28 free agents per position).
- Not used: Transfermarkt `international_caps` is a 2026 total (it counts caps
  won after the final season), and tournament line-ups exist only from 2024.

## Looked at and not used

- **Labelled transfer history as a bigger sample.** The same scrape has 1.1
  million labelled moves and would give 2,875 free agents instead of 999, but its
  €0 fee also covers unknown fees: of its €0 moves that our data also has, ours
  marks 63% as unknown and only 37% as free.
- **understat.com 2024-25 and 2025-26**: the site is offline; no mirror found.
- **Shots mirror** `mat126/shots-dataset-for-footballsoccer`: stops in 2021.
- **SofaScore ratings** `akshankrithick/sofascore-seasonwise-ratings-football-soccer`:
  top ~400 players per league-season only, so most of the sample is missing.
- **Running distance / sprints, pressures, keeper post-shot xG**: no free
  source found covering these leagues and seasons.

## Not done yet

- Hand-check of the loan filter: mostly superseded by the labelled transfer
  history; the sheet is still there for a manual look.
- Understat 2024-25 and 2025-26, if the site comes back.
