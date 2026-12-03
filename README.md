# Playing for a Contract

**Do footballers play better in the last season of their contract?**

This repo holds everything for the BU3109 *Sports Data and Decision Making* group project (Plaksha University, instructor Divyanshu Jain): the code, every results table, the final presentation and its script.

| | |
|---|---|
| Group | Rishaan Damani, Migul Shyamalen, Dhruv Pande, Daksh Bathla |
| Sample | 999 free-agent final seasons (885 players), 21 European leagues, final seasons 2013-14 to 2025-26 |
| Compared with | 12,959 seasons of contracted players |
| Final paper | 2,000 to 3,000 words, due **12 December 2026** |

> **Numbers only.** The code and this README report what was measured and computed. Saying what the numbers mean (which of the four stories they support, and why) is the group's job, under the course's AI policy. AI was used for coding and for tidying text; the group adds an AI-use disclosure to what it submits.

---

## Contents

1. [The project in one minute](#1-the-project-in-one-minute)
2. [What's in this repo](#2-whats-in-this-repo)
3. [I want to...](#3-i-want-to)
4. [How the study works, step by step](#4-how-the-study-works-step-by-step)
5. [The results files and how to read them](#5-the-results-files-and-how-to-read-them)
6. [Run it yourself](#6-run-it-yourself)
7. [Settings you can change](#7-settings-you-can-change)
8. [The presentation folder](#8-the-presentation-folder)
9. [Checks on the data build](#9-checks-on-the-data-build)
10. [Limits, open items and things not used](#10-limits-open-items-and-things-not-used)
11. [What changed since the mid-semester deck](#11-what-changed-since-the-mid-semester-deck)
12. [Glossary](#12-glossary)
13. [Sources and references](#13-sources-and-references)

---

## 1. The project in one minute

**The question.** Does a player's output per game rise in his final season, compared with the season before and with similar players still under contract?

**Why it matters.** Every summer, clubs decide what to do with each expiring contract: renew the player, sell him, or let him leave for free. Since the Bosman ruling (1995), free moves are common. Contracts have a fixed end date and every match is recorded, so a change near the end can be measured.

**The idea in plain words.** For every player whose contract ran out, we build a forecast of how his final season *would* have gone if his contract were not ending. The forecast is learned from thousands of similar players who still had time left on their contracts. Then we compare what really happened with that forecast:

```
final-year effect = what actually happened − what the forecast said
```

Averaged over hundreds of players, a gap that is clearly above or below zero means the final season looked different from a normal season.

**The catch: January.** From 1 January, a player whose contract ends in June can sign a pre-contract with his next club, with half a season still to play. Signing dates are not in the data, so every final season is also split into August to December and January to May.

**Four stories the final year could follow** (from the deck, slide 5). Each one predicts a different pattern:

| Story | Output per game | League minutes | Once his next move is agreed |
|---|---|---|---|
| He plays for his next contract | Rises more than contracted players' | Hold | Not stated |
| He eases off because he is leaving | Falls | Stay the same | Output falls most |
| The club freezes him out | Holds | Fall | Not stated |
| He is simply getting older | Falls, but no faster than contracted players his age | Not stated | Not stated |

**Course links:** moral hazard (week 7) and labour market institutions (week 13).

---

## 2. What's in this repo

```
contract-year/
├── README.md                 this file
├── CONTEXT_FOR_CLAUDE.md     the whole project on one page, with every number,
│                             to paste into an AI chat (section 0 has the AI-policy rules)
├── src/                      the analysis code (Python)
│   ├── config.py             every setting that changes the numbers
│   ├── build_panel.py        player-season table from Transfermarkt
│   ├── sample.py             picks free agents, placebo rows and contracted players
│   ├── understat.py          xG measures from Understat
│   ├── extras.py             selection and conduct, injuries, FBref measures
│   ├── analysis.py           the model, the three checks, January split, robustness
│   ├── fifa_contracts.py     contract end years from EA FIFA files (a check on the sample)
│   ├── national_team.py      national-squad status from EA FIFA files (an extra control)
│   ├── splits.py             league and age splits (deck slides 16 and 17)
│   └── handcheck.py          50 random free agents to check by hand
├── results/                  every output table (CSV) and the run logs
├── presentation/             final deck, speaker script and the code that built them
└── data/                     NOT in git (about 2 GB): raw/, ext/, processed/
```

The `data/` folder is left out on purpose because it is large. Section 6 shows how to download it again.

---

## 3. I want to...

| I want to... | Go to |
|---|---|
| See the main numbers | [Section 5.3](#53-main-numbers-at-a-glance), or `results/effect_main.csv` |
| Present the deck | `presentation/Playing for a Contract Final Presentation (19 slides, updated notes).pptx` (see [section 8](#8-the-presentation-folder)) |
| Print the speaker script | `presentation/Playing_for_a_Contract_Script.pdf` |
| Understand a word (xG, placebo, DiD...) | [Glossary](#12-glossary) |
| Ask an AI about the project | Paste `CONTEXT_FOR_CLAUDE.md` into the chat first |
| Change a setting and re-run | [Section 7](#7-settings-you-can-change), then [section 6](#6-run-it-yourself) |
| Check the sample is the latest one | `results/sample_counts.csv`: the free-agent row should add up to **999** (1,014 means old results) |

---

## 4. How the study works, step by step

### 4.1 Data sources

All free, all from Kaggle.

| Source | What it gives | Coverage |
|---|---|---|
| Transfermarkt, `davidcariboo/player-scores`, **version 679** (5 Sep 2026) | Every league appearance, lineup, substitution, goal and card; transfers; market values | 50,149 players, 1,894,350 appearances, 175,165 transfers |
| Understat mirror, `codytipton/player-stats-per-game-understat` | Per-match xG, xA, key passes, xGChain, xGBuildup, every shot with its minute | Six leagues, 2014-15 to 2023-24 |
| FBref mirror, `emrey3lmaz/top-5-league-football-player-stats-2017-2025` | Tackles + interceptions, aerials, progressive actions, recoveries, touches, shot-creating actions | Big five, 2017-18 to 2024-25, season totals only |
| Transfermarkt scrape, `xfkzujqjvx97n/football-datasets` (Sept 2025) | Labelled transfer types (to catch loans) and injury histories | Seasons to 2024-25 |
| EA FIFA, `stefanoleone992/fifa-22-complete-player-dataset` | Contract end years, national-squad status, international reputation | FIFA 15 to 22 (seasons 2014-15 to 2021-22) |

understat.com itself has been offline since early November 2026, so the mirror is used.

### 4.2 Finding final seasons

Transfermarkt's contract end dates are a July 2026 snapshot (only 51 of 3,628 regulars show a 2025-26 final year), so they cannot tell us who was in his final year in, say, 2017. Instead, **the move itself tells us**: a permanent summer move with a fee of exactly €0 means the contract had run out.

The funnel:

| Step | Count |
|---|---|
| All transfers in the data | 175,165 |
| Summer (May to September) moves with a €0 fee, loans removed | 23,360 |
| ...where the player had 900+ league minutes for the same club in both the final season and the season before | **999 final seasons (885 players)** |

- **Loans are removed** because a loan also shows a €0 fee. A move is dropped if the player goes back to the old club within two years (the move out), if he returns to a club he left within two years (the move back), or if the labelled transfer history calls it a loan or a loan return.
- **A player can have two final seasons** (two contracts that ran out), which is why 999 seasons come from 885 players.
- **Leagues:** 21 European leagues with August-to-May seasons. 14 are covered since 2012-13 (the big five plus Portugal, Netherlands, Belgium, Turkey, Russia, Ukraine, Greece, Scotland, Denmark); 7 only from 2024-25 (Austria, Switzerland, Poland, Romania, Serbia, Czechia, Croatia). Calendar-year leagues are left out.
- **Check on the €0 rule:** EA's FIFA files list **83.8%** of our free agents (351 of 419 with a FIFA record) as in a final contract year, against **17.7%** of contracted players (1,392 of 7,874).

Free agents per final season:

| 13-14 | 14-15 | 15-16 | 16-17 | 17-18 | 18-19 | 19-20 | 20-21 | 21-22 | 22-23 | 23-24 | 24-25 | 25-26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | 28 | 32 | 37 | 51 | 44 | 63 | 105 | 156 | 124 | 161 | 152 | 30 |

2025-26 is small because the data snapshot is from early summer 2026.

### 4.3 Who is compared with whom

Three kinds of rows. The words matter: the project says **free agents** and **contracted players**.

| Row type | What it is | DEF | MID | FWD | GK | Total |
|---|---|---|---|---|---|---|
| **Free-agent final season** | The season before a €0 summer move | 416 | 281 | 200 | 102 | **999** |
| **Placebo row** | The same free agent's season *before* his final one, when his contract was not ending yet | 237 | 151 | 98 | 48 | 534 |
| **Contracted player** | 900+ minutes for the same club this season and last, still at the club next season, no summer move out | 5,281 | 4,056 | 2,509 | 1,113 | **12,959** |

### 4.4 What "better" means for each position

Everything is **per 90 minutes played** ("per game"). The deck shows most numbers per 10 full games, which is the per-90 number times ten. "On the pitch" means only goals scored or conceded **while that player was on**.

**Main measures (Transfermarkt, all 999 free agents):**

| Position | Measures |
|---|---|
| Defenders | Goals conceded per 90 on the pitch (lower is better), clean-sheet rate |
| Midfielders | Goals + assists per 90, goal difference per 90 on the pitch |
| Forwards | Goals + assists per 90 |
| Keepers | Goals conceded per 90 on the pitch (lower is better), clean-sheet rate |
| Everyone | League minutes, league starts, cards per 90 |

That is **19 main measures**. A clean sheet needs 60+ minutes played and nothing conceded while on.

**Extra families (smaller samples):**

| Family | Measures | Coverage |
|---|---|---|
| Understat | DEF: xG conceded on the pitch, xGBuildup. MID: xA, key passes, xGChain. FWD: non-penalty xG, shots. GK: save rate, xG faced minus goals let in | 312 of 999 (127 DEF, 81 MID, 69 FWD, 35 GK); a season counts only if Understat covers 80%+ of its minutes |
| FBref | Tackles + interceptions, aerial win share, progressive carries + passes, recoveries, touches (DEF, MID); shot-creating actions (MID, FWD); touches in the box (FWD). No keeper measures | Big five, 2017-18 to 2024-25. FBref per-90 rates use FBref's own minutes |
| Selection and conduct | Share of team games in the matchday squad, unused-sub share, subbed-off share of starts, captaincy share, conduct cards per 90 (dissent, time wasting, diving...), subbed off injured per 90, non-penalty goals + assists (MID, FWD) | All 21 leagues, 2013-14 on |
| Injuries | Days out injured, injury spells (1 July to 30 June; illness and Covid excluded) | Seasons to 2024-25; about 90% of sample players are in the scrape, and no record counts as 0 days |

All together: **76 measures**. Squad, captaincy and injury measures have no "better" direction: they describe what happened.

### 4.5 The model (the "forecaster")

**In plain words.** A model studies contracted players and learns how a player's numbers usually change from one season to the next, given his age, position, league, recent seasons, team and market value. It then forecasts each free agent's final season as if his contract were not ending. The gap between the real season and the forecast is the final-year effect.

**Why a forecast and not just "this season minus last season"?** Free agents tend to be older and on the way down. A simple before/after would mix the final-year effect with normal ageing. The model already knows how players of that age and form usually change, so the gap is what is left **beyond** that.

**The details:**

| Part | What is done |
|---|---|
| Algorithm | scikit-learn `HistGradientBoostingRegressor`: many small decision trees, each one correcting the mistakes of the ones before. Learning rate 0.05, up to 1,000 trees with early stopping, 15 leaves per tree, at least 30 rows per leaf, L2 = 1.0 |
| One model per... | position and measure |
| Trained on | contracted players only |
| Inputs | Only things known **before** the season being predicted: age, sub-position, league, minutes and all measures for the two earlier seasons, team points and goal difference per game the season before, market value on 1 August this season and last. Understat, FBref, injury and selection models also get the player's earlier values of their own family's measures |
| Cross-fitting | Players are split into 5 groups. Each row is predicted by a model trained on the other 4 groups, so **no player is ever predicted by a model that saw him** |
| Error bars | 95% bootstrap: resample players (not seasons, since one player can have two final seasons) 2,000 times, recompute the average each time, keep the middle 95%. Seeded per table cell (seed 20261212) |
| "Clear difference" | The 95% interval does not include zero |

One caveat on error bars: they leave out the model's own fitting noise, so an interval edge very close to zero can move under a different random seed (this happened once, for forwards' goals + assists).

### 4.6 The three checks on the model

Set at mid-semester to test whether the forecaster can be trusted.

**Test 1: Is it accurate on players it has never seen? (cross-validation)**
Hide one in five contracted players, train on the rest, predict the hidden ones, repeat five times. It passes if actual minus predicted averages close to zero. We also compare it with the lazy guess "same as last season" using R² (the share of season-to-season ups and downs a guess gets right).
→ Average miss within ±0.003 per 90 and ±9 minutes. Beats "same as last season" on **19 of 19** main measures (e.g. defenders' goals conceded: R² 0.38 against 0.04).

**Test 2: Does it find a gap that isn't there? (placebo)**
Run the same comparison on the free agents' season *before* the final one, when their contract was not ending. There should be no gap.
→ **0 of 19** main measures show a clear gap in the season before (**11 of 19** do in the final season). Across all 76 measures, 2 do, where chance alone would give about 4.

**Test 3: Does a simpler method agree? (difference-in-differences)**
No model this time: take each free agent's change from the season before to the final season, and subtract the change of matched contracted players over the same two seasons. Two ways of matching:
- *Strict:* same season, same league, age within 1, at least 3 matches. Matches only 8 of 102 keepers and 54 of 200 forwards.
- *Loose:* same season, age within 2, any league. Matches 96%+.

→ For the 11 measures with a clear model gap, DiD points the same way **11 of 11** times in both versions. Its intervals are wider and clear zero in at most 6 of 11.

### 4.7 Extra analyses

| Analysis | What it does | Output |
|---|---|---|
| January split | Effect and placebo for each half of the season. A half counts if he played 450+ league minutes in it | `january_split.csv` |
| Robustness | Re-runs the main effect with minute floors of 600, 1,350 and 1,800; without market value; and with players sold for a fee counted as contracted | `robustness.csv` |
| FIFA contract check | Re-runs without the 1,392 contracted seasons FIFA lists as a final contract year (likely renewers) | `fifa_contract_check.csv`, `robustness_fifa_control.csv`, `test2_placebo_fifa_control.csv` |
| National team | Adds FIFA national-squad status and international reputation (1 to 5) as model inputs, on the rows FIFA covers, and splits by squad status | `national_coverage.csv`, `robustness_national.csv`, `test2_placebo_national.csv`, `national_split.csv` |
| By league and by age | Big five vs other leagues; under 26, 26 to 29, 30 and over. Regroups the saved predictions (no refitting) for the five measures on the slides, with each group's placebo and the difference between every pair of groups | `splits_league_age.csv` (999), `splits_league_age_1014.csv` (the slides' sample) |

**Note on the league and age splits:** the slides (16 and 17) were made in a separate session on the **18 November sample of 1,014 final seasons**, before the labelled transfer history removed 15 more loan returns, and that session's code was not kept. `src/splits.py` rebuilds them. Run on the 18 November predictions (commit `5657b7c`) it gives back every group's gap and n, every †, and the same pairs under "gaps that clear zero" on both slides. The 95% intervals come from a fresh bootstrap, so some ends differ from the slides by 0.01 to 0.1 per 10 games, or 1 to 5 minutes. Two cells sit right at zero and change between clear and not clear with the random draw: keepers in the big five (slide 0.0 to +2.5, rebuild +0.1 to +2.5) and forwards aged 30 and over (slide −0.99 to +0.01, rebuild −1.00 to −0.06). The forwards' "under 26 vs 26 to 29" gap is +1.11 on the slide and +1.10 in the rebuild. `results/splits_league_age.csv` has the same splits on the current 999 seasons.

---

## 5. The results files and how to read them

### 5.1 What each file holds

| File | Contents |
|---|---|
| `effect_main.csv` | **The main result:** final-year effect per position and measure |
| `test1_cross_validation.csv` | Test 1 on held-out contracted players: mean gap, MAE, R² of the model, R² of "same as last season" |
| `test2_placebo.csv` | Test 2: the same model on the season before the final one |
| `test3_did.csv` | Test 3: difference-in-differences, strict and loose cells |
| `january_split.csv` | Effect and placebo for each half of the season |
| `robustness.csv` | Main effect under other minute floors, without market value, and with sold players as contracted |
| `fifa_contract_check.csv` | Share of each group FIFA lists as in a final contract year |
| `robustness_fifa_control.csv`, `test2_placebo_fifa_control.csv` | Main effect and placebo without likely renewers |
| `national_coverage.csv` | FIFA national-squad coverage and shares |
| `robustness_national.csv`, `test2_placebo_national.csv` | Main effect and placebo on FIFA-covered rows, with and without national-team inputs |
| `national_split.csv` | Effect and placebo split by national-squad status |
| `splits_league_age.csv` | League and age splits on the 999 final seasons: each group's gap, n and interval, its placebo, and every pair's difference |
| `splits_league_age_1014.csv` | The same on the 18 November sample of 1,014, which the slides use |
| `predictions_all_rows.csv.gz` | Every row's actual and predicted value, per measure (keyed by `player_id` and `season`) |
| `sample_counts.csv`, `free_agents_by_final_season.csv` | Sample sizes |
| `loan_filter_handcheck.csv` | 50 random free agents with Transfermarkt links, to check by hand |
| `understat_mapping_check.csv`, `fbref_mapping_check.csv` | The weakest name matches, for a look by hand |
| `run*.log` | Logs of the runs that produced these files |

### 5.2 How to read a row of `effect_main.csv`

| Column | Meaning |
|---|---|
| `position` | Defender, Midfield, Attack (forwards), Goalkeeper |
| `measure`, `label` | Short code and plain-English name of the measure |
| `source` | Family: Transfermarkt, Understat, FBref, selection and conduct, injuries |
| `higher_is_better` | True, False, or blank (no better direction) |
| `n`, `players` | Final seasons and distinct players in that cell |
| `mean_actual`, `mean_predicted` | Average real value and average forecast |
| `effect` | `mean_actual − mean_predicted` |
| `ci_low`, `ci_high` | 95% bootstrap interval for the effect. If both are on the same side of zero, it is a **clear difference** |

**Sign guide.** Effect is always actual minus predicted. For a "lower is better" measure such as goals conceded, a **positive** effect means **more** conceded than forecast. For minutes and starts, a negative effect means fewer than forecast.

### 5.3 Main numbers at a glance

The 19 main measures, all 999 final seasons, per 90 minutes (minutes and starts per season). ✱ = clear difference (95% interval excludes zero). Reading them is the group's job.

| Pos | Measure | Better is | n | Actual | Predicted | Effect [95% interval] | |
|---|---|---|---|---|---|---|---|
| DEF | Goals conceded per 90 on the pitch | lower | 416 | 1.40 | 1.30 | +0.104 [+0.074, +0.133] | ✱ |
| DEF | Clean-sheet rate | higher | 416 | 0.276 | 0.304 | −0.028 [−0.039, −0.017] | ✱ |
| DEF | League minutes | | 416 | 1981 | 2060 | −78.8 [−129, −27.0] | ✱ |
| DEF | League starts | | 416 | 22.4 | 23.2 | −0.79 [−1.39, −0.17] | ✱ |
| DEF | Cards per 90 | lower | 416 | 0.209 | 0.211 | −0.002 [−0.014, +0.010] | |
| MID | Goals + assists per 90 | higher | 281 | 0.215 | 0.219 | −0.003 [−0.019, +0.014] | |
| MID | Goal difference per 90 on the pitch | higher | 281 | −0.166 | +0.026 | −0.191 [−0.251, −0.134] | ✱ |
| MID | League minutes | | 281 | 1865 | 1987 | −121 [−183, −60.9] | ✱ |
| MID | League starts | | 281 | 21.3 | 22.7 | −1.33 [−2.03, −0.64] | ✱ |
| MID | Cards per 90 | lower | 281 | 0.237 | 0.238 | −0.001 [−0.014, +0.012] | |
| FWD | Goals + assists per 90 | higher | 200 | 0.464 | 0.493 | −0.029 [−0.054, −0.002] | ✱ |
| FWD | League minutes | | 200 | 1848 | 1891 | −42.7 [−119, +33.6] | |
| FWD | League starts | | 200 | 20.8 | 21.5 | −0.65 [−1.62, +0.28] | |
| FWD | Cards per 90 | lower | 200 | 0.181 | 0.172 | +0.009 [−0.004, +0.022] | |
| GK | Goals conceded per 90 on the pitch | lower | 102 | 1.46 | 1.35 | +0.110 [+0.056, +0.167] | ✱ |
| GK | Clean-sheet rate | higher | 102 | 0.251 | 0.281 | −0.031 [−0.051, −0.012] | ✱ |
| GK | League minutes | | 102 | 2265 | 2368 | −103 [−222, +14.3] | |
| GK | League starts | | 102 | 25.2 | 26.6 | −1.38 [−2.65, −0.06] | ✱ |
| GK | Cards per 90 | lower | 102 | 0.068 | 0.059 | +0.008 [−0.003, +0.019] | |

Across all 76 measures: **21** clear in the final season, **2** clear in the season before. The rest (extra families, placebo, DiD, January split, robustness) are in the CSV files above, and every one of them is also written out in `CONTEXT_FOR_CLAUDE.md`, section 6.

No correction has been made for running many measures at once.

---

## 6. Run it yourself

### 6.1 What you need

- Python 3 with `pandas`, `scikit-learn` **1.8** and `pyarrow` (Rishaan's runs used `/opt/anaconda3/bin/python`).
- About 2 GB of disk for the data.
- No Kaggle login is needed for the downloads below.

### 6.2 Download the data

Each dataset is unzipped into its own folder. The folder names must match exactly.

```bash
cd contract-year
mkdir -p data/raw data/ext

# Transfermarkt, version 679 (the version behind every number here) -> data/raw/
curl -L -o ps.zip "https://www.kaggle.com/api/v1/datasets/download/davidcariboo/player-scores?datasetVersionNumber=679"
unzip ps.zip -d data/raw && rm ps.zip

# The other four -> data/ext/<owner>_<slug>/
for ds in codytipton/player-stats-per-game-understat \
          emrey3lmaz/top-5-league-football-player-stats-2017-2025 \
          xfkzujqjvx97n/football-datasets \
          stefanoleone992/fifa-22-complete-player-dataset; do
  name=$(echo "$ds" | tr '/' '_')
  curl -L -o tmp.zip "https://www.kaggle.com/api/v1/datasets/download/$ds"
  unzip tmp.zip -d "data/ext/$name" && rm tmp.zip
done
```

### 6.3 Run the pipeline, in this order

```bash
cd src
python build_panel.py        # ~10 s   player-season table from Transfermarkt
python understat.py          # ~10 s   Understat mapping and xG measures
python extras.py             # ~30 s   selection/conduct, injuries, FBref
python analysis.py           # ~20 min model, tests 1-3, January split, robustness
python fifa_contracts.py     # ~3 min  FIFA contract-year check
python national_team.py      # ~3 min  national-team check
python splits.py             # ~5 s    league and age splits (after analysis.py)
python handcheck.py          # optional: 50 free agents to check by hand
```

Shortcuts for `analysis.py`:
- `python analysis.py --quick`: main effect and the three checks only (~2 min).
- `python analysis.py --robustness`: only re-runs `robustness.csv` (~15 min).

Everything is written to `results/`. Intermediate tables go to `data/processed/`.

**Tip:** if you send the output to a log file, Python buffers it, so a log with no "done:" line yet does not mean the run died.

**Reproducibility:** the same data version, settings and seed give the same numbers. Bootstrap seeds are set per table cell.

---

## 7. Settings you can change

Every choice that changes the numbers lives in [`src/config.py`](src/config.py). Choices the mid-semester deck did not fix are marked **DECIDE** there; the defaults are:

| Setting | Default | Other option |
|---|---|---|
| `CONTRACTED_DEFINITION` | `"stayed"` (still at the club next season) | `"stayed_or_sold"` also counts players sold for a fee (run as a robustness version) |
| `CLEAN_SHEET_MIN_MINUTES` | 60 | |
| `HALF_MIN_MINUTES` (January split) | 450 | |
| `USE_MARKET_VALUE` | `True` | `False`. Transfermarkt values can drop while a contract runs down, which would lower a free agent's forecast; a run without it is in `robustness.csv` |
| DiD matching cell | both reported | strict or loose |
| Injury window | 1 July to 30 June, illness excluded | |

Fixed settings in the same file: `MIN_MINUTES = 900`, `SUMMER_MONTHS = May to September`, `LOAN_WINDOW_DAYS = 730`, `N_FOLDS = 5`, `N_BOOT = 2000`, `SEED = 20261212`, and the league list.

---

## 8. The presentation folder

### 8.1 Which deck is which

| File | What it is |
|---|---|
| `Playing for a Contract Final Presentation (19 slides, updated notes).pptx` | **Latest version.** 19 slides (the big-five-vs-other-leagues slide is removed). Speaker notes were edited by hand on 3 December on slides 3 and 5 (shortened) and 10 to 15 (replaced with a new script); the other slides keep the generated script |
| `Playing for a Contract Final Presentation (script).pptx` | 20-slide version with the full four-speaker script in the notes, generated from `script.json` |
| `Playing_for_a_Contract_Script.pdf` / `.html` | The four-speaker script for printing (20-slide version) |

Each slide's notes start with a bold line naming the speaker, the time on that slide and a running clock, then the spoken script, then an *"If asked:"* paragraph with backup facts for questions.

**Speakers (20-slide version, about 14:25 in total at 135 words a minute):** Rishaan slides 1 to 5, Migul 6 to 10, Dhruv 11 to 15, Daksh 16 to 20. In the 19-slide version Daksh has slides 16 to 19.

**Heads-up on the 19-slide version:** the new notes on slides 10 to 15 are longer than the generated script, so the timings in those slides' bold lines are out of date, and the handover lines ("Over to Dhruv." on slide 10, "Over to Daksh." on slide 15) are no longer in the notes.

### 8.2 The deck, slide by slide (20-slide version)

| # | Slide | What it shows |
|---|---|---|
| 1 | Cover | Title, question, group |
| 2 | Why this question matters | Clubs' renew/sell/release decision; what a rise, fall or no difference would mean |
| 3 | What earlier studies found | Krautmann and Donley (2009), Frick (2011), Butler, Farnell and Simmons (2024); how this study differs |
| 4 | Our question | The question and the January catch |
| 5 | Four ways the final year could go | The four stories |
| 6 | From 175,000 transfers to 999 final seasons | The sample funnel and the FIFA check |
| 7 | What "better" means for each position | The measures |
| 8 | How we measure the final-year effect | Learn, predict, compare |
| 9 | The three checks | Cross-validation, placebo, DiD |
| 10 | Result 1: goals while he is on the pitch | DEF and GK goals conceded, MID goal difference |
| 11 | Result 2: his own goals and assists | MID and FWD goals + assists, xA, npxG, cards |
| 12 | Result 3: how much he plays | Minutes and starts |
| 13 | Result 4: every measure we ran | 21 of 76 clear in the final season, 2 of 76 in the season before |
| 14 | Result 5: each half of the season | January split |
| 15 | Result 6: other choices | Robustness across 7 versions |
| 16 | Result 7: big five against the other leagues | League split (1,014-season sample; `src/splits.py`) |
| 17 | Result 8: by age | Age split (1,014-season sample; `src/splits.py`) |
| 18 | The four stories next to our numbers | Each story's predictions beside the results, **with no verdict** |
| 19 | What the data cannot tell us | Limits |
| 20 | Thank you | Headline counts |

### 8.3 How the presentation files were built

| File | What it does | Run |
|---|---|---|
| `build_final_deck.py` | Builds the slides (HTML for the slide tool) and `script.json` straight from `results/*.csv`, so no number is typed by hand | `python build_final_deck.py <out_dir>` (needs pandas) |
| `script.json` | The four-speaker script: speaker, spoken text, "If asked" text, words, seconds, running clock for every slide | written by `build_final_deck.py` |
| `add_notes_to_pptx.py` | Puts the script from `script.json` into the speaker notes of a PowerPoint export | `python add_notes_to_pptx.py <export.pptx> script.json <out.pptx>` |
| `build_script_pdf.py` | Makes the printable script (HTML + PDF) | `python build_script_pdf.py script.json <out.pdf>` (needs Google Chrome) |
| `added_slides/` | The by-league and by-age slides, kept exactly as published (built on the 1,014-season sample) | |

**Careful:** the hand-edited notes on slides 3, 5 and 10 to 15 of the 19-slide deck are **not** in `script.json`. Running `add_notes_to_pptx.py` on that deck would overwrite them with the old script (and `script.json` still has 20 slides, so the rows would no longer line up).

---

## 9. Checks on the data build

| Check | Result |
|---|---|
| Starter flag (from substitution events) vs lineups | Agree on 100% of 1.49 million appearances (2013-14 on) |
| Rebuilt on-pitch time vs recorded minutes | Within 3 minutes in 99.98% of appearances |
| Full-game starters' goals conceded vs final score | Match in 99.94% of games |
| Goal events vs final scores | Match in 99.2% to 100% of league games, every season |
| Understat to Transfermarkt mapping | 99.98% of 20,617 matches and 9,712 of 9,927 players map; goals agree in 99.97% of mapped appearances |
| Understat on-pitch xG vs team xG against (full-game players) | Equal in 99.99% of 307,000 appearances |
| FBref to Transfermarkt mapping | 99.6% of 900-minute FBref rows map; birth year agrees on 99.8% |
| FIFA to Transfermarkt matching | Exact birth date and name; 5,224 of 5,903 sample players |

---

## 10. Limits, open items and things not used

### 10.1 What the data cannot tell us (deck slide 19)

| We cannot see | What it means |
|---|---|
| Players who renewed | They sit in the comparison group. Removing the ones FIFA flags moves defenders' figure from +1.0 to +0.9 goals per 10 games |
| Players under 900 minutes | Not in the sample |
| Pre-contract signing dates | The January split stands in for them |
| Contract end dates | Inferred from €0 moves; FIFA confirms 83.8% of the ones it covers |
| Richer stats for everyone | Understat covers 312 of 999; FBref only the big five |
| A controlled experiment | We compare with a prediction, not a control group. Free agents could still differ from contracted players in ways the data does not show |

### 10.2 Open items for the group

1. **Renewers as their own group?** The 1,392 contracted seasons FIFA flags as a final contract year could become a separate comparison group (the question put to the instructor at mid-semester).
2. **DECIDE settings** in `src/config.py` (section 7).
3. **Loan hand-check:** `results/loan_filter_handcheck.csv` lists 50 free agents to check by hand; 0 of 50 are filled in. It is mostly superseded by the labelled transfer history.
4. **Understat 2024-25 and 2025-26** are missing because the site is down and no mirror covers them.
5. **League and age slides** use the 1,014-season sample; the 999-season versions are in `results/splits_league_age.csv` (section 4.7).

### 10.3 Looked at and not used

| Source or idea | Why not |
|---|---|
| Labelled transfer history as a bigger sample (2,875 free agents) | Its €0 fee also covers unknown fees: of its €0 moves that our data also has, ours marks 63% as unknown and only 37% as free |
| Shots mirror `mat126/shots-dataset-for-footballsoccer` | Stops in 2021 |
| SofaScore ratings | Top ~400 players per league-season only |
| Running distance, sprints, pressures, keeper post-shot xG | No free source for these leagues and seasons |
| Transfermarkt `international_caps` | A 2026 total, so it counts caps won after the final season |
| Transfermarkt contract-expiry column | A July 2026 snapshot, not historical |

---

## 11. What changed since the mid-semester deck

| Mid-semester deck said | Now | Why |
|---|---|---|
| 989 free agents (415 DEF, 272 MID, 197 FWD, 105 GK) | 999 final seasons, 885 players (416 / 281 / 200 / 102) | The deck's filter code was lost and rebuilt from its description. Loan return legs are now dropped too (giving 1,014), then the labelled transfer history showed 15 more were returns from loans longer than two years (e.g. Courtois, Chelsea 2014) |
| 23,889 summer free transfers | 23,360 | Same filter changes |
| "No free data source has tackles or interceptions" | FBref mirror gives them, big five 2017-18 to 2024-25 | Mirror found on Kaggle |
| Understat extras for 352 of 989 | 312 of 999 | Players now matched to Understat; 2024-25 and 2025-26 have no source |
| Starters from lineups | Starters from substitution events | Lineups are empty for 2012-13; the two agree on 100% from 2013-14 |

---

## 12. Glossary

| Term | Meaning |
|---|---|
| **Free agent** | A player whose contract ran out and who left on a free (€0 summer move) |
| **Contracted player** | The comparison group: a similar player still under contract |
| **Final season** | A free agent's last season under the expiring contract |
| **Per 90 / per game** | A count divided by minutes played, times 90 |
| **Per 10 full games** | Per 900 minutes: the per-90 number times ten (used on the slides) |
| **On the pitch** | Only goals (or xG) scored and conceded while the player was on, rebuilt from substitutions, red cards and goal minutes |
| **Clean sheet** | 60+ minutes played and nothing conceded while on |
| **xG / npxG** | Expected goals: the chance a shot goes in, given where and how it was taken. npxG leaves out penalties |
| **xA** | Expected assists: the xG of shots a player's pass set up |
| **xGChain / xGBuildup** | xG of every attack the player was involved in; xGBuildup leaves out the final shot and the pass before it |
| **Shot-creating actions** | The two attacking actions directly before a shot (FBref) |
| **Progressive carries and passes** | Moves that take the ball well towards the opponent's goal (FBref) |
| **Final-year effect** | Actual minus predicted, averaged over free agents |
| **Gradient boosting** | Many small decision trees, each correcting the mistakes of the ones before |
| **Cross-fitting** | Each row is predicted by a model trained on other players, never on that player |
| **Bootstrap interval** | Resample players 2,000 times, recompute the average each time, keep the middle 95% |
| **Clear difference** | The 95% interval does not include zero |
| **R²** | Share of the ups and downs in a measure that a prediction gets right (1 = perfect, 0 = no better than the average, negative = worse) |
| **Placebo test** | The same comparison where no effect should exist (here, the season before the final one) |
| **Difference-in-differences (DiD)** | The free agent's change over two seasons minus matched contracted players' change over the same seasons |
| **Pre-contract** | An agreement a player can sign with his next club from January when his contract ends in June |
| **Bosman ruling (1995)** | Lets players in the EU move for free once their contract ends |

---

## 13. Sources and references

**Data**
- Transfermarkt via Kaggle `davidcariboo/player-scores` (github.com/dcaribou/transfermarkt-datasets), version 679
- Understat via Kaggle `codytipton/player-stats-per-game-understat`
- FBref via Kaggle `emrey3lmaz/top-5-league-football-player-stats-2017-2025`
- Kaggle `xfkzujqjvx97n/football-datasets`
- Kaggle `stefanoleone992/fifa-22-complete-player-dataset`

**Literature (from the 22 October lecture)**
- Krautmann, A. and T. Donley (2009), "Shirking in Major League Baseball: Revisited," *Journal of Sports Economics*, 10(3), 292-304.
- Frick, B. (2011), "Performance, Salaries, and Contract Length: Empirical Evidence from German Soccer," *International Journal of Sport Finance*, 6, 87-118.
- Butler, Farnell and Simmons (2024), on what football pays for. Named in the lecture without a full citation: look it up before citing.
