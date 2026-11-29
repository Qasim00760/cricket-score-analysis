# Cricket Score Analysis

Analyzes over by over data from 30 one day matches between 6 teams to compare team scoring, run rates in the powerplay, middle and death overs, when wickets fall, and how each match unfolded. It is meant for cricket analysts and fans who want more than the final scorecard.

## Live Demo

https://mq-cricket-score-analysis.streamlit.app/

## Tech Stack

Python, Pandas, NumPy, Matplotlib, Streamlit, Jupyter Notebook

## Getting Started

```bash
git clone https://github.com/Qasim00760/cricket-score-analysis.git
cd cricket-score-analysis
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501 with the sample data in `data/ball_by_over.csv`. You can also upload your own CSV with the columns `match_id`, `date`, `innings`, `batting_team`, `bowling_team`, `over`, `runs` and `wickets`.

The full analysis is in `notebooks/cricket_score_analysis.ipynb`. The sample data is synthetic: `scripts/generate_data.py` simulates the matches with a fixed seed, giving each team its own batting and bowling strength.

## Environment Variables

None. The project does not use API keys or secrets. `.env.example` is included and explains this.

## Screenshots

![Streamlit app comparing team totals and wins](docs/screenshots/app.png)

## Project Structure

```
app.py          Streamlit app
src/            analysis and chart functions shared by the app and the notebook
notebooks/      full analysis with findings
data/           sample dataset
scripts/        sample data generator
reports/        exported tables and charts
```
