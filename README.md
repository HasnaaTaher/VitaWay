# VitaWay 🏥
 Smart Healthcare & Hospital Route Planner

## 📌 Overview
VitaWay is a smart healthcare project designed to help users find suitable hospitals and identify efficient routes to reach them.

The project combines Artificial Intelligence, Machine Learning, and search algorithms to support hospital discovery and travel-time estimation.

## 🎯 Project Objectives
- Help users find hospitals.
- Represent roads and connections using a road network.
- Estimate travel time based on distance, departure time, day, and traffic level.
- Use the A* search algorithm to find an efficient route based on predicted travel time.

## ⚙️ Technologies Used
- **Python** – Main programming language.
- **Machine Learning** – Travel time prediction using Random Forest Regression.
- **Scikit-learn** – Model training and evaluation.
- **Pandas & NumPy** – Data preparation and processing.
- **A* Search Algorithm** – Route search.
- **Git & GitHub** – Version control and collaboration.

## 🧠 Machine Learning Component
VitaWay uses a Random Forest Regressor to predict the travel time of individual road segments.

### Input Features
- Distance (km)
- Departure hour
- Day of week
- Weekend indicator
- Traffic level

### Model Output
Predicted travel time in minutes.

### Model Evaluation
The model was trained using 1,000 synthetic dataset records with an 80/20 train-test split.

| Metric | Result |
|---|---:|
| R² Score | 0.9873 |
| MAE | 1.63 minutes |
| RMSE | 2.63 minutes |
| Test Records | 200 |

### Model Files
- `train_model.py` – Trains and evaluates the model.
- `predict_cost.py` – Loads the trained model and provides travel-time predictions.
- `traffic_model.pkl` – Saved trained model.

## 🔍 Route Search
The predicted travel time of each road segment is used as its edge weight.

The A* algorithm uses these weights to search for an efficient route.

## 📁 Project Structure
```text
VitaWay/
│
├── chatbot/
├── hospital/
├── road_network/
├── search/
├── machine_learning/
│   ├── train_model.py
│   ├── predict_cost.py
│   └── saved_model/
│       └── traffic_model.pkl
│
├── data/
├── interface/
├── tests/
├── main.py
├── evaluation.py
├── requirements.txt
└── README.md
```

## 🚀 Installation

1. Clone the repository:

```bash
git clone https://github.com/HasnaaTaher/VitaWay.git
```

2. Navigate to the project directory:

```bash
cd VitaWay
```

3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## 👥 Team Project
VitaWay is developed as part of the CS313 Artificial Intelligence course project.

**Course:** Artificial Intelligence  
**Project:** VitaWay – Smart Healthcare & Hospital Route Planner

## 📌 Notes
The travel-time prediction model was trained on a synthetic dataset for educational and project demonstration purposes. Its evaluation metrics do not represent verified real-world traffic accuracy.
