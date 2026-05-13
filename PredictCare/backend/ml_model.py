import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score
import pickle
import os

def train_models(data_path, model_dir):
    df = pd.read_csv(data_path)
    
    # Assuming 'Disease' and 'Advice' are columns, the rest are symptoms
    columns_to_drop = ['Disease']
    if 'Advice' in df.columns:
        columns_to_drop.append('Advice')
    if 'Medicines' in df.columns:
        columns_to_drop.append('Medicines')
        
    X = df.drop(columns=columns_to_drop)
    y = df['Disease']
    
    # Handle the case where dataset is very small, we might not have enough samples to split reliably,
    # but for this demo, we'll try to split. If we can't, use the whole dataset for train and test.
    if len(df) > 10:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    else:
        X_train, X_test, y_train, y_test = X, X, y, y
    
    # Train Random Forest
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42)
    rf_model.fit(X_train, y_train)
    rf_acc = accuracy_score(y_test, rf_model.predict(X_test))
    
    # Train Decision Tree
    dt_model = DecisionTreeClassifier(random_state=42)
    dt_model.fit(X_train, y_train)
    dt_acc = accuracy_score(y_test, dt_model.predict(X_test))
    
    # Save the models and symptoms
    os.makedirs(model_dir, exist_ok=True)
    with open(os.path.join(model_dir, 'rf_model.pkl'), 'wb') as f:
        pickle.dump(rf_model, f)
        
    with open(os.path.join(model_dir, 'dt_model.pkl'), 'wb') as f:
        pickle.dump(dt_model, f)
        
    # Save symptoms list
    symptoms = list(X.columns)
    with open(os.path.join(model_dir, 'symptoms.pkl'), 'wb') as f:
        pickle.dump(symptoms, f)
        
    # Save disease advices mapper
    if 'Advice' in df.columns:
        advices = df.set_index('Disease')['Advice'].to_dict()
    else:
        advices = {}
    with open(os.path.join(model_dir, 'advices.pkl'), 'wb') as f:
        pickle.dump(advices, f)
        
    # Save disease medicines mapper
    if 'Medicines' in df.columns:
        medicines = df.set_index('Disease')['Medicines'].to_dict()
    else:
        medicines = {}
    with open(os.path.join(model_dir, 'medicines.pkl'), 'wb') as f:
        pickle.dump(medicines, f)

    # Save disease symptoms mapping (where value is 1)
    disease_symptoms_map = {}
    for idx, row in df.iterrows():
        disease = row['Disease']
        if pd.isna(disease) or disease == "": continue
        symptom_list_for_disease = [col for col in X.columns if row[col] == 1]
        disease_symptoms_map[disease] = symptom_list_for_disease
        
    with open(os.path.join(model_dir, 'disease_symptoms.pkl'), 'wb') as f:
        pickle.dump(disease_symptoms_map, f)

    return rf_acc, dt_acc

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, 'dataset', 'dataset.csv')
    model_dir = os.path.join(base_dir, 'models')
    rf_acc, dt_acc = train_models(data_path, model_dir)
    print(f"Models trained. RF Accuracy: {rf_acc:.2f}, DT Accuracy: {dt_acc:.2f}")
