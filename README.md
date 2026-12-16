# VitaWay — Smart Healthcare Accessibility & Hospital Recommendation System

CS313 Artificial Intelligence project. VitaWay helps a patient find the most **suitable reachable**
hospital, not just the nearest one:

1. A ready-made LLM (Gemini) chats with the patient and **suggests** a medical specialty (the patient confirms or changes it).
2. Hospitals are filtered by specialty and recorded availability (`data/hospitals.csv`).
3. A Random Forest model predicts the travel time of every road edge for the chosen day and hour.
4. Our own **A\*** (heapq + Haversine heuristic) finds the fastest route to each eligible hospital.
5. The interface shows time, estimated transport cost, route and why each hospital qualified.

> Version 1 uses fictional demo data. Travel times are ML estimates, availability is a stored record,
> and VitaWay gives guidance only — not a medical diagnosis.

## Run

```bash
pip install -r requirements.txt
cp .env.example .env          # then put your GEMINI_API_KEY inside (optional)
streamlit run app.py
```

Without an API key the app still works: it falls back to manual specialty selection.

## Project structure

| Folder / file | Purpose |
|---|---|
| `app.py` | Streamlit entry point |
| `interface/` | Streamlit pages (`overview`, `find_hospital`, `insights`), `components`, `styles`, navigation in `gui.py` |
| `integration/` | Glue code: `pipeline.py` (filter → ML → A* → routes), `analysis.py` (A* vs Dijkstra), `chat_service.py` |
| `chatbot/` | LLM chatbot, emergency detection, prompt |
| `hospital/` | Hospital CSV loading, validation, filtering |
| `road_network/` | Manual road graph loading and validation |
| `search/` | A\* and the geographic heuristic |
| `machine_learning/` | Edge travel-time model (training, prediction, integration) |
| `data/` | `hospitals.csv`, `roads.json`, ML dataset |
| `tests/` | Unit and integration tests (`python -m pytest tests`) |
| `main.py` | Original command-line version of the chatbot |

## Shared interface (integration contract)

`integration.pipeline.run_pipeline(specialty, start_node, departure)` → dictionary with
`status`, `results` (ranked reachable hospitals with `travel_time_min`, `transport_cost`, `distance_km`,
`route_nodes`, `legs`, `expanded_nodes`, `search_time_ms`), `unreachable`, `excluded` and `nearest`.

Units: distance in km, time in minutes, cost in EGP (estimate). Specialties use snake_case ids
(`internal_medicine`); the interface formats them for display.

## Demo scenarios

The *Quick demo scenarios* box on the **Find a Hospital** page runs: a normal case, a harder case
(single hospital, rush hour), hospital filtering (all providers unavailable) and an unreachable hospital.
