import itertools
import math
import random

import pytest

from engine.astar import SHOT_SUCCESS, most_probable_plan
from engine.ball_model import INTENTS, PLANS, outcome_probs
from engine.expectiminimax import analyse_chase, best_bowling_plan, win_probability
from engine.team_csp import ROLE_LIMITS, TEAM_SIZE, Player, load_players, select_xi


# ---------------- ball model ----------------
@pytest.mark.parametrize("intent,plan,w", list(itertools.product(INTENTS, PLANS, [1, 3, 6, 10])))
def test_outcome_probabilities_are_a_distribution(intent, plan, w):
    probs = [p for _, p in outcome_probs(intent, plan, w)]
    assert all(p > 0 for p in probs)
    assert math.isclose(sum(probs), 1.0, abs_tol=1e-9)


# ---------------- expectiminimax ----------------
def test_terminal_states():
    assert win_probability(0, 0, 0) == 100.0
    assert win_probability(5, 0, 5) == 0.0
    assert win_probability(5, 10, 0) == 0.0
    assert analyse_chase(0, 30, 5).status == "won"
    assert analyse_chase(10, 0, 5).status == "lost"


def test_impossible_chase_is_zero():
    assert win_probability(37, 6, 10) == 0.0          # more than six sixes


def test_probability_is_monotonic():
    base = win_probability(60, 36, 6)
    assert win_probability(50, 36, 6) > base           # fewer runs needed helps
    assert win_probability(60, 42, 6) > base           # more balls helps
    assert win_probability(60, 36, 8) > base           # more wickets help


def test_full_chase_is_plausible():
    p = win_probability(180, 120, 10)                  # 9 an over from ball one
    assert 20 < p < 55
    assert win_probability(140, 120, 10) > 70


def test_intent_advice_follows_the_situation():
    assert analyse_chase(12, 6, 2).recommended_intent == "Aggressive"   # must hit out
    assert analyse_chase(20, 30, 2).recommended_intent == "Defensive"   # just survive


def test_bowler_reply_is_minimising():
    for intent in INTENTS:
        assert best_bowling_plan(intent, 30, 24, 5) in PLANS


# ---------------- A* ----------------
def brute_best(r, b, w):
    """Exact max probability of completing r runs in <= b balls by DP."""
    table = SHOT_SUCCESS["top" if w >= 4 else "tail"]
    best = {0: 1.0}
    for _ in range(b):
        nxt = dict(best)
        for need in range(1, r + 1):
            cand = [p * best.get(max(need - s, 0), 0.0) for s, p in table.items()]
            nxt[need] = max(cand + [best.get(need, 0.0)])
        best = nxt
    return best.get(r, 0.0) * 100


@pytest.mark.parametrize("r,b,w", [(10, 6, 8), (24, 12, 6), (30, 18, 3), (12, 6, 2), (36, 6, 10)])
def test_astar_finds_the_most_probable_plan(r, b, w):
    plan = most_probable_plan(r, b, w)
    assert plan.found
    assert sum(plan.shots) >= r and len(plan.shots) <= b
    assert plan.probability == pytest.approx(brute_best(r, b, w), rel=1e-3)


def test_astar_reports_impossible():
    assert not most_probable_plan(37, 6, 10).found
    assert most_probable_plan(0, 6, 10).found


# ---------------- CSP ----------------
def is_legal(team, budget, max_overseas):
    counts = {r: sum(p.role == r for p in team) for r in ROLE_LIMITS}
    return (len(team) == TEAM_SIZE and sum(p.credits for p in team) <= budget + 1e-9
            and sum(p.overseas for p in team) <= max_overseas
            and all(lo <= counts[r] <= hi for r, (lo, hi) in ROLE_LIMITS.items()))


def small_pool(seed):
    rng = random.Random(seed)
    roles = ["Wicket-keeper"] * 2 + ["Batter"] * 4 + ["All-rounder"] * 3 + ["Bowler"] * 5
    return [Player(f"P{i}", role, rng.random() < .3, rng.choice([6, 6.5, 7, 7.5, 8, 8.5, 9, 9.5, 10]),
                   rng.randint(60, 95)) for i, role in enumerate(roles)]


@pytest.mark.parametrize("seed", range(6))
def test_csp_matches_brute_force(seed):
    pool, budget, cap = small_pool(seed), 88, 3
    legal = [t for t in itertools.combinations(pool, TEAM_SIZE) if is_legal(t, budget, cap)]
    res = select_xi(pool, budget=budget, max_overseas=cap)
    if not legal:
        assert not res.found
        return
    assert res.found and is_legal(res.team, budget, cap)
    assert res.total_rating == max(sum(p.rating for p in t) for t in legal)


def test_csp_respects_locks_and_exclusions():
    players = load_players()
    res = select_xi(players, budget=95, max_overseas=2, locked={"Sohail Dar"}, excluded={"Faizan Malik"})
    names = {p.name for p in res.team}
    assert res.found and "Sohail Dar" in names and "Faizan Malik" not in names
    assert is_legal(res.team, 95, 2)


def test_csp_infeasible_and_bad_names():
    players = load_players()
    assert not select_xi(players, budget=60).found
    assert "Unknown" in select_xi(players, locked={"Nobody"}).reason
    assert not select_xi(players, locked={"Sohail Dar"}, excluded={"Sohail Dar"}).found
