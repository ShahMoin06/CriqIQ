"""
A* search for the most probable scoring plan.

Question answered: "If every ball has to come off as planned, which sequence
of shots finishes the chase with the highest chance of success?"

    state   (runs_needed, balls_left)
    action  attempt a shot worth s runs (1, 2, 4 or 6); a dot ball only adds
            cost without progress, so it never appears on an optimal plan
    cost    -ln(P(shot comes off))  so the cheapest path is the most probable one
    goal    runs_needed <= 0

Heuristic: every remaining run costs at least the cheapest cost-per-run of
any scoring shot, so  h(r) = r * min_s(cost_s / s)  never overestimates:
A* returns the optimal (most probable) plan.
"""

import heapq
import math
from dataclasses import dataclass

# Chance that an attempted shot scores exactly as planned without a wicket,
# for a set batter (>= 4 wickets in hand) and for the tail.
SHOT_SUCCESS = {
    "top": {1: 0.86, 2: 0.62, 4: 0.30, 6: 0.16},
    "tail": {1: 0.80, 2: 0.50, 4: 0.18, 6: 0.08},
}


@dataclass
class PlanResult:
    found: bool
    shots: list                 # e.g. [1, 4, 1, 1, 6, ...]
    probability: float          # 0-100, chance the whole plan comes off
    balls_used: int
    nodes_expanded: int

    def to_dict(self) -> dict:
        return self.__dict__.copy()


def _costs(wickets_left: int) -> dict:
    table = SHOT_SUCCESS["top" if wickets_left >= 4 else "tail"]
    return {s: -math.log(p) for s, p in table.items()}


def most_probable_plan(runs_needed: int, balls_left: int, wickets_left: int, max_nodes: int = 200_000) -> PlanResult:
    if runs_needed <= 0:
        return PlanResult(True, [], 100.0, 0, 0)
    if balls_left <= 0 or wickets_left <= 0 or runs_needed > 6 * balls_left:
        return PlanResult(False, [], 0.0, 0, 0)

    costs = _costs(wickets_left)
    per_run = min(c / s for s, c in costs.items())
    h = lambda r: r * per_run

    start = (runs_needed, balls_left)
    frontier = [(h(runs_needed), 0.0, start)]
    best_g = {start: 0.0}
    parent = {start: (None, None)}
    expanded = 0

    while frontier and expanded < max_nodes:
        f, g, state = heapq.heappop(frontier)
        if g > best_g.get(state, math.inf):
            continue                                    # stale queue entry
        r, b = state
        if r <= 0:
            shots = []
            while parent[state][0] is not None:
                state, shot = parent[state]
                shots.append(shot)
            shots.reverse()
            return PlanResult(True, shots, float(f"{math.exp(-g) * 100:.6g}"), len(shots), expanded)
        expanded += 1
        if b == 0:
            continue
        for shot, cost in costs.items():
            nr, nb = max(r - shot, 0), b - 1
            if nr > 6 * nb:                             # cannot finish from here
                continue
            ng = g + cost
            if ng < best_g.get((nr, nb), math.inf):
                best_g[(nr, nb)] = ng
                parent[(nr, nb)] = (state, shot)
                heapq.heappush(frontier, (ng + h(nr), ng, (nr, nb)))

    return PlanResult(False, [], 0.0, 0, expanded)
