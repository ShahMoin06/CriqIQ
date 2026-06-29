# CrickIQ Development Guide

## Setup for Development

### 1. Environment Setup
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Running the Development Server
```bash
cd backend
python app.py
```

The application will run on `http://localhost:5000`

### 3. Directory Structure Overview

#### Backend (`backend/`)
- `app.py` - Main Flask application with API endpoints
- `generate_players.py` - Generates player statistics from CSV data
- `team_csp.py` - Team selection using CSP solver
- `minimax_strategy.py` - Strategy recommendation using minimax
- `algorithms/astar.py` - A* algorithm for chase optimization

#### Frontend (`frontend/`)
- `templates/` - HTML templates for different pages
- `static/` - CSS, JavaScript, and images

#### Data (`backend/data/`)
- `matches.csv` - Match metadata
- `deliveries.csv` - Ball-by-ball data
- `players.csv` - Player statistics

## Key Features

### 1. Chase Analyzer (`/chase`)
Analyzes ongoing cricket chases and predicts win probability.

**Input:**
- Target score
- Current runs
- Balls remaining
- Wickets remaining

**Output:**
- Win probability percentage
- Recommended run pattern

### 2. Team Selection (`/team`)
Uses constraint satisfaction to build optimal teams.

**Constraints:**
- Total 11 players
- Max 100 credits budget
- Max 4 overseas players
- Role-based limits (3-5 Batsmen, 3-5 Bowlers, 1-3 All-rounders, 1-2 Wicket-keepers)

### 3. Strategy Advisor (`/strategy`)
Recommends batting strategies using minimax algorithm.

**Strategies:**
- Aggressive: Aim for high boundaries early
- Balanced: Mix of singles and boundaries
- Conservative: Focus on singles and low-risk shots

## API Endpoints

### GET Endpoints
- `/` - Home page
- `/chase` - Chase analyzer page
- `/team` - Team selection page
- `/strategy` - Strategy advisor page

### POST Endpoints
- `/analyze_chase` - Analyze chase situation
- `/minimax_strategy` - Get strategy recommendation
- `/select_team` - Generate optimal team

## Data Format

### Chase Analysis Request
```json
{
  "target": 180,
  "current": 95,
  "balls": 60,
  "wickets": 6
}
```

### Chase Analysis Response
```json
{
  "result": "Good chance to win",
  "probability": 72.5,
  "pattern": [2, 4, 1, 1, 2, 6]
}
```

## Common Issues & Solutions

### Port Already in Use
If port 5000 is already in use:
```bash
python app.py --port 5001
```

### Module Not Found
Ensure you're in the correct directory and virtual environment is activated:
```bash
cd backend
source ../venv/bin/activate
python app.py
```

### CORS Issues
The app includes CORS support. If you see CORS errors:
1. Check that the Flask server is running on the correct port
2. Verify the frontend is making requests to the correct URL

## Performance Optimization

### CSP Solver
- Domain reduction limits to 30 players per role
- Backtracking with constraint checking
- Early termination when valid team found

### A* Algorithm
- Uses heuristic function for efficient search
- Considers wicket pressure and required run rate
- Optimizes for ball efficiency

## Future Development

- [ ] Database integration
- [ ] User authentication
- [ ] Match history tracking
- [ ] Advanced analytics
- [ ] Mobile app
- [ ] Real-time WebSocket updates

## Debugging Tips

1. **Enable Flask debug mode:**
   ```python
   app.run(debug=True)
   ```

2. **Check console output** for error messages and stack traces

3. **Use browser DevTools** (F12) to inspect network requests and responses

4. **Print debugging:**
   ```python
   print(f"Debug: {variable_name}")
   ```

## Resources

- [Flask Documentation](https://flask.palletsprojects.com/)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [A* Algorithm](https://en.wikipedia.org/wiki/A*_search_algorithm)
- [Constraint Satisfaction Problems](https://en.wikipedia.org/wiki/Constraint_satisfaction_problem)

---

For more information, see README.md
