import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import pickle

# 1. Dummy Data (Age, Height, Weight, Gender) -> Status (0=Healthy, 1=MAM, 2=SAM)
data = {
    'age':    [12, 24, 36, 48, 60, 10, 20, 30, 40, 50, 15, 25, 35, 45, 55, 12, 24, 36],
    'height': [75, 87, 96, 103,110, 65, 78, 88, 95, 102, 70, 80, 90, 98, 105, 60, 70, 80],
    'weight': [10, 12, 14, 16, 18,  5,  9,  11, 13, 15,  7,  10, 12, 14, 16,  4,  7,  9],
    'gender': [0,  1,  0,  1,  0,   0,  1,  0,  1,  0,   1,  0,  1,  0,  1,   0,  1,  0], 
    'status': [0,  0,  0,  0,  0,   2,  0,  0,  0,  0,   1,  1,  0,  0,  0,   2,  2,  1]
}
df = pd.DataFrame(data)

# 2. Train
X = df[['age', 'height', 'weight', 'gender']]
y = df['status']
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X, y)

# 3. Save
pickle.dump(model, open('NutriModel.pkl', 'wb'))
print("✅ NutriModel.pkl created!")