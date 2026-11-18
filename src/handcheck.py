"""Random free agents for the group to hand-check on Transfermarkt.

For each row, open the link and check that the move really was the player
leaving after his contract ran out (not a loan, loan return or undisclosed fee).
"""
import numpy as np

import config as C
from sample import build

N = 50

rows, free = build(verbose=False)
fa = rows[rows.group == "fa"][["player_id", "season", "club_id"]]
moves = free.rename(columns={"after_season": "season", "from_club_id": "club_id"})
x = fa.merge(moves, on=["player_id", "season", "club_id"]).drop_duplicates(["player_id", "season"])
x = x.sample(N, random_state=C.SEED).sort_values("transfer_date")
urls = rows.drop_duplicates("player_id").set_index("player_id").url
x["transfermarkt_transfers_page"] = x.player_id.map(urls).str.replace("/profil/", "/transfers/", regex=False)
x["final_season"] = x.season.astype(str) + "-" + (x.season + 1).astype(str).str[-2:]
out = x[["player_name", "final_season", "from_club_name", "to_club_name", "transfer_date",
         "transfermarkt_transfers_page"]].copy()
out["transfer_date"] = out.transfer_date.dt.date
out["real_free_transfer (Y/N)"] = ""
out["checked_by"] = ""
out["note"] = ""
path = C.RESULTS / "loan_filter_handcheck.csv"
out.to_csv(path, index=False)
print(f"wrote {len(out)} rows to {path}")
