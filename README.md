# Cricket Score Analysis

Over-by-over analysis of one-day international (50-over) cricket matches. It compares teams, measures run rates in the powerplay, middle and death overs, shows when wickets fall, and draws run curves for every team and every match.

**Live demo:** https://mq-cricket-score-analysis.streamlit.app/

![Run curves](reports/figures/run_curves.png)

## Problem

A final scorecard shows how many runs a team made but not how they made them. Two teams can finish on the same total with very different innings: one builds steadily, the other collapses early and recovers late. This project answers:

1. Which teams score the most and which win the most?
2. How fast do teams score in each phase of the innings?
3. In which overs are wickets most likely to fall?
4. How did each match unfold over by over?

## Dataset

`data/ball_by_over.csv` holds 2,764 overs from 30 matches between 6 teams (Australia, India, England, South Africa, New Zealand, Pakistan). Every team bats first once against every other team. Each row is one over of one innings.

| Column | Description |
|---|---|
| match_id | Match number |
| date | Match date (YYYY-MM-DD) |
| innings | 1 for the team batting first, 2 for the chasing team |
| batting_team | Team batting in this innings |
| bowling_team | Team bowling in this innings |
| over | Over number, 1 to 50 |
| runs | Runs scored in the over |
| wickets | Wickets lost in the over |

The data is synthetic. It is created by `scripts/generate_data.py` with a fixed random seed. The simulation gives each team its own batting and bowling strength, uses different scoring and wicket rates for each phase, slows scoring after several wickets fall, and ends a chase as soon as the target is reached. You can analyze your own data by uploading a CSV with the same columns in the app.

## Approach

1. Load the data and check for missing values, duplicate overs, and innings with more than 50 overs or 10 wickets.
2. Build one row per innings (total, wickets, overs, run rate) and one row per match (winner and margin).
3. Summarize each team's batting (average, highest, lowest, run rate), bowling (economy, wickets taken) and results.
4. Split every innings into powerplay, middle and death overs and compare run rates and wickets lost.
5. Build a run curve for each team from the average runs scored in each over.
6. Count how often wickets fall in each over.
7. Plot a worm chart (cumulative score by over) for any match.

## Results

| Team | Matches | Wins | Avg score | Highest | Run rate | Economy |
|---|---|---|---|---|---|---|
| Australia | 10 | 7 | 270.0 | 330 | 5.7 | 5.2 |
| India | 10 | 9 | 255.1 | 333 | 5.8 | 5.0 |
| South Africa | 10 | 4 | 252.1 | 295 | 5.3 | 5.5 |
| England | 10 | 5 | 246.3 | 302 | 5.3 | 5.6 |
| New Zealand | 10 | 3 | 242.2 | 290 | 5.1 | 5.5 |
| Pakistan | 10 | 2 | 225.2 | 258 | 4.9 | 5.5 |

| Phase | Run rate | Wickets per 10 overs | Share of runs | Share of wickets |
|---|---|---|---|---|
| Powerplay (1-10) | 5.14 | 1.05 | 20.7% | 15.0% |
| Middle (11-40) | 4.95 | 1.25 | 57.9% | 52.3% |
| Death (41-50) | 7.63 | 3.28 | 21.4% | 32.7% |

- Australia has the highest average total and the fastest powerplay (5.68 runs per over).
- India won 9 of 10 matches. Its average total is lower than Australia's because many of its innings were successful chases that ended before 50 overs. It also has the best bowling economy (5.0).
- Pakistan has the lowest average total, the slowest middle overs (4.50) and 2 wins.
- The death overs are 20% of an innings but produce a third of all wickets. England scores fastest at the death (8.32 runs per over).
- Chasing teams won 16 of 30 matches.

![Run rate by phase](reports/figures/run_rate_by_phase.png)

![When wickets fall](reports/figures/wickets_by_over.png)

## Web app

The Streamlit app runs the same analysis on the sample data or on an uploaded CSV. It has six tabs:

- **Teams:** team summary table, innings totals and win percentage
- **Phases:** run rate heatmap and wickets lost per phase
- **Run curves:** expected score after each over, with a filter to highlight teams
- **Wickets:** average wickets in each over
- **Match view:** worm chart for any selected match and the full results table
- **Data:** innings table and CSV downloads

## Tech stack

Python, Pandas, NumPy, Matplotlib, Seaborn, Streamlit, Jupyter Notebook

## Project structure

```
cricket-score-analysis/
├── app.py                              Streamlit app
├── data/
│   └── ball_by_over.csv                Sample dataset
├── notebooks/
│   └── cricket_score_analysis.ipynb    Full analysis with charts and findings
├── reports/
│   ├── figures/                        Charts exported by the notebook
│   ├── team_summary.csv
│   └── match_results.csv
├── scripts/
│   └── generate_data.py                Creates the sample dataset
├── src/
│   └── analysis.py                     Analysis and chart functions used by the notebook and the app
├── requirements.txt
└── README.md
```

## Run locally

```bash
git clone https://github.com/Qasim00760/cricket-score-analysis.git
cd cricket-score-analysis
pip install -r requirements.txt
streamlit run app.py
```

To run the notebook:

```bash
pip install notebook
jupyter notebook notebooks/cricket_score_analysis.ipynb
```

To regenerate the sample dataset:

```bash
python scripts/generate_data.py
```

## Author

Muhammad Qasim
[Portfolio](https://qasim.devsil.com) | [LinkedIn](https://www.linkedin.com/in/muhammad-qasim-1944b8349) | [GitHub](https://github.com/Qasim00760)
