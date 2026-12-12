# Retention Radar: interface notes (final prototype)

Run: `pip install -r requirements.txt` then `streamlit run app.py`.
The previous interface is kept as `app_v1_legacy.py`. Model code (`fevs_logistic_regression.py`,
`export_models.py`, `hr_core.py`) is unchanged.

## Scenario = demo
Diana (fictional), USDA retention analyst, must pick which sub-agency gets retention attention first and brief her
CHCO. Everything she needs every time is on one page (Units); the rest sits behind buttons along the top.
Section titles are her questions; short explanations sit behind (i) tooltips; the short-survey mode
(Data & privacy) shows what the model adds beyond counting answers; Unit detail ends with a one-page unit summary.

**Plain-language pass:** no source badges (numbers say "predicted" or "said in survey"), no odds or item codes on
the main pages, no suggested actions; model statistics on the Reliability page sit in a collapsed section.

## Structure
- **Units** (main), one question per screen so nobody is overloaded, numbered buttons + Back / Next:
  1 at-risk units (one bar each in its risk-tier colour with the tier word, government tick, short names with
  the full name on hover; clicking a unit moves on) · 2 where they would go (100 squares in three shades of the
  app's blue) · 3 what is behind it (top 3 questions to focus on, then the question gap chart) · 4 new or
  long-standing (any question, top 3 first; verdict; numbers in an expander) · 5 what if (pick up to three
  questions, slider for how far toward government; considering leaving large, leaving government small) +
  unit summary download · 6 other units with the same problems (this department or all).
- Explanations sit behind a small (i) that opens on click, so the page shows only what HR needs to read.
- Colour: the app's blue and grey; risk tiers in red / orange / soft blue, always with the tier word (checked
  for colour-blind separation); green only for people who would no longer consider leaving.
- Top 3: ranked by the model's what-if (drop in people considering leaving if the unit reached the government
  average on that question), leaving out overall-satisfaction questions (Q70, Q72, Q46). Code: `rr/focus.py`.
- Similar units: below government on at least two of the unit's top 3 questions; most shared first, then risk.
- **Key questions**, **Reliability**, **Data & privacy** (supporting).

## Labels on every number
- **Reported**: survey answers to the leaving question (weighted with POSTWT).
- **Estimated**: the model's average probability from workplace answers only.
- **Pattern**: associations from the analysis (not causes).

## Design decisions (and why)
1. **Demo data = real units, held-out respondents only.** `build_demo_units.py` rebuilds the team's exact
   80/20 split (same cleaning, SEED 67) and keeps only the 20% test respondents of four departments
   (AG, HE, IN, TR) with their real sub-agency. The script STOPS unless the split is exactly the saved model's
   test split (the model was exported with SEED 42; test AUC 0.7825 reproduced). The old demo grouped people by
   predicted risk, which made unit checks flattering.
2. **"What is different here" only uses questions with OR < 1** for the chosen kind of leaving. Questions with
   OR > 1 (e.g. Q37 mission, Q62 respect for leaders) are negative in the simple data but flip once correlated
   questions are held equal; shown as drivers they would read as "worse answers = less risk".
3. **Q70, Q72, Q46 are marked "close to the outcome"** in Drivers and can be removed from unit comparisons
   (Data & privacy toggle). Final decision waits for the with/without experiment.
4. **Hide the leaving question** (toggle) simulates a short pulse survey: only estimates remain. This is where
   the model adds something ordinary aggregation cannot.
5. **Unit-level check** (Model trust): estimated vs reported per unit, gap by unit size, rank agreement.
   Default minimum group size 100 and risk tiers (±2 points vs government-wide) are provisional.
6. **No suggested actions.** The app shows where a unit differs and what a change could do; deciding what to do
   stays with HR.

7. **Year layer (2019–2024), only where it answers an HR question.**
   - Overview › Since 2019: department's reported leaving vs government-wide, every year.
   - Unit detail › Over time: is the unit's main issue new or long-standing? Sub-agencies only 2019 vs 2024
     (2020–2023 public files have no sub-agency codes); department trend for the same question every year;
     government-wide weight of that question 2019 vs 2024.
   - Model trust › Last year's model: a model trained on 2023 scores 2024 units almost as well as the 2024 model
     (avg unit gap 4.9 pts for both, rank agreement 0.67 vs 0.68; individual AUC 0.781 vs 0.783).
   Built by `build_year_summary.py` (org_years.csv, unit_years.csv, year_items.csv) and `temporal_check.py`
   (temporal_check_2024.csv). Questions are matched across years by wording; 2019 units are matched to 2024 by
   code, else by name within the department, and the 2019 name is shown when it differs.

## Files
- `app.py`: navigation. `rr/data.py`: loading, scoring, group summaries. `rr/ui.py`: styles and charts.
- `rr/views/`: one file per page. `.streamlit/config.toml`: theme.
