"""Units: the main page. One question at a time, in order:
1 Which units are most at risk?  2 Where would they go?  3 What is behind it (top 3)?  4 Is it new?
5 What if?  6 Which other units have the same problems?
Numbered buttons at the top jump between them; Back / Next at the bottom. Explanations open from the small (i)."""
import re

import streamlit as st

import hr_core as core
from rr import data, focus, ui
from rr.views import unit as unit_view

STEPS = {1: "At-risk units", 2: "Where they would go", 3: "What is behind it", 4: "New or long-standing",
         5: "What if", 6: "Similar units"}
LAST = max(STEPS)
TITLES = {1: "Which units are most at risk?", 2: "Where would they go?", 3: "What is behind it?",
          4: "Is it new, or long-standing?", 5: "What if this unit caught up with government?",
          6: "Which other units have the same problems?"}


def _help(step):
    """The explanation behind the (i) of each part."""
    n = st.session_state.min_n
    return {
        1: "<p>Share of people <b>considering leaving</b>, predicted by the model from their workplace answers, "
           "so it also works for surveys without the leaving question.</p>"
           "<p><b>Colour = risk tier.</b> High: 2 or more points above the government average (the dark tick). "
           f"Low: 2 or more below. Moderate: in between.</p><p>Units with fewer than {n} people are hidden.</p>",
        2: "<p>Out of 100 people in this unit: how many are considering leaving, and where they would go. "
           "Predicted from workplace answers.</p><p>Darkest blue: leaving government entirely.</p>",
        3: "<p><b>Top 3:</b> the questions where catching up with the government average goes with the biggest "
           "drop in people considering leaving (model estimate). A link in the data, not a proven cause.</p>"
           "<p>Overall-satisfaction questions (job, organization, recommend) are not ranked: they show who is "
           "unhappy, not what to change.</p><p><b>Chart:</b> average answer from 1 (worst) to 5 (best), this unit "
           "against government. Hover a code to read the question.</p>",
        4: "<p>Pick any question. <b>Long-standing</b>: below the government average in 2019 and in 2024. "
           "<b>New</b>: below only in 2024.</p><p>Public survey files name sub-agencies only in 2019 and 2024, so "
           "the unit is compared across those two years; the department line covers every year.</p>",
        5: "<p>Pick up to three questions and move the slider. 0% = as now; 100% = this unit's average answer "
           "equals government's.</p><p>The squares are the model's estimate out of 100 people; green squares "
           "are people who would no longer be considering leaving. A prediction, not a promise.</p>",
        6: "<p>Units that are also below the government average on <b>at least two</b> of this unit's top 3 "
           "questions (one, if only one is ranked). Most shared first, then highest risk.</p>"
           "<p>Tackling them together can save time. Click a unit to open it.</p>",
    }[step]


STOP = {"and", "of", "the", "for", "&", "on", "in"}
KNOWN = {                                          # official short names, where the plain initials would be wrong
    "Centers for Disease Control & Prevention": "CDC",
    "Centers for Medicare and Medicaid Services": "CMS",
    "Farm Production and Conservation": "FPAC",
    "U.S. Geological Survey": "USGS",
    "U.S. Fish and Wildlife Service": "USFWS",
    "Bureau of Reclamation": "Reclamation",
    "Office of the Secretary": "Secretary's Office",
    "Office of the Secretary of the Interior": "Secretary's Office",
    "Office of the Comptroller of the Currency": "OCC",
}

# One hue (the app's blue) in three shades for the kinds of leaving: darkest = lost to government entirely
SHADES = {"outside": "#2B3A9E", "fedjob": "#6F82FA", "other": "#BEC7FD"}
EMPTY = "#E9ECF2"
KIND_WORDS = {"outside": "Leave government", "fedjob": "Another federal job", "other": "Other reasons"}


# =====================================================================================================
# SHORT NAMES (full name on hover)
# =====================================================================================================
def dept_short(name):
    return re.sub(r"^Department of (the )?", "", str(name))


