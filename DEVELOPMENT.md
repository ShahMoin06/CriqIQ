# Development notes

## Layout

- `backend/app.py` builds the app with `create_app()`. Pages render Jinja templates from `frontend/templates`; the JSON API lives under `/api/*`. Each input is checked by `_int` / `_state`, and a `BadInput` becomes a `400` response.
- `backend/engine/` holds pure Python modules with no Flask imports. Each one can be imported and tested on its own.
- `frontend/static/app.js` has the shared fetch and format helpers. `chase.js` and `team.js` drive their own pages.

## Changing the ball model

`ball_model.py` is the only place outcome probabilities come from. After a change:

1. run `pytest -q`, since the distribution and monotonicity tests catch most mistakes;
2. check the sanity numbers: 180 off 120 with 10 wickets should stay roughly 30–45%, and `analyse_chase(12, 6, 2)` should still recommend Aggressive.

`_solve` is wrapped in `lru_cache`. Tables are sized up to multiples of 60 runs and 30 balls, so nearby queries share one table.

## Adding a page

1. Add a template that extends `base.html`, and pass `active=` for the nav highlight.
2. Use the `icon()` macro from `_macros.html` for icons. It draws from the SVG sprite in `base.html`, so add a `<symbol>` there for any new icon. Don't use emoji or unicode glyphs as icons.
3. Reuse the tokens in `styles.css` (`--pitch-*`, `--ink-*`, `--ball`, `--amber`). Numbers are tabular by default.

## Templates are cached

With debug off, Flask caches templates. Restart the server after you edit a template, or run with `CRICKIQ_DEBUG=1` while you work.
