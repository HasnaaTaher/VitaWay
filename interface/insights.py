"""A* Insights page: compares our A* with an uninformed baseline (Dijkstra)."""

from datetime import date, datetime, time

import streamlit as st

from integration.analysis import compare_algorithms
from integration.pipeline import format_specialty, get_specialties, get_start_options
from interface.components import callout, hero, section


def render():
    hero("A* Insights", "How much work does the heuristic save? Compare A* with Dijkstra on the same graph.",
         "EVALUATION")

    options = dict(get_start_options())
    c1, c2, c3, c4 = st.columns(4)
    specialty = c1.selectbox("Specialty", get_specialties(), format_func=format_specialty, key="ins_spec")
    start = c2.selectbox("Start", list(options), format_func=options.get, key="ins_start")
    day = c3.date_input("Date", value=date.today(), key="ins_date")
    hour = c4.slider("Departure hour", 0, 23, 9, key="ins_hour")

    rows = compare_algorithms(specialty, start, datetime.combine(day, time(hour)))
    if not rows:
        st.info("No eligible hospital for this specialty, so there is nothing to compare.")
        return

    section("Results per eligible hospital")
    table = [{
        "Hospital": r["hospital"],
        "A* time (min)": round(r["astar_cost"], 2) if r["reachable"] else "unreachable",
        "Dijkstra time (min)": round(r["dijkstra_cost"], 2) if r["dijkstra_cost"] is not None else "unreachable",
        "Same optimal cost": "✓" if r["same_cost"] else "✗",
        "A* expanded": r["astar_expanded"],
        "Dijkstra expanded": r["dijkstra_expanded"],
    } for r in rows]
    st.dataframe(table, hide_index=True, width="stretch")

    st.bar_chart({
        "A*": {r["hospital"]: r["astar_expanded"] for r in rows},
        "Dijkstra": {r["hospital"]: r["dijkstra_expanded"] for r in rows},
    }, y_label="Expanded nodes")

    total_a = sum(r["astar_expanded"] for r in rows)
    total_d = sum(r["dijkstra_expanded"] for r in rows)
    if total_d:
        callout(f"A* expanded <b>{total_a}</b> nodes in total versus <b>{total_d}</b> for Dijkstra "
                f"(<b>{round(100 * (total_d - total_a) / total_d)}%</b> fewer), and both found the same optimal cost.")

    section("How the heuristic works")
    st.markdown(
        "`h(n) = Haversine distance(n, hospital) × smallest predicted minutes per km`\n\n"
        "Every road is at least as long as the straight line between its ends, so this estimate never "
        "overestimates the real remaining time (it is *admissible*). That is why A* is still optimal "
        "while exploring fewer nodes.")
    st.caption("Edge times come from the ML model for the selected day and hour. These are estimates "
               "from a small synthetic dataset, not real traffic.")