def short_names(units):
    """Long unit names -> official short names or initials (Food Safety and Inspection Service -> FSIS)."""
    out = {}
    for u in units:
        paren = re.search(r"\(([A-Z]{2,})\)\s*$", u)
        if u.startswith("All other units"):
            out[u] = "Other units"
        elif u in KNOWN:
            out[u] = KNOWN[u]
        elif paren:
            out[u] = paren.group(1)
        elif len(u) <= 20:
            out[u] = u
        else:
            out[u] = "".join(w[0].upper() for w in re.split(r"[\s,/\-&.]+", u) if w and w.lower() not in STOP)
    seen = {}
    for u, s in out.items():                      # two units with the same short name: use the cut-off name instead
        seen.setdefault(s, []).append(u)
    for s, us in seen.items():
        if len(us) > 1:
            for u in us:
                out[u] = u[:18] + "…"
    return out


# =====================================================================================================
# SMALL VISUALS
# =====================================================================================================
def risk_bar(val, vmax, gov, tier):
    """One bar per unit in its risk-tier colour, the tier word beside it; dark tick = government."""
    c = focus.TIER_COLORS.get(tier, ui.ACCENT)
    return (f'<div class="rr-stack"><div class="bar"><span style="width:{val / vmax * 100:.1f}%;'
            f'background:{c}"></span><i style="left:{gov / vmax * 100:.1f}%"></i></div>'
            f'<b>{val:.0f}%</b><em>{focus.tier_chip(tier, "")}</em></div>')


