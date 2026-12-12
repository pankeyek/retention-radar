# Retention Radar

**FEVS retention insights for federal HR analysts.** DA333 *Practical Applications of Machine Learning*,
Taejae University. Team: Kanat Atakonys, Jungin Lim, Hyeseung Oh.

Retention Radar turns a department's Federal Employee Viewpoint Survey (FEVS) answers into unit-level
priorities: **which sub-agency to look at first, why, whether the problem is new, and what a change could do**.
It reports groups only, never individuals.

- **User:** department retention analysts who prepare the yearly FEVS action plan and need their Chief Human
  Capital Officer (CHCO) to approve a focus.
- **Demo scenario:** *Diana* (fictional), retention analyst at USDA, has two weeks to choose which sub-agency gets
  retention attention first.

## Run the prototype

```bash
pip install -r requirements.txt
streamlit run app.py
```

Everything the app needs is in this repository (`models/`, `logit_by_year_out/`); the raw FEVS files are not
needed to run it.

Pages are buttons along the top (no sidebar):

| Page | What it shows |
|---|---|
| **Units** (main) | One question at a time, with numbered buttons and Back / Next: **1** at-risk units, coloured by risk tier (short names, full name on hover) · **2** where they would go (100 squares) · **3** what is behind it: the top 3 questions to focus on, then the chart (Q-codes, question on hover) · **4** new or long-standing, for any question · **5** what if (questions + slider; considering leaving shown large) and a unit summary download · **6** other units with the same problems. Explanations open from the small (i) |
| Key questions | Government-wide key questions |
| Reliability | How far the predictions can be trusted (model statistics in a collapsed section) |
| Data & privacy | Upload, checks, short-survey mode, guardrails |

The interface uses plain words: *said in survey* (what employees answered), *predicted* (model output from their
other answers). Earlier versions labelled numbers **Reported** (survey answers), **Estimated** (model output from workplace answers only)
or **Pattern** (association found by the analysis, not a cause).

## Data

U.S. Office of Personnel Management. *Federal Employee Viewpoint Survey (FEVS) Public Release Data Files*,
2014–2024. https://www.opm.gov/fevs/public-data-file/ · Technical reports:
https://www.opm.gov/fevs/reports/technical-reports/

The 2024 file has 674,207 respondents; 632,179 are used (answered the leaving question, have a survey weight,
answered at least half the scale questions). Target: `DLEAVING` (not leaving / other reasons / another federal
job / leave government). Raw files are not in the repository because of their size.

## Pipeline

| Step | Script | Output |
|---|---|---|
| Train and evaluate one model per year (2014–2024) | `fevs_logistic_regression.py` | `logit_by_year_out/` |
| Save the 2024 model for the app | `export_models.py` | `models/fevs_model_2024.joblib` |
| Demo data: held-out 2024 respondents with real sub-agencies (stops if the split is not the model's test split) | `build_demo_units.py` | `models/demo_units_2024.csv` |
| Year layer 2019–2024 (departments every year; sub-agencies 2019 and 2024) | `build_year_summary.py` | `models/org_years.csv`, `unit_years.csv`, `year_items.csv` |
| Last year's model on this year's units | `temporal_check.py` | `models/temporal_check_2024.csv` |

Preprocessing: blank and "Do not know" answers are missing (training median + a "no answer" flag), inputs are
standardized, stratified 80/20 split (SEED 42), multinomial logistic regression with L2 penalty (C chosen on a
validation part of the training data), survey weights (POSTWT) in training, evaluation and all dashboard shares.

## Key results (2024)

- Individual level: AUC 0.78 for any leaving, 0.79 for leaving government; the riskiest 10% hold 38% of those
  planning to leave government.
- Unit level (held-out respondents, 156 sub-agencies): estimates differ from reported shares by 4.9 points on
  average; rank agreement 0.68. A model trained on 2023 does almost as well (4.9 points, 0.67).
- Limits: intention is not departure; associations, not causes; some units differ by 20+ points, so estimates
  show where to look, not exact rates.

## Repository

```
app.py                 Streamlit entry point (navigation)
rr/                    interface: data.py (loading, scoring, summaries), ui.py (styles),
                       views/ (one file per page)
hr_core.py             model helpers used by the app (prepare, predict, shares, what-if)
DESIGN_NOTES.md        interface design decisions
app_v1_legacy.py       previous interface
```
