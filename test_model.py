import joblib
import pandas as pd


model = joblib.load("anomaly_model.pkl")

sample = pd.DataFrame([
    {
        "cpu": 5,
        "memory": 15,
        "load": 0.3,
        "disk": 20,
        "process_count": 150
    }
])

prediction = model.predict(sample)

print(prediction)
