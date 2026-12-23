"""
Chase win probability by expectiminimax over the whole remaining innings.

Game tree for one delivery:
    MAX  node  batting side picks an intent  (Aggressive / Balanced / Defensive)
    MIN  node  bowling side answers with a plan (Attack / Contain)
    CHANCE node the ball's outcome, weighted by ball_model.outcome_probs

    V(runs_needed <= 0)               = 1      chase completed
    V(balls = 0 or wickets = 0)       = 0      chase failed (a tie counts as not won)
    V(r, b, w) = max_intent min_plan  sum_o p(o) * V(next state)

Because the state space is just (runs needed, balls left, wickets in hand),
the tree collapses into a dynamic-programming table. Each (balls, wickets)
layer is a NumPy vector over runs needed, so a full 20-over chase
(~300 x 120 x 10 states) solves in a fraction of a second, exactly, with
no sampling noise.
"""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from engine.ball_model import INTENTS, PLANS, outcome_probs

MAX_WICKETS = 10


def _shift(vec: np.ndarray, runs: int) -> np.ndarray:
    """Value after scoring `runs`: index r reads vec[max(r - runs, 0)]."""
    out = np.empty_like(vec)
    runs = min(runs, len(vec))
    out[:runs] = 1.0
    out[runs:] = vec[:len(vec) - runs]
    return out


@lru_cache(maxsize=8)
def _solve(max_runs: int, max_balls: int) -> np.ndarray:
    """
    V[b, w, r] = win probability with optimal play by both sides, for
    r = runs needed (0..max_runs), b = balls left, w = wickets in hand.
    """
    R = max_runs + 1
    V = np.zeros((max_balls + 1, MAX_WICKETS + 1, R))
    V[:, :, 0] = 1.0                                  # nothing left to score: won

    for b in range(1, max_balls + 1):
        for w in range(1, MAX_WICKETS + 1):
            prev_same, prev_out = V[b - 1, w], V[b - 1, w - 1]
            best_intent = None
            for intent in INTENTS:                    # MAX: batting intent
                best_reply = None
                for plan in PLANS:                    # MIN: bowling plan
                    value = np.zeros(R)               # CHANCE: ball outcome
                    for outcome, p in outcome_probs(intent, plan, w):
                        if outcome == "W":
                            value += p * prev_out
                        elif outcome == 0:
                            value += p * prev_same
                        else:
                            value += p * _shift(prev_same, outcome)
                    best_reply = value if best_reply is None else np.minimum(best_reply, value)
                best_intent = best_reply if best_intent is None else np.maximum(best_intent, best_reply)
            V[b, w] = best_intent
            V[b, w, 0] = 1.0
    return V


def _table_size(runs: int, balls: int):
    """Round up so nearby queries (what-ifs, the simulator) reuse one table."""
    round_up = lambda x, step: ((max(x, 1) + step - 1) // step) * step
    return round_up(runs, 60), round_up(balls, 30)


@dataclass
class ChaseAnalysis:
    win_probability: float               # 0-100
    recommended_intent: str | None       # best intent to commit to for the next over
    intent_values: dict                  # intent -> win probability if committed for the next over
    required_run_rate: float | None
    status: str                          # in_progress | won | lost

    def to_dict(self) -> dict:
        return self.__dict__.copy()


OVER = 6


def _commit_value(V, intent: str, runs_needed: int, balls_left: int, wickets_left: int) -> float:
    """
    Win probability if the batting side commits to `intent` for the next over
    (or the balls that remain), the bowler replies optimally to every ball,
    and both sides play optimally afterwards.
    """
    k = min(OVER, balls_left)
    U = V[balls_left - k].copy()                    # shape (wickets+1, runs+1)
    for step in range(k, 0, -1):
        b = balls_left - k + step                   # balls left at this delivery
        new = np.zeros_like(U)
        new[:, 0] = 1.0
        for w in range(1, MAX_WICKETS + 1):
            best = None
            for plan in PLANS:
                value = np.zeros(U.shape[1])
                for outcome, p in outcome_probs(intent, plan, w):
                    if outcome == "W":
                        value += p * U[w - 1]
                    else:
                        value += p * _shift(U[w], outcome) if outcome else p * U[w]
                best = value if best is None else np.minimum(best, value)
            new[w] = best
            new[w, 0] = 1.0
        U = new
    return float(U[wickets_left, runs_needed])


def analyse_chase(runs_needed: int, balls_left: int, wickets_left: int) -> ChaseAnalysis:
    if runs_needed <= 0:
        return ChaseAnalysis(100.0, None, {}, None, "won")
    if balls_left <= 0 or wickets_left <= 0:
        return ChaseAnalysis(0.0, None, {}, None, "lost")

    wickets_left = min(wickets_left, MAX_WICKETS)
    V = _solve(*_table_size(runs_needed, balls_left))
    values = {intent: round(_commit_value(V, intent, runs_needed, balls_left, wickets_left) * 100, 2)
              for intent in INTENTS}
    best = max(values, key=values.get)
    return ChaseAnalysis(
        win_probability=round(float(V[balls_left, wickets_left, runs_needed]) * 100, 2),
        recommended_intent=best,
        intent_values=values,
        required_run_rate=round(runs_needed * 6 / balls_left, 2),
        status="in_progress",
    )


def win_probability(runs_needed: int, balls_left: int, wickets_left: int) -> float:
    """Win probability alone (0-100), without the per-intent breakdown."""
    if runs_needed <= 0:
        return 100.0
    if balls_left <= 0 or wickets_left <= 0:
        return 0.0
    V = _solve(*_table_size(runs_needed, balls_left))
    return round(float(V[balls_left, min(wickets_left, MAX_WICKETS), runs_needed]) * 100, 2)


def best_bowling_plan(intent: str, runs_needed: int, balls_left: int, wickets_left: int) -> str:
    """The bowling side's minimising reply to a given batting intent (used by the simulator)."""
    if runs_needed <= 0 or balls_left <= 0 or wickets_left <= 0:
        return PLANS[0]
    V = _solve(*_table_size(runs_needed, balls_left))
    nxt_same, nxt_out = V[balls_left - 1, wickets_left], V[balls_left - 1, wickets_left - 1]

    def value(plan):
        total = 0.0
        for outcome, p in outcome_probs(intent, plan, wickets_left):
            if outcome == "W":
                total += p * nxt_out[runs_needed]
            else:
                total += p * nxt_same[max(runs_needed - outcome, 0)]
        return total

    return min(PLANS, key=value)
