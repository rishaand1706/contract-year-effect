# Contract-year project: full context for Claude

**BU3109 Sports Data and Decision Making, group project ("the contract extension project").**
Group: Rishaan Damani, Migul Shyamalen, Dhruv Pande, Daksh Bathla. Instructor: Divyanshu Jain (DSEB, Plaksha University).
Snapshot taken 3 Dec 2026 from the analysis repo at commit `aa1cfe1`. Every number below is copied from the repo's `results/*.csv` files by script, not typed by hand.

How to use this file: paste all of it into a new Claude chat (or add it to a Claude Project's knowledge) before asking anything about the project. Section 0 tells Claude how it may and may not help.

---

## 0. Rules for Claude on this project (read first)

1. **Course AI policy.** AI may be used for coding, debugging and cleaning up writing. It may **not** do the analysis, the interpretation or the argument. In practice:
    - **Allowed:** running, fixing or extending the code; explaining what a method or a column means mechanically (what a bootstrap interval is, what "per 90 while on the pitch" counts); finding a number in this file; formatting tables and figures; fixing grammar, clarity and length in text the students wrote; checking that a sentence quotes a number correctly.
    - **Not allowed:** saying what the results mean, which of the four stories they support, why an effect appears, what clubs should do, or drafting the discussion, conclusion or any argument. If asked for that, say it falls under the course's AI policy and stop there. Do not give "your own read" either.
    - The group adds an AI-use disclosure to what it submits.
2. **Numbers.** Use only the numbers in this file or in the repo's `results/` folder. If a number isn't here, say it hasn't been computed. Never estimate or invent one.
3. **Words the group uses.** "Free agents" = players whose contract ran out and who left on a free. "Contracted players" = the comparison group, players still under contract. Do not say "leavers" or "stayers". "Per game" means per 90 minutes played. "Final season" = the free agent's last season under the expiring contract.
4. **Framing already chosen.** The mid-semester deck links the project to two course topics only: moral hazard (week 7) and labour market institutions (week 13). Principal-agent theory was deliberately left out of the deck. Whether to bring in the 22 Oct lecture's ideas (section 7) is the group's decision, not Claude's.

---

## 1. The project in brief

- **Question (mid-sem deck, slide 3, verbatim):** "Does a player's output per game rise in his final season, compared with the season before and with similar players still under contract?"
- **Deck title:** "Playing for a Contract". Cover line: "Do footballers play better in the last season of their contract?"
- **Assessment (course outline):** the group project is 40% of the course: mid-semester update 10%, final presentation 15%, final paper 15%. Week 16 of the course is final projects. The course outline says a few final papers may be funded by LEO Lab for eventual journal publication.
- **Final paper:** 2,000 to 3,000 words, due **12 December 2026** (deck slide 10), plus the final presentation.
- **Where things stand:** the full pipeline has run on the final sample (999 free-agent final seasons). Main effect, all three model checks, the January split, robustness runs, extra measure families, a FIFA contract-year check and a national-team check are all done (section 6). What's left is the group's reading of the numbers, the open choices in section 8, and the paper and presentation.

---

## 2. The design as presented at mid-semester

### 2.1 Why the question matters (slide 2)
- Clubs decide every summer, for each expiring contract: renew the player, sell him, or let him leave for no fee.
- Free transfers are common. Since the 1995 Bosman ruling, players can leave for free when their contract ends.
- Contracts have a clear end date and every match is recorded, so a change in performance can be seen.
- What each result would mean, as the deck put it: if output rises, his final season overstates his level, so buyers should also check earlier seasons; if output falls, an expiring contract costs the club on the pitch, so renew or sell a year earlier; if no difference, his final season is a fair guide to his usual level.

### 2.2 The idea (slide 3)
- Mid-contract: pressure low, wage guaranteed for years, one poor season costs little.
- Final season: pressure peaks, his next contract and its wage depend on how he plays.
- New contract signed: pressure drops.
- **The catch:** from January, a player whose contract ends in June can agree a pre-contract with his next club. Once he signs, the pressure is gone with half a season still to play. This is why the final season is also split at 1 January.

### 2.3 Four ways the final year could go (slide 4)
| Pattern | Story | What it predicts |
|---|---|---|
| Output up | He plays for his next contract | Output per game rises more than contracted players' does, and his minutes hold |
| Output down | He eases off because he is leaving | Output per game falls while minutes stay the same, most of all once he has agreed his next move |
| Minutes down | The club freezes him out | The club plays him less, but his output per game holds |
| No difference | He is simply getting older | Output falls, but no more than contracted players of the same age |

The deck's line: all four are plausible, so the data has to decide, and finding no difference is still a result.

### 2.4 Method (slide 7)
1. **Learn:** train a gradient-boosting model on contracted players: how output normally changes from one season to the next.
2. **Predict:** predict each free agent's final season as if his contract were not ending.
3. **Compare:** final-year effect = actual output − predicted output, averaged over free agents, with bootstrap error bars. Above zero means the measure was higher than predicted.
4. Then split at January: first half (every free agent still faces the deadline) vs second half (some have signed a pre-contract).

### 2.5 Three model checks (slide 8)
| Test | What we do | It passes if |
|---|---|---|
| 1. Cross-validation | Hide one in five contracted players, train on the rest, predict the hidden ones; repeat five times | Actual minus predicted averages close to zero |
| 2. Placebo | Predict each free agent's season before his final one, when his contract wasn't ending yet | There is no gap |
| 3. Cross-check | Compare each free agent's change with matched contracted players (difference-in-differences) | It points the same way as the model |

### 2.6 Limits listed on slide 9
- Players who renewed early can't be seen: results describe only players who let their contract run out.
- A pre-contract may already be agreed part-way through the final season; signing dates are not in the data, hence the January split.
- Free agents tend to be older and declining; the model accounts for age.
- Contracted players may differ in ways the data can't show; the placebo test checks this.
- Loans and free transfers both show a €0 fee; loan moves are filtered out.
- Defenders are judged on goals and xG conceded while on the pitch, plus build-up play.

### 2.7 Question the group put to the instructor (slide 10)
"We only see players who left on a free. Is that a fair test of the final-year effect, or should we also collect renewal dates for players who stayed?" No answer is recorded in this file.

---

## 3. Data and sample (what the code does now)

### 3.1 Sources
| Source | What it gives | Coverage |
|---|---|---|
| Kaggle `davidcariboo/player-scores` (Transfermarkt), **version 679**, 5 Sep 2026 | Appearances, lineups, substitution and goal events, transfers, market values | 50,149 players, 1,894,350 appearances, 175,165 transfers |
| Kaggle `codytipton/player-stats-per-game-understat` (mirror; understat.com has been offline since early Nov 2026) | Per-match xG, xA, key passes, xGChain, xGBuildup, every shot | Six leagues, 2014-15 to 2023-24 |
| Kaggle `emrey3lmaz/top-5-league-football-player-stats-2017-2025` (FBref mirror) | Tackles + interceptions, aerials, progressive actions, recoveries, touches, shot-creating actions | Big five, 2017-18 to 2024-25, season totals only |
| Kaggle `xfkzujqjvx97n/football-datasets` (Transfermarkt scrape, Sept 2025) | Labelled transfer types (to catch loans) and injury histories | Seasons to 2024-25 |
| Kaggle `stefanoleone992/fifa-22-complete-player-dataset` | EA FIFA 15 to 22 contract end years, national-squad status, international reputation | Seasons 2014-15 to 2021-22 |

Why free transfers are used to find final seasons: the Transfermarkt contract-expiry column is a July 2026 snapshot (only 51 of 3,628 regulars show a 2025-26 final year), the fee is 0 for both free transfers and loans, and there are no renewal events. A €0 permanent summer move means the contract had run out.

### 3.2 Definitions as coded
| Thing | Rule |
|---|---|
| Leagues | 21 European leagues with August-to-May seasons (14 covered since 2012-13, 7 from 2024-25 only). Calendar-year leagues are left out. |
| Free agent | Transfer dated May to September, fee exactly 0, not a loan leg, not labelled a loan or loan return in the scraped transfer history. Final season = the season before the move, 2013-14 to 2025-26. |
| Loan filter | Drops the move out (player goes back to the old club within 2 years) **and** the move back (player returns to a club he left within 2 years), plus moves the labelled history calls a loan or loan return |
| Minutes rule | 900+ league minutes for the same club in the final season and the one before (about ten full games) |
| Contracted player | Same 900-minute rule, still at the club the next season (appears or is named in a squad), no summer move out |
| Placebo row | A free agent's season before his final one, under the same rule as contracted rows |
| On-pitch goals | Rebuilt from substitution events, red cards and goal minutes |
| Clean sheet | 60+ minutes played and nothing conceded while on the pitch |
| January split | H1 = league games before 1 January, H2 = from 1 January; a half needs 450+ minutes |

### 3.3 Sample sizes
- Summer free moves (not loans), all leagues and years: **23,360**.
- **Free agents: 999 final seasons, 885 players** (a player can have two final seasons).

| Group | DEF | MID | FWD | GK | Total |
|---|---|---|---|---|---|
| Free-agent final seasons | 416 | 281 | 200 | 102 | 999 |
| Placebo rows (season before final) | 237 | 151 | 98 | 48 | 534 |
| Contracted rows | 5,281 | 4,056 | 2,509 | 1,113 | 12,959 |

Free agents by final season: 2013-14: 16, 2014-15: 28, 2015-16: 32, 2016-17: 37, 2017-18: 51, 2018-19: 44, 2019-20: 63, 2020-21: 105, 2021-22: 156, 2022-23: 124, 2023-24: 161, 2024-25: 152, 2025-26: 30 (the data snapshot is from early summer 2026).

### 3.4 What changed since the mid-sem deck
| Deck said | Now | Why |
|---|---|---|
| 989 free agents (415 DEF, 272 MID, 197 FWD, 105 GK) | 999 final seasons / 885 players (416 / 281 / 200 / 102) | The deck's filter code was lost and rebuilt from the deck's description. The return leg of a loan is now also dropped (gave 1,014), then a labelled transfer history showed 15 more were returns from loans longer than two years (e.g. Courtois, Chelsea 2014), so those were dropped too |
| 23,889 summer free transfers | 23,360 | Same filter changes |
| "No free data source has tackles or interceptions" | FBref mirror gives tackles + interceptions and more, big five 2017-18 to 2024-25 | Mirror found on Kaggle |
| Understat extra stats for 352 of 989 | Understat measures for 312 of 999 final seasons (127 DEF, 81 MID, 69 FWD, 35 GK) | Players now matched to Understat; 2024-25 and 2025-26 have no source because the site is down |
| Starters from lineups | Starters from substitution events | Lineups are empty for 2012-13; the two agree on 100% of 1.49 million appearances from 2013-14 |

### 3.5 Data-build checks
- Starter flag agrees with lineups on 100% of 1.49 million appearances (2013-14 on).
- Rebuilt on-pitch time is within 3 minutes of recorded minutes in 99.98% of appearances.
- Full-game starters' goals conceded match the final score in 99.94% of games.
- Goal events match final scores in 99.2% to 100% of league games, every season.
- Understat mapping: 99.98% of 20,617 matches and 9,712 of 9,927 players map to Transfermarkt; goals agree in 99.97% of mapped appearances. On-pitch xG equals team xG against for full-game players in 99.99% of 307,000 appearances.
- FBref mapping: 99.6% of 900-minute FBref rows map; birth year agrees on 99.8%.

---

## 4. Measures

"Better is" gives the direction in which a higher number means better play. Measures marked n/a describe what happened and have no better direction.

| Position | Transfermarkt (all 999) | Understat (2014-15 to 2023-24) | FBref (big five, 2017-18 to 2024-25) |
|---|---|---|---|
| Defenders | Goals conceded per 90 on the pitch (lower better), clean-sheet rate | xG conceded per 90 on the pitch, xGBuildup per 90 | Tackles + interceptions, aerial win share, progressive carries + passes, recoveries, touches (all per 90) |
| Midfielders | Goals + assists per 90, goal difference per 90 on the pitch | xA, key passes, xGChain (per 90) | Tackles + interceptions, progressive actions, shot-creating actions, recoveries, touches |
| Forwards | Goals + assists per 90 | Non-penalty xG, shots (per 90) | Shot-creating actions, box touches, progressive actions, touches |
| Goalkeepers | Goals conceded per 90 on the pitch, clean-sheet rate | Save rate, xG faced minus goals let in per 90 | None (keeper tables not in the mirror) |
| Everyone | League minutes, league starts, cards per 90 | | |

Two more families, all positions:
- **Selection and conduct** (Transfermarkt lineups and event text, 2013-14 on): share of team games in the matchday squad, unused-sub share, subbed-off share of starts, captaincy share of starts, conduct cards per 90 (dissent, time wasting, diving, unsporting behaviour), substituted off injured per 90, non-penalty goals + assists per 90 (MID, FWD).
- **Injuries** (labelled scrape, seasons to 2024-25): days out injured, injury spells, 1 July to 30 June, illness and Covid excluded. About 90% of sample players are in the scrape's player list; no record counts as 0 days.

---

## 5. The model

- **Algorithm:** scikit-learn `HistGradientBoostingRegressor` (learning rate 0.05, up to 1,000 trees with early stopping, 15 leaves per tree, at least 30 rows per leaf, L2 = 1.0). One model per position and measure.
- **Inputs (all from before the season being predicted):** age, sub-position, league, minutes and all measures for the two earlier seasons, team points and goal difference per game the season before, market value at 1 August this season and last. Understat, FBref, injury and selection models also get the player's earlier values of their own family's measures.
- **Trained on contracted players only.** Predictions are **cross-fitted**: players are split into 5 folds and each row is predicted by a model that never saw that player, so placebo rows never leak.
- **Error bars:** 95% bootstrap, 2,000 resamples of players (clustered by player, since a player can have two final seasons), seeded per table cell. They leave out model-fitting uncertainty, and an edge close to zero can cross zero under a different seed (this happened once for forwards' goals + assists when seeds changed).
- **DiD cross-check** uses two matching cells: strict (same season, same league, age within 1, at least 3 controls) and loose (same season, age within 2, any league). The strict cell matches only 8 of 102 goalkeepers and 54 of 200 forwards; the loose one matches 96%+.

---

## 6. Results (numbers only; no reading of them is given here, by policy)

Sign guide: effect = actual − predicted. For a "lower is better" measure such as goals conceded, a positive effect means more conceded than predicted. For minutes and starts, negative means fewer than predicted.

### 6.1 Main result: Transfermarkt measures (all 999 final seasons)

Effect = mean actual − mean predicted for free agents in their final season. 95% bootstrap interval in brackets.

| Pos | Measure | Better is | n | Players | Actual | Predicted | Effect [95% CI] |
|---|---|---|---|---|---|---|---|
| DEF | Goals conceded per 90 while on the pitch | lower | 416 | 371 | 1.40 | 1.30 | 0.104 [0.074, 0.133] |
| DEF | Clean sheet rate (games with 60+ min) | higher | 416 | 371 | 0.276 | 0.304 | −0.028 [−0.039, −0.017] |
| DEF | League minutes | higher | 416 | 371 | 1981 | 2060 | −78.8 [−129, −27.0] |
| DEF | League starts | higher | 416 | 371 | 22.4 | 23.2 | −0.791 [−1.39, −0.165] |
| DEF | Cards per 90 | lower | 416 | 371 | 0.209 | 0.211 | −0.002 [−0.014, 0.010] |
| MID | Goals + assists per 90 | higher | 281 | 250 | 0.215 | 0.219 | −0.003 [−0.019, 0.014] |
| MID | Goal difference per 90 while on the pitch | higher | 281 | 250 | −0.166 | 0.026 | −0.191 [−0.251, −0.134] |
| MID | League minutes | higher | 281 | 250 | 1865 | 1987 | −121 [−183, −60.9] |
| MID | League starts | higher | 281 | 250 | 21.3 | 22.7 | −1.33 [−2.03, −0.635] |
| MID | Cards per 90 | lower | 281 | 250 | 0.237 | 0.238 | −0.001 [−0.014, 0.012] |
| FWD | Goals + assists per 90 | higher | 200 | 177 | 0.464 | 0.493 | −0.029 [−0.054, −0.002] |
| FWD | League minutes | higher | 200 | 177 | 1848 | 1891 | −42.7 [−119, 33.6] |
| FWD | League starts | higher | 200 | 177 | 20.8 | 21.5 | −0.646 [−1.62, 0.278] |
| FWD | Cards per 90 | lower | 200 | 177 | 0.181 | 0.172 | 0.009 [−0.004, 0.022] |
| GK | Goals conceded per 90 while on the pitch | lower | 102 | 87 | 1.46 | 1.35 | 0.110 [0.056, 0.167] |
| GK | Clean sheet rate (games with 60+ min) | higher | 102 | 87 | 0.251 | 0.281 | −0.031 [−0.051, −0.012] |
| GK | League minutes | higher | 102 | 87 | 2265 | 2368 | −103 [−222, 14.3] |
| GK | League starts | higher | 102 | 87 | 25.2 | 26.6 | −1.38 [−2.65, −0.058] |
| GK | Cards per 90 | lower | 102 | 87 | 0.068 | 0.059 | 0.008 [−0.003, 0.019] |

### 6.2 Main result: extra measure families (smaller samples)

Understat = six leagues, final seasons 2014-15 to 2023-24. FBref = big five, 2017-18 to 2024-25. Injuries = seasons to 2024-25. Selection and conduct = all 21 leagues from 2013-14. "n/a" = no better direction; the measure describes what happened.

| Pos | Family | Measure | Better is | n | Actual | Predicted | Effect [95% CI] |
|---|---|---|---|---|---|---|---|
| DEF | Understat | xG conceded per 90 while on the pitch (Understat) | lower | 127 | 1.40 | 1.34 | 0.059 [0.021, 0.098] |
| DEF | Understat | xGBuildup per 90 (Understat) | higher | 127 | 0.240 | 0.229 | 0.011 [−0.004, 0.027] |
| DEF | Selection and conduct | Share of team league games in the matchday squad | n/a | 416 | 0.848 | 0.851 | −0.002 [−0.014, 0.009] |
| DEF | Selection and conduct | Share of squad games as an unused substitute | n/a | 416 | 0.115 | 0.107 | 0.008 [−0.004, 0.020] |
| DEF | Selection and conduct | Share of starts substituted off before 90 | n/a | 416 | 0.178 | 0.164 | 0.015 [0.003, 0.026] |
| DEF | Selection and conduct | Share of starts as captain | n/a | 416 | 0.171 | 0.154 | 0.017 [−0.003, 0.039] |
| DEF | Selection and conduct | Conduct cards per 90 (dissent, time wasting, diving, ...) | lower | 416 | 0.028 | 0.023 | 0.005 [0.001, 0.009] |
| DEF | Selection and conduct | Substituted off injured, per 90 | n/a | 416 | 0.027 | 0.028 | −0.001 [−0.005, 0.003] |
| DEF | Injuries | Days out injured (illness excluded) | n/a | 372 | 22.7 | 23.6 | −0.874 [−4.26, 2.86] |
| DEF | Injuries | Injury spells starting in the period | n/a | 372 | 0.855 | 0.816 | 0.039 [−0.068, 0.156] |
| DEF | FBref | Tackles + interceptions per 90 (FBref) | higher | 123 | 2.90 | 2.92 | −0.020 [−0.129, 0.096] |
| DEF | FBref | Aerial duels won share (FBref) | higher | 123 | 0.553 | 0.560 | −0.007 [−0.024, 0.009] |
| DEF | FBref | Progressive carries + passes per 90 (FBref) | higher | 123 | 5.32 | 5.11 | 0.209 [−0.013, 0.441] |
| DEF | FBref | Ball recoveries per 90 (FBref) | higher | 123 | 5.23 | 5.22 | 0.009 [−0.162, 0.187] |
| DEF | FBref | Touches per 90 (FBref) | higher | 123 | 66.0 | 65.9 | 0.097 [−1.18, 1.28] |
| MID | Understat | xA per 90 (Understat) | higher | 81 | 0.111 | 0.107 | 0.004 [−0.008, 0.016] |
| MID | Understat | Key passes per 90 (Understat) | higher | 81 | 1.17 | 1.13 | 0.044 [−0.063, 0.151] |
| MID | Understat | xGChain per 90 (Understat) | higher | 81 | 0.371 | 0.391 | −0.020 [−0.045, 0.006] |
| MID | Selection and conduct | Share of team league games in the matchday squad | n/a | 281 | 0.855 | 0.860 | −0.004 [−0.019, 0.010] |
| MID | Selection and conduct | Share of squad games as an unused substitute | n/a | 281 | 0.080 | 0.065 | 0.015 [0.005, 0.026] |
| MID | Selection and conduct | Share of starts substituted off before 90 | n/a | 281 | 0.409 | 0.381 | 0.027 [0.007, 0.049] |
| MID | Selection and conduct | Share of starts as captain | n/a | 281 | 0.155 | 0.143 | 0.011 [−0.015, 0.040] |
| MID | Selection and conduct | Conduct cards per 90 (dissent, time wasting, diving, ...) | lower | 281 | 0.037 | 0.031 | 0.007 [0.001, 0.012] |
| MID | Selection and conduct | Substituted off injured, per 90 | n/a | 281 | 0.024 | 0.027 | −0.003 [−0.007, 0.001] |
| MID | Selection and conduct | Non-penalty goals + assists per 90 | higher | 281 | 0.197 | 0.208 | −0.011 [−0.025, 0.003] |
| MID | Injuries | Days out injured (illness excluded) | n/a | 252 | 19.9 | 23.3 | −3.38 [−7.18, 0.660] |
| MID | Injuries | Injury spells starting in the period | n/a | 252 | 0.750 | 0.810 | −0.060 [−0.174, 0.058] |
| MID | FBref | Tackles + interceptions per 90 (FBref) | higher | 73 | 2.92 | 3.04 | −0.116 [−0.263, 0.041] |
| MID | FBref | Progressive carries + passes per 90 (FBref) | higher | 73 | 6.71 | 6.71 | 0.002 [−0.313, 0.357] |
| MID | FBref | Shot-creating actions per 90 (FBref) | higher | 73 | 2.68 | 2.61 | 0.063 [−0.112, 0.252] |
| MID | FBref | Ball recoveries per 90 (FBref) | higher | 73 | 5.81 | 5.87 | −0.060 [−0.274, 0.168] |
| MID | FBref | Touches per 90 (FBref) | higher | 73 | 58.8 | 60.2 | −1.40 [−3.09, 0.260] |
| FWD | Understat | Non-penalty xG per 90 (Understat) | higher | 69 | 0.297 | 0.301 | −0.004 [−0.031, 0.021] |
| FWD | Understat | Shots per 90 (Understat) | higher | 69 | 2.52 | 2.50 | 0.016 [−0.130, 0.163] |
| FWD | Selection and conduct | Share of team league games in the matchday squad | n/a | 200 | 0.878 | 0.866 | 0.012 [−0.003, 0.027] |
| FWD | Selection and conduct | Share of squad games as an unused substitute | n/a | 200 | 0.052 | 0.050 | 0.001 [−0.007, 0.010] |
| FWD | Selection and conduct | Share of starts substituted off before 90 | n/a | 200 | 0.520 | 0.515 | 0.005 [−0.023, 0.034] |
| FWD | Selection and conduct | Share of starts as captain | n/a | 200 | 0.126 | 0.123 | 0.004 [−0.012, 0.021] |
| FWD | Selection and conduct | Conduct cards per 90 (dissent, time wasting, diving, ...) | lower | 200 | 0.050 | 0.039 | 0.011 [0.003, 0.020] |
| FWD | Selection and conduct | Substituted off injured, per 90 | n/a | 200 | 0.032 | 0.028 | 0.003 [−0.003, 0.009] |
| FWD | Selection and conduct | Non-penalty goals + assists per 90 | higher | 200 | 0.423 | 0.446 | −0.023 [−0.047, 0.002] |
| FWD | Injuries | Days out injured (illness excluded) | n/a | 183 | 17.5 | 25.3 | −7.75 [−12.1, −3.20] |
| FWD | Injuries | Injury spells starting in the period | n/a | 183 | 0.869 | 0.952 | −0.083 [−0.266, 0.124] |
| FWD | FBref | Shot-creating actions per 90 (FBref) | higher | 60 | 3.06 | 3.13 | −0.076 [−0.268, 0.113] |
| FWD | FBref | Touches in the opposition box per 90 (FBref) | higher | 60 | 4.25 | 4.40 | −0.150 [−0.386, 0.084] |
| FWD | FBref | Progressive carries + passes per 90 (FBref) | higher | 60 | 5.46 | 5.49 | −0.026 [−0.333, 0.294] |
| FWD | FBref | Touches per 90 (FBref) | higher | 60 | 43.5 | 43.2 | 0.231 [−1.15, 1.68] |
| GK | Understat | Save rate, shots on target faced (Understat) | higher | 35 | 0.666 | 0.693 | −0.027 [−0.048, −0.007] |
| GK | Understat | xG faced minus goals let in, per 90 (Understat) | higher | 35 | −0.020 | 0.067 | −0.086 [−0.172, 0.004] |
| GK | Selection and conduct | Share of team league games in the matchday squad | n/a | 102 | 0.893 | 0.922 | −0.028 [−0.058, −0.000] |
| GK | Selection and conduct | Share of squad games as an unused substitute | n/a | 102 | 0.132 | 0.130 | 0.002 [−0.028, 0.034] |
| GK | Selection and conduct | Share of starts substituted off before 90 | n/a | 102 | 0.011 | 0.013 | −0.003 [−0.007, 0.002] |
| GK | Selection and conduct | Share of starts as captain | n/a | 102 | 0.175 | 0.131 | 0.044 [−0.015, 0.107] |
| GK | Selection and conduct | Conduct cards per 90 (dissent, time wasting, diving, ...) | lower | 102 | 0.041 | 0.036 | 0.005 [−0.004, 0.015] |
| GK | Selection and conduct | Substituted off injured, per 90 | n/a | 102 | 0.006 | 0.008 | −0.002 [−0.005, 0.001] |
| GK | Injuries | Days out injured (illness excluded) | n/a | 93 | 17.7 | 18.0 | −0.234 [−8.13, 8.34] |
| GK | Injuries | Injury spells starting in the period | n/a | 93 | 0.505 | 0.505 | 0.000 [−0.162, 0.190] |

### 6.3 Test 1: cross-validation on held-out contracted players

Passes (deck wording) if actual − predicted averages close to zero. R² model vs R² of "same as last season" shows how much the model adds. Negative R² = worse than predicting the average.

| Pos | Family | Measure | n | Mean actual − predicted | MAE | R² model | R² last season only |
|---|---|---|---|---|---|---|---|
| DEF | Transfermarkt | conceded90_on | 5281 | 0.001 | 0.231 | 0.384 | 0.039 |
| DEF | Transfermarkt | clean_sheet_rate | 5281 | 0.000 | 0.089 | 0.292 | −0.248 |
| DEF | Transfermarkt | minutes | 5281 | −0.967 | 468 | 0.151 | −0.321 |
| DEF | Transfermarkt | starts | 5281 | −0.007 | 5.34 | 0.150 | −0.335 |
| DEF | Transfermarkt | cards90 | 5281 | 0.000 | 0.083 | 0.199 | −0.189 |
| DEF | Understat | xga90_on | 2668 | −0.000 | 0.185 | 0.451 | 0.255 |
| DEF | Understat | xgbuildup90 | 2668 | −0.000 | 0.062 | 0.630 | 0.467 |
| DEF | Selection and conduct | squad_rate | 5281 | −0.001 | 0.102 | 0.040 | −0.885 |
| DEF | Selection and conduct | unused_sub_rate | 5281 | 0.000 | 0.092 | 0.139 | −0.271 |
| DEF | Selection and conduct | subbed_off_rate | 5281 | 0.000 | 0.087 | 0.321 | 0.110 |
| DEF | Selection and conduct | captain_rate | 5281 | 0.001 | 0.107 | 0.589 | 0.595 |
| DEF | Selection and conduct | conduct_cards90 | 5281 | −0.000 | 0.027 | 0.131 | −0.312 |
| DEF | Selection and conduct | injury_off90 | 5281 | −0.000 | 0.031 | 0.078 | −0.412 |
| DEF | Injuries | days_injured | 4740 | −0.151 | 28.9 | 0.079 | −0.375 |
| DEF | Injuries | injury_spells | 4740 | −0.006 | 0.838 | 0.138 | −0.261 |
| DEF | FBref | tkl_int90 | 1908 | −0.001 | 0.511 | 0.443 | 0.376 |
| DEF | FBref | aerial_win_pct | 1902 | 0.000 | 0.066 | 0.385 | 0.171 |
| DEF | FBref | prog90 | 1908 | 0.004 | 1.03 | 0.599 | 0.557 |
| DEF | FBref | recov90 | 1908 | 0.002 | 0.762 | 0.356 | 0.305 |
| DEF | FBref | touches90 | 1908 | 0.028 | 5.89 | 0.659 | 0.659 |
| MID | Transfermarkt | ga90 | 4056 | 0.001 | 0.109 | 0.505 | 0.323 |
| MID | Transfermarkt | gd90_on | 4056 | 0.001 | 0.373 | 0.603 | 0.443 |
| MID | Transfermarkt | minutes | 4056 | −2.16 | 434 | 0.194 | −0.236 |
| MID | Transfermarkt | starts | 4056 | −0.046 | 5.16 | 0.172 | −0.287 |
| MID | Transfermarkt | cards90 | 4056 | 0.000 | 0.087 | 0.272 | −0.038 |
| MID | Understat | xa90 | 2043 | 0.000 | 0.044 | 0.581 | 0.504 |
| MID | Understat | key_passes90 | 2043 | 0.000 | 0.329 | 0.644 | 0.612 |
| MID | Understat | xgchain90 | 2043 | −0.001 | 0.093 | 0.670 | 0.608 |
| MID | Selection and conduct | squad_rate | 4056 | 0.000 | 0.093 | 0.030 | −0.924 |
| MID | Selection and conduct | unused_sub_rate | 4056 | 0.000 | 0.061 | 0.125 | −0.332 |
| MID | Selection and conduct | subbed_off_rate | 4056 | 0.000 | 0.141 | 0.363 | 0.180 |
| MID | Selection and conduct | captain_rate | 4056 | −0.000 | 0.111 | 0.575 | 0.564 |
| MID | Selection and conduct | conduct_cards90 | 4056 | 0.000 | 0.032 | 0.090 | −0.407 |
| MID | Selection and conduct | injury_off90 | 4056 | 0.000 | 0.031 | 0.054 | −0.455 |
| MID | Selection and conduct | np_ga90 | 4056 | 0.000 | 0.102 | 0.504 | 0.289 |
| MID | Injuries | days_injured | 3651 | −0.123 | 26.0 | 0.063 | −0.369 |
| MID | Injuries | injury_spells | 3651 | 0.000 | 0.807 | 0.134 | −0.291 |
| MID | FBref | tkl_int90 | 1455 | −0.012 | 0.546 | 0.561 | 0.503 |
| MID | FBref | prog90 | 1455 | 0.010 | 1.24 | 0.605 | 0.640 |
| MID | FBref | sca90 | 1455 | −0.004 | 0.571 | 0.649 | 0.628 |
| MID | FBref | recov90 | 1455 | −0.013 | 0.816 | 0.442 | 0.391 |
| MID | FBref | touches90 | 1455 | −0.141 | 6.40 | 0.666 | 0.707 |
| FWD | Transfermarkt | ga90 | 2509 | 0.001 | 0.158 | 0.443 | 0.223 |
| FWD | Transfermarkt | minutes | 2509 | 5.84 | 441 | 0.223 | −0.102 |
| FWD | Transfermarkt | starts | 2509 | 0.071 | 5.41 | 0.197 | −0.153 |
| FWD | Transfermarkt | cards90 | 2509 | −0.000 | 0.077 | 0.248 | −0.048 |
| FWD | Understat | npxg90 | 1384 | 0.001 | 0.086 | 0.544 | 0.499 |
| FWD | Understat | shots90 | 1384 | −0.001 | 0.478 | 0.539 | 0.543 |
| FWD | Selection and conduct | squad_rate | 2509 | 0.000 | 0.098 | 0.014 | −0.968 |
| FWD | Selection and conduct | unused_sub_rate | 2509 | −0.001 | 0.050 | 0.092 | −0.338 |
| FWD | Selection and conduct | subbed_off_rate | 2509 | −0.000 | 0.157 | 0.293 | 0.093 |
| FWD | Selection and conduct | captain_rate | 2509 | −0.000 | 0.073 | 0.555 | 0.549 |
| FWD | Selection and conduct | conduct_cards90 | 2509 | 0.000 | 0.040 | 0.099 | −0.309 |
| FWD | Selection and conduct | injury_off90 | 2509 | −0.000 | 0.033 | 0.049 | −0.646 |
| FWD | Selection and conduct | np_ga90 | 2509 | −0.000 | 0.149 | 0.415 | 0.129 |
| FWD | Injuries | days_injured | 2319 | −0.515 | 26.9 | 0.045 | −0.317 |
| FWD | Injuries | injury_spells | 2319 | −0.003 | 0.891 | 0.112 | −0.240 |
| FWD | FBref | sca90 | 1045 | 0.012 | 0.587 | 0.567 | 0.559 |
| FWD | FBref | box_touches90 | 1045 | 0.004 | 0.764 | 0.618 | 0.627 |
| FWD | FBref | prog90 | 1045 | 0.038 | 1.04 | 0.723 | 0.788 |
| FWD | FBref | touches90 | 1045 | 0.091 | 4.29 | 0.734 | 0.805 |
| GK | Transfermarkt | conceded90_on | 1113 | −0.001 | 0.225 | 0.339 | 0.128 |
| GK | Transfermarkt | clean_sheet_rate | 1113 | 0.002 | 0.082 | 0.249 | −0.148 |
| GK | Transfermarkt | minutes | 1113 | 8.78 | 457 | 0.256 | −0.141 |
| GK | Transfermarkt | starts | 1113 | 0.056 | 5.04 | 0.263 | −0.139 |
| GK | Transfermarkt | cards90 | 1113 | −0.001 | 0.038 | 0.128 | −0.330 |
| GK | Understat | save_rate | 547 | 0.000 | 0.038 | 0.075 | −0.436 |
| GK | Understat | goals_prevented90 | 547 | 0.001 | 0.151 | 0.025 | −0.664 |
| GK | Selection and conduct | squad_rate | 1113 | 0.001 | 0.083 | −0.017 | −0.886 |
| GK | Selection and conduct | unused_sub_rate | 1113 | −0.002 | 0.104 | 0.167 | −0.182 |
| GK | Selection and conduct | subbed_off_rate | 1113 | −0.000 | 0.018 | −0.050 | −0.575 |
| GK | Selection and conduct | captain_rate | 1113 | 0.000 | 0.127 | 0.530 | 0.578 |
| GK | Selection and conduct | conduct_cards90 | 1113 | −0.000 | 0.029 | 0.195 | −0.158 |
| GK | Selection and conduct | injury_off90 | 1113 | −0.000 | 0.013 | −0.052 | −0.583 |
| GK | Injuries | days_injured | 1005 | −0.127 | 24.4 | 0.006 | −0.334 |
| GK | Injuries | injury_spells | 1005 | −0.006 | 0.663 | 0.040 | −0.446 |

### 6.4 Test 2: placebo (free agents' season before the final one)

Same model, same free agents, one season earlier, when the contract was not yet ending. Passes (deck wording) if there is no gap.

| Pos | Family | Measure | n | Actual | Predicted | Placebo effect [95% CI] |
|---|---|---|---|---|---|---|
| DEF | Transfermarkt | conceded90_on | 237 | 1.29 | 1.26 | 0.033 [−0.003, 0.070] |
| DEF | Transfermarkt | clean_sheet_rate | 237 | 0.304 | 0.313 | −0.010 [−0.024, 0.005] |
| DEF | Transfermarkt | minutes | 237 | 2084 | 2082 | 2.01 [−72.6, 74.6] |
| DEF | Transfermarkt | starts | 237 | 23.4 | 23.5 | −0.058 [−0.907, 0.794] |
| DEF | Transfermarkt | cards90 | 237 | 0.201 | 0.207 | −0.006 [−0.020, 0.009] |
| DEF | Understat | xga90_on | 102 | 1.34 | 1.30 | 0.039 [−0.007, 0.084] |
| DEF | Understat | xgbuildup90 | 102 | 0.238 | 0.239 | −0.001 [−0.017, 0.015] |
| DEF | Selection and conduct | squad_rate | 237 | 0.852 | 0.848 | 0.004 [−0.014, 0.020] |
| DEF | Selection and conduct | unused_sub_rate | 237 | 0.099 | 0.109 | −0.009 [−0.024, 0.006] |
| DEF | Selection and conduct | subbed_off_rate | 237 | 0.151 | 0.152 | −0.002 [−0.018, 0.016] |
| DEF | Selection and conduct | captain_rate | 237 | 0.141 | 0.137 | 0.005 [−0.017, 0.029] |
| DEF | Selection and conduct | conduct_cards90 | 237 | 0.025 | 0.023 | 0.002 [−0.003, 0.006] |
| DEF | Selection and conduct | injury_off90 | 237 | 0.030 | 0.026 | 0.004 [−0.002, 0.010] |
| DEF | Injuries | days_injured | 221 | 22.8 | 26.0 | −3.11 [−7.66, 1.57] |
| DEF | Injuries | injury_spells | 221 | 0.810 | 0.877 | −0.067 [−0.223, 0.100] |
| DEF | FBref | tkl_int90 | 87 | 3.03 | 2.99 | 0.032 [−0.087, 0.147] |
| DEF | FBref | aerial_win_pct | 87 | 0.564 | 0.557 | 0.007 [−0.009, 0.023] |
| DEF | FBref | prog90 | 87 | 5.27 | 5.29 | −0.024 [−0.286, 0.246] |
| DEF | FBref | recov90 | 87 | 5.42 | 5.33 | 0.092 [−0.084, 0.267] |
| DEF | FBref | touches90 | 87 | 66.9 | 67.6 | −0.621 [−2.11, 0.839] |
| MID | Transfermarkt | ga90 | 151 | 0.242 | 0.237 | 0.005 [−0.016, 0.024] |
| MID | Transfermarkt | gd90_on | 151 | 0.095 | 0.139 | −0.043 [−0.121, 0.031] |
| MID | Transfermarkt | minutes | 151 | 2027 | 2029 | −2.08 [−83.0, 80.5] |
| MID | Transfermarkt | starts | 151 | 23.0 | 23.1 | −0.088 [−1.06, 0.882] |
| MID | Transfermarkt | cards90 | 151 | 0.226 | 0.231 | −0.006 [−0.023, 0.013] |
| MID | Understat | xa90 | 65 | 0.125 | 0.122 | 0.003 [−0.017, 0.027] |
| MID | Understat | key_passes90 | 65 | 1.18 | 1.21 | −0.028 [−0.141, 0.104] |
| MID | Understat | xgchain90 | 65 | 0.421 | 0.439 | −0.018 [−0.042, 0.008] |
| MID | Selection and conduct | squad_rate | 151 | 0.872 | 0.857 | 0.016 [−0.003, 0.033] |
| MID | Selection and conduct | unused_sub_rate | 151 | 0.060 | 0.066 | −0.005 [−0.017, 0.007] |
| MID | Selection and conduct | subbed_off_rate | 151 | 0.368 | 0.363 | 0.004 [−0.024, 0.033] |
| MID | Selection and conduct | captain_rate | 151 | 0.121 | 0.135 | −0.014 [−0.045, 0.020] |
| MID | Selection and conduct | conduct_cards90 | 151 | 0.033 | 0.029 | 0.004 [−0.003, 0.010] |
| MID | Selection and conduct | injury_off90 | 151 | 0.029 | 0.027 | 0.003 [−0.005, 0.012] |
| MID | Selection and conduct | np_ga90 | 151 | 0.228 | 0.223 | 0.004 [−0.016, 0.025] |
| MID | Injuries | days_injured | 146 | 20.5 | 24.6 | −4.16 [−9.29, 1.01] |
| MID | Injuries | injury_spells | 146 | 0.740 | 0.832 | −0.093 [−0.231, 0.051] |
| MID | FBref | tkl_int90 | 52 | 2.98 | 3.02 | −0.037 [−0.215, 0.173] |
| MID | FBref | prog90 | 52 | 6.67 | 6.88 | −0.203 [−0.521, 0.150] |
| MID | FBref | sca90 | 52 | 2.70 | 2.77 | −0.063 [−0.241, 0.113] |
| MID | FBref | recov90 | 52 | 6.07 | 5.78 | 0.292 [0.040, 0.550] |
| MID | FBref | touches90 | 52 | 60.2 | 60.6 | −0.440 [−2.49, 1.68] |
| FWD | Transfermarkt | ga90 | 98 | 0.533 | 0.531 | 0.002 [−0.034, 0.040] |
| FWD | Transfermarkt | minutes | 98 | 1966 | 1922 | 44.8 [−78.6, 155] |
| FWD | Transfermarkt | starts | 98 | 22.7 | 22.0 | 0.644 [−0.749, 1.97] |
| FWD | Transfermarkt | cards90 | 98 | 0.156 | 0.168 | −0.012 [−0.033, 0.009] |
| FWD | Understat | npxg90 | 53 | 0.301 | 0.310 | −0.009 [−0.033, 0.012] |
| FWD | Understat | shots90 | 53 | 2.56 | 2.56 | 0.001 [−0.174, 0.182] |
| FWD | Selection and conduct | squad_rate | 98 | 0.866 | 0.865 | 0.002 [−0.024, 0.025] |
| FWD | Selection and conduct | unused_sub_rate | 98 | 0.039 | 0.051 | −0.012 [−0.024, 0.001] |
| FWD | Selection and conduct | subbed_off_rate | 98 | 0.524 | 0.505 | 0.019 [−0.018, 0.058] |
| FWD | Selection and conduct | captain_rate | 98 | 0.135 | 0.135 | −0.001 [−0.030, 0.030] |
| FWD | Selection and conduct | conduct_cards90 | 98 | 0.033 | 0.041 | −0.008 [−0.016, 0.001] |
| FWD | Selection and conduct | injury_off90 | 98 | 0.034 | 0.028 | 0.006 [−0.004, 0.015] |
| FWD | Selection and conduct | np_ga90 | 98 | 0.490 | 0.484 | 0.006 [−0.028, 0.041] |
| FWD | Injuries | days_injured | 92 | 22.6 | 24.8 | −2.24 [−8.54, 4.80] |
| FWD | Injuries | injury_spells | 92 | 0.957 | 0.933 | 0.024 [−0.203, 0.267] |
| FWD | FBref | sca90 | 44 | 3.37 | 3.34 | 0.026 [−0.222, 0.279] |
| FWD | FBref | box_touches90 | 44 | 4.32 | 4.49 | −0.165 [−0.407, 0.085] |
| FWD | FBref | prog90 | 44 | 6.09 | 6.03 | 0.060 [−0.303, 0.473] |
| FWD | FBref | touches90 | 44 | 45.4 | 45.6 | −0.198 [−1.73, 1.49] |
| GK | Transfermarkt | conceded90_on | 48 | 1.33 | 1.31 | 0.017 [−0.069, 0.099] |
| GK | Transfermarkt | clean_sheet_rate | 48 | 0.290 | 0.283 | 0.007 [−0.019, 0.032] |
| GK | Transfermarkt | minutes | 48 | 2577 | 2498 | 79.3 [−36.9, 188] |
| GK | Transfermarkt | starts | 48 | 28.8 | 28.2 | 0.555 [−0.769, 1.72] |
| GK | Transfermarkt | cards90 | 48 | 0.065 | 0.058 | 0.007 [−0.010, 0.025] |
| GK | Understat | save_rate | 20 | 0.686 | 0.692 | −0.006 [−0.024, 0.013] |
| GK | Understat | goals_prevented90 | 20 | 0.040 | 0.050 | −0.010 [−0.081, 0.065] |
| GK | Selection and conduct | squad_rate | 48 | 0.942 | 0.919 | 0.024 [0.000, 0.048] |
| GK | Selection and conduct | unused_sub_rate | 48 | 0.067 | 0.094 | −0.027 [−0.058, 0.006] |
| GK | Selection and conduct | subbed_off_rate | 48 | 0.012 | 0.012 | 0.001 [−0.005, 0.006] |
| GK | Selection and conduct | captain_rate | 48 | 0.143 | 0.154 | −0.011 [−0.073, 0.050] |
| GK | Selection and conduct | conduct_cards90 | 48 | 0.043 | 0.035 | 0.009 [−0.002, 0.020] |
| GK | Selection and conduct | injury_off90 | 48 | 0.008 | 0.008 | −0.000 [−0.005, 0.005] |
| GK | Injuries | days_injured | 45 | 12.2 | 16.5 | −4.26 [−10.9, 3.22] |
| GK | Injuries | injury_spells | 45 | 0.533 | 0.476 | 0.058 [−0.226, 0.415] |

### 6.5 Test 3: difference-in-differences cross-check

DiD = free agent's change (final season minus season before) minus matched contracted players' change over the same two seasons. Strict cell: same season + same league + age within 1, at least 3 controls. Loose cell: same season + age within 2, any league. Passes (deck wording) if it points the same way as the model.

| Cell | Pos | Measure | Matched / all FAs | FA change | Control change | DiD [95% CI] |
|---|---|---|---|---|---|---|
| strict | DEF | conceded90_on | 275/416 | 0.068 | 0.011 | 0.058 [0.009, 0.106] |
| strict | DEF | clean_sheet_rate | 275/416 | −0.026 | −0.005 | −0.021 [−0.041, −0.003] |
| strict | DEF | minutes | 275/416 | 9.21 | 93.2 | −84.0 [−166, 7.60] |
| strict | DEF | starts | 275/416 | 0.244 | 1.10 | −0.860 [−1.90, 0.160] |
| strict | DEF | cards90 | 275/416 | 0.010 | −0.005 | 0.015 [−0.004, 0.034] |
| strict | MID | ga90 | 161/281 | 0.003 | 0.007 | −0.004 [−0.031, 0.024] |
| strict | MID | gd90_on | 161/281 | −0.159 | −0.054 | −0.105 [−0.204, −0.008] |
| strict | MID | minutes | 161/281 | −33.1 | 45.3 | −78.4 [−184, 30.7] |
| strict | MID | starts | 161/281 | −0.242 | 0.499 | −0.742 [−1.99, 0.447] |
| strict | MID | cards90 | 161/281 | 0.002 | −0.002 | 0.003 [−0.023, 0.030] |
| strict | FWD | ga90 | 54/200 | −0.029 | −0.022 | −0.007 [−0.081, 0.066] |
| strict | FWD | minutes | 54/200 | 81.9 | 29.3 | 52.6 [−160, 262] |
| strict | FWD | starts | 54/200 | 0.426 | 0.304 | 0.122 [−2.47, 2.62] |
| strict | FWD | cards90 | 54/200 | 0.014 | 0.013 | 0.000 [−0.034, 0.036] |
| strict | GK | conceded90_on | 8/102 | 0.114 | 0.097 | 0.017 [−0.244, 0.214] |
| strict | GK | clean_sheet_rate | 8/102 | −0.043 | −0.038 | −0.005 [−0.070, 0.087] |
| strict | GK | minutes | 8/102 | −264 | 255 | −519 [−1198, −93.9] |
| strict | GK | starts | 8/102 | −2.62 | 2.75 | −5.38 [−12.8, −0.860] |
| strict | GK | cards90 | 8/102 | −0.052 | −0.002 | −0.050 [−0.113, 0.009] |
| loose | DEF | conceded90_on | 401/416 | 0.079 | 0.027 | 0.053 [0.014, 0.090] |
| loose | DEF | clean_sheet_rate | 401/416 | −0.023 | −0.008 | −0.015 [−0.030, −0.001] |
| loose | DEF | minutes | 401/416 | −12.2 | 22.0 | −34.3 [−99.3, 32.9] |
| loose | DEF | starts | 401/416 | −0.035 | 0.311 | −0.346 [−1.13, 0.411] |
| loose | DEF | cards90 | 401/416 | 0.003 | 0.003 | 0.000 [−0.015, 0.014] |
| loose | MID | ga90 | 271/281 | −0.007 | −0.003 | −0.005 [−0.024, 0.015] |
| loose | MID | gd90_on | 271/281 | −0.199 | −0.048 | −0.151 [−0.220, −0.086] |
| loose | MID | minutes | 271/281 | −60.8 | 26.9 | −87.7 [−164, −7.16] |
| loose | MID | starts | 271/281 | −0.583 | 0.315 | −0.898 [−1.85, 0.062] |
| loose | MID | cards90 | 271/281 | 0.008 | 0.002 | 0.005 [−0.011, 0.022] |
| loose | FWD | ga90 | 193/200 | −0.017 | −0.015 | −0.002 [−0.034, 0.029] |
| loose | FWD | minutes | 193/200 | 5.78 | 14.4 | −8.59 [−103, 81.8] |
| loose | FWD | starts | 193/200 | −0.244 | 0.109 | −0.352 [−1.50, 0.875] |
| loose | FWD | cards90 | 193/200 | 0.019 | 0.003 | 0.016 [−0.002, 0.033] |
| loose | GK | conceded90_on | 101/102 | 0.128 | 0.033 | 0.096 [0.028, 0.159] |
| loose | GK | clean_sheet_rate | 101/102 | −0.049 | −0.010 | −0.039 [−0.065, −0.013] |
| loose | GK | minutes | 101/102 | −89.6 | 17.0 | −107 [−245, 26.0] |
| loose | GK | starts | 101/102 | −0.980 | 0.192 | −1.17 [−2.63, 0.350] |
| loose | GK | cards90 | 101/102 | 0.001 | −0.000 | 0.001 [−0.014, 0.017] |

### 6.6 January split (H1 = league games before 1 January, H2 = from 1 January; a half needs 450+ minutes)

| Pos | Measure | Final season H1 | Final season H2 | Placebo H1 | Placebo H2 |
|---|---|---|---|---|---|
| DEF | conceded90_on | 0.094 [0.057, 0.134] (n=392) | 0.102 [0.060, 0.146] (n=355) | 0.052 [0.002, 0.100] (n=215) | 0.001 [−0.048, 0.053] (n=209) |
| DEF | clean_sheet_rate | −0.026 [−0.040, −0.012] (n=392) | −0.028 [−0.044, −0.011] (n=355) | −0.013 [−0.033, 0.007] (n=215) | 0.005 [−0.017, 0.025] (n=209) |
| MID | ga90 | −0.003 [−0.024, 0.019] (n=269) | −0.005 [−0.026, 0.016] (n=232) | −0.012 [−0.041, 0.019] (n=140) | 0.008 [−0.020, 0.036] (n=140) |
| MID | gd90_on | −0.205 [−0.278, −0.134] (n=269) | −0.138 [−0.218, −0.055] (n=232) | −0.050 [−0.150, 0.051] (n=140) | −0.029 [−0.129, 0.058] (n=140) |
| FWD | ga90 | −0.014 [−0.046, 0.017] (n=190) | −0.018 [−0.055, 0.020] (n=159) | 0.041 [−0.012, 0.096] (n=87) | −0.021 [−0.064, 0.029] (n=89) |
| GK | conceded90_on | 0.072 [0.006, 0.143] (n=97) | 0.141 [0.060, 0.225] (n=82) | −0.026 [−0.122, 0.081] (n=47) | −0.013 [−0.114, 0.080] (n=45) |
| GK | clean_sheet_rate | −0.024 [−0.046, −0.003] (n=97) | −0.029 [−0.060, 0.003] (n=82) | 0.006 [−0.033, 0.044] (n=47) | 0.022 [−0.021, 0.067] (n=45) |

### 6.7 Robustness: main effect under other choices (Transfermarkt measures)

Columns: the main run, then other minute floors (sample size changes), the model without market value, and contracted = stayed or sold for a fee. Cells are effect [95% CI] (n).

| Pos | Measure | Main (900 min) | 600 min | 1,350 min | 1,800 min | No market value | Stayed or sold |
|---|---|---|---|---|---|---|---|
| DEF | conceded90_on | 0.104 [0.074, 0.133] (416) | 0.099 [0.067, 0.129] (501) | 0.079 [0.045, 0.112] (300) | 0.091 [0.049, 0.132] (168) | 0.100 [0.070, 0.129] (416) | 0.100 [0.071, 0.129] (416) |
| DEF | clean_sheet_rate | −0.028 [−0.039, −0.017] (416) | −0.026 [−0.036, −0.015] (501) | −0.026 [−0.038, −0.014] (300) | −0.024 [−0.038, −0.010] (168) | −0.029 [−0.040, −0.018] (416) | −0.027 [−0.038, −0.017] (416) |
| DEF | minutes | −78.8 [−129, −27.0] (416) | −112 [−167, −59.9] (501) | −83.6 [−132, −33.6] (300) | −49.7 [−102, 4.45] (168) | −79.3 [−131, −26.6] (416) | −84.9 [−136, −33.2] (416) |
| DEF | starts | −0.791 [−1.39, −0.165] (416) | −1.25 [−1.86, −0.591] (501) | −0.870 [−1.45, −0.339] (300) | −0.551 [−1.19, 0.072] (168) | −0.846 [−1.45, −0.224] (416) | −0.944 [−1.55, −0.344] (416) |
| DEF | cards90 | −0.002 [−0.014, 0.010] (416) | −0.001 [−0.011, 0.010] (501) | 0.002 [−0.009, 0.015] (300) | 0.002 [−0.012, 0.017] (168) | −0.002 [−0.013, 0.010] (416) | −0.001 [−0.013, 0.011] (416) |
| MID | ga90 | −0.003 [−0.019, 0.014] (281) | −0.014 [−0.028, 0.002] (349) | −0.003 [−0.021, 0.015] (178) | −0.004 [−0.029, 0.020] (92) | −0.007 [−0.023, 0.010] (281) | −0.004 [−0.019, 0.013] (281) |
| MID | gd90_on | −0.191 [−0.251, −0.134] (281) | −0.186 [−0.239, −0.133] (349) | −0.175 [−0.244, −0.108] (178) | −0.176 [−0.256, −0.095] (92) | −0.199 [−0.259, −0.142] (281) | −0.176 [−0.234, −0.119] (281) |
| MID | minutes | −121 [−183, −60.9] (281) | −122 [−177, −62.8] (349) | −74.8 [−144, −9.85] (178) | −71.3 [−142, 6.64] (92) | −126 [−187, −64.8] (281) | −132 [−193, −72.2] (281) |
| MID | starts | −1.33 [−2.03, −0.635] (281) | −1.33 [−2.07, −0.673] (349) | −0.807 [−1.60, −0.029] (178) | −0.758 [−1.58, 0.077] (92) | −1.42 [−2.12, −0.734] (281) | −1.59 [−2.31, −0.868] (281) |
| MID | cards90 | −0.001 [−0.014, 0.012] (281) | −0.004 [−0.017, 0.009] (349) | −0.001 [−0.017, 0.015] (178) | −0.010 [−0.030, 0.011] (92) | −0.002 [−0.015, 0.011] (281) | −0.001 [−0.013, 0.013] (281) |
| FWD | ga90 | −0.029 [−0.054, −0.002] (200) | −0.019 [−0.042, 0.005] (253) | −0.023 [−0.054, 0.007] (122) | −0.002 [−0.043, 0.039] (63) | −0.029 [−0.054, −0.002] (200) | −0.032 [−0.055, −0.007] (200) |
| FWD | minutes | −42.7 [−119, 33.6] (200) | −91.7 [−160, −20.0] (253) | −85.3 [−171, −1.32] (122) | −27.4 [−128, 73.7] (63) | −45.8 [−121, 28.5] (200) | −77.2 [−148, −4.69] (200) |
| FWD | starts | −0.646 [−1.62, 0.278] (200) | −1.19 [−2.02, −0.267] (253) | −1.31 [−2.33, −0.241] (122) | −0.759 [−1.88, 0.394] (63) | −0.741 [−1.69, 0.183] (200) | −1.05 [−1.96, −0.118] (200) |
| FWD | cards90 | 0.009 [−0.004, 0.022] (200) | 0.008 [−0.007, 0.023] (253) | 0.008 [−0.008, 0.024] (122) | 0.020 [−0.001, 0.043] (63) | 0.009 [−0.004, 0.022] (200) | 0.006 [−0.008, 0.018] (200) |
| GK | conceded90_on | 0.110 [0.056, 0.167] (102) | 0.092 [0.040, 0.149] (116) | 0.094 [0.037, 0.151] (80) | 0.110 [0.049, 0.175] (66) | 0.119 [0.066, 0.175] (102) | 0.115 [0.054, 0.176] (102) |
| GK | clean_sheet_rate | −0.031 [−0.051, −0.012] (102) | −0.022 [−0.041, −0.003] (116) | −0.025 [−0.044, −0.004] (80) | −0.032 [−0.052, −0.014] (66) | −0.030 [−0.049, −0.012] (102) | −0.028 [−0.048, −0.009] (102) |
| GK | minutes | −103 [−222, 14.3] (102) | −64.2 [−185, 56.2] (116) | −12.7 [−102, 76.6] (80) | −49.8 [−145, 40.8] (66) | −111 [−224, 0.627] (102) | −119 [−237, −4.83] (102) |
| GK | starts | −1.38 [−2.65, −0.058] (102) | −0.750 [−2.06, 0.576] (116) | −0.148 [−1.22, 0.857] (80) | −0.728 [−1.81, 0.312] (66) | −1.20 [−2.39, 0.023] (102) | −1.45 [−2.73, −0.129] (102) |
| GK | cards90 | 0.008 [−0.003, 0.019] (102) | 0.006 [−0.004, 0.016] (116) | 0.010 [−0.001, 0.022] (80) | 0.006 [−0.006, 0.019] (66) | 0.008 [−0.003, 0.019] (102) | 0.008 [−0.003, 0.019] (102) |

### 6.8 FIFA contract-year check

EA FIFA 15 to 22 game files (seasons 2014-15 to 2021-22) list each player's contract end year. Matched to Transfermarkt by exact birth date and name.

| Group | Rows | With a FIFA contract year | Listed as final contract year | Share |
|---|---|---|---|---|
| Contracted rows | 8807 | 7874 | 1392 | 17.7% |
| Free-agent final seasons | 516 | 419 | 351 | 83.8% |

The contracted rows that FIFA lists as a final contract year (players who renewed, or FIFA was out of date) sit in the comparison group in the main run. Re-run without them:

| Pos | Measure | Main effect | Main effect, FIFA final-year contracted rows removed | Placebo | Placebo, same removal |
|---|---|---|---|---|---|
| DEF | conceded90_on | 0.104 [0.074, 0.133] | 0.091 [0.061, 0.121] | 0.033 [−0.003, 0.070] | 0.024 [−0.012, 0.062] |
| DEF | clean_sheet_rate | −0.028 [−0.039, −0.017] | −0.027 [−0.038, −0.016] | −0.010 [−0.024, 0.005] | −0.009 [−0.023, 0.006] |
| DEF | minutes | −78.8 [−129, −27.0] | −74.6 [−127, −22.4] | 2.01 [−72.6, 74.6] | −3.43 [−76.6, 67.5] |
| DEF | starts | −0.791 [−1.39, −0.165] | −0.838 [−1.45, −0.223] | −0.058 [−0.907, 0.794] | −0.149 [−0.953, 0.682] |
| DEF | cards90 | −0.002 [−0.014, 0.010] | −0.002 [−0.014, 0.009] | −0.006 [−0.020, 0.009] | −0.006 [−0.021, 0.010] |
| MID | ga90 | −0.003 [−0.019, 0.014] | −0.003 [−0.018, 0.015] | 0.005 [−0.016, 0.024] | 0.007 [−0.014, 0.027] |
| MID | gd90_on | −0.191 [−0.251, −0.134] | −0.176 [−0.236, −0.119] | −0.043 [−0.121, 0.031] | −0.030 [−0.107, 0.045] |
| MID | minutes | −121 [−183, −60.9] | −118 [−181, −58.4] | −2.08 [−83.0, 80.5] | 17.3 [−66.0, 101] |
| MID | starts | −1.33 [−2.03, −0.635] | −1.29 [−2.02, −0.588] | −0.088 [−1.06, 0.882] | 0.035 [−0.913, 1.01] |
| MID | cards90 | −0.001 [−0.014, 0.012] | −0.003 [−0.016, 0.010] | −0.006 [−0.023, 0.013] | −0.009 [−0.027, 0.009] |
| FWD | ga90 | −0.029 [−0.054, −0.002] | −0.023 [−0.046, 0.003] | 0.002 [−0.034, 0.040] | 0.001 [−0.037, 0.040] |
| FWD | minutes | −42.7 [−119, 33.6] | −63.3 [−137, 7.09] | 44.8 [−78.6, 155] | 31.7 [−83.8, 141] |
| FWD | starts | −0.646 [−1.62, 0.278] | −0.950 [−1.88, −0.039] | 0.644 [−0.749, 1.97] | 0.697 [−0.722, 1.99] |
| FWD | cards90 | 0.009 [−0.004, 0.022] | 0.009 [−0.004, 0.022] | −0.012 [−0.033, 0.009] | −0.009 [−0.030, 0.013] |
| GK | conceded90_on | 0.110 [0.056, 0.167] | 0.109 [0.052, 0.166] | 0.017 [−0.069, 0.099] | 0.001 [−0.085, 0.084] |
| GK | clean_sheet_rate | −0.031 [−0.051, −0.012] | −0.028 [−0.047, −0.009] | 0.007 [−0.019, 0.032] | 0.007 [−0.019, 0.035] |
| GK | minutes | −103 [−222, 14.3] | −109 [−222, 3.18] | 79.3 [−36.9, 188] | 114 [−7.22, 228] |
| GK | starts | −1.38 [−2.65, −0.058] | −1.09 [−2.41, 0.208] | 0.555 [−0.769, 1.72] | 1.34 [−0.075, 2.67] |
| GK | cards90 | 0.008 [−0.003, 0.019] | 0.008 [−0.003, 0.019] | 0.007 [−0.010, 0.025] | 0.007 [−0.011, 0.026] |

### 6.9 National-team status (FIFA 15 to 22, seasons 2014-15 to 2021-22)

| Group | Rows | With FIFA record | In national squad | Share in squad | Mean international reputation (1-5) |
|---|---|---|---|---|---|
| Contracted rows | 8807 | 7923 | 1862 | 23.5% | 1.58 |
| Free-agent final seasons | 516 | 421 | 68 | 16.2% | 1.42 |
| Placebo rows | 328 | 288 | 62 | 21.5% | 1.54 |

Main effect on FIFA-covered rows only, with the deck's inputs and with national squad + international reputation added as inputs:

| Pos | Measure | n | Deck inputs | + national-team inputs |
|---|---|---|---|---|
| DEF | conceded90_on | 175 | 0.116 [0.072, 0.159] | 0.117 [0.074, 0.161] |
| DEF | clean_sheet_rate | 175 | −0.036 [−0.052, −0.019] | −0.035 [−0.051, −0.019] |
| DEF | minutes | 175 | −64.7 [−146, 18.4] | −63.2 [−146, 19.8] |
| DEF | starts | 175 | −0.624 [−1.58, 0.297] | −0.681 [−1.63, 0.250] |
| DEF | cards90 | 175 | −0.004 [−0.020, 0.013] | −0.004 [−0.019, 0.013] |
| MID | ga90 | 107 | 0.014 [−0.010, 0.040] | 0.016 [−0.009, 0.042] |
| MID | gd90_on | 107 | −0.113 [−0.205, −0.019] | −0.107 [−0.201, −0.012] |
| MID | minutes | 107 | −178 [−280, −75.1] | −177 [−278, −72.4] |
| MID | starts | 107 | −1.76 [−2.88, −0.518] | −1.90 [−3.03, −0.634] |
| MID | cards90 | 107 | −0.007 [−0.031, 0.019] | −0.006 [−0.030, 0.019] |
| FWD | ga90 | 85 | −0.024 [−0.059, 0.011] | −0.024 [−0.059, 0.012] |
| FWD | minutes | 85 | −26.7 [−149, 106] | −32.3 [−155, 101] |
| FWD | starts | 85 | −0.568 [−2.10, 0.936] | −0.634 [−2.14, 0.900] |
| FWD | cards90 | 85 | 0.016 [−0.006, 0.038] | 0.015 [−0.006, 0.037] |
| GK | conceded90_on | 54 | 0.058 [−0.020, 0.140] | 0.060 [−0.018, 0.142] |
| GK | clean_sheet_rate | 54 | 0.000 [−0.023, 0.023] | 0.000 [−0.023, 0.024] |
| GK | minutes | 54 | −55.8 [−227, 110] | −68.3 [−245, 97.5] |
| GK | starts | 54 | −0.710 [−2.62, 1.16] | −0.841 [−2.76, 1.05] |
| GK | cards90 | 54 | 0.008 [−0.006, 0.021] | 0.008 [−0.006, 0.022] |

Split by squad status (second run). In-squad cells are small:

| Test | Pos | Measure | In national squad | Not in national squad |
|---|---|---|---|---|
| final season | DEF | conceded90_on | 0.093 [0.018, 0.166] (n=28) | 0.121 [0.068, 0.172] (n=147) |
| final season | DEF | clean_sheet_rate | −0.037 [−0.082, 0.009] (n=28) | −0.035 [−0.052, −0.017] (n=147) |
| final season | DEF | minutes | −117 [−353, 132] (n=28) | −53.0 [−142, 35.5] (n=147) |
| final season | DEF | starts | −1.31 [−3.82, 1.35] (n=28) | −0.561 [−1.58, 0.461] (n=147) |
| final season | DEF | cards90 | −0.009 [−0.047, 0.030] (n=28) | −0.003 [−0.021, 0.016] (n=147) |
| final season | MID | ga90 | 0.022 [−0.067, 0.120] (n=11) | 0.015 [−0.012, 0.040] (n=96) |
| final season | MID | gd90_on | −0.154 [−0.413, 0.095] (n=11) | −0.101 [−0.203, −0.002] (n=96) |
| final season | MID | minutes | −59.3 [−375, 252] (n=11) | −190 [−303, −80.5] (n=96) |
| final season | MID | starts | −0.757 [−4.71, 2.83] (n=11) | −2.03 [−3.31, −0.650] (n=96) |
| final season | MID | cards90 | 0.014 [−0.068, 0.112] (n=11) | −0.008 [−0.033, 0.017] (n=96) |
| final season | FWD | ga90 | −0.072 [−0.159, 0.024] (n=15) | −0.014 [−0.049, 0.022] (n=70) |
| final season | FWD | minutes | −109 [−386, 180] (n=15) | −15.9 [−155, 122] (n=70) |
| final season | FWD | starts | −1.69 [−5.06, 1.76] (n=15) | −0.407 [−2.13, 1.31] (n=70) |
| final season | FWD | cards90 | 0.021 [−0.022, 0.067] (n=15) | 0.014 [−0.010, 0.038] (n=70) |
| final season | GK | conceded90_on | 0.039 [−0.101, 0.195] (n=14) | 0.068 [−0.026, 0.160] (n=40) |
| final season | GK | clean_sheet_rate | 0.001 [−0.050, 0.052] (n=14) | −0.000 [−0.028, 0.025] (n=40) |
| final season | GK | minutes | −141 [−642, 304] (n=14) | −43.0 [−211, 135] (n=40) |
| final season | GK | starts | −1.85 [−7.35, 3.04] (n=14) | −0.488 [−2.42, 1.33] (n=40) |
| final season | GK | cards90 | −0.018 [−0.041, 0.007] (n=14) | 0.017 [0.001, 0.033] (n=40) |
| placebo (season before) | DEF | conceded90_on | 0.027 [−0.091, 0.147] (n=25) | 0.021 [−0.025, 0.073] (n=107) |
| placebo (season before) | DEF | clean_sheet_rate | 0.029 [−0.025, 0.083] (n=25) | −0.006 [−0.025, 0.011] (n=107) |
| placebo (season before) | DEF | minutes | −55.1 [−272, 176] (n=25) | 51.6 [−75.1, 173] (n=107) |
| placebo (season before) | DEF | starts | −0.317 [−2.83, 2.18] (n=25) | 0.498 [−0.891, 1.83] (n=107) |
| placebo (season before) | DEF | cards90 | −0.005 [−0.050, 0.041] (n=25) | 0.007 [−0.015, 0.030] (n=107) |
| placebo (season before) | MID | ga90 | −0.006 [−0.082, 0.076] (n=13) | −0.007 [−0.037, 0.022] (n=65) |
| placebo (season before) | MID | gd90_on | −0.097 [−0.325, 0.141] (n=13) | −0.014 [−0.130, 0.100] (n=65) |
| placebo (season before) | MID | minutes | 139 [−146, 397] (n=13) | −41.8 [−163, 82.9] (n=65) |
| placebo (season before) | MID | starts | 1.64 [−1.66, 4.72] (n=13) | −0.937 [−2.50, 0.521] (n=65) |
| placebo (season before) | MID | cards90 | 0.015 [−0.054, 0.090] (n=13) | −0.015 [−0.041, 0.011] (n=65) |
| placebo (season before) | FWD | ga90 | 0.009 [−0.088, 0.097] (n=15) | 0.015 [−0.045, 0.076] (n=39) |
| placebo (season before) | FWD | minutes | −209 [−613, 217] (n=15) | 20.3 [−149, 174] (n=39) |
| placebo (season before) | FWD | starts | −2.60 [−7.21, 2.07] (n=15) | 0.143 [−1.96, 2.00] (n=39) |
| placebo (season before) | FWD | cards90 | −0.061 [−0.092, −0.027] (n=15) | 0.000 [−0.034, 0.036] (n=39) |
| placebo (season before) | GK | conceded90_on | −0.055 [−0.238, 0.139] (n=9) | 0.063 [−0.027, 0.163] (n=15) |
| placebo (season before) | GK | clean_sheet_rate | 0.036 [−0.029, 0.111] (n=9) | −0.039 [−0.069, −0.008] (n=15) |
| placebo (season before) | GK | minutes | 60.1 [−380, 416] (n=9) | 184 [26.7, 349] (n=15) |
| placebo (season before) | GK | starts | 0.397 [−4.17, 4.60] (n=9) | 1.84 [0.106, 3.60] (n=15) |
| placebo (season before) | GK | cards90 | 0.013 [−0.018, 0.044] (n=9) | −0.015 [−0.036, 0.007] (n=15) |


---

## 7. What the 22 Oct lecture says that bears on this project

Source: "Sports Data and Decision Making", Divyanshu Jain, DSEB, Plaksha University, 2026 (slides `Sports_22Oct.pdf`). Its section titled **"The Next Contract"** is this project's topic; the closing slides on incentives and measurement are also covered below. This section reports what the slides say. It does not say how the project's numbers relate to them; that is the group's job.

### 7.1 "The Next Contract" (slides 35 to 52)

**What fans believe (slide 36):** players push hard in the last year of a contract, when the next one is on the line; players ease off once a long, guaranteed deal is signed.

**Krautmann and Donley (2009), baseball (slides 37 to 43)**
- 108 MLB batters who signed new contracts as free agents before the 2005 and 2006 seasons. 15 signed for four years or more, 61 for one year.
- Idea: compare what a club expected with what it got. If long deals make players ease off, long-deal players should fall further short.
- Two measures of what a player gives:
    - OPS (on-base percentage plus slugging). Expected = average of the last three seasons.
    - Value to the club. Actual = the player's on-base and slugging turned into runs, and runs into club revenue. Expected = the wage the market agreed to pay.
- Table 1 (averages, OPS × 1,000):

| | Four years or more | One year |
|---|---|---|
| OPS expected | 829 | 731 |
| OPS actual | 803 | 699 |
| Wage ($ million) | 10.94 | 1.97 |
| Value actually added ($ million) | 6.78 | 2.50 |

- Lecture's reading of the OPS row: one-year players fell short by about as much as long-deal players. Players are signed after good seasons, good seasons are partly luck, so the next one is usually a little worse whatever the contract (regression to the mean).
- Figure 1: predicted shortfall in value to the club rises with contract length ("the longer the guarantee, the bigger the gap"). Read off the chart: about −4 ($m) at 0 years, about 0 at 3 years, about +6 at 7 years.
- "Two readings" (slides 41 to 43): the value measure is built from the same batting numbers as OPS; only the benchmark differs (past OPS in one test, the wage in the other). So the value gap says long-deal players were paid well above what their batting brought in, while their batting did not drop more than anyone else's. Either clubs paid for things batting numbers miss (fans who come to watch), or clubs paid too much: a free-agent signing is an auction won by the club that valued the player most (winner's curse). The slide's bold line: **"Whether long deals look like easing off depends on what you count, and what you compare it with."**

**Frick (2011), German football (slides 44 to 49)**
- Bundesliga, 1998-99 to 2002-03, 760 regular players.
- Performance = the grade *Kicker* magazine gives every player after every match, from 1 (exceptional) to 6 (very poor). Lower is better.
- Compares a player's last contract year with the earlier years of the **same** contract.
- Table 6 (holds fixed goals, cards, age, experience, position and the team's average grade):

| Effect on the season's average grade | Estimate | t |
|---|---|---|
| Each extra year left on the contract | +0.019 | 2.70 |
| Last year of the contract | −0.041 | −2.85 |

- Lecture's summary: grades improve by about 2 to 3 per cent a year as the contract runs down, and vary less as renegotiation nears.
- "Who gives the grade" (slides 48 and 49): journalists. In Frick's own table every goal improves the grade. So better grades in the last year can mean more effort, or effort moved towards what the grader notices. Frick raises this point in the paper.

**Butler, Farnell and Simmons (2024), what football pays for (slides 50 and 51)**
- Premier League and Serie A, 2018-19 to 2021-22, players in the first year of a new contract.
- Goals and assists predict both a player's pay and the team's points.
- Creating chances and passing the ball forward predict points more than pay.
- Defensive work is largely unpaid.
- Slide's line: "If pay follows goals, a player in the last year of a contract has a reason to chase goals."

**"A study for the football question" (slide 52), verbatim points**
- The question "do footballers play better in the last season of their contract?" has answers. Frick says yes, in Germany, on grades.
- What is still open: (a) in the last year, do players raise the numbers that get paid (goals, assists) more than the team work that does not (tackles, chances created, passes forward)? (b) Do several measures agree on the same players? (c) Do players who renew behave differently from players about to leave?

Where each open question has material in the repo (a list of files, not a finding):

| Slide 52 question | Measures or files that exist | Status |
|---|---|---|
| (a) Paid numbers vs unpaid team work | Paid: `ga90`, `np_ga90`. Team work: FBref `tkl_int90`, `prog90`, `sca90`, `recov90`; Understat `key_passes90`, `xa90`, `xgchain90`, `xgbuildup90`. All in `effect_main.csv` and `test2_placebo.csv` | Effects computed per measure (tables 6.1, 6.2, 6.4). No test comparing paid against unpaid measures has been run. FBref n = 60 to 123, Understat n = 35 to 127 |
| (b) Do several measures agree on the same players? | `predictions_all_rows.csv.gz` holds every row's actual and predicted value per measure, keyed by `player_id` and `season` | Not computed yet |
| (c) Renewers vs players about to leave | `fifa_contract_check.csv`: 1,392 contracted rows that FIFA lists as a final contract year (renewed, or FIFA out of date). `robustness_fifa_control.csv` drops them from the comparison group | Renewers have not been run as their own group. This is also the slide-10 question to the instructor |

Design differences between Frick and this project, for the paper's literature section (facts only):

| | Frick (2011) | This project |
|---|---|---|
| League, years | Bundesliga, 1998-99 to 2002-03 | 21 European leagues, final seasons 2013-14 to 2025-26 |
| Players | 760 regulars | 999 free-agent final seasons (885 players) |
| Performance measure | *Kicker* journalist grade | Counted match data (goals, on-pitch goals, minutes, xG, FBref actions, ...) |
| Who is in the final year | Contract data | Inferred from a €0 permanent summer move |
| Comparison | Same player's earlier years of the same contract | Prediction from contracted players, plus placebo season and DiD |

### 7.2 Ideas from the close of the lecture (slides 53 to 65)

- **Players and their numbers (slides 53 and 54):** "Players respond to their own rewards. ... Footballers play better as a contract runs out." And: "They respond to the number that is counted, not to everything the team needs. ... The grade and the goals, not the defending nobody pays for."
- **Multitasking problem, Holmström and Milgrom (1991)** (slides 55 and 56): a job has many parts; only some are counted in the reward; effort moves towards the counted parts and away from the rest. Pay for performance works when the measure is close to what you value.
- **"Before you reward a number" (slide 57):** 1. What do I actually want? 2. Where does the number come apart from it (cliffs, parts of the job the number ignores)? 3. Smooth the cliff, or add a second number for the part the first ignores. 4. To judge whether a scheme worked, look at more than one measure.
- **Teacher bonuses, outside sport (slides 58 to 64):** Kenya (Glewwe, Ilias and Kremer, "Teacher Incentives"): scores rose while the programme ran, teachers ran more test-prep sessions, attendance, homework and teaching methods did not change, and the gains disappeared once it ended. Andhra Pradesh (Muralidharan and Sundararaman 2011): bonus of about 3% of annual pay on improvement in externally set tests with understanding questions; after two years scores were 0.28 SD higher in maths and 0.16 SD in language, including on understanding questions and on subjects with no bonus.
- Closing line (slide 65): "People deliver the number you reward, not the thing you meant by it."

### 7.3 References

On the lecture's reading list (slide 67), full citations:
- Krautmann, A. and T. Donley (2009), "Shirking in Major League Baseball: Revisited," *Journal of Sports Economics*, 10(3), 292-304.
- Frick, B. (2011), "Performance, Salaries, and Contract Length: Empirical Evidence from German Soccer," *International Journal of Sport Finance*, 6, 87-118.
- Muralidharan, K. and V. Sundararaman (2011), "Teacher Performance Pay: Experimental Evidence from India," *Journal of Political Economy*, 119(1), 39-77.
- Lazear, E. (2000), "Performance Pay and Productivity," *American Economic Review*, 90(5), 1346-61.

Named on the slides but **without a full citation** (look these up before citing): Butler, Farnell and Simmons (2024); Holmström and Milgrom (1991); Glewwe, Ilias and Kremer, "Teacher Incentives".

Data citations for the paper: Transfermarkt via Kaggle `davidcariboo/player-scores` (github.com/dcaribou/transfermarkt-datasets), version 679; Understat via Kaggle `codytipton/player-stats-per-game-understat`; FBref via Kaggle `emrey3lmaz/top-5-league-football-player-stats-2017-2025`; Kaggle `xfkzujqjvx97n/football-datasets`; Kaggle `stefanoleone992/fifa-22-complete-player-dataset`.

---

## 8. Open items and decisions for the group

1. **Repo access.** The code is in a private GitHub repo, `github.com/rishaand1706/contract-year-effect`. Teammates need to be added as collaborators. As of 3 Dec 2026 everything is pushed: the 999-sample results (commit `aa1cfe1`), this file and the `presentation/` folder (final decks, speaker script and the code that built them). Check: if your `results/sample_counts.csv` free-agent row adds up to 1,014 instead of 999, you have the old results.
2. **Choices still marked DECIDE in `src/config.py`** (defaults in brackets): contracted = "stayed" or "stayed or sold" [stayed; sold is a robustness variant]; clean-sheet minimum minutes [60]; January-half minimum minutes [450]; market value as a model input [on; a run without it is in robustness]; which DiD cell to report [both are reported]; injury window [1 July to 30 June, illness excluded].
3. **Renewers.** Whether players who renewed (1,392 FIFA-flagged contracted rows) should become their own comparison group, as slide 10 asked the instructor.
4. **Loan hand-check.** `results/loan_filter_handcheck.csv` lists 50 random free agents with Transfermarkt links; 0 of 50 filled in. The README calls it mostly superseded by the labelled transfer history.
5. **Understat 2024-25 and 2025-26** are missing because understat.com is offline and no mirror covers them.
6. **Not used, and why** (from the README): the labelled transfer history as a bigger sample (would give 2,875 free agents, but its €0 fee also covers unknown fees: of its €0 moves that our data also has, ours marks 63% unknown and 37% free); a shots mirror that stops in 2021; SofaScore ratings (top ~400 players per league-season only); running distance, pressures and keeper post-shot xG (no free source for these leagues and seasons); Transfermarkt `international_caps` (a 2026 total, so it counts caps won after the final season).
7. **Writing:** final paper (2,000 to 3,000 words) and final presentation. The analysis, interpretation and argument are written by the group (section 0).

---

## 9. Repo map and how to run

```
contract-year/
  README.md              every definition, source, check and open choice
  src/config.py          every setting that changes the numbers (DECIDE items)
  src/sample.py          builds free-agent, placebo and contracted rows
  src/build_panel.py     player-season panel from Transfermarkt     (~10 s)
  src/understat.py       Understat mapping and measures             (~10 s)
  src/extras.py          selection/conduct, injuries, FBref         (~30 s)
  src/analysis.py        models, tests 1-3, January split, robustness (~20 min;
                         --quick = main + checks only ~2 min; --robustness ~15 min)
  src/fifa_contracts.py  FIFA contract-year check                   (~3 min)
  src/national_team.py   FIFA national-squad check                  (~3 min)
  src/handcheck.py       50 free agents to check by hand
  results/               all output tables (listed below)
  data/                  NOT in git (~2 GB): raw/, ext/, processed/
```

Run in this order from `src/` with Python that has pandas, scikit-learn 1.8 and pyarrow: `build_panel.py`, `understat.py`, `extras.py`, `analysis.py`, `fifa_contracts.py`, `national_team.py`. Output to a redirected log is block-buffered, so a log with no "done:" line does not mean the run died.

Data downloads (no Kaggle login needed), each unzipped into its own folder:
- `curl -L -o ps.zip "https://www.kaggle.com/api/v1/datasets/download/davidcariboo/player-scores?datasetVersionNumber=679"` → `data/raw/`
- `https://www.kaggle.com/api/v1/datasets/download/<owner>/<slug>` for the other four datasets → `data/ext/<owner>_<slug>/`

Results files:

| File | Contents |
|---|---|
| `effect_main.csv` | Final-year effect per position and measure |
| `test1_cross_validation.csv` | Test 1 on held-out contracted players |
| `test2_placebo.csv` | Test 2, season before the final one |
| `test3_did.csv` | Test 3, DiD, strict and loose cells |
| `january_split.csv` | Effect and placebo for each half of the season |
| `robustness.csv` | 600 / 1,350 / 1,800 minutes, no market value, stayed or sold |
| `predictions_all_rows.csv.gz` | Every row's actual and predicted value |
| `fifa_contract_check.csv`, `robustness_fifa_control.csv`, `test2_placebo_fifa_control.csv` | FIFA contract-year check and reruns |
| `national_coverage.csv`, `robustness_national.csv`, `test2_placebo_national.csv`, `national_split.csv` | National-team check |
| `sample_counts.csv`, `free_agents_by_final_season.csv` | Sample sizes |
| `loan_filter_handcheck.csv` | Hand-check sheet |
| `understat_mapping_check.csv`, `fbref_mapping_check.csv` | Weakest name matches, for a look by hand |

---

## 10. Glossary

- **Per 90:** a count divided by minutes played, times 90.
- **On the pitch:** only goals (or xG) scored and conceded while the player was on, rebuilt from substitutions, red cards and goal minutes.
- **xG / npxG:** expected goals, the chance a shot goes in given where and how it was taken; npxG leaves out penalties.
- **xA:** expected assists, the xG of shots a player's pass set up.
- **xGChain:** xG of every attack the player was involved in. **xGBuildup:** the same without the final shot and the pass before it.
- **Shot-creating actions (FBref):** the two offensive actions directly before a shot.
- **Progressive carries and passes (FBref):** moves that take the ball substantially towards the opponent's goal.
- **Cross-fitting:** each row is predicted by a model trained on the other folds of players, never on that player.
- **Bootstrap CI:** resample players 2,000 times, recompute the mean each time, take the middle 95%.
- **Placebo test:** run the same comparison where no effect should exist (here, the season before the final one).
- **Difference-in-differences (DiD):** the free agent's change over two seasons minus matched contracted players' change over the same seasons.
- **Pre-contract:** an agreement a player can sign with a new club from January when his contract ends in June.
- **Bosman ruling (1995):** lets players in the EU move for free once their contract ends.