def mix_counts(shares):
    """Shares in % -> squares out of 100 per kind (largest remainder, so they add up)."""
    n = round(shares["any"])
    raw = {k: shares[k] for k in ("outside", "fedjob", "other")}
    tot = sum(raw.values()) or 1
    raw = {k: v * n / tot for k, v in raw.items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[: n - sum(out.values())]:
        out[k] += 1
    return out


def squares(colors, cls="rr-waffle"):
    return f'<div class="{cls}">{"".join(f"<i style=background:{c}></i>" for c in colors)}</div>'


def rank_cards(top):
    """Top 3 questions as numbered cards: code (question on hover), short question, estimated drop."""
    cards = ""
    for r in top.itertuples():
        cards += (f'<div class="c r{r.rank}"><div class="n">{r.rank}</div><div>'
                  f'<div class="q">{ui.qcode(r.item, r.question)}{ui.esc(data.short_q(r.question, 48))}</div>'
                  f'<div class="e"><b>{-r.effect:.1f} fewer</b> in 100 considering leaving, if it matched '
                  f'government</div></div></div>')
    return f'<div class="rr-rank">{cards}</div>'


# =====================================================================================================
# CACHED PER UNIT (the what-if for every question takes a moment)
# =====================================================================================================
def _levers(d, m, org, unit):
    key = (d["name"], len(d["X"]), org, unit)
    cache = st.session_state.setdefault("_lever_cache", {})
    if key not in cache:
        cache[key] = unit_view._levers(d, m, "any")
    return cache[key]


# =====================================================================================================
# FLOW NAVIGATION
# =====================================================================================================
def _go(n):
    st.session_state.flow = n
    st.session_state.flow_nav = n


def _pick(unit):
    st.session_state.unit = unit
    _go(2)


def _open_similar(org, unit):
    st.session_state.org, st.session_state.unit = org, unit
    _go(3)


def _nav_changed():
    v = st.session_state.flow_nav
    if v is None:                                  # clicking the current button again keeps it selected
        st.session_state.flow_nav = st.session_state.flow
    else:
        st.session_state.flow = v


def _back_next(step):
    st.markdown('<div style="height:1.6rem"></div>', unsafe_allow_html=True)
    a, _, b = st.columns([1, 3, 1])
    if step > 1:
        a.button("← Back", on_click=_go, args=(step - 1,), use_container_width=True, key=f"back_{step}")
    if step < LAST:
        b.button("Next →", on_click=_go, args=(step + 1,), type="primary", use_container_width=True,
                 key=f"next_{step}")


def _title(step, unit=None, n=None, short=None, tier=None):
    sub = ""
    if unit:
        chip = focus.tier_chip(tier) if tier else ""
        sub = (f'<div class="rr-flow-unit"><b data-tip="{ui.esc(unit)}">{ui.esc(short or unit)}</b>{chip}'
               f'<span class="meta">{n:,} people</span></div>')
    st.markdown(f'{sub}<div class="rr-flow-title"><h3 class="rr-flow-q">{ui.esc(TITLES[step])}</h3>'
                f'{ui.help_pop(_help(step))}</div>', unsafe_allow_html=True)


# =====================================================================================================
# PAGE
# =====================================================================================================
def render():
    d = data.dataset()
    orgs = data.orgs(d)
    if st.session_state.org not in orgs:
        st.session_state.org = orgs[0]
    st.session_state.setdefault("flow", 1)
    st.session_state.setdefault("flow_nav", st.session_state.flow)

    st.segmented_control("Step", list(STEPS), format_func=lambda i: f"{i}  {STEPS[i]}", key="flow_nav",
                         on_change=_nav_changed, label_visibility="collapsed")
    step = st.session_state.flow

    org = st.session_state.org
    t = data.unit_table(d, org, "any")
    shown = t[~t["hidden"]].sort_values("est_any", ascending=False).reset_index(drop=True)
    units = shown["unit"].tolist()
    if units and st.session_state.unit not in units:
        st.session_state.unit = units[0]
    names = short_names(units)
    gov = data.gov_estimated()

    # -------------------------------------------------------------------------------------------------
    # 1  Which units are most at risk?
    # -------------------------------------------------------------------------------------------------
    if step == 1:
        new = st.pills("Department", orgs, default=org, format_func=dept_short,
                       label_visibility="collapsed") or org
        if new != org:
            st.session_state.org, st.session_state.unit = new, None
            st.rerun()
        _title(1)
        if shown.empty:
            st.info("No unit is large enough to show.")
            return
        vmax = max(float(shown["est_any"].max()), gov["any"]) * 1.1
        left, _ = st.columns([1.45, 1])
        with left:
            for _, r in shown.iterrows():
                a, b = st.columns([1.1, 2.8], vertical_alignment="center")
                a.button(names[r["unit"]], key=f"pick_{org}_{r['unit']}", help=r["unit"], use_container_width=True,
                         type="primary" if r["unit"] == st.session_state.unit else "secondary",
                         on_click=_pick, args=(r["unit"],))
                b.markdown(risk_bar(r["est_any"], vmax, gov["any"], r["tier"]), unsafe_allow_html=True)
            st.markdown(f'<div class="rr-legend">{focus.tier_legend()}<span><i class="tick"></i>Government '
                        f'({gov["any"]:.0f}%)</span></div>', unsafe_allow_html=True)
            n_hidden = int(t["hidden"].sum())
            if n_hidden:
                st.caption(f"{n_hidden} small unit{'s' if n_hidden > 1 else ''} hidden for privacy")
        _back_next(1)
        return

    if shown.empty:
        _go(1)
        st.rerun()

    unit = st.session_state.unit
    row = shown[shown["unit"] == unit].iloc[0]
    m = data.org_mask(d, org) & (data.groups_of(d) == unit)
    n_resp = int(m.sum())
    est = data.est_shares(d, m)
    _title(step, unit, n_resp, names[unit], row["tier"])
    levers = _levers(d, m, org, unit) if step >= 3 else None
    top = focus.top_questions(levers) if levers is not None else None
    top_items = list(top["item"]) if top is not None and len(top) else []

    # -------------------------------------------------------------------------------------------------
    # 2  Where would they go?
    # -------------------------------------------------------------------------------------------------
    if step == 2:
        c = mix_counts(est)
        cells = [SHADES["outside"]] * c["outside"] + [SHADES["fedjob"]] * c["fedjob"] + [SHADES["other"]] * c["other"]
        cells += [EMPTY] * (100 - len(cells))
        rows = "".join(f'<div class="r"><i style="background:{SHADES[k]}"></i><b>{c[k]}</b>{KIND_WORDS[k]}</div>'
                       for k in ("outside", "fedjob", "other"))
        a, b, _ = st.columns([1, 1.1, 0.6], gap="large", vertical_alignment="center")
        a.markdown(squares(cells, "rr-waffle big"), unsafe_allow_html=True)
        b.markdown(f'<div class="rr-mix"><div class="tot"><b>{round(est["any"])}</b> in 100 considering leaving'
                   f'<span>government {round(gov["any"])}</span></div>{rows}</div>', unsafe_allow_html=True)

    # -------------------------------------------------------------------------------------------------
    # 3  What is behind it? Top 3, then the chart
    # -------------------------------------------------------------------------------------------------
    elif step == 3:
        if top_items:
            st.markdown('<div class="rr-cap" style="margin-top:0.2rem">Where to focus</div>', unsafe_allow_html=True)
            st.markdown(rank_cards(top), unsafe_allow_html=True)
        else:
            weak = [i for i in levers["item"] if i not in data.OUTCOME_LIKE] if len(levers) else []
            extra = (" Slightly below government, with a weak link to leaving: "
                     + " · ".join(ui.qcode(i, focus.question_text(i)) for i in weak[:4]) + ".") if weak else ""
            st.markdown('<p class="rr-flow-hint">No question stands out: this unit is close to or above government '
                        f'on the questions that matter most.{extra}</p>', unsafe_allow_html=True)
        gaps = data.driver_gaps(d, m, "any", st.session_state.show_outcome_like, top_k=8)
        if len(gaps):
            st.markdown('<div class="rr-cap" style="margin-top:1rem">This unit vs government</div>',
                        unsafe_allow_html=True)
            unit_view._gap_chart(gaps)

    # -------------------------------------------------------------------------------------------------
    # 4  Is it new, or long-standing? Any question; the top 3 come first
    # -------------------------------------------------------------------------------------------------
    elif step == 4:
        items = focus.history_items(first=top_items)
        if not items:
            st.markdown('<p class="rr-flow-hint">No year data for this department.</p>', unsafe_allow_html=True)
        else:
            rank_of = {i: k + 1 for k, i in enumerate(top_items)}
            qtext = {i: focus.question_text(i) for i in items}
            key = f"flow_q_{org}_{unit}"
            if st.session_state.get(key) not in items:
                st.session_state[key] = items[0]
            c1, _ = st.columns([1.4, 1])
            item = c1.selectbox(
                "Question", items, key=key, label_visibility="collapsed",
                format_func=lambda i: (f"{rank_of[i]}.  " if i in rank_of else "") + f"{i} · {data.short_q(qtext[i], 60)}")
            plain = unit_view._over_time(unit, org, item, qtext[item], title=False)
            st.session_state.setdefault("flow_hist", {})[unit] = plain

    # -------------------------------------------------------------------------------------------------
    # 5  What if? "Considering leaving" large, "to leave government" small
    # -------------------------------------------------------------------------------------------------
    elif step == 5:
        if levers.empty:
            st.markdown('<p class="rr-flow-hint">This unit is at or above government on every key question.</p>',
                        unsafe_allow_html=True)
        else:
            order = top_items + [i for i in levers["item"] if i not in top_items]
            effect = dict(zip(levers["item"], levers["effect"]))
            gap_of = dict(zip(levers["item"], levers["gap"]))
            qtext = dict(zip(levers["item"], levers["question"]))
            rank_of = {i: k + 1 for k, i in enumerate(top_items)}
            a, b = st.columns([1, 1], gap="large")
            with a, st.container(key="wi_pick"):        # the key gives this box a CSS class for the hover line
                picked = st.multiselect(
                    "Questions to improve", order, default=order[:1], max_selections=3,
                    format_func=lambda i: (f"{rank_of[i]}. " if i in rank_of else "") + f"{i}  ({effect[i]:+.1f})",
                    key=f"flow_wi_{org}_{unit}")
                if picked:
                    # Hovering the k-th chosen question shows its full text here (CSS in ui.py, no reruns)
                    lines = "".join(f'<span class="q{k + 1}"><b>{ui.esc(i)}</b> {ui.esc(qtext[i])}</span>'
                                    for k, i in enumerate(picked[:3]))
                    st.markdown(f'<div class="rr-wi-hover"><span class="d">Hover a question to read it</span>'
                                f'{lines}</div>', unsafe_allow_html=True)
            with b:
                far = st.slider("How far toward the government average", 0, 100, 100, 10, format="%d%%",
                                key=f"flow_far_{org}_{unit}")
            shifts = {i: gap_of[i] * far / 100 for i in picked}
            base, scen = core.what_if(data.bundle(), d["X"], m, d["w"], shifts)

            def cell(k, cls, size):
                people = round(max(base[k] - scen[k], 0) / 100 * n_resp)
                change = (f' · <span style="color:#2F9E66;font-weight:700">{people:,} fewer people</span>'
                          if people > 0 else "")
                return (f'<div class="{cls}"><div class="rr-panel-k">{data.LABEL[k]}</div>'
                        f'{ui.waffle(base[k], scen[k], ui.ACCENT, size)}'
                        f'<div class="rr-wkey"><b>{base[k]:.1f} → {scen[k]:.1f}</b> in 100{change}</div></div>')

            key_html = ('<div class="rr-wkey" style="margin-top:0.6rem"><i style="display:inline-block;width:10px;'
                        'height:10px;background:#7CC9A0;border-radius:2px"></i> would no longer be considering '
                        'leaving</div>') if round(scen["any"]) < round(base["any"]) else ""
            st.markdown(f'<div class="rr-wi2">{cell("any", "wi-main", "rr-waffle big")}'
                        f'{cell("outside", "wi-minor", "rr-waffle small")}</div>{key_html}', unsafe_allow_html=True)

            gaps = data.driver_gaps(d, m, "any", st.session_state.show_outcome_like, top_k=15)
            brief = unit_view._brief(unit, org, n_resp, est, data.rep_shares(d, m), data.gov_reported(), gov,
                                     row["tier"], gaps, st.session_state.get("flow_hist", {}).get(unit),
                                     (shifts, base, scen, qtext, n_resp), d["name"])
            st.markdown('<div style="height:1rem"></div>', unsafe_allow_html=True)
            st.download_button("Download unit summary", brief, f"unit_summary_{unit[:40].replace(' ', '_')}.md",
                               "text/markdown")

    # -------------------------------------------------------------------------------------------------
    # 6  Which other units have the same problems?
    # -------------------------------------------------------------------------------------------------
    else:
        if not top_items:
            st.markdown('<p class="rr-flow-hint">No question stands out for this unit, so there is nothing to '
                        'match.</p>', unsafe_allow_html=True)
        else:
            qtext = dict(zip(top["item"], top["question"]))
            a, b = st.columns([2, 1.2], vertical_alignment="center")
            a.markdown('<div class="rr-wkey">Matching on ' + " · ".join(
                f"{r.rank}. {ui.qcode(r.item, r.question)}" for r in top.itertuples()) + "</div>",
                unsafe_allow_html=True)
            scope = b.segmented_control("Where", ["This department", "All departments"], default="This department",
                                        key="flow_sim_scope", label_visibility="collapsed") or "This department"
            sim = focus.similar_units(d, [org] if scope == "This department" else orgs, org, unit, top_items)
            if sim.empty:
                st.markdown('<p class="rr-flow-hint" style="margin-top:1rem">No other unit shares two of these '
                            'problems.</p>', unsafe_allow_html=True)
            else:
                st.markdown('<div style="height:0.6rem"></div>', unsafe_allow_html=True)
                short_by_org = {}
                for r in sim.itertuples():
                    if r.org not in short_by_org:
                        tt = data.unit_table(d, r.org)
                        short_by_org[r.org] = short_names(tt.loc[~tt["hidden"], "unit"].tolist())
                    c1, c2 = st.columns([1, 3.2], vertical_alignment="center")
                    c1.button(short_by_org[r.org].get(r.unit, r.unit), key=f"sim_{r.org}_{r.unit}", help=r.unit,
                              use_container_width=True, on_click=_open_similar, args=(r.org, r.unit))
                    chips = "".join(f'<span class="{"" if i in r.shared else "no"}" data-tip="{ui.esc(qtext[i])}">'
                                    f'{i}</span>' for i in top_items)
                    where = f'<span class="org">{ui.esc(dept_short(r.org))}</span>' if r.org != org else ""
                    c2.markdown(f'<div class="rr-sim">{focus.tier_chip(r.tier)}<span class="qs">{chips}</span>'
                                f'{where}</div>', unsafe_allow_html=True)

    _back_next(step)
