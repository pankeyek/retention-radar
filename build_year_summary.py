"""
Year layer for Retention Radar: small summary tables from the 2019-2024 FEVS public files.

What the public files allow:
    department (agency)   every year 2019-2024   -> models/org_years.csv
    sub-agency (LEVEL1)   2019 and 2024 only      -> models/unit_years.csv
    (the 2020-2023 public files identify the department only)

For each group and year: respondents, survey-weighted REPORTED shares of each leaving answer, and the weighted
average answer (1-5) on the key questions of the 2024 model. Questions are matched to their 2024 code by exact
wording (fx.text_key), because question numbers change between years. Answer letters are recoded to the same
meanings for every year with the analysis script's own rules (2019 uses the 2014-2019 letter order; 2020 uses
DLEAVINGB). Sub-agencies are matched by code; when the 2019 name differs, both names are kept.

Run:   python build_year_summary.py <folder with the yearly FEVS CSVs and codebooks>
       (files are found by year in their names, e.g. 2021_OPM_FEVS_PRDF.csv and ..._Codebook_r2.xlsx)
"""
import glob
import os
import re
import sys

import fevs_logistic_regression as fx          # sets thread caps before numpy

import joblib                                  # noqa: E402
import numpy as np                             # noqa: E402
import openpyxl                                # noqa: E402
import pandas as pd                            # noqa: E402

from build_demo_units import tidy              # noqa: E402

YEARS = [2019, 2020, 2021, 2022, 2023, 2024]
MODELS_DIR = "models"
N_KEY = 15                                     # key questions: the 2024 model's most important scale questions
EXTRA_KEY = ["Q70", "Q72", "Q46"]              # always kept (close to the outcome, shown separately in the app)


def find(folder, year, kind):
    pats = [p for p in glob.glob(os.path.join(folder, "**", "*"), recursive=True) if str(year) in os.path.basename(p)]
    if kind == "data":
        c = [p for p in pats if p.lower().endswith(".csv") and "prdf" in p.lower()]
    else:
        c = [p for p in pats if p.lower().endswith(".xlsx") and "codebook" in p.lower()]
    if not c:
        raise SystemExit(f"No {kind} file for {year} in {folder}")
    return sorted(c, key=len)[0]


def code_names(cb_path):
    """Every 'CODE | NAME' pair in sheets about agencies or work units."""
    out = {}
    wb = openpyxl.load_workbook(cb_path, read_only=True)
    for ws in wb.worksheets:
        if not re.search(r"agency|level1|work unit", ws.title, re.I):
            continue
        for row in ws.iter_rows(values_only=True):
            if row and row[0] and len(row) > 1 and row[1]:
                code = str(row[0]).strip()
                if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{0,2}", code):
                    out[code] = str(row[1]).strip()
    return out


def key_items(bundle):
    q = bundle["questions"]
    q = q[(q["type"] == "scale") & (q["item"] != "Q91") & (q["OR_any"] < 1)]
    items = q.sort_values("importance_overall", ascending=False)["item"].head(N_KEY).tolist()
    return items + [i for i in EXTRA_KEY if i not in items]


def wshares(y, w):
    ok = y >= 0
    if not ok.any():
        return [np.nan] * 4
    m = np.bincount(y[ok], weights=w[ok], minlength=4) / w[ok].sum()
    return [100 * (1 - m[0]), 100 * m[3], 100 * m[2], 100 * m[1]]      # any, outside, fedjob, other


