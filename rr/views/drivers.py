"""Key questions: which survey questions are most linked to leaving, government-wide, and over the years."""
import altair as alt
import pandas as pd
import streamlit as st

from rr import data, ui

KEYS = {"overall": "importance_overall", "outside": "importance_outside", "fedjob": "importance_fedjob",
        "other": "importance_other"}
NAMES = {"overall": "All leaving", "outside": "Leave government", "fedjob": "Another federal job",
         "other": "Other reasons"}


def render():
    out = data.outputs()
    qs = out["questions"]
    ui.page_header("Key questions · government-wide", "What goes with leaving intention",
                   "The survey questions most linked to people considering leaving, across government.")
    if not qs:
        st.info("No analysis outputs found in logit_by_year_out/. Run fevs_logistic_regression.py first.")
        return

    years = list(qs)
    c1, c2, c3 = st.columns([1, 2.4, 1])
    year = c1.selectbox("Survey year", years, index=len(years) - 1)
    key = c2.radio("Kind of leaving", list(KEYS), format_func=NAMES.get, horizontal=True)
    n = c3.selectbox("Questions shown", [8, 12, 20], index=1)

    q = qs[year].sort_values(KEYS[key], ascending=False).head(n).copy()
    q["label"] = q["item"].tolist()
    q["text"] = [t if "_" not in i else f"Poor performers in my unit: option {i.split('_')[1]}"
                 for i, t in zip(q["item"], q["text"].fillna(""))]
    q["share"] = 100 * q[KEYS[key]]
    flag = q["item"].isin(data.OUTCOME_LIKE) if year == data.YEAR else False
    q["kind"] = pd.Series(flag, index=q.index).map({True: "Overall satisfaction", False: "Workplace experience"})

    ui.section(f"Most important questions, {NAMES[key].lower()}, {year}",
               note="All questions together add up to 100%. Grey: overall satisfaction questions, which show who is "
               "unhappy more than why.")
    chart = alt.Chart(q).mark_bar(height=16).encode(
        y=alt.Y("label:N", sort=q["label"].tolist(), title=None, axis=alt.Axis(labelLimit=520, ticks=False,
                                                                              domain=False)),
        x=alt.X("share:Q", title="Share of importance (%)"),
        color=alt.Color("kind:N", scale=alt.Scale(domain=["Workplace experience", "Overall satisfaction"],
                                                  range=[ui.ACCENT, "#B7BDCB"]), title=None),
        tooltip=["text", alt.Tooltip("share:Q", format=".1f", title="%")],
    )
    text = chart.mark_text(align="left", dx=4, color=ui.MUTED, fontSize=11).encode(
        text=alt.Text("share:Q", format=".1f"), color=alt.value(ui.MUTED))
    st.altair_chart((chart + text).properties(height=26 * len(q) + 40), use_container_width=True)

    # --- One question across the years -------------------------------------------------------------------
    trends = out["trends"]
    if trends is None or trends.empty:
        return
    ui.section("One question across the years",
               note="Questions are matched across years by their exact wording.")
    g = trends.groupby("key").agg(text=("text", "last"), years=("year", "nunique"),
                                  mean=("importance_overall", "mean"))
    g = g[g["years"] >= 3].sort_values("mean", ascending=False)
    pick = st.selectbox("Question", g.index, format_func=lambda k: g.at[k, "text"], index=min(1, len(g) - 1))
    t = trends[trends["key"] == pick].sort_values("year")
    long = pd.concat([pd.DataFrame({"year": t["year"].astype(str), "kind": NAMES[k],
                                    "share": 100 * t[f"importance_{k}"]}) for k in KEYS])
    order = [NAMES[k] for k in KEYS]
    colors = [ui.INK, ui.DEST_COLORS["outside"], ui.DEST_COLORS["fedjob"], ui.DEST_COLORS["other"]]
    line = alt.Chart(long).mark_line(point=True, strokeWidth=2).encode(
        x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("share:Q", title="Share of importance (%)"),
        color=alt.Color("kind:N", sort=order, scale=alt.Scale(domain=order, range=colors), title=None),
        tooltip=["year", "kind", alt.Tooltip("share:Q", format=".1f")])
    st.altair_chart(line.properties(height=300), use_container_width=True)
