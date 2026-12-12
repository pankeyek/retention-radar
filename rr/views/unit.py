"""Unit detail: one unit's leaving intention, what is different about it, whether it is new, and what-if."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

import hr_core as core
from rr import data, ui


def render():
    d = data.dataset()
    org_list = data.orgs(d)
    if st.session_state.org not in org_list:
        st.session_state.org = org_list[0]

    head = st.container()
    ui.step_bar({"2", "3", "4"})
    c1, c2, c3 = st.columns([2, 2.4, 1.4])
    st.session_state.org = c1.selectbox("Organization", org_list, index=org_list.index(st.session_state.org))
    org = st.session_state.org
    t = data.unit_table(d, org)
    units = t.loc[~t["hidden"], "unit"].tolist()
    if not units:
        st.info("No unit in this organization reaches the minimum group size.")
        return
    if st.session_state.unit not in units:
        st.session_state.unit = units[0]
    st.session_state.unit = c2.selectbox("Unit", units, index=units.index(st.session_state.unit))
    kinds = ["any", "outside", "fedjob"]
    kind = c3.selectbox("Focus", kinds, format_func=lambda k: data.SHORT[k], key="unit_focus")
    unit = st.session_state.unit

    om = data.org_mask(d, org)
    m = om & (data.groups_of(d) == unit)
    row = t[t["unit"] == unit].iloc[0]
    est, rep = data.est_shares(d, m), data.rep_shares(d, m)
    org_est = data.est_shares(d, om)
    gov, gov_e = data.gov_reported(), data.gov_estimated()

    with head:
        ui.page_header(f"Unit detail · {org}", unit,
                       meta=f"<b>{int(m.sum()):,}</b> people · {ui.esc(d['name'])}")

    # --- Key figures -----------------------------------------------------------------------------------------
    figs = [(f"Considering leaving {ui.tag('estimated')}", ui.pct(est["any"]),
             f"government-wide {ui.pct(gov_e['any'])}", row["tier"] == "High")]
    if rep:
        figs.append((f"Considering leaving {ui.tag('reported')}", ui.pct(rep["any"]),
                     f"government-wide {ui.pct(gov['any'])}", False))
        figs.append((f"To leave government {ui.tag('reported')}", ui.pct(rep["outside"]),
                     f"government-wide {ui.pct(gov['outside'])}", rep["outside"] > gov["outside"] + 1))
    else:
        figs.append((f"To leave government {ui.tag('estimated')}", ui.pct(est["outside"]),
                     f"government-wide {ui.pct(gov_e['outside'])}", est["outside"] > gov_e["outside"] + 1))
    figs.append(("Risk", row["tier"], "compared with government", row["tier"] == "High"))
    ui.figs(figs)
    with st.expander("Breakdown by where people would go"):
        vmax = max(50.0, max(est.values()))
        rows = [[data.LABEL[k], ui.bar(est[k], vmax, ui.ACCENT if k == "any" else ui.DEST_COLORS[k]) + ui.pct(est[k]),
                 ui.pct(rep[k]) if rep else "–", ui.pct(org_est[k]), ui.pct(gov[k])] for k in data.ORDER]
        ui.table(["", f"This unit {ui.tag('estimated')}", f"This unit {ui.tag('reported')}",
                  f"Organization {ui.tag('estimated')}", f"Government-wide {ui.tag('reported')}"], rows, emph_rows=[0])

    # --- Step 2: why this unit ----------------------------------------------------------------------------------
    gaps = data.driver_gaps(d, m, kind, st.session_state.show_outcome_like, top_k=12)
    flagged = gaps[gaps["odds_effect"] > 1.02] if len(gaps) else gaps
    lead = None
    if len(flagged):
        g0 = flagged.iloc[0]
        lead = (f"Main issue: {ui.qcode(g0['item'], g0['question'])} · {g0['group_avg']:.1f} here, "
                f"{g0['ref_avg']:.1f} government. Hover a code for the question.")
    ui.step(2, "Why this unit?",
            note="Average answer, 1 = worst, 5 = best. Hover a point for the full question.",
            lead=lead)
    if gaps.empty:
        st.info("No comparable questions in this file.")
    else:
        _gap_chart(gaps.head(7))
        with st.expander("The numbers behind the chart"):
            rows = [[ui.qcode(g.item, g.question), f"{g.group_avg:.2f}", f"{g.ref_avg:.2f}", ui.gap(g.difference)]
                    for g in gaps.head(10).itertuples()]
            ui.table(["Question", "This unit", "Government-wide", "Difference"], rows)

    # --- Step 3: is it new --------------------------------------------------------------------------------------
    history = None
    if len(gaps):
        top = (flagged if len(flagged) else gaps).iloc[0]
        history = _over_time(unit, org, top["item"], top["question"])

    # --- Step 4: what if --------------------------------------------------------------------------------------
    n_resp = int(m.sum())
    ui.step(4, "What if we act?",
            note="A prediction based on patterns in the survey, not a promise.",
            lead="Each bar: fewer people considering leaving if this unit matched government on that question.")
    levers = _levers(d, m, kind)
    if levers.empty:
        st.markdown('<p class="rr-lead">This unit is at or above the government average on every key question.</p>',
                    unsafe_allow_html=True)
        shifts, base, scen, labels = {}, est, est, {}
    else:
        _lever_chart(levers, kind, n_resp)
        labels = dict(zip(levers["item"], levers["question"]))
        gap_of = dict(zip(levers["item"], levers["gap"]))
        st.markdown('<div class="rr-cap" style="margin-top:1.2rem">Try a scenario <span>· pick up to three '
                    'questions</span></div>', unsafe_allow_html=True)
        left, right = st.columns([1.15, 1], gap="large")
        with left:
            picked = st.multiselect("Questions", list(labels), default=list(levers["item"])[:1], max_selections=3,
                                    format_func=lambda i: f"{i} · {data.short_q(labels[i], 34)}",
                                    key=f"wi_{unit}_{kind}")
            shifts = {}
            for item in picked:
                g = gap_of[item]
                mode = st.segmented_control(
                    f"{item} · {data.short_q(labels[item], 40)}", ["Half the gap", "Match government", "Custom"],
                    default="Match government", key=f"wim_{unit}_{item}",
                    help=f"This unit is {g:.2f} points below the government average (1–5 scale)")
                if mode == "Custom":
                    shifts[item] = st.slider("Change in average answer", -1.0, 1.0, round(g * 4) / 4 or 0.25, 0.05,
                                             key=f"wis_{unit}_{item}")
                else:
                    shifts[item] = g / 2 if mode == "Half the gap" else g
        base, scen = core.what_if(data.bundle(), d["X"], m, d["w"], shifts)
        with right:
            st.markdown('<div class="rr-panel-k">Result · out of 100 people</div>', unsafe_allow_html=True)
            cells = ""
            for k in ["any", "outside"]:
                dlt = scen[k] - base[k]
                people = round(abs(dlt) / 100 * n_resp)
                color = ui.ACCENT if k == "any" else ui.DEST_COLORS["outside"]
                change = (f' · <span style="color:#2F9E66;font-weight:700">{people:,} fewer people</span>' if people > 0
                          else (f' · <span style="color:#C2373C;font-weight:700">{people:,} more people</span>'
                                if dlt > 0.05 else ""))
                cells += (f'<div class="g"><div class="l">{data.LABEL[k]}</div>'
                          f'{ui.waffle(base[k], scen[k], color)}'
                          f'<div class="rr-wkey"><b>{base[k]:.1f} → {scen[k]:.1f}</b> in 100{change}</div></div>')
            st.markdown(f'<div class="rr-wi-result">{cells}</div>'
                        '<div class="rr-wkey" style="margin-top:0.6rem"><i style="display:inline-block;width:10px;'
                        'height:10px;background:#7CC9A0;border-radius:2px"></i> would no longer be considering '
                        'leaving</div>', unsafe_allow_html=True)
    whatif = (shifts, base, scen, labels, n_resp)

    brief = _brief(unit, org, n_resp, est, rep, gov, gov_e, row["tier"], gaps, history, whatif, d["name"])
    st.markdown('<div style="height:1.2rem"></div>', unsafe_allow_html=True)
    c1, c2 = st.columns([1.3, 2])
    c1.download_button("Download unit summary", brief, f"unit_summary_{unit[:40].replace(' ', '_')}.md",
                       "text/markdown", type="primary", use_container_width=True)
    with st.expander("Preview the summary"):
        st.markdown(brief)


def _f2(v):
    return f"{v:.2f}" if v == v else "–"


def _over_time(unit, org, item, question, title=True):
    now, old, how = data.unit_history(unit, org)
    hist = data.org_history(org)
    if now is None and hist is None:
        return None
    col = f"avg_{item}"
    if title:
        ui.step(3, "Is it new, or long-standing?",
                note="Sub-agencies can only be compared between 2019 and 2024. The department is shown for every year.",
                lead=f"Main issue: {ui.qcode(item, question)}")
    plain = None

    # Unit: 2019 vs 2024
    if now is not None and old is not None and not unit.startswith("All other units") and col in now.index:
        g19, g24 = data.gov_item_avg(item, 2019), data.gov_item_avg(item, 2024)
        o = data.org_years()
        gl19 = o[(o["agency"] == "ALL") & (o["year"] == 2019)].iloc[0]
        gl24 = o[(o["agency"] == "ALL") & (o["year"] == 2024)].iloc[0]
        rows = [["Considering leaving (%)", f"{old['rep_any']:.1f}", f"{gl19['rep_any']:.1f}",
                 f"{now['rep_any']:.1f}", f"{gl24['rep_any']:.1f}"],
                ["To leave government (%)", f"{old['rep_outside']:.1f}", f"{gl19['rep_outside']:.1f}",
                 f"{now['rep_outside']:.1f}", f"{gl24['rep_outside']:.1f}"],
                [f"{ui.qcode(item, question)} (average, 1–5)", _f2(old[col]),
                 _f2(g19),
                 f"{now[col]:.2f}", f"{g24:.2f}"]]
        has19 = old[col] == old[col] and g19 == g19
        below19 = has19 and old[col] < g19 - 0.05
        below24 = now[col] < g24 - 0.05
        if below24 and not has19:
            verdict = (f"<b>Below government in 2024</b> ({now[col]:.2f} vs {g24:.2f}). There is no 2019 answer to "
                       "compare, so whether it is new cannot be told.")
        elif below19 and below24:
            verdict = (f"<b>Long-standing.</b> This answer was already below the government average in 2019 "
                       f"({old[col]:.2f} vs {g19:.2f}) and still is in 2024 ({now[col]:.2f} vs {g24:.2f}).")
        elif below24:
            verdict = (f"<b>New since 2019.</b> In 2019 this unit was at or above the government average "
                       f"({old[col]:.2f} vs {g19:.2f}); in 2024 it is below ({now[col]:.2f} vs {g24:.2f}).")
        else:
            verdict = "Not below the government average in 2024 on this question."
        note = ""
        if how == "name" or old["name"].lower() != unit.lower():
            note = (f" In 2019 this unit was listed as “{ui.esc(old['name'])}”"
                    f"{' (matched by name)' if how == 'name' else ' (same code)'}; its boundaries may differ.")
        ui.answer("Verdict", verdict)
        heads = ["", "2019 · this unit", "2019 · government", "2024 · this unit", "2024 · government"]
        if title:
            ui.table(heads, rows)
        else:
            with st.expander("The numbers"):
                ui.table(heads, rows)
        if note:
            st.markdown(f'<p class="rr-note" style="margin-top:0.5rem">{note}</p>', unsafe_allow_html=True)
        plain = ui._strip_tags(verdict) + ui._strip_tags(note)
    elif now is not None:
        st.markdown('<p class="rr-note">No comparable 2019 unit (new or regrouped unit, or an "all other" '
                    'group whose members change between years).</p>', unsafe_allow_html=True)
        plain = "No comparable 2019 unit."

    # Department: every year, for the same question
    if hist is not None and col in hist.columns:
        mine = hist[hist["agency_name"] == org]
        gov = hist[hist["agency"] == "ALL"]
        long = pd.concat([pd.DataFrame({"year": mine["year"].astype(str), "who": org, "v": mine[col]}),
                          pd.DataFrame({"year": gov["year"].astype(str), "who": "Government-wide", "v": gov[col]})])
        long = long.dropna()
        if long["year"].nunique() >= 3:
            base = alt.Chart(long).encode(
                x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("v:Q", title="Average answer", scale=alt.Scale(zero=False)),
                color=alt.Color("who:N", scale=alt.Scale(domain=[org, "Government-wide"],
                                                         range=[ui.ACCENT, ui.FAINT]), title=None),
                strokeDash=alt.StrokeDash("who:N", scale=alt.Scale(domain=[org, "Government-wide"],
                                                                   range=[[1, 0], [4, 3]]), legend=None),
                tooltip=["year", "who", alt.Tooltip("v:Q", format=".2f")])
            c1, _ = st.columns([1.3, 1])
            with c1:
                st.markdown(f'<p class="rr-cap">{ui.esc(org)} <span>· same question, every year</span></p>',
                            unsafe_allow_html=True)
                st.altair_chart((base.mark_line(strokeWidth=2) + base.mark_point(filled=True, size=40))
                                .properties(height=190), use_container_width=True)
    return plain


def _gap_chart(g):
    g = g.copy()
    g["label"] = g["item"].tolist()
    order = g["label"].tolist()
    long = pd.concat([
        pd.DataFrame({"label": g["label"], "who": "This unit", "avg": g["group_avg"]}),
        pd.DataFrame({"label": g["label"], "who": "Government-wide", "avg": g["ref_avg"]}),
    ])
    lo = float(min(g["group_avg"].min(), g["ref_avg"].min())) - 0.15
    hi = float(max(g["group_avg"].max(), g["ref_avg"].max())) + 0.15
    qtext = dict(zip(g["item"], g["question"]))
    long["question"] = long["label"].map(qtext)
    y = alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=80, ticks=False, domain=False,
                                                               labelFontSize=13, labelFontWeight=600))
    x = alt.X("avg:Q", title="Average answer (1 = worst, 5 = best)", scale=alt.Scale(domain=[lo, hi]),
              axis=alt.Axis(tickCount=6, format=".1f"))
    line = alt.Chart(long).mark_line(color="#C9CED9", strokeWidth=2).encode(y=y, x=x, detail="label:N")
    pts_ = alt.Chart(long).mark_point(filled=True, size=90, opacity=1).encode(
        y=y, x=x,
        color=alt.Color("who:N", scale=alt.Scale(domain=["This unit", "Government-wide"],
                                                  range=[ui.ACCENT, "#A3AABB"]), title=None),
        tooltip=[alt.Tooltip("question:N", title="Question"), alt.Tooltip("who:N", title=" "),
                 alt.Tooltip("avg:Q", format=".2f", title="Average")])
    st.altair_chart(alt.layer(line, pts_).properties(height=30 * len(order) + 40), use_container_width=True)


def _levers(d, m, kind):
    """For each key question where the unit is below the government average: the estimated change in the unit's
    leaving intention if its average answer reached the government average (model what-if)."""
    gaps = data.driver_gaps(d, m, kind, True, top_k=15)
    rows = []
    for g in gaps.itertuples():
        gap = g.ref_avg - g.group_avg
        if gap <= 0.02:
            continue
        base, scen = core.what_if(data.bundle(), d["X"], m, d["w"], {g.item: gap})
        rows.append({"item": g.item, "question": g.question, "unit_avg": g.group_avg, "gov_avg": g.ref_avg,
                     "gap": gap, "effect": scen[kind] - base[kind], "effect_out": scen["outside"] - base["outside"]})
    t = pd.DataFrame(rows)
    return t.sort_values("effect").reset_index(drop=True) if len(t) else t


def _lever_chart(levers, kind, n_resp):
    t = levers.head(8).copy()
    t["label"] = t["item"].tolist()
    t["drop"] = -t["effect"]
    t["kindc"] = ["broad" if i in data.OUTCOME_LIKE else ("top" if j == 0 else "rest")
                  for j, i in enumerate(t["item"])]
    t["txt"] = [f"−{v:.1f}" for v in t["drop"]]
    t["people"] = [round(v / 100 * n_resp) for v in t["drop"]]
    first_act = t[t["kindc"] != "broad"].index.min()
    t.loc[t["kindc"] == "top", "kindc"] = "rest"
    if first_act == first_act:
        t.loc[first_act, "kindc"] = "top"
    order = t["label"].tolist()
    y = alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=80, ticks=False, domain=False,
                                                               labelFontSize=13, labelFontWeight=600, labelPadding=10))
    xmax = float(t["drop"].max()) * 1.6
    bars = alt.Chart(t).mark_bar(height=20, cornerRadiusEnd=2).encode(
        y=y, x=alt.X("drop:Q", title=f"Fewer people considering leaving (points of {data.SHORT[kind].lower()})",
                     scale=alt.Scale(domain=[0, xmax], nice=False), axis=alt.Axis(tickCount=4, grid=True)),
        color=alt.Color("kindc:N", scale=alt.Scale(domain=["top", "rest", "broad"],
                                                   range=[ui.ACCENT, "#AEB7D6", "#DADDE5"]), legend=None),
        tooltip=[alt.Tooltip("question:N", title="Question"), alt.Tooltip("unit_avg:Q", format=".2f", title="this unit"),
                 alt.Tooltip("gov_avg:Q", format=".2f", title="government"),
                 alt.Tooltip("drop:Q", format=".1f", title="fewer (pts)"),
                 alt.Tooltip("people:Q", title="about this many people")])
    txt = alt.Chart(t).mark_text(align="left", dx=6, fontSize=12.5, color=ui.INK).encode(y=y, x="drop:Q", text="txt:N")
    st.altair_chart(alt.layer(bars, txt).properties(height=34 * len(t) + 40), use_container_width=True)
    if (t["kindc"] == "broad").any():
        st.markdown('<p class="rr-note">Light grey: overall satisfaction, not something to change directly.</p>',
                    unsafe_allow_html=True)


def _brief(unit, org, n, est, rep, gov, gov_e, tier, gaps, history, whatif, source):
    """A one-page Markdown summary of the unit: figures, main issues, history and the tested scenario."""
    shifts, base, scen, labels, n_resp = whatif
    L = [f"# Unit summary: {unit}", "",
         f"**Organization:** {org}  ", f"**People:** {n:,} ({source})", "",
         "## Considering leaving", "",
         f"- Predicted: **{est['any']:.1f}%** (government {gov_e['any']:.1f}%), risk **{tier}**."]
    if rep:
        L.append(f"- Said in the survey: {rep['any']:.1f}% considering leaving, {rep['outside']:.1f}% to leave "
                 f"government (government {gov['any']:.1f}% and {gov['outside']:.1f}%).")
    low = gaps[gaps["difference"] < -0.05].head(3) if len(gaps) else gaps
    if len(low):
        L += ["", "## Main issues", ""]
        L += [f"- {data.short_q(g.question, 90)}: {g.group_avg:.2f} here, {g.ref_avg:.2f} across government."
              for g in low.itertuples()]
    if history:
        L += ["", "## Over time", "", f"- {ui._strip_tags(history)}"]
    if shifts:
        moved = "; ".join(f"{data.short_q(labels[i], 50)} {v:+.2f}" for i, v in shifts.items())
        L += ["", "## Scenario tested", "",
              f"- {moved}: considering leaving {base['any']:.1f}% -> {scen['any']:.1f}%, "
              f"leave government {base['outside']:.1f}% -> {scen['outside']:.1f}%."]
    L += ["", "## Read with care", "",
          "- Considering leaving is not the same as leaving.",
          "- Issues are patterns in survey answers, not proven causes.",
          "- Figures are for a group; no individual is identified."]
    return "\n".join(L)
