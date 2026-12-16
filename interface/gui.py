"""VitaWay Streamlit interface: page setup and navigation.

Run from the project root with:   streamlit run app.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # lets "streamlit run interface/gui.py" work too
    sys.path.insert(0, str(ROOT))

import streamlit as st

from interface import find_hospital, insights, overview
from interface.styles import inject_css


def main():
    st.set_page_config(page_title="VitaWay | Healthcare Access", page_icon="🏥",
                       layout="wide", initial_sidebar_state="collapsed")
    inject_css()

    find_page = st.Page(find_hospital.render, title="Find a Hospital", icon="🏥", url_path="find")

    def home():
        overview.render(find_page)

    pages = [
        st.Page(home, title="Home", icon="🏠", url_path="home", default=True),
        find_page,
    ]
    st.navigation(pages, position="top").run()

    st.markdown(
        '<hr><div style="text-align:center;color:#8796A3;font-size:.8rem;">'
        'VitaWay · Smart Healthcare Accessibility · CS313 Artificial Intelligence Project<br>'
        'Healthcare guidance only — not a medical diagnosis. In an emergency, contact local emergency services.'
        '</div>', unsafe_allow_html=True)
