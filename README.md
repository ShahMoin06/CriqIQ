# CrickIQ 🏏

**CrickIQ** is an AI-powered cricket analytics platform that uses advanced algorithms to analyze match strategies, predict chase probabilities, and optimize team selection.

## Features

- **Chase Analysis**: Predicts win probability for ongoing chases with real-time metrics
- **AI Strategy Advisor**: Uses minimax algorithm to recommend optimal batting strategies
- **Team Selection**: Implements Constraint Satisfaction Problem (CSP) solver with backtracking for optimal team selection
- **A* Pathfinding**: Optimizes batting shot selection based on game state
- **Interactive Dashboard**: Real-time visualization of match metrics and probabilities

## Project Structure

```
CrickIQ/
├── backend/                    # Flask server & AI algorithms
│   ├── app.py                  # Main Flask application
│   ├── generate_players.py     # Player statistics generator
│   ├── minimax_strategy.py     # Minimax algorithm for strategy
│   ├── team_csp.py             # Constraint satisfaction for team selection
│   ├── algorithms/
│   │   └── astar.py            # A* algorithm for chase optimization
│   └── data/
│       ├── matches.csv         # Historical match data
│       ├── deliveries.csv      # Ball-by-ball delivery data
│       └── players.csv         # Player statistics
├── frontend/                   # Web interface
│   ├── static/
│   │   ├── script.js           # Frontend logic
│   │   ├── styles.css          # Styling
│   │   └── cricket-bg.jpg      # Background image
│   └── templates/
│       ├── index.html          # Home page
│       ├── chase.html          # Chase analyzer
│       ├── team.html           # Team selection
│       ├── strategy.html       # Strategy advisor
│       └── venue.html          # Venue analysis
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git ignore rules
└── README.md                   # This file
```

## Tech Stack

- **Backend**: Python Flask, Pandas
- **Frontend**: HTML5, CSS3, JavaScript
- **Algorithms**: Minimax, A*, CSP Backtracking
- **API**: REST API with CORS support

## Installation

### Prerequisites
- Python 3.8+
- pip or conda

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/CrickIQ.git
   cd CrickIQ
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Running the Application

1. **Start the Flask server**
   ```bash
   cd backend
   python app.py
   ```

2. **Open your browser**
   ```
   http://localhost:5000
   ```

### Key Endpoints

- `GET /` - Home page
- `GET /chase` - Chase analyzer
- `GET /team` - Team selection
- `GET /strategy` - Strategy advisor
- `POST /analyze_chase` - Analyze chase probability
- `POST /minimax_strategy` - Get AI strategy recommendation
- `POST /select_team` - Generate optimal team

## Algorithms

### 1. Chase Analyzer
Calculates win probability based on:
- Required run rate
- Current run rate vs required run rate
- Wickets remaining
- Psychological factors

### 2. Minimax Strategy
Implements minimax algorithm to:
- Evaluate game states
- Simulate both batting and bowling strategies
- Provide optimal decisions at each state

### 3. Team Selection (CSP)
Uses Constraint Satisfaction Problem with:
- Role-based player limits (Batsman, Bowler, All-rounder, WicketKeeper)
- Credit constraints (budget: 100 credits)
- Overseas player limits (max 4)
- Domain reduction for efficiency

### 4. A* Pathfinding
Optimizes shot selection using:
- Heuristic evaluation based on required run rate
- State-space search for optimal batting patterns
- Wicket-aware decision making

## Data Sources

- **matches.csv**: Historical match metadata
- **deliveries.csv**: Ball-by-ball data from IPL/Cricket datasets
- **players.csv**: Generated player profiles from deliveries data

## API Examples

### Chase Analysis
```bash
curl -X POST http://localhost:5000/analyze_chase \
  -H "Content-Type: application/json" \
  -d '{
    "target": 180,
    "current": 95,
    "balls": 60,
    "wickets": 6
  }'
```

### Team Selection
```bash
curl -X GET http://localhost:5000/select_team
```

## Future Enhancements

- [ ] Machine Learning predictions
- [ ] Real-time live match integration
- [ ] Player performance analytics
- [ ] Historical comparison tools
- [ ] Mobile app (React Native/Flutter)
- [ ] Database integration (PostgreSQL)
- [ ] Docker containerization
- [ ] CI/CD pipeline

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Authors

- **Your Name** - Initial work

## Acknowledgments

- Cricket data from IPL and international cricket databases
- Inspired by fantasy cricket optimization problems
- Algorithm research from computer science literature

## Contact

For questions or feedback, please reach out through:
- GitHub Issues
- Email: your.email@example.com

---

**⭐ If you find this project useful, please give it a star!**
