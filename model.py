import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import seaborn as sns

# 1. Generate sample dataset
np.random.seed(42)
n_samples = 500

# Base features
day_of_week = np.random.randint(0, 7, n_samples)
hour = np.random.randint(0, 24, n_samples)

#Derived feature
is_peak_day = np.array([1 if d in [5, 6] else 0 for d in day_of_week])
is_peak_hour = np.array([1 if (8 <= h <= 11 or 17 <= h <= 21) else 0 for h in hour])

# Vehicle count logic: more vehicles during peak days/hours
vehicle_count = []
for peak_day, peak_hour in zip(is_peak_day, is_peak_hour):
    base_prob = 0.2 + 0.3 * peak_day + 0.3 * peak_hour
    count = np.random.binomial(n=4, p=base_prob)
    vehicle_count.append(count)

# Convert to DataFrame
data = pd.DataFrame({
    'day_of_week': day_of_week,
    'hour': hour,
    'is_peak_day': is_peak_day,
    'is_peak_hour': is_peak_hour,
    'vehicle_count': vehicle_count
})

# Price calculation: simulate pricing model
data['price'] = 10 + (data['vehicle_count'] * 2) + \
                (data['is_peak_day'] * 5) + (data['is_peak_hour'] * 3) + \
                np.random.normal(0, 1, n_samples)

# 2. Model Training
X = data[['day_of_week', 'hour', 'vehicle_count', 'is_peak_day', 'is_peak_hour']]
y = data['price']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

rf_model = RandomForestRegressor(n_estimators=100, random_state=42)
rf_model.fit(X_train, y_train)

# 3. Evaluation
y_pred = rf_model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print(f"MAE: {mae:.2f}")
print(f"R² Score: {r2:.2f}")

# 4. Save the model
joblib.dump(rf_model, 'parking_price_model.pkl')
