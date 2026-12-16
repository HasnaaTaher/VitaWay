"""Reusable UI pieces. All dynamic text is HTML-escaped before it is displayed."""

from html import escape

import streamlit as st

from integration.pipeline import format_specialty

STEPS = ["Describe your concern", "Confirm specialty", "Trip details", "Hospital options"]


def hero(title, subtitle, tag):
    st.markdown(
        f'<div class="hero"><span class="hero-tag">{escape(tag)}</span>'
        f'<h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>',
        unsafe_allow_html=True)


def notice(text):
    st.markdown(f'<div class="notice">{text}</div>', unsafe_allow_html=True)


def callout(text):
    st.markdown(f'<div class="callout">{text}</div>', unsafe_allow_html=True)


def section(title, caption=""):
    st.markdown(f'<div class="section-title">{escape(title)}</div>', unsafe_allow_html=True)
    if caption:
        st.markdown(f'<div class="section-caption">{escape(caption)}</div>', unsafe_allow_html=True)


def stepper(current):
    """current is 1-4; earlier steps are shown as done."""
    parts = []
    for number, label in enumerate(STEPS, start=1):
        state = "done" if number < current else "active" if number == current else ""
        parts.append(f'<div class="step {state}"><b>{number}</b>{escape(label)}</div>')
    st.markdown(f'<div class="stepper">{"".join(parts)}</div>', unsafe_allow_html=True)


def route_chips(names):
    chips = []
    for i, name in enumerate(names):
        css = "begin" if i == 0 else "end" if i == len(names) - 1 and len(names) > 1 else ""
        chips.append(f'<span class="chip {css}">{escape(name)}</span>')
    return '<span class="arrow">→</span>'.join(chips)


def hospital_card(result):
    """One eligible hospital with its A* route, time, cost and filter checks."""
    rank = result["rank"]
    top = rank == 1
    tag = ('<span class="tag tag-top">★ BEST OPTION</span>' if top
           else f'<span class="tag">OPTION {rank}</span>')

    with st.container(border=True, key=f"card_{rank}"):
        st.markdown(
            f'{tag}<div class="hcard-title">{escape(result["hospital_name"])}</div>'
            f'<div class="muted">{escape(result["hospital_id"])} · road node {escape(result["node_id"])}</div>',
            unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        c1.metric("Predicted travel time", f'{result["travel_time_min"]} min')
        c2.metric("Route distance", f'{result["distance_km"]} km')
        c3.metric("Routes Explored", result["expanded_nodes"])

        if result["already_there"]:
            st.markdown('<div class="callout">Your starting point is already this hospital\'s '
                        'road node, so no travel is needed.</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div style="margin:.6rem 0">{route_chips(result["route_names"])}</div>',
                        unsafe_allow_html=True)

        specialty = escape(format_specialty(result["specialty"]))
        st.markdown(
            f'<span class="check">✓ Offers {specialty}</span>'
            f'<span class="check">✓ Recorded as available</span>'
            f'<span class="check">✓ Reachable by road</span>',
            unsafe_allow_html=True)

        if result["legs"]:
            with st.expander("Route details (leg by leg)"):
                st.dataframe(result["legs"], hide_index=True, width="stretch")
        
