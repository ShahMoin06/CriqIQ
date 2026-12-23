"""
Playing XI selection as a constraint-satisfaction / optimisation problem.

Variables  one include/exclude decision per player in the pool
Constraints
    exactly 11 players
    total credits      <= budget          (default 100)
    overseas players   <= max_overseas    (default 4)
    role counts within ROLE_LIMITS (e.g. 1-2 wicket-keepers)
    locked players are in, excluded players are out
Objective  maximise the sum of player ratings

Search: depth-first backtracking over players ordered by rating, with
  * forward checking  - prune a branch when the remaining players can no
    longer fill a role minimum or the remaining slots within budget;
  * branch and bound  - prune when even the best remaining players could not
    beat the best XI found so far.
Both prunings are exact, so the returned XI is optimal (tests compare it with
brute force on a small pool).
"""

import csv
from dataclasses import dataclass, field
from pathlib import Path

TEAM_SIZE = 11
ROLE_LIMITS = {
    "Wicket-keeper": (1, 2),
    "Batter": (3, 5),
    "All-rounder": (1, 4),
    "Bowler": (3, 5),
}
DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "players.csv"


@dataclass(frozen=True)
class Player:
    name: str
    role: str
    overseas: bool
    credits: float
    rating: int


@dataclass
class Selection:
    found: bool
    team: list = field(default_factory=list)
    total_rating: int = 0
    total_credits: float = 0.0
    overseas: int = 0
    role_counts: dict = field(default_factory=dict)
    nodes: int = 0
    pruned: int = 0
    reason: str = ""

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["team"] = [p.__dict__ for p in self.team]
        return d


def load_players(path: Path = DATA_FILE) -> list[Player]:
    with open(path, newline="", encoding="utf-8") as f:
        return [
            Player(row["name"], row["role"], row["overseas"].strip().lower() == "yes",
                   float(row["credits"]), int(row["rating"]))
            for row in csv.DictReader(f)
        ]


def select_xi(players: list[Player], budget: float = 100.0, max_overseas: int = 4,
              locked: set[str] = frozenset(), excluded: set[str] = frozenset()) -> Selection:
    unknown = (set(locked) | set(excluded)) - {p.name for p in players}
    if unknown:
        return Selection(False, reason=f"Unknown player(s): {', '.join(sorted(unknown))}")
    if set(locked) & set(excluded):
        return Selection(False, reason="A player cannot be both locked and excluded.")

    fixed = [p for p in players if p.name in locked]
    pool = sorted((p for p in players if p.name not in locked and p.name not in excluded),
                  key=lambda p: (-p.rating, p.credits))
    n = len(pool)
    role_left = [{r: 0 for r in ROLE_LIMITS} for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        role_left[i] = dict(role_left[i + 1])
        role_left[i][pool[i].role] += 1
    cheapest = [sorted(p.credits for p in pool[i:]) for i in range(n + 1)]

    # knap[i][k][c]: best rating from k players of pool[i:] costing <= c half-credits.
    # Credits come in steps of 0.5, so this table is an exact count+budget relaxation.
    units = [round(p.credits * 2) for p in pool]
    cap = int(budget * 2 + 1e-9)
    NEG = -10**9
    knap = [[[NEG] * (cap + 1) for _ in range(TEAM_SIZE + 1)] for _ in range(n + 1)]
    knap[n][0] = [0] * (cap + 1)
    for i in range(n - 1, -1, -1):
        nxt, cur, u, rt = knap[i + 1], knap[i], units[i], pool[i].rating
        cur[0] = [0] * (cap + 1)
        for k in range(1, TEAM_SIZE + 1):
            row, skip, take = cur[k], nxt[k], nxt[k - 1]
            for c in range(cap + 1):
                v = skip[c]
                if c >= u and take[c - u] + rt > v:
                    v = take[c - u] + rt
                row[c] = v

    best = {"rating": -1, "team": None}
    stats = {"nodes": 0, "pruned": 0}
    chosen: list[Player] = list(fixed)
    counts = {r: sum(p.role == r for p in fixed) for r in ROLE_LIMITS}
    start_credits = sum(p.credits for p in fixed)
    start_overseas = sum(p.overseas for p in fixed)
    if (len(fixed) > TEAM_SIZE or start_credits > budget + 1e-9 or start_overseas > max_overseas
            or any(counts[r] > hi for r, (_, hi) in ROLE_LIMITS.items())):
        return Selection(False, reason="The locked players already break a constraint.")

    def feasible(i: int, credits: float) -> bool:
        """Forward checking: can the open slots still be filled legally?"""
        slots = TEAM_SIZE - len(chosen)
        if slots > n - i:
            return False
        if sum(max(0, lo - counts[r]) for r, (lo, _) in ROLE_LIMITS.items()) > slots:
            return False
        if any(counts[r] + role_left[i][r] < lo for r, (lo, _) in ROLE_LIMITS.items()):
            return False
        return credits + sum(cheapest[i][:slots]) <= budget + 1e-9

    def bound(i: int, credits: float, overseas: int) -> int:
        """Upper bound on the final rating: the tightest of three relaxations, each
        solved exactly (overseas cap only, role caps only, count + budget only)."""
        slots = TEAM_SIZE - len(chosen)
        base = sum(p.rating for p in chosen)
        by_overseas, by_role = 0, 0
        o_left, taken = max_overseas - overseas, 0
        caps = {r: ROLE_LIMITS[r][1] - counts[r] for r in ROLE_LIMITS}
        taken_r = 0
        for p in pool[i:]:
            if taken < slots and (not p.overseas or o_left > 0):
                by_overseas += p.rating
                taken += 1
                o_left -= p.overseas
            if taken_r < slots and caps[p.role] > 0:
                by_role += p.rating
                taken_r += 1
                caps[p.role] -= 1
            if taken >= slots and taken_r >= slots:
                break
        left = int((budget - credits) * 2 + 1e-6)
        by_budget = knap[i][slots][min(max(left, 0), cap)]
        return base + min(by_overseas, by_role, by_budget)

    def search(i: int, credits: float, overseas: int):
        stats["nodes"] += 1
        if len(chosen) == TEAM_SIZE:
            if all(lo <= counts[r] <= hi for r, (lo, hi) in ROLE_LIMITS.items()):
                total = sum(p.rating for p in chosen)
                if total > best["rating"]:
                    best["rating"], best["team"] = total, list(chosen)
            return
        if not feasible(i, credits) or bound(i, credits, overseas) <= best["rating"]:
            stats["pruned"] += 1
            return
        p = pool[i]
        # include first (highest rating first, so a strong incumbent is found early)
        if (counts[p.role] < ROLE_LIMITS[p.role][1] and credits + p.credits <= budget + 1e-9
                and overseas + p.overseas <= max_overseas):
            chosen.append(p)
            counts[p.role] += 1
            search(i + 1, credits + p.credits, overseas + p.overseas)
            chosen.pop()
            counts[p.role] -= 1
        search(i + 1, credits, overseas)

    search(0, start_credits, start_overseas)

    if best["team"] is None:
        return Selection(False, nodes=stats["nodes"], pruned=stats["pruned"],
                         reason="No XI satisfies every constraint. Raise the budget or relax the locks.")
    team = sorted(best["team"], key=lambda p: list(ROLE_LIMITS).index(p.role))
    return Selection(
        found=True, team=team, total_rating=best["rating"],
        total_credits=round(sum(p.credits for p in team), 1),
        overseas=sum(p.overseas for p in team),
        role_counts={r: sum(p.role == r for p in team) for r in ROLE_LIMITS},
        nodes=stats["nodes"], pruned=stats["pruned"],
    )
