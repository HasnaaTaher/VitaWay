"""Global CSS for the VitaWay interface (blue healthcare palette)."""

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, .stApp {
    font-family: 'Inter', sans-serif;
}

/* Main background */
.stApp {
    background-color: #F0F6FC;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #E3EFFB;
}

/* Layout */
.block-container {
    max-width: 1200px;
    padding-top: 2.2rem;
    padding-bottom: 3rem;
}

/* Headings */
h1, h2, h3, h4 {
    color: #173B65;
    font-weight: 700;
}

/* Hero */
.hero {
    background: linear-gradient(120deg, #174A7E, #2878B8);
    padding: 2rem 2.2rem;
    border-radius: 18px;
    margin-bottom: 1.2rem;
    color: white;
}

.hero h1 {
    color: white !important;
    font-size: 2.2rem;
    font-weight: 800;
    margin: 0;
}

.hero p {
    color: #E3F1FF !important;
    font-size: 1rem;
    margin: .5rem 0 0 0;
}

.hero-tag {
    display: inline-block;
    background: rgba(255,255,255,.16);
    color: white;
    padding: 5px 12px;
    border-radius: 20px;
    font-size: .75rem;
    margin-bottom: 10px;
    letter-spacing: .04em;
}

/* Notices */
.notice {
    background: #FFF8E8;
    border: 1px solid #F3D9A5;
    border-left: 5px solid #D99A32;
    padding: 12px 16px;
    border-radius: 10px;
    color: #805B20;
    font-size: .88rem;
    margin-bottom: 1.2rem;
}

/* Callout */
.callout {
    background: #E8F2FC;
    border: 1px solid #C9DFF5;
    border-left: 5px solid #2878B8;
    border-radius: 12px;
    padding: 13px 16px;
    color: #244D75;
    line-height: 1.6;
    margin: .6rem 0 1rem 0;
}

/* Emergency */
.emergency {
    background: #FDECEC;
    border: 1px solid #F5B5B5;
    border-left: 5px solid #D64545;
    border-radius: 12px;
    padding: 14px 18px;
    color: #8A2323;
    line-height: 1.6;
}

/* Section headings */
.section-title {
    color: #174A7E;
    font-size: 1.15rem;
    font-weight: 700;
    margin-bottom: 2px;
}

.section-caption {
    color: #71869C;
    font-size: .88rem;
    margin-bottom: .9rem;
}

.muted {
    color: #71869C;
    font-size: .85rem;
}

/* Stepper */
.stepper {
    display: flex;
    gap: 10px;
    margin: 0 0 1.3rem 0;
    flex-wrap: wrap;
}

.step {
    flex: 1;
    min-width: 150px;
    padding: 10px 14px;
    border-radius: 12px;
    background: #FFFFFF;
    border: 1px solid #D7E5F2;
    color: #8296AA;
    font-size: .85rem;
    font-weight: 600;
}

.step b {
    display: inline-block;
    width: 24px;
    height: 24px;
    line-height: 24px;
    text-align: center;
    border-radius: 50%;
    background: #E5EDF6;
    margin-right: 8px;
    font-size: .78rem;
}

.step.active {
    border-color: #2878B8;
    color: #174A7E;
    background: #E8F2FC;
}

.step.active b {
    background: #174A7E;
    color: #FFFFFF;
}

.step.done {
    color: #174A7E;
}

.step.done b {
    background: #2878B8;
    color: #FFFFFF;
}

/* Tags, chips, checks */
.tag {
    display: inline-block;
    background: #E8EEF5;
    color: #526B84;
    padding: 4px 10px;
    border-radius: 20px;
    font-size: .72rem;
    font-weight: 700;
    margin-bottom: 6px;
}

.tag-top {
    background: #DCEBFA;
    color: #174A7E;
}

.chip {
    display: inline-block;
    background: #EDF4FB;
    border: 1px solid #D3E3F2;
    color: #244D75;
    padding: 4px 10px;
    border-radius: 8px;
    font-size: .8rem;
    font-weight: 500;
}

.chip.end {
    background: #174A7E;
    color: #FFFFFF;
    border-color: #174A7E;
}

.chip.begin {
    background: #DCEBFA;
    font-weight: 700;
}

.arrow {
    color: #8296AA;
    margin: 0 4px;
}

.check {
    display: inline-block;
    color: #174A7E;
    font-size: .8rem;
    font-weight: 600;
    margin-right: 14px;
}

.hcard-title {
    margin: 0 0 2px 0;
    color: #174A7E;
    font-size: 1.15rem;
    font-weight: 700;
}

/* How to use cards */
.how-card {
    background: #FFFFFF;
    border: 1px solid #DCE8F5;
    border-top: 4px solid #2878B8;
    border-radius: 16px;
    padding: 24px 20px;
    min-height: 210px;
    box-shadow: 0 4px 14px rgba(23, 74, 126, 0.08);
    box-sizing: border-box;
}

.how-number {
    background: #E3EFFB;
    color: #174A7E;
    width: 48px;
    height: 48px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    font-weight: 800;
    margin-bottom: 18px;
}

.how-title {
    color: #174A7E;
    font-size: 19px;
    font-weight: 700;
    margin: 0 0 12px 0;
}

.how-description {
    color: #657C94;
    font-size: 14px;
    line-height: 1.8;
    margin: 0;
}

/* Streamlit components */
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 15px;
}

.st-key-card_1 {
    border: 2px solid #2878B8 !important;
    border-radius: 15px;
}

div[data-testid="stMetric"] {
    background: #F7FAFE;
    border: 1px solid #DCE7F2;
    border-radius: 12px;
    padding: 10px 14px;
}

/* All buttons */
.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 44px;
}

/* Primary buttons */
.stButton > button[kind="primary"] {
    background: linear-gradient(120deg, #174A7E, #2878B8) !important;
    color: #FFFFFF !important;
    border: none !important;
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(120deg, #123B65, #1D639B) !important;
    color: #FFFFFF !important;
    border: none !important;
}

/* Secondary buttons */
.stButton > button[kind="secondary"] {
    background-color: #E3EFFB !important;
    color: #174A7E !important;
    border: 1px solid #B8D2EC !important;
}

.stButton > button[kind="secondary"]:hover {
    background-color: #D1E4F7 !important;
    color: #123B65 !important;
}

/* Inputs */
.stTextArea textarea,
.stDateInput input,
.stTimeInput input {
    border-radius: 9px !important;
}
</style>
"""


def inject_css():
    """Apply the global VitaWay stylesheet."""
    st.markdown(CSS, unsafe_allow_html=True)


__all__ = ["inject_css"]