def summarize(df, keys, items, w_col="w"):
    rows = []
    for key, g in df.groupby(keys, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        w = g[w_col].to_numpy()
        r = dict(zip(keys, key))
        r["n"] = len(g)
        r["rep_any"], r["rep_outside"], r["rep_fedjob"], r["rep_other"] = wshares(g["y"].to_numpy(), w)
        for it in items:
            v = g[it].to_numpy(dtype=float)
            ok = ~np.isnan(v)
            r[f"avg_{it}"] = float(np.sum(v[ok] * w[ok]) / np.sum(w[ok])) if ok.sum() >= 10 else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def load(year, folder, items_2024, texts_2024):
    data_path, cb_path = find(folder, year, "data"), find(folder, year, "codebook")
    cb = fx.read_codebook(cb_path)
    header = pd.read_csv(data_path, nrows=0).columns
    lower = {c.lower(): c for c in header}
    target = fx.TARGET_COL.get(year, fx.DEFAULT_TARGET)
    coding = fx.answer_coding(year, target, cb)

    # 2024 key question -> this year's column, by exact wording
    by_text = {fx.text_key(d["text"]): v for v, d in cb.items() if fx.ITEM_NAME.fullmatch(v) and v in header}
    mapping = {it: by_text.get(fx.text_key(texts_2024[it])) for it in items_2024}
    mapping = {k: v for k, v in mapping.items() if v}

    cols = [lower["agency"], target, fx.WEIGHT_COL] + ([lower["level1"]] if "level1" in lower else []) \
        + list(mapping.values())
    raw = pd.read_csv(data_path, usecols=cols, na_values=["X"], low_memory=False)
    df = pd.DataFrame({"agency": raw[lower["agency"]].astype(str).str.strip()})
    df["level1"] = raw[lower["level1"]].astype(str).str.strip() if "level1" in lower else np.nan
    df["y"] = raw[target].astype(str).str.strip().str.upper().map(coding).fillna(-1).astype(int)
    df["w"] = pd.to_numeric(raw[fx.WEIGHT_COL], errors="coerce").fillna(0)
    for it, col in mapping.items():
        v = pd.to_numeric(raw[col], errors="coerce")
        df[it] = v.where((v >= 1) & (v <= 5))
    for it in items_2024:
        if it not in df:
            df[it] = np.nan
    df = df[df["w"] > 0]
    print(f"  {year}: {len(df):,} respondents, {len(mapping)} of {len(items_2024)} key questions matched by wording"
          f"{'' if 'level1' in lower else ' (no sub-agency codes in this year)'}", flush=True)
    return df, code_names(cb_path), sorted(set(items_2024) - set(mapping))


STOP = {"and", "of", "the", "for", "&", "agencies", "agency", "services", "service", "office"}


def _words(name):
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", name.lower()).split() if w not in STOP}


def link_2019(units):
    """For each 2024 sub-agency, find its 2019 row in the same department: same code first, else the most
    similar name (word overlap >= 0.6). Adds name_2024 and match ('code', 'name') to the 2019 rows."""
    units = units.copy()
    units["name_2024"], units["match"] = pd.Series(None, index=units.index, dtype=object), pd.Series(None, index=units.index, dtype=object)
    now = units[units["year"] == 2024]
    old = units[units["year"] == 2019]
    used = set()
    for r in now.itertuples():
        same = old[(old["agency"] == r.agency) & (old["level1"] == r.level1)]
        if len(same):
            i, how = same.index[0], "code"
        else:
            best, i = 0.0, None
            for o in old[(old["agency"] == r.agency) & ~old.index.isin(used)].itertuples():
                a, b = _words(r.name), _words(o.name)
                if a and b:
                    score = len(a & b) / min(len(a), len(b))
                    if score > best:
                        best, i = score, o.Index
            if i is None or best < 0.6:
                continue
            how = "name"
        used.add(i)
        units.loc[i, ["name_2024", "match"]] = [r.name, how]
        units.loc[r.Index, ["name_2024", "match"]] = [r.name, "self"]
    return units


def main(folder):
    b = joblib.load(os.path.join(MODELS_DIR, "fevs_model_2024.joblib"))
    items = key_items(b)
    texts = {it: b["texts"][it] for it in items}
    org_rows, unit_rows, unmatched = [], [], {}
    names_2024 = {}
    for year in YEARS:
        df, names, miss = load(year, folder, items, texts)
        unmatched[year] = miss
        if year == 2024:
            names_2024 = names
        o = summarize(df, ["agency"], items)
        o["year"] = year
        g = summarize(df.assign(agency="ALL"), ["agency"], items)
        g["year"] = year
        org_rows += [o, g]
        if df["level1"].notna().any() and year in (2019, 2024):
            u = summarize(df, ["agency", "level1"], items)
            u["year"] = year
            u["name"] = u["level1"].map(names).fillna(u["level1"])
            unit_rows.append(u)
        del df

    org = pd.concat(org_rows, ignore_index=True)
    org["agency_name"] = org["agency"].map(names_2024).fillna(org["agency"]).replace({"ALL": "Government-wide"})
    units = pd.concat(unit_rows, ignore_index=True)
    units["name"] = units["name"].map(tidy).str.replace(r"^All Other (.*)$", r"All other units (\1)", regex=True)
    units = link_2019(units)

    os.makedirs(MODELS_DIR, exist_ok=True)
    org.round(4).to_csv(os.path.join(MODELS_DIR, "org_years.csv"), index=False)
    units.round(4).to_csv(os.path.join(MODELS_DIR, "unit_years.csv"), index=False)
    pd.DataFrame([{"item": it, "text": texts[it], "missing_in": " ".join(str(y) for y in YEARS if it in unmatched[y])}
                  for it in items]).to_csv(os.path.join(MODELS_DIR, "year_items.csv"), index=False)
    print(f"wrote models/org_years.csv ({len(org)} rows), models/unit_years.csv ({len(units)} rows), "
          f"models/year_items.csv")
    for y, m in unmatched.items():
        if m:
            print(f"  {y}: not found by wording: {', '.join(m)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
