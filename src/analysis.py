"""Analysis and chart functions shared by the notebook and the Streamlit app."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

REQUIRED_COLUMNS = [
    "match_id", "date", "innings", "batting_team", "bowling_team", "over", "runs", "wickets",
]
PHASE_ORDER = ["Powerplay (1-10)", "Middle (11-40)", "Death (41-50)"]
PHASE_COLORS = {"Powerplay (1-10)": "#e8f1fa", "Middle (11-40)": "#ffffff", "Death (41-50)": "#fdecea"}
NAVY, BLUE, RED = "#0f2a44", "#3d6d99", "#b2182b"

sns.set_theme(style="whitegrid", font_scale=1.0)


# ---------------------------------------------------------------- loading


def load_overs(source) -> pd.DataFrame:
    """Read an over-by-over CSV (path or uploaded file) and validate it."""
    df = pd.read_csv(source)
    df.columns = [c.strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing)
            + ". Expected: " + ", ".join(REQUIRED_COLUMNS)
        )
    df = df[REQUIRED_COLUMNS].copy()
    for col in ["match_id", "innings", "over", "runs", "wickets"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna().astype({"match_id": int, "innings": int, "over": int, "runs": int, "wickets": int})
    df["phase"] = pd.Categorical(df["over"].apply(phase_of), categories=PHASE_ORDER, ordered=True)
    return df.sort_values(["match_id", "innings", "over"]).reset_index(drop=True)


def phase_of(over: int) -> str:
    if over <= 10:
        return PHASE_ORDER[0]
    if over <= 40:
        return PHASE_ORDER[1]
    return PHASE_ORDER[2]


# ---------------------------------------------------------------- innings and matches


def innings_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per innings: total, wickets, overs faced and run rate."""
    out = (
        df.groupby(["match_id", "date", "innings", "batting_team", "bowling_team"], observed=True)
        .agg(runs=("runs", "sum"), wickets=("wickets", "sum"), overs=("over", "max"))
        .reset_index()
    )
    out["run_rate"] = (out["runs"] / out["overs"]).round(2)
    return out


