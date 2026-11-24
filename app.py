"""Streamlit app for exploring one-day cricket scores over by over.

Run locally:
    streamlit run app.py
"""

from pathlib import Path

import streamlit as st

from src.analysis import (
    REQUIRED_COLUMNS,
    innings_summary,
    load_overs,
    match_results,
    overall_phase_summary,
    phase_summary,
    plot_match_worm,
    plot_phase_heatmap,
    plot_run_curves,
    plot_team_scores,
    plot_wickets_by_over,
    plot_win_pct,
    team_summary,
)

SAMPLE_DATA = Path(__file__).parent / "data" / "ball_by_over.csv"

st.set_page_config(page_title="Cricket Score Analysis", layout="wide")
st.title("Cricket Score Analysis")
st.write(
    "Over-by-over analysis of one-day matches: team scoring, run rates in each phase of the "
    "innings, when wickets fall, and how each match unfolded."
)

# ---------------------------------------------------------------- data source
with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload an over-by-over CSV", type="csv")
    st.caption("Required columns: " + ", ".join(REQUIRED_COLUMNS))
    with open(SAMPLE_DATA, "rb") as f:
        st.download_button("Download sample CSV", f, file_name="ball_by_over.csv")

try:
    df = load_overs(uploaded if uploaded is not None else SAMPLE_DATA)
except ValueError as err:
    st.error(str(err))
    st.stop()

if df.empty:
    st.error("The file has no usable rows.")
    st.stop()

if uploaded is None:
    st.info("Showing the sample dataset. Upload your own CSV from the sidebar to analyze it.")

teams = sorted(df["batting_team"].unique())
with st.sidebar:
    st.header("Highlight")
    highlight = st.multiselect("Teams on the run curve", teams, default=teams)

# ---------------------------------------------------------------- headline numbers
innings = innings_summary(df)
results = match_results(df)
phases = overall_phase_summary(df).set_index("phase")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Matches", df["match_id"].nunique())
c2.metric("Average innings total", f"{innings['runs'].mean():.0f}")
c3.metric("Overall run rate", f"{df['runs'].mean():.2f}")
if "Death (41-50)" in phases.index:
    c4.metric("Death overs run rate", f"{phases.loc['Death (41-50)', 'run_rate']:.2f}")

# ---------------------------------------------------------------- tabs
tab_teams, tab_phases, tab_curves, tab_wickets, tab_match, tab_data = st.tabs(
    ["Teams", "Phases", "Run curves", "Wickets", "Match view", "Data"]
)

with tab_teams:
    summary = team_summary(df)
    st.dataframe(summary, hide_index=True, width="stretch")
    left, right = st.columns(2)
    left.pyplot(plot_team_scores(df))
    if not results.empty:
        right.pyplot(plot_win_pct(df))

with tab_phases:
    st.caption("Powerplay is overs 1 to 10, middle overs are 11 to 40, death overs are 41 to 50.")
    st.dataframe(phases.reset_index(), hide_index=True, width="stretch")
    st.pyplot(plot_phase_heatmap(df))
    st.dataframe(
        phase_summary(df).pivot(index="team", columns="phase", values="wickets_per_10_overs"),
        width="stretch",
    )
    st.caption("Table above: wickets lost per 10 overs in each phase.")

with tab_curves:
    st.pyplot(plot_run_curves(df, highlight=highlight or None))
    st.caption(
        "Each line adds up the average runs a team scores in each over, using the innings "
        "that were still going at that point."
    )

with tab_wickets:
    st.pyplot(plot_wickets_by_over(df))

with tab_match:
    labels = {
        r.match_id: f"Match {r.match_id}: {r.batting_first} vs {r.chasing} ({r.winner} won by {r.margin})"
        for r in results.itertuples()
    } or {m: f"Match {m}" for m in sorted(df["match_id"].unique())}
    match_id = st.selectbox("Choose a match", list(labels), format_func=labels.get)
    st.pyplot(plot_match_worm(df, match_id))
    if not results.empty:
        st.dataframe(results, hide_index=True, width="stretch")
        st.caption(
            f"Teams batting first won {int((results['won_by'] == 'Batting first').sum())} matches "
            f"and chasing teams won {int((results['won_by'] == 'Chasing').sum())}."
        )

with tab_data:
    st.dataframe(innings, hide_index=True, width="stretch")
    st.download_button("Download team summary", summary.to_csv(index=False), file_name="team_summary.csv")
    st.download_button("Download match results", results.to_csv(index=False), file_name="match_results.csv")
