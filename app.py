"""
Retention Radar: FEVS retention insights for agency HR (Streamlit prototype).

Main page         Units, one question at a time: 1 at-risk units · 2 where they would go · 3 what is behind it ·
                  4 new or long-standing · 5 what if (slider) + unit summary download
Other pages       Key questions · Reliability · Data & privacy, reached from the buttons along the top.

Needs, in this folder:
    models/fevs_model_2024.joblib     written by export_models.py (the team's trained model)
    models/demo_units_2024.csv        written by build_demo_units.py (held-out respondents, real units)
    logit_by_year_out/                written by fevs_logistic_regression.py (key questions, reliability)

Run:  streamlit run app.py
The previous interface is kept as app_v1_legacy.py.
"""
import streamlit as st

st.set_page_config(page_title="Retention Radar", page_icon="◎", layout="wide")

from rr import data, nav, ui                                          # noqa: E402
from rr.views import data_privacy, drivers, home, trust              # noqa: E402

ui.inject_css()
data.init_state()

nav.PAGES.update({
    "overview": st.Page(home.render, title="Units", url_path="units", default=True),
    "drivers": st.Page(drivers.render, title="Key questions", url_path="drivers"),
    "trust": st.Page(trust.render, title="Reliability", url_path="model-trust"),
    "data": st.Page(data_privacy.render, title="Data & privacy", url_path="data"),
})
page = st.navigation(list(nav.PAGES.values()), position="top")
page.run()
