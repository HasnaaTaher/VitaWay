"""Patient-friendly home page for VitaWay."""

import textwrap
import streamlit as st

from interface.components import hero, notice, section


def render(find_page):

    # Welcome section
    hero(
        "VitaWay",
        "Find the right hospital for your healthcare needs.",
        "YOUR HEALTHCARE JOURNEY STARTS HERE"
    )

    st.markdown(
        """
        <div style="text-align:center; max-width:750px;
                    margin:auto; font-size:17px;">
            Tell us how you feel, choose your medical specialty,
            and discover suitable hospitals based on your location.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # How to use
    section(
        "How to use VitaWay",
        "Follow three simple steps to find a suitable hospital."
    )

    steps = [
        (
            "01",
            "Describe Your Symptoms",
            "Tell our assistant what you are experiencing. "
            "You can describe your symptoms in Arabic or English."
        ),
        (
            "02",
            "Confirm Your Specialty",
            "Review the suggested medical specialty and confirm it, "
            "or choose another specialty yourself."
        ),
        (
            "03",
            "Find Your Hospital",
            "Enter your starting location and travel details "
            "to view suitable hospitals and suggested routes."
        ),
    ]

    # Step cards
    columns = st.columns(3, gap="large")

    for column, (number, title, description) in zip(columns, steps):
        with column:

            card_html = f"""
                <div class="how-card">
                    <div class="how-number">{number}</div>
                    <div class="how-title">{title}</div>
                    <p class="how-description">{description}</p>
                </div>
            """

            with st.container():
                st.markdown(
                    textwrap.dedent(card_html),
                    unsafe_allow_html=True
                )

    st.markdown("<br>", unsafe_allow_html=True)

    # Main action
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        if st.button(
            "Find a Hospital  →",
            type="primary",
            width="stretch"
        ):
            st.switch_page(find_page)

    st.markdown("<br>", unsafe_allow_html=True)

    # Important information
    section("Important information")

    notice(
        "<b>Medical guidance:</b> VitaWay helps you find suitable "
        "medical specialties and hospitals. It does not provide "
        "medical diagnoses or replace professional medical advice."
    )
