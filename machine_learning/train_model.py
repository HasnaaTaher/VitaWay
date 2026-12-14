import pandas as pd
import numpy as np

df = pd.read_csv('/content/vitaway_travel_time_dataset.csv')

print(df.head())
print(df.info())
print(df.isnull().sum())

X = df.drop('travel_time_min', axis=1)
y = df['travel_time_min']

print("Features:")
print(X.columns.tolist())

print("Target:", y.name)

from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

print("Training data:", X_train.shape)
print("Testing data:", X_test.shape)

from sklearn.ensemble import RandomForestRegressor

model = RandomForestRegressor(
    n_estimators=100,
    max_depth=10,
    random_state=42
)

model.fit(X_train, y_train)

print("Model Training Completed!")

from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from sklearn.metrics import r2_score

predictions = model.predict(X_test)

mae = mean_absolute_error(y_test, predictions)
rmse = np.sqrt(mean_squared_error(y_test, predictions))
r2 = r2_score(y_test, predictions)

print("MAE:", mae)
print("RMSE:", rmse)
print("R2 Score:", r2)

new_trip = pd.DataFrame([{
    'distance_km': 19,
    'departure_hour': 21,
    'day_of_week': 6,
    'is_weekend': 1,
    'traffic_level': 2
}])

predicted_time = model.predict(new_trip)

print(
    f"Estimated Travel Time: {predicted_time[0]:.2f} minutes"
)

import matplotlib.pyplot as plt

importance = pd.Series(
    model.feature_importances_,
    index=X.columns
).sort_values()

importance.plot(kind='barh')

plt.title("Feature Importance")
plt.xlabel("Importance")
plt.show()


import joblib
from pathlib import Path

MODEL_PATH = Path("saved_model") / "traffic_model.pkl"

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(model, MODEL_PATH)

print("Model saved successfully!")
print(f"Model location: {MODEL_PATH}")
