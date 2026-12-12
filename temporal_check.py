"""
Temporal check: can LAST year's model estimate THIS year's units?

This is how the service would really be used: a model trained on the previous survey scores the new one.
    1. Train the team's model setup (same cleaning, median + missing flags, scaling, multinomial logistic
       regression, C = 0.01) on ALL 2023 respondents, using only questions whose wording also appears in 2024.
    2. Score the 2024 respondents of the saved 2024 model's TEST split (the same people for both models).
    3. Per 2024 sub-agency (>= MIN_N test respondents): reported share vs the estimate of the 2024 model
       (same year) and of the 2023 model (last year).

Run:   python temporal_check.py <folder with the yearly FEVS CSVs and codebooks>
Writes: models/temporal_check_2024.csv (one row per unit) and prints the summary.
"""
import os
import sys

import fevs_logistic_regression as fx          # sets thread caps before numpy

import joblib                                  # noqa: E402
import numpy as np                             # noqa: E402
import pandas as pd                            # noqa: E402
from sklearn.model_selection import train_test_split   # noqa: E402

import hr_core as core                         # noqa: E402
from build_demo_units import code_names, tidy  # noqa: E402
from build_year_summary import find            # noqa: E402

MIN_N = 100
C = 0.01


def shares(P, w):
    m = (P * w[:, None]).sum(axis=0) / w.sum()
    return 100 * (1 - m[0]), 100 * m[3]                                 # any, outside


def main(folder):
    b = joblib.load(os.path.join("models", "fevs_model_2024.joblib"))

    # --- 2024: the saved model's test split, with sub-agency codes ----------------------------------------
    p24, c24 = find(folder, 2024, "data"), find(folder, 2024, "codebook")
    cb24 = fx.read_codebook(c24)
    d24 = fx.load_year(2024, p24, cb24)
    tr, te = train_test_split(np.arange(len(d24.X)), test_size=fx.TEST_SIZE, random_state=fx.SEED,
                              stratify=d24.y.to_numpy())
    P_same = core.predict(b, d24.X.iloc[te])
    w_te = d24.w.iloc[te].to_numpy()
    if np.abs((P_same * w_te[:, None]).sum(0) / w_te.sum() - b["workforce_pred"]).max() > 1e-9:
        raise SystemExit("STOP: not the saved model's test split; check SEED.")
    target = fx.TARGET_COL.get(2024, fx.DEFAULT_TARGET)
    raw = pd.read_csv(p24, usecols=["agency", "level1", fx.WEIGHT_COL, target] + d24.num_cols,
                      na_values=["X"], low_memory=False)
    y_raw = raw[target].astype(str).str.strip().str.upper().map(fx.answer_coding(2024, target, cb24))
    scale = [c for c in d24.num_cols if "_" not in c]
    answered = raw[scale].apply(pd.to_numeric, errors="coerce").notna().sum(axis=1)
    keep = y_raw.notna() & (pd.to_numeric(raw[fx.WEIGHT_COL], errors="coerce").fillna(0) > 0) & \
        (answered >= max(1, len(scale) // 2))
    meta = raw.loc[keep, ["agency", "level1"]].reset_index(drop=True).iloc[te].reset_index(drop=True)
    y_te = d24.y.iloc[te].to_numpy()

    # --- 2023: questions matched to 2024 wording -----------------------------------------------------------
    p23, c23 = find(folder, 2023, "data"), find(folder, 2023, "codebook")
    cb23 = fx.read_codebook(c23)
    d23 = fx.load_year(2023, p23, cb23)
    key24 = {fx.text_key(b["texts"][c]): c for c in b["scale_cols"] if c != "Q91" and b["texts"].get(c)}
    rename = {c: key24[fx.text_key(cb23[c]["text"])] for c in d23.num_cols
              if "_" not in c and c in cb23 and fx.text_key(cb23[c]["text"]) in key24}
    cols = sorted(rename.values(), key=lambda c: b["scale_cols"].index(c))
    print(f"  {len(cols)} questions asked in both 2023 and 2024 with the same wording "
          f"(2024 model uses {len(b['scale_cols'])} scale questions)", flush=True)
    X23 = d23.X[list(rename)].rename(columns=rename)[cols]
    prep = fx.make_prep(cols, [])
    T23 = prep.fit_transform(X23).astype(np.float64)
    model, conv = fx.fit_logit(T23, d23.y.to_numpy(), d23.w.to_numpy(), C, "2023 model (last year)")
    P_last = fx.proba4(model, prep.transform(d24.X.iloc[te][cols]).astype(np.float64))

    # --- Individual level --------------------------------------------------------------------------------------
    prior = np.bincount(y_te, weights=w_te, minlength=4) / w_te.sum()
    m_same, _, _ = fx.evaluate(P_same, y_te, w_te, prior, np.random.default_rng(0))
    m_last, _, _ = fx.evaluate(P_last, y_te, w_te, prior, np.random.default_rng(0))

    # --- Units ----------------------------------------------------------------------------------------------
    names_ag, names_l1 = code_names(c24, "Agency Variable"), code_names(c24, "LEVEL1 Variable")
    rows = []
    for (ag, l1), idx in meta.groupby(["agency", "level1"]).groups.items():
        idx = np.asarray(idx)
        if len(idx) < MIN_N:
            continue
        w = w_te[idx]
        yy = y_te[idx]
        rep = np.bincount(yy, weights=w, minlength=4) / w.sum()
        s_any, s_out = shares(P_same[idx], w)
        l_any, l_out = shares(P_last[idx], w)
        name = tidy(names_l1.get(l1, l1))
        name = name.replace("All Other ", "All other units (") + ")" if name.startswith("All Other ") else name
        rows.append({"agency": names_ag.get(ag, ag), "unit": name, "n": len(idx),
                     "rep_any": 100 * (1 - rep[0]), "rep_outside": 100 * rep[3],
                     "same_any": s_any, "same_outside": s_out, "last_any": l_any, "last_outside": l_out})
    t = pd.DataFrame(rows)
    t.round(3).to_csv(os.path.join("models", "temporal_check_2024.csv"), index=False)

    def summ(col):
        e = t[f"{col}_any"] - t["rep_any"]
        return e.abs().mean(), e.abs().max(), t[f"{col}_any"].rank().corr(t["rep_any"].rank())
    print(f"wrote models/temporal_check_2024.csv: {len(t)} units with >= {MIN_N} test respondents")
    for col, lab, m in [("same", "2024 model (same year)", m_same), ("last", "2023 model (last year)", m_last)]:
        mae, mx, rho = summ(col)
        print(f"  {lab}: individual AUC {m['AUC_any']:.3f} | units: avg gap {mae:.1f} pts, largest {mx:.1f}, "
              f"rank agreement {rho:.2f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