def match_results(df: pd.DataFrame) -> pd.DataFrame:
    """Winner and margin for every match that has both innings."""
    inn = innings_summary(df)
    first = inn[inn["innings"] == 1].set_index("match_id")
    second = inn[inn["innings"] == 2].set_index("match_id")
    rows = []
    for match_id in first.index.intersection(second.index):
        a, b = first.loc[match_id], second.loc[match_id]
        if b["runs"] > a["runs"]:
            winner, margin = b["batting_team"], f"{10 - b['wickets']} wickets"
        elif a["runs"] > b["runs"]:
            winner, margin = a["batting_team"], f"{a['runs'] - b['runs']} runs"
        else:
            winner, margin = "Tie", "-"
        rows.append(
            {
                "match_id": match_id,
                "date": a["date"].date(),
                "batting_first": a["batting_team"],
                "score_1": f"{a['runs']}/{a['wickets']} ({a['overs']} ov)",
                "chasing": b["batting_team"],
                "score_2": f"{b['runs']}/{b['wickets']} ({b['overs']} ov)",
                "winner": winner,
                "margin": margin,
                "won_by": "Batting first" if winner == a["batting_team"] else ("Chasing" if winner == b["batting_team"] else "Tie"),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- team level


def team_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Batting, bowling and results per team, best average score first."""
    inn = innings_summary(df)
    results = match_results(df)

    bat = inn.groupby("batting_team").agg(
        innings=("runs", "size"),
        avg_score=("runs", "mean"),
        highest=("runs", "max"),
        lowest=("runs", "min"),
        score_std=("runs", "std"),
        run_rate=("run_rate", "mean"),
        avg_wickets_lost=("wickets", "mean"),
    )
    bowl = inn.groupby("bowling_team").agg(
        economy=("run_rate", "mean"),
        avg_wickets_taken=("wickets", "mean"),
    )
    played = pd.concat([results["batting_first"], results["chasing"]]).value_counts()
    wins = results["winner"].value_counts()

    out = bat.join(bowl)
    out["matches"] = played.reindex(out.index).fillna(0).astype(int)
    out["wins"] = wins.reindex(out.index).fillna(0).astype(int)
    out["win_%"] = (out["wins"] / out["matches"] * 100).round(1)
    out = out.round(1).sort_values("avg_score", ascending=False)
    out.index.name = "team"
    cols = ["matches", "wins", "win_%", "avg_score", "highest", "lowest", "score_std",
            "run_rate", "avg_wickets_lost", "economy", "avg_wickets_taken"]
    return out[cols].reset_index()


def phase_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Run rate and wickets lost per 10 overs for each team in each phase."""
    g = df.groupby(["batting_team", "phase"], observed=True)
    out = pd.DataFrame(
        {
            "overs": g["over"].size(),
            "run_rate": g["runs"].mean().round(2),
            "wickets_per_10_overs": (g["wickets"].mean() * 10).round(2),
        }
    ).reset_index()
    return out.rename(columns={"batting_team": "team"})


def overall_phase_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("phase", observed=True)
    total_runs = df["runs"].sum()
    total_wkts = df["wickets"].sum()
    return pd.DataFrame(
        {
            "run_rate": g["runs"].mean().round(2),
            "wickets_per_10_overs": (g["wickets"].mean() * 10).round(2),
            "share_of_runs_%": (g["runs"].sum() / total_runs * 100).round(1),
            "share_of_wickets_%": (g["wickets"].sum() / total_wkts * 100).round(1),
        }
    ).reset_index()


def run_curves(df: pd.DataFrame) -> pd.DataFrame:
    """Expected cumulative score after each over, per team.

    For every over, the average runs scored in that over is taken across the
    innings that were still going, then added up over by over.
    """
    per_over = df.groupby(["batting_team", "over"])["runs"].mean().reset_index()
    per_over["cumulative_runs"] = per_over.groupby("batting_team")["runs"].cumsum()
    return per_over.rename(columns={"batting_team": "team"})


def wickets_by_over(df: pd.DataFrame) -> pd.DataFrame:
    """How often a wicket falls in each over, across all innings."""
    g = df.groupby("over")
    return pd.DataFrame({"innings": g.size(), "wickets": g["wickets"].sum(),
                         "wickets_per_innings": g["wickets"].mean().round(3)}).reset_index()


def match_worm(df: pd.DataFrame, match_id: int) -> pd.DataFrame:
    m = df[df["match_id"] == match_id].copy()
    m["cumulative_runs"] = m.groupby("innings")["runs"].cumsum()
    m["cumulative_wickets"] = m.groupby("innings")["wickets"].cumsum()
    return m


# ---------------------------------------------------------------- charts


def _finish(ax, title):
    ax.set_title(title, fontsize=13, loc="left", fontweight="bold")
    sns.despine(ax=ax)
    ax.figure.tight_layout()
    return ax.figure


def _shade_phases(ax):
    ax.axvspan(0.5, 10.5, color=PHASE_COLORS[PHASE_ORDER[0]], zorder=0)
    ax.axvspan(40.5, 50.5, color=PHASE_COLORS[PHASE_ORDER[2]], zorder=0)


def plot_team_scores(df: pd.DataFrame):
    inn = innings_summary(df)
    order = inn.groupby("batting_team")["runs"].mean().sort_values(ascending=False).index
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.boxplot(data=inn, x="batting_team", y="runs", order=order, color="#cfe2f3",
                width=0.55, fliersize=0, ax=ax)
    sns.stripplot(data=inn, x="batting_team", y="runs", order=order, color=NAVY,
                  size=5, alpha=0.7, jitter=0.15, ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel("Innings total")
    return _finish(ax, "Innings totals by team")


def plot_phase_heatmap(df: pd.DataFrame):
    table = phase_summary(df).pivot(index="team", columns="phase", values="run_rate")
    table = table.reindex(columns=PHASE_ORDER)
    table = table.loc[table.mean(axis=1).sort_values(ascending=False).index]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.heatmap(table, annot=True, fmt=".2f", cmap="Blues", linewidths=1,
                cbar_kws={"label": "Runs per over"}, ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_title("Run rate by phase of the innings", fontsize=13, loc="left", fontweight="bold")
    fig.tight_layout()
    return fig


def plot_run_curves(df: pd.DataFrame, highlight: list[str] | None = None):
    curves = run_curves(df)
    fig, ax = plt.subplots(figsize=(9, 5))
    _shade_phases(ax)
    palette = dict(zip(sorted(curves["team"].unique()), sns.color_palette("tab10")))
    for team, c in curves.groupby("team"):
        strong = highlight is None or team in highlight
        ax.plot(c["over"], c["cumulative_runs"], color=palette[team] if strong else "#c8c8c8",
                linewidth=2.2 if strong else 1.2, label=team if strong else None)
    ax.set_xlim(0.5, 50.5)
    ax.set_xlabel("Over")
    ax.set_ylabel("Expected runs")
    ax.text(5.5, ax.get_ylim()[1] * 0.97, "Powerplay", ha="center", va="top", fontsize=9, color="#555")
    ax.text(45.5, ax.get_ylim()[1] * 0.97, "Death", ha="center", va="top", fontsize=9, color="#555")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.2, 1))
    return _finish(ax, "Run curve: expected score after each over")


def plot_wickets_by_over(df: pd.DataFrame):
    w = wickets_by_over(df)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    _shade_phases(ax)
    colors = [RED if o > 40 else (BLUE if o <= 10 else "#7f9bb5") for o in w["over"]]
    ax.bar(w["over"], w["wickets_per_innings"], color=colors, width=0.8)
    ax.set_xlim(0.5, 50.5)
    ax.set_xlabel("Over")
    ax.set_ylabel("Wickets per innings")
    return _finish(ax, "When wickets fall: average wickets in each over")


def plot_win_pct(df: pd.DataFrame):
    t = team_summary(df).sort_values("win_%", ascending=False)
    fig, ax = plt.subplots(figsize=(9, 4))
    sns.barplot(data=t, x="team", y="win_%", color=BLUE, ax=ax)
    for i, (w, m) in enumerate(zip(t["wins"], t["matches"])):
        ax.text(i, t["win_%"].iloc[i] + 1.5, f"{w}/{m}", ha="center", fontsize=10)
    ax.set_ylim(0, 100)
    ax.set_xlabel("")
    ax.set_ylabel("Win %")
    return _finish(ax, "Win percentage by team")


def plot_match_worm(df: pd.DataFrame, match_id: int):
    m = match_worm(df, match_id)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    _shade_phases(ax)
    for (innings, team), part in m.groupby(["innings", "batting_team"]):
        color = BLUE if innings == 1 else RED
        ax.plot(part["over"], part["cumulative_runs"], color=color, linewidth=2.2,
                label=f"{team} ({part['runs'].sum()}/{part['wickets'].sum()})")
        falls = part[part["wickets"] > 0]
        ax.scatter(falls["over"], falls["cumulative_runs"], color=color, s=28 * falls["wickets"],
                   zorder=3, edgecolor="white")
    ax.set_xlim(0.5, 50.5)
    ax.set_xlabel("Over")
    ax.set_ylabel("Runs")
    ax.legend(frameon=False, loc="upper left")
    return _finish(ax, f"Match {match_id}: score progression (dots mark wickets)")
