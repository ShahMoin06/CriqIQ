# CrickIQ

T20 chase analytics built on three classic AI search algorithms. Each one answers a single match question and shows the work it did.

| Question | Algorithm | Where |
|---|---|---|
| What are our chances, and how hard should we bat the next over? | **Expectiminimax**, solved exactly as a dynamic-programming table | `backend/engine/expectiminimax.py` |
| If every ball has to come off, which shots should we attempt? | **A\*** search with an admissible heuristic | `backend/engine/astar.py` |
| Which eleven gives the highest rating inside the rules? | **CSP**: backtracking with forward checking and branch and bound | `backend/engine/team_csp.py` |

![Home page](docs/home.jpg)

## Features

- **Chase analyzer.** Enter target, score, overs and wickets. You get the exact win probability, the best batting intent for the next over (with the bowler's best reply to each), what-if scenarios (a 15-run over, a wicket, two dots, a six) and the A\* safest scoring route laid out over by over.
- **Play it out.** A ball-by-ball simulator: you pick the intent (or follow the advice), the bowler picks its plan from the game tree, and the outcome is drawn from the ball model. A live chart tracks win probability and marks every wicket.
- **Playing XI.** Set the credit budget and overseas cap, lock players in or leave them out, and the solver returns the best legal eleven with node and prune counts.
- **Venues.** Chase success by ground from your own match dataset. Nothing is invented if the file is missing.

![Chase analyzer](docs/chase.png)

## How the engines work

### Expectiminimax: win probability

Every delivery is a three-level game tree:

```
MAX     batting intent      Aggressive | Balanced | Defensive
MIN     bowling plan        Attack | Contain
CHANCE  ball outcome        0, 1, 2, 3, 4, 6, W   (ball_model.outcome_probs)

V(runs <= 0)              = 1
V(balls = 0 or wkts = 0)  = 0          (a tie is not a win)
V(r, b, w) = max_intent min_plan  sum_o p(o) * V(next state)
```

The state is just (runs needed, balls left, wickets in hand), so the tree collapses into a table. Each (balls, wickets) layer is one NumPy vector over runs needed. A full 20-over chase (up to 360,000 states) solves in about half a second, then stays cached, so what-ifs and the simulator answer instantly. The result is exact, with no sampling noise.

"How to bat the next over" asks a slightly different question: the win probability if the batting side **commits** to one intent for six balls while the bowler answers every ball, with optimal play afterwards. Committing for a full over is what separates the intents. If you could switch every ball, the choice would hardly matter.

The ball model in `ball_model.py` starts from typical T20 outcome rates (about 8.3 an over and a 5% wicket chance per ball) and scales them by intent, by the bowling plan and by how deep into the batting order the side is. Every row sums to 1, and the tests check that.

### A\*: safest scoring route

- **State:** (runs needed, balls left). **Actions:** attempt a 1, 2, 4 or 6. Each succeeds with a probability that falls once the tail is in.
- **Cost** of a shot is `-ln P(success)`, so the cheapest path is the most probable sequence.
- **Heuristic:** `h(r) = r * min_s(cost_s / s)`. Every remaining run costs at least the cheapest cost per run, so `h` never overestimates and A\* returns the optimal route.
- States that would need more than six an over are pruned. The tests compare the result with an exhaustive DP.

### CSP: playing XI

- **Variables:** pick or skip, for each of the 40 players in the (fictional) pool.
- **Constraints:** exactly 11 players, credits ≤ budget, overseas ≤ cap, and role limits (WK 1–2, BAT 3–5, AR 1–4, BOWL 3–5). Locked players are in and excluded players are out.
- **Forward checking** cuts a branch as soon as the remaining players can no longer fill a role minimum, the open slots, or the budget.
- **Branch and bound** cuts a branch when even an optimistic finish cannot beat the best XI so far. The bound is the tightest of three exact relaxations: the overseas cap alone and role caps alone (each solved greedily), and count plus budget (a knapsack table built once per query).
- The search space is 2⁴⁰ ≈ 1.1 trillion subsets. A typical query explores a few hundred nodes in under 0.1 s. Before the knapsack bound, a tight-budget query took 147 s. The tests compare the answer with brute force on random pools.

## Run it

```bash
git clone https://github.com/shahmoin06/CriqIQ.git
cd CriqIQ
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd backend
python app.py                                       # http://127.0.0.1:5000
```

Optional settings live in `.env.example` (`CRICKIQ_SECRET_KEY`, `CRICKIQ_HOST`, `CRICKIQ_PORT`, `CRICKIQ_DEBUG`). Debug is off unless you set `CRICKIQ_DEBUG=1`.

**Venue data (optional):** put a `matches.csv` with the columns `venue, team2, winner, result` in `backend/data/`. The IPL `matches.csv` on Kaggle works as-is. CSV datasets are git-ignored, except the bundled player pool.

## API

All endpoints take and return JSON. Bad input gets a `400` with an `error` message.

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/chase` | `target, current, balls, wickets` or `runs_needed, balls, wickets` | win probability, per-intent values, the bowler's reply to each, A\* route |
| POST | `/api/what-if` | same | five scenarios, each with its new win probability and change |
| POST | `/api/simulate` | state + `intent` (+ optional `seed`) | one ball: outcome, bowling plan, new state, win probability |
| GET | `/api/players` | | the player pool |
| POST | `/api/team` | `budget, max_overseas, locked[], excluded[]` | best XI and search stats (`422` with a reason if none is legal) |
| GET | `/api/venues` | | venue table, or `available: false` with a reason |

## Tests

```bash
pip install -r requirements-dev.txt
cd backend && pytest -q
```

There are 63 tests. They cover the ball model distributions, terminal and impossible chases, monotonicity of win probability, the advice in clear-cut situations, A\* against an exhaustive DP, the CSP against brute force, locks and exclusions, infeasible rules, every API route and its validation, and venue parsing. GitHub Actions runs them on every push.

## Project structure

```
backend/
  app.py               Flask app: pages + JSON API, input validation
  engine/
    ball_model.py      outcome probabilities by intent, plan and wickets
    expectiminimax.py  exact win-probability table, per-over intent advice
    astar.py           most-probable scoring route
    team_csp.py        playing XI search
    venues.py          venue chase record from matches.csv
  data/players.csv     fictional 40-player pool
  tests/
frontend/
  templates/           Jinja pages on one base layout
  static/              styles.css, app.js, chase.js, team.js, self-hosted fonts
docs/                  screenshots
```

## Limits

- Scope is a 20-over chase. The ball model is a calibrated approximation, not fitted to a particular league, and it treats every batter in the order alike apart from a tail penalty.
- The player pool is fictional. Ratings and credits are illustrative.

## License

MIT. See [LICENSE](LICENSE).
