"""
Venue chase difficulty from a ball-by-ball match dataset.

The dataset is not bundled (licence and size). Drop a `matches.csv` with at
least the columns venue, team2, winner and result into backend/data/ — the
IPL "matches.csv" from Kaggle works as-is — and the page fills itself in.
Nothing is invented when the file is missing.
"""

import csv
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "matches.csv"
REQUIRED = {"venue", "team2", "winner"}
MIN_MATCHES = 5


def _difficulty(rate: float) -> str:
    if rate > 55:
        return "Easy"
    if rate > 40:
        return "Medium"
    return "Hard"


def venue_stats(path: Path = DATA_FILE, min_matches: int = MIN_MATCHES) -> dict:
    if not path.exists():
        return {"available": False,
                "reason": "No match dataset found. Add backend/data/matches.csv "
                          "(columns: venue, team2, winner, result) to see venue difficulty."}

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED - set(reader.fieldnames or [])
        if missing:
            return {"available": False,
                    "reason": f"matches.csv is missing column(s): {', '.join(sorted(missing))}."}
        tally: dict[str, list[int]] = {}
        for row in reader:
            venue, winner, chaser = (row.get(k, "").strip() for k in ("venue", "winner", "team2"))
            if not venue or not winner or not chaser or row.get("result", "").strip().lower() == "no result":
                continue
            played, chased = tally.setdefault(venue, [0, 0])
            tally[venue] = [played + 1, chased + (winner == chaser)]

    rows = []
    for venue, (played, chased) in tally.items():
        if played < min_matches:
            continue
        rate = round(chased / played * 100, 1)
        rows.append({"venue": venue, "matches": played, "chase_wins": chased,
                     "chase_success": rate, "difficulty": _difficulty(rate)})
    rows.sort(key=lambda r: r["chase_success"])
    return {"available": True, "venues": rows, "min_matches": min_matches}
