"""Shared logic for the unit-level additions: risk tier colours, the top-3 questions to focus on, and other units
with the same problems. Used by the unit pages; no Streamlit layout here except small HTML strings."""
import numpy as np
import pandas as pd

from rr import data

# Status colours for the risk tiers (checked for colour-blind separation). Always shown with the tier word,
# never colour alone: orange is light on white.
TIER_COLORS = {"High": "#D64545", "Moderate": "#E8912D", "Low": "#7088C8"}
TIER_ORDER = ["High", "Moderate", "Low"]


def tier_chip(tier, words="risk"):
    """Coloured square + the tier word in normal text colour."""
    c = TIER_COLORS.get(tier, "#A3AABB")
    return (f'<span class="rr-tier"><i style="background:{c}"></i>{tier}{" " + words if words else ""}</span>')


def tier_legend():
    return ('<span class="rr-tier-key">' + "".join(tier_chip(t, "") for t in TIER_ORDER) + "</span>")


# =====================================================================================================
# TOP 3: where to focus
# Ranked by the model's what-if: the drop in people considering leaving if the unit's average answer on that
# question reached the government average. Overall-satisfaction questions (job, organization, recommend) are
# left out: they show who is unhappy, not what to change.
# =====================================================================================================
def top_questions(levers, k=3, min_drop=0.1, topic_of=None):
    if levers is None or levers.empty:
        return levers
    act = levers[~levers["item"].isin(data.OUTCOME_LIKE) & (levers["effect"] <= -min_drop)]
    keep, seen = [], set()
    for idx, r in act.sort_values("effect").iterrows():
        if topic_of is not None:                     # one question per topic (the original design's grouping)
            key = topic_of(r["item"])[0]
            if key in seen:
                continue
            seen.add(key)
        keep.append(idx)
        if len(keep) == k:
            break
    out = act.loc[keep].reset_index(drop=True)
    out["rank"] = range(1, len(out) + 1)
    return out


# =====================================================================================================
# QUESTIONS WITH A HISTORY (for "new or long-standing")
# =====================================================================================================
def history_items(first=()):
    """Questions that the year files cover, the given ones first (in order), then the rest by item number."""
    u = data.unit_years()
    if u is None:
        return []
    items = [c[4:] for c in u.columns if c.startswith("avg_")]
    rest = sorted((i for i in items if i not in first), key=lambda i: int(i[1:]) if i[1:].isdigit() else 999)
    return [i for i in first if i in items] + rest


def question_text(item):
    q = data.bundle()["questions"]
    t = q.loc[q["item"] == item, "text"]
    return str(t.iloc[0]) if len(t) else item


# =====================================================================================================
# OTHER UNITS WITH THE SAME PROBLEMS
# A unit counts if it is also below the government average (by more than 0.05 on the 1-5 scale) on at least two
# of the given questions (or on the one question, if only one is given). Most shared first, then highest risk.
# =====================================================================================================
def similar_units(d, orgs, this_org, this_unit, items, limit=6):
    if not items:
        return pd.DataFrame()
    ref = data.bundle()["ref_mean"]
    groups = data.groups_of(d)
    need = min(2, len(items))
    rows = []
    for org in orgs:
        t = data.unit_table(d, org)
        om = np.asarray(data.org_mask(d, org))
        for r in t[~t["hidden"]].itertuples():
            if org == this_org and r.unit == this_unit:
                continue
            m = om & np.asarray(groups == r.unit)
            w = np.asarray(d["w"])[m]
            shared, short = [], 0.0
            for it in items:
                v = d["X"].loc[m, it].to_numpy(dtype=np.float64)
                ok = ~np.isnan(v)
                if not ok.any():
                    continue
                diff = float(np.sum(v[ok] * w[ok]) / np.sum(w[ok])) - float(ref[it])
                if diff < -0.05:
                    shared.append(it)
                    short -= diff
            if len(shared) >= need:
                rows.append({"org": org, "unit": r.unit, "tier": r.tier, "est_any": r.est_any,
                             "shared": shared, "n_shared": len(shared), "shortfall": short})
    if not rows:
        return pd.DataFrame()
    out = pd.DataFrame(rows).sort_values(["n_shared", "est_any"], ascending=[False, False])
    return out.head(limit).reset_index(drop=True)
