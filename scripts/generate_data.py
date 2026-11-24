"""Generate the sample over-by-over ODI dataset used by the notebook and the app.

The data is synthetic. It simulates a double round-robin of one-day matches
between six teams with a fixed random seed, so every result can be reproduced.

Each row is one over of one innings. The second innings stops as soon as the
chasing team passes the target or loses all ten wickets.

Usage:
    python scripts/generate_data.py
"""

from datetime import date, timedelta
from itertools import permutations
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 7
OVERS = 50
START_DATE = date(2024, 1, 5)

# Batting and bowling strength: positive numbers favour the team.
TEAMS = {
    "Australia": {"bat": 0.10, "bowl": 0.08},
    "India": {"bat": 0.09, "bowl": 0.06},
    "England": {"bat": 0.06, "bowl": 0.00},
    "South Africa": {"bat": 0.03, "bowl": 0.05},
    "New Zealand": {"bat": 0.00, "bowl": 0.03},
    "Pakistan": {"bat": -0.03, "bowl": 0.04},
}

# Average runs and wicket chance per over in each phase of the innings.
PHASES = [
    (range(1, 11), 5.3, 0.11),   # powerplay, overs 1 to 10
    (range(11, 41), 4.9, 0.12),  # middle overs, 11 to 40
    (range(41, 51), 8.2, 0.30),  # death overs, 41 to 50
]

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "ball_by_over.csv"


def phase_params(over: int) -> tuple[float, float]:
    for overs, runs, wicket_rate in PHASES:
        if over in overs:
            return runs, wicket_rate
    raise ValueError(over)


def simulate_innings(rng, batting, bowling, target=None):
    rows, total, wickets = [], 0, 0
    bat, bowl = TEAMS[batting]["bat"], TEAMS[bowling]["bowl"]
    for over in range(1, OVERS + 1):
        mean_runs, wicket_rate = phase_params(over)
        # Teams score more slowly once they have lost several wickets.
        caution = 1 - 0.035 * max(wickets - 4, 0)
        runs = rng.poisson(mean_runs * (1 + bat - bowl) * caution)
        lost = min(rng.poisson(wicket_rate * (1 - bat + bowl)), 10 - wickets)
        total += runs
        wickets += lost
        rows.append({"over": over, "runs": int(runs), "wickets": int(lost)})
        if wickets == 10 or (target is not None and total >= target):
            break
    return rows, total


def generate(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    fixtures = list(permutations(TEAMS, 2))  # every team bats first against every other team
    rng.shuffle(fixtures)

    records = []
    for match_id, (first, second) in enumerate(fixtures, start=1):
        match_date = START_DATE + timedelta(days=3 * (match_id - 1))
        first_rows, first_total = simulate_innings(rng, first, second)
        second_rows, _ = simulate_innings(rng, second, first, target=first_total + 1)
        for innings, (bat, bowl, rows) in enumerate(
            [(first, second, first_rows), (second, first, second_rows)], start=1
        ):
            for row in rows:
                records.append(
                    {
                        "match_id": match_id,
                        "date": match_date.isoformat(),
                        "innings": innings,
                        "batting_team": bat,
                        "bowling_team": bowl,
                        **row,
                    }
                )
    return pd.DataFrame(records)


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    df = generate()
    df.to_csv(OUTPUT, index=False)
    print(f"Wrote {len(df)} overs from {df['match_id'].nunique()} matches to {OUTPUT}")
