"""Reliability: how far the predictions can be trusted, at the unit level where HR uses them.
Model statistics for analysts sit in one collapsed section at the bottom."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from rr import data, ui

AUC_NAMES = {"AUC_any": "Any leaving", "AUC_outside": "Leave government", "AUC_fedjob": "Another federal job",
             "AUC_other": "Other reasons"}


def render():
    out = data.outputs()
    s = out["summary"]
    b = data.bundle()
    m = b["metrics"]
    ui.page_header("Retention Radar · Reliability", "How far the predictions can be trusted")
    ui.step_bar({"5"})
    tc = data.temporal_check()
    ui.step(5, "Can Diana rely on these numbers?",
            note="Checked on whole units, using survey answers the model had never seen.",
            lead="Good enough to decide <b>where to look first</b>; not precise enough to read a unit's rate to the "
                 "point. Last year's model works almost as well, so a new survey can be scored right away.")
    figs = [("Picks the right person", f"{100 * m['AUC_any']:.0f} in 100",
             "someone considering leaving, over someone who is not", False)]
    if tc is not None:
        e_same = (tc["same_any"] - tc["rep_any"]).abs().mean()
        e_last = (tc["last_any"] - tc["rep_any"]).abs().mean()
        figs += [("Typical gap for a unit", f"±{e_same:.0f} pts", f"predicted vs survey answer, {len(tc)} units",
                  False),
                 ("With last year's data", f"±{e_last:.0f} pts", "almost as good: no need to wait for new data",
                  False)]
    ui.figs(figs)

    # --- 1. Unit level (the level HR uses) ------------------------------------------------------------------
    ui.section("Predicted vs survey answer, by unit",
               note="Each dot is one unit. On the dashed line, the prediction matches what people said.")
    d = data.dataset()
    if d["y"] is None:
        st.info("This check needs the leaving question in the file (and short-survey mode off).")
    else:
        _unit_check(d)

    # --- 1b. Last year's model on this year's units --------------------------------------------------------
    tc = data.temporal_check()
    if tc is not None:
        ui.section("Using last year's survey to predict this year",
                   note=f"A model built on the 2023 survey, checked against 2024 answers in {len(tc)} sub-agencies.")
        rows = []
        for col, lab in [("same", "2024 survey (same year)"), ("last", "2023 survey (last year)")]:
            e = (tc[f"{col}_any"] - tc["rep_any"]).abs()
            eo = (tc[f"{col}_outside"] - tc["rep_outside"]).abs()
            rho = tc[f"{col}_any"].rank().corr(tc["rep_any"].rank())
            rows.append([lab, f"{e.mean():.1f}", f"{e.max():.1f}", f"{eo.mean():.1f}", f"{rho:.2f}"])
        ui.table(["Built on", "Typical gap (pts)", "Largest gap", "Typical gap · leave gov.", "Order match"], rows)
        st.caption("Gap: difference between the predicted and the survey share considering leaving, per unit. "
                   "Some units are several points off, so use the predictions to decide where to look, not as "
                   "exact rates.")

    with st.expander("Technical details (for analysts)"):
        _technical(out, s, b, m)


def _technical(out, s, b, m):
    # --- Individual level ---------------------------------------------------------------------------------
    ui.section(f"Individual level, {data.YEAR} test set",
               note="AUC: the chance that a person considering leaving is ranked above one who is not "
               "(0.5 = coin flip, 1 = perfect). Recall: share of people with that answer whom the model labels "
               "correctly, using the prior-corrected rule that is fair to rare answers.")
    cm = out["confusion"].get(data.YEAR, {}).get("prior_corrected")
    recall = {}
    if cm is not None:
        diag = np.diag(cm.to_numpy())
        recall = dict(zip(["no", "other", "fedjob", "outside"], diag))
    rows = [["Any leaving", f"{m['AUC_any']:.3f}", "–", f"{100 * m['capture_top_any']:.0f}%"],
            ["Leave government", f"{m['AUC_outside']:.3f}", ui.pct(100 * recall.get("outside", np.nan), 0),
             f"{100 * m['capture_top_outside']:.0f}%"],
            ["Another federal job", f"{m['AUC_fedjob']:.3f}", ui.pct(100 * recall.get("fedjob", np.nan), 0),
             f"{100 * m['capture_top_fedjob']:.0f}%"],
            ["Other reasons", f"{m['AUC_other']:.3f}", ui.pct(100 * recall.get("other", np.nan), 0),
             f"{100 * m['capture_top_other']:.0f}%"]]
    ui.table(["", "AUC", "Recall", "Found in the riskiest 10%"], rows)
    st.caption(f"Test set: {b['n_test']:,} respondents. 'Found in the riskiest 10%': share of all people with that "
               "answer who are among the 10% the model rates most at risk. Leaving for other reasons (including "
               "retirement) is the hardest to estimate.")

    c1, c2 = st.columns([1, 1.15])
    with c1:
        if cm is not None:
            st.markdown('<p class="rr-cap">Who is predicted as what <span>· rows: true answer, each row 100%</span></p>',
                        unsafe_allow_html=True)
            _confusion(cm)
    with c2:
        if s is not None:
            st.markdown('<p class="rr-cap">AUC by year <span>· one model per year</span></p>', unsafe_allow_html=True)
            long = pd.concat([pd.DataFrame({"year": s.index.astype(str), "kind": n, "auc": s[c]})
                              for c, n in AUC_NAMES.items()])
            order = list(AUC_NAMES.values())
            colors = [ui.INK, ui.DEST_COLORS["outside"], ui.DEST_COLORS["fedjob"], ui.DEST_COLORS["other"]]
            ch = alt.Chart(long).mark_line(point=True, strokeWidth=2).encode(
                x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("auc:Q", title="AUC", scale=alt.Scale(domain=[0.6, 0.85])),
                color=alt.Color("kind:N", sort=order, scale=alt.Scale(domain=order, range=colors), title=None,
                                legend=alt.Legend(columns=2, labelLimit=200)),
                tooltip=["year", "kind", alt.Tooltip("auc:Q", format=".3f")])
            st.altair_chart(ch.properties(height=290), use_container_width=True)

    _how_it_works(b)

    if "calibration_by_year" in out["images"]:          # plain heading: expanders cannot be nested
        st.markdown('<p class="rr-cap">Calibration by year <span>· from the analysis script</span></p>',
                    unsafe_allow_html=True)
        st.image(out["images"]["calibration_by_year"])


def _unit_check(d):
    groups = data.groups_of(d)
    org_col, _ = data.columns_for(d)
    orgs = d["meta"][org_col].astype(str).to_numpy() if org_col else np.array(["All"] * len(groups))
    rows = []
    for (o, g) in pd.unique(pd.Series(list(zip(orgs, groups)))):
        msk = (orgs == o) & (groups == g)
        n = int(msk.sum())
        if n < 30:
            continue
        e, r = data.est_shares(d, msk), data.rep_shares(d, msk)
        if r is None:
            continue
        rows.append({"org": o, "unit": g, "n": n, "est": e["any"], "rep": r["any"],
                     "est_out": e["outside"], "rep_out": r["outside"]})
    t = pd.DataFrame(rows)
    if t.empty:
        st.info("Not enough respondents per unit for this check.")
        return
    t["err"] = t["est"] - t["rep"]
    t["err_out"] = t["est_out"] - t["rep_out"]
    lim = [min(t["est"].min(), t["rep"].min()) - 3, max(t["est"].max(), t["rep"].max()) + 3]

    c1, c2 = st.columns([1.2, 1])
    with c1:
        diag = alt.Chart(pd.DataFrame({"x": lim, "y": lim})).mark_line(color="#C9CED9", strokeDash=[4, 3]).encode(
            x="x:Q", y="y:Q")
        dots = alt.Chart(t).mark_circle(opacity=0.85, color=ui.ACCENT).encode(
            x=alt.X("rep:Q", title="Said in survey: % considering leaving", scale=alt.Scale(domain=lim),
                    axis=alt.Axis(tickCount=6)),
            y=alt.Y("est:Q", title="Predicted: % considering leaving", scale=alt.Scale(domain=lim),
                    axis=alt.Axis(tickCount=6)),
            size=alt.Size("n:Q", title="People", scale=alt.Scale(range=[30, 400]), legend=None),
            tooltip=["org", "unit", "n", alt.Tooltip("rep:Q", format=".1f"), alt.Tooltip("est:Q", format=".1f")])
        st.altair_chart((diag + dots).properties(height=340), use_container_width=True)
    with c2:
        bins = [0, 250, 500, 1000, 10 ** 9]
        names = ["30–249", "250–499", "500–999", "1,000+"]
        t["size"] = pd.cut(t["n"], bins, labels=names, right=False)
        rows = []
        for name in names:
            s = t[t["size"] == name]
            if len(s):
                rows.append([name, f"{len(s)}", f"{s['err'].abs().mean():.1f}", f"{s['err'].abs().max():.1f}",
                             f"{s['err_out'].abs().mean():.1f}"])
        rows.append(["All units", f"{len(t)}", f"{t['err'].abs().mean():.1f}", f"{t['err'].abs().max():.1f}",
                     f"{t['err_out'].abs().mean():.1f}"])
        st.markdown('<p class="rr-cap">Gap between prediction and survey answer <span>· points, '
                    'by unit size</span></p>', unsafe_allow_html=True)
        ui.table(["People", "Units", "Typical gap", "Largest gap", "Typical gap · leave gov."], rows,
                 emph_rows=[len(rows) - 1])
        st.caption("Bigger units are predicted more closely.")


def _confusion(cm):
    labels = ["No", "Other", "Fed job", "Outside"]
    v = cm.to_numpy()
    long = pd.DataFrame([{"true": labels[i], "pred": labels[j], "v": 100 * v[i, j]}
                         for i in range(4) for j in range(4)])
    base = alt.Chart(long).encode(
        x=alt.X("pred:N", sort=labels, title="Predicted", axis=alt.Axis(labelAngle=0, orient="top")),
        y=alt.Y("true:N", sort=labels, title="True answer"))
    heat = base.mark_rect().encode(color=alt.Color("v:Q", scale=alt.Scale(range=["#FFFFFF", ui.ACCENT],
                                                                           domain=[0, 100]), legend=None))
    txt = base.mark_text(fontSize=13).encode(text=alt.Text("v:Q", format=".0f"),
                                             color=alt.condition("datum.v > 45", alt.value("#FFFFFF"),
                                                                 alt.value(ui.INK)))
    st.altair_chart((heat + txt).properties(height=250), use_container_width=True)


def _how_it_works(b):
    ui.section("How the model works", note="The team's analysis script (fevs_logistic_regression.py) and export "
               "(export_models.py). The dashboard only applies the saved model.")
    n_kept = b["n_train"] + b["n_test"]
    rows = [
        ["Data", "OPM FEVS 2024 public release file, one row per respondent."],
        ["Who is used", f"{n_kept:,} respondents who answered the leaving question, have a survey weight and "
                        "answered at least half of the scale questions."],
        ["Target", "DLEAVING: not leaving · other reasons · another federal job · leave government (4 classes)."],
        ["Inputs", f"{len(b['scale_cols'])} agree/satisfy questions on a 1–5 scale and "
                   f"{len(b['num_cols']) - len(b['scale_cols'])} tick boxes (Q16). Questions that ask about leaving "
                   "directly are removed by wording. No demographics."],
        ["Missing answers", "Blank and \u201cDo not know\u201d (X) are missing, never a score. Each is filled with "
                            "the training median and gets a \u201cno answer\u201d flag, so the model can use the "
                            "fact that someone skipped."],
        ["Scaling", "Every input standardized (mean 0, SD 1) on the training data."],
        ["Split", f"Stratified 80/20 ({b['n_train']:,} training, {b['n_test']:,} test). The test set is never used "
                  "for training or tuning; the demo file holds only test respondents."],
        ["Model", "Multinomial logistic regression, L2 penalty; strength C chosen from 0.01, 0.1, 1 on a "
                  f"validation part of the training data (C = {b.get('C', 0.01)})."],
        ["Survey weights", "POSTWT used in training (sample weights), in every evaluation metric and in all "
                           "shares on this dashboard."],
        ["Unit estimate", "Average of the model's probabilities over a unit's respondents, survey-weighted."],
    ]
    ui.table(["Step", "What is done"], [[f"<b>{a}</b>", f'<span style="text-align:left;display:block">{b_}</span>']
                                        for a, b_ in rows])
