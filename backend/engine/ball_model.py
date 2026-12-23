"""
Ball-outcome model: the probability of each result of one legal delivery,
given the batting side's intent, the bowling side's plan and wickets in hand.

Baseline (balanced batting vs a standard plan, set top order) is tuned to
typical T20 numbers: about 8 runs per over and a wicket every ~20 balls.
Intents and plans scale those odds; every distribution is renormalised so it
sums to 1. Extras (wides, no-balls) are not modelled.
"""

from functools import lru_cache

OUTCOMES = (0, 1, 2, 3, 4, 6, "W")
INTENTS = ("Aggressive", "Balanced", "Defensive")
PLANS = ("Attack", "Contain")

BASELINE = {0: 0.33, 1: 0.34, 2: 0.09, 3: 0.01, 4: 0.12, 6: 0.06, "W": 0.05}

INTENT_EFFECT = {
    "Aggressive": {0: 0.85, 1: 0.80, 2: 0.90, 4: 1.50, 6: 2.00, "W": 1.80},
    "Balanced": {},
    "Defensive": {0: 1.10, 1: 1.25, 2: 1.10, 4: 0.60, 6: 0.40, "W": 0.55},
}

PLAN_EFFECT = {
    "Attack": {0: 0.95, 4: 1.10, 6: 1.10, "W": 1.30},     # close fielders, wicket-taking lengths
    "Contain": {0: 1.03, 1: 1.05, 4: 0.88, 6: 0.85, "W": 0.85},  # boundary riders, defensive lines
}


def _tail_effect(wickets_in_hand: int) -> dict:
    """Lower order bats with less power and gets out more often."""
    if wickets_in_hand <= 3:
        return {4: 0.75, 6: 0.60, "W": 1.50}
    if wickets_in_hand <= 6:
        return {6: 0.90, "W": 1.15}
    return {}


@lru_cache(maxsize=None)
def outcome_probs(intent: str, plan: str, wickets_in_hand: int) -> tuple:
    """Return ((outcome, probability), ...) in OUTCOMES order, summing to 1."""
    if intent not in INTENT_EFFECT or plan not in PLAN_EFFECT:
        raise ValueError(f"unknown intent/plan: {intent}/{plan}")
    weights = {}
    for o in OUTCOMES:
        w = BASELINE[o]
        for effect in (INTENT_EFFECT[intent], PLAN_EFFECT[plan], _tail_effect(wickets_in_hand)):
            w *= effect.get(o, 1.0)
        weights[o] = w
    total = sum(weights.values())
    return tuple((o, weights[o] / total) for o in OUTCOMES)


def expected_runs_per_over(intent: str, plan: str, wickets_in_hand: int = 10) -> float:
    return 6 * sum(p * o for o, p in outcome_probs(intent, plan, wickets_in_hand) if o != "W")


def wicket_prob(intent: str, plan: str, wickets_in_hand: int = 10) -> float:
    return dict(outcome_probs(intent, plan, wickets_in_hand))["W"]
