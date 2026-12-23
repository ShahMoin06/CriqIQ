"""
CrickIQ web app: chase analysis (expectiminimax), most-probable scoring plan
(A*), playing XI selection (CSP) and venue difficulty.

Run:  python app.py           (from backend/)
"""

import os
import random
import sys
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, request, url_for

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine.astar import most_probable_plan                       # noqa: E402
from engine.ball_model import INTENTS, outcome_probs, expected_runs_per_over, wicket_prob  # noqa: E402
from engine.expectiminimax import analyse_chase, best_bowling_plan, win_probability     # noqa: E402
from engine.team_csp import ROLE_LIMITS, load_players, select_xi  # noqa: E402
from engine.venues import venue_stats                             # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MAX_BALLS = 120          # T20 scope: the model is calibrated for 20-over chases
MAX_TARGET = 300


class BadInput(ValueError):
    pass


def _int(data: dict, key: str, lo: int, hi: int) -> int:
    value = data.get(key)
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise BadInput(f"'{key}' must be a whole number.")
    if not lo <= value <= hi:
        raise BadInput(f"'{key}' must be between {lo} and {hi}.")
    return value


def _state(data: dict) -> tuple[int, int, int]:
    """(runs_needed, balls_left, wickets_left) from target/current or runs_needed."""
    if "runs_needed" in data:
        runs = _int(data, "runs_needed", 0, MAX_TARGET)
    else:
        target = _int(data, "target", 1, MAX_TARGET)
        current = _int(data, "current", 0, MAX_TARGET + 6)
        runs = max(target - current, 0)
    balls = _int(data, "balls", 0, MAX_BALLS)
    wickets = _int(data, "wickets", 0, 10)
    return runs, balls, wickets


def _json() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BadInput("Send a JSON object.")
    return data


def _snapshot(runs: int, balls: int, wickets: int) -> dict:
    return {"runs_needed": runs, "balls_left": balls, "wickets_left": wickets,
            "win_probability": win_probability(runs, balls, wickets)}


SCENARIOS = {
    "big_over": ("15-run over", lambda r, b, w: (max(r - 15, 0), max(b - 6, 0), w)),
    "quiet_over": ("4-run over", lambda r, b, w: (max(r - 4, 0), max(b - 6, 0), w)),
    "wicket": ("Wicket next ball", lambda r, b, w: (r, max(b - 1, 0), max(w - 1, 0))),
    "two_dots": ("Two dot balls", lambda r, b, w: (r, max(b - 2, 0), w)),
    "boundary": ("Six next ball", lambda r, b, w: (max(r - 6, 0), max(b - 1, 0), w)),
}


def create_app() -> Flask:
    app = Flask(__name__, template_folder=str(ROOT / "frontend" / "templates"),
                static_folder=str(ROOT / "frontend" / "static"))
    app.config["SECRET_KEY"] = os.environ.get("CRICKIQ_SECRET_KEY") or os.urandom(32)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    players = load_players()

    @app.errorhandler(BadInput)
    def bad_input(err):
        return jsonify({"error": str(err)}), 400

    # ---------- pages ----------
    @app.get("/")
    def home():
        sample = {"runs": 54, "balls": 36, "wickets": 6}
        analysis = analyse_chase(sample["runs"], sample["balls"], sample["wickets"])
        return render_template("index.html", active="home", sample=sample, analysis=analysis)

    @app.get("/chase")
    def chase():
        return render_template("chase.html", active="chase", intents=INTENTS)

    @app.get("/team")
    def team():
        return render_template("team.html", active="team", players=players, roles=ROLE_LIMITS)

    @app.get("/venue")
    def venue():
        return render_template("venue.html", active="venue")

    @app.get("/strategy")
    @app.get("/dashboard")
    def legacy():
        return redirect(url_for("chase"), code=301)

    # ---------- API ----------
    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "players": len(players)})

    @app.post("/api/chase")
    def api_chase():
        runs, balls, wickets = _state(_json())
        analysis = analyse_chase(runs, balls, wickets).to_dict()
        plan = most_probable_plan(runs, balls, wickets).to_dict()
        model = {}
        for intent in INTENTS:          # what each intent looks like against the bowler's best reply
            reply = best_bowling_plan(intent, runs, balls, wickets)
            model[intent] = {"bowling_reply": reply,
                             "runs_per_over": round(expected_runs_per_over(intent, reply, max(wickets, 1)), 2),
                             "wicket_chance": round(wicket_prob(intent, reply, max(wickets, 1)) * 100, 1)}
        return jsonify({"state": {"runs_needed": runs, "balls_left": balls, "wickets_left": wickets},
                        "analysis": analysis, "plan": plan, "intent_model": model})

    @app.post("/api/what-if")
    def api_what_if():
        runs, balls, wickets = _state(_json())
        base = win_probability(runs, balls, wickets)
        out = []
        for key, (label, apply) in SCENARIOS.items():
            snap = _snapshot(*apply(runs, balls, wickets))
            snap.update(key=key, label=label, delta=round(snap["win_probability"] - base, 2))
            out.append(snap)
        return jsonify({"base": base, "scenarios": out})

    @app.post("/api/simulate")
    def api_simulate():
        """Bowl one ball: the batting side plays `intent`, the bowler picks its best
        reply from the game tree, the outcome is sampled from the ball model."""
        data = _json()
        runs, balls, wickets = _state(data)
        intent = data.get("intent", "Balanced")
        if intent not in INTENTS:
            raise BadInput(f"'intent' must be one of {', '.join(INTENTS)}.")
        if runs <= 0 or balls <= 0 or wickets <= 0:
            raise BadInput("This chase is already over.")
        rng = random.Random(data["seed"]) if isinstance(data.get("seed"), int) else random
        plan = best_bowling_plan(intent, runs, balls, wickets)
        outcomes, weights = zip(*outcome_probs(intent, plan, wickets))
        outcome = rng.choices(outcomes, weights=weights)[0]
        if outcome == "W":
            wickets -= 1
        else:
            runs = max(runs - outcome, 0)
        balls -= 1
        snap = _snapshot(runs, balls, wickets)
        snap.update(outcome=outcome, bowling_plan=plan,
                    over_complete=balls % 6 == 0,
                    finished=runs == 0 or balls == 0 or wickets == 0)
        return jsonify(snap)

    @app.get("/api/players")
    def api_players():
        return jsonify([p.__dict__ for p in players])

    @app.post("/api/team")
    def api_team():
        data = _json()
        budget = data.get("budget", 100)
        if not isinstance(budget, (int, float)) or not 60 <= budget <= 120:
            raise BadInput("'budget' must be between 60 and 120 credits.")
        max_overseas = _int({"v": data.get("max_overseas", 4)}, "v", 0, 11)
        locked = data.get("locked", [])
        excluded = data.get("excluded", [])
        if not all(isinstance(x, list) and all(isinstance(n, str) for n in x) for x in (locked, excluded)):
            raise BadInput("'locked' and 'excluded' must be lists of player names.")
        result = select_xi(players, budget=float(budget), max_overseas=max_overseas,
                           locked=set(locked), excluded=set(excluded))
        return jsonify(result.to_dict()), (200 if result.found else 422)

    @app.get("/api/venues")
    def api_venues():
        return jsonify(venue_stats())

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ.get("CRICKIQ_HOST", "127.0.0.1"),
            port=int(os.environ.get("CRICKIQ_PORT", "5000")),
            debug=os.environ.get("CRICKIQ_DEBUG") == "1")
