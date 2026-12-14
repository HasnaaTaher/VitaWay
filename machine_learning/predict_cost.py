
import joblib
import pandas as pd
from pathlib import Path

MODEL_PATH = (
    Path(__file__).parent
    /"saved_model"
    / "traffic_model.pkl"
)

model = joblib.load(MODEL_PATH)


def predict_travel_time(
    distance_km,
    departure_hour,
    day_of_week,
    is_weekend,
    traffic_level
):
    edge_data = pd.DataFrame([{
        "distance_km": distance_km,
        "departure_hour": departure_hour,
        "day_of_week": day_of_week,
        "is_weekend": is_weekend,
        "traffic_level": traffic_level
    }])

    prediction = model.predict(edge_data)

    return round(float(prediction[0]), 2)
