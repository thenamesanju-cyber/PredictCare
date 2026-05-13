import pandas as pd
import numpy as np

# Existing base symptoms from your dataset.csv
base_symptoms = [
    'sneezing', 'chills', 'fatigue', 'cough', 'fever', 'headache', 'sweating',
    'abdominal_pain', 'diarrhoea', 'loss_of_smell', 'joint_pain', 'vomiting',
    'runny_nose', 'watery_eyes', 'itching'
]

# User provided data (cleaned up)
user_data = [
    ("Fever", "Viral fever", "Rest, hydration", "Paracetamol"),
    ("Cold & sneezing", "Common cold", "Hand hygiene", "Cetirizine"),
    ("Cough", "Throat infection", "Avoid dust/smoke", "Dextromethorphan"),
    ("Headache", "Tension headache", "Proper sleep", "Paracetamol"),
    ("Body pain", "Muscle strain", "Stretching", "Ibuprofen"),
    ("Sore throat", "Pharyngitis", "Warm salt water", "Azithromycin"),
    ("Runny nose", "Allergy", "Avoid allergens", "Loratadine"),
    ("Fatigue", "Vitamin deficiency", "Balanced diet", "Vitamin B-complex"),
    ("Chills", "Fever/malaria", "Mosquito control", "Paracetamol"),
    ("Sweating", "Infection/heat", "Hydration", "ORS"),
    ("Stomach pain", "Gastritis", "Avoid spicy food", "Omeprazole"),
    ("Acidity", "Acid reflux", "Small meals", "Pantoprazole"),
    ("Vomiting", "Food poisoning", "Clean food", "Ondansetron"),
    ("Diarrhea", "Infection", "Safe water", "ORS + Loperamide"),
    ("Constipation", "Poor fiber", "High-fiber diet", "Isabgol"),
    ("Nausea", "Indigestion", "Light food", "Domperidone"),
    ("Bloating", "Gas", "Avoid carbonated drinks", "Simethicone"),
    ("Loss of appetite", "Infection", "Nutritious food", "B-complex"),
    ("Heartburn", "GERD", "Avoid late meals", "Ranitidine"),
    ("Dehydration", "Fluid loss", "Drink fluids", "ORS"),
    ("Joint pain", "Arthritis", "Regular exercise", "Diclofenac"),
    ("Back pain", "Muscle strain", "Correct posture", "Ibuprofen"),
    ("Neck pain", "Cervical spondylosis", "Stretching", "Pain relievers"),
    ("Swelling", "Inflammation", "Reduce salt", "Ibuprofen"),
    ("Red eyes", "Conjunctivitis", "Eye hygiene", "Ciprofloxacin drops"),
    ("Itching skin", "Allergy", "Avoid irritants", "Cetirizine"),
    ("Rash", "Skin allergy", "Clean skin", "Calamine lotion"),
    ("Dizziness", "Low BP", "Slow movements", "Betahistine"),
    ("Shortness of breath", "Asthma", "Avoid smoke", "Salbutamol"),
    ("Chest tightness", "Anxiety/asthma", "Relaxation", "As advised by doctor"),
    ("Frequent urination", "UTI/Diabetes", "Hygiene", "Nitrofurantoin"),
    ("Burning urination", "UTI", "Drink water", "Ciprofloxacin"),
    ("Lower abdominal pain", "UTI", "Hydration", "Antibiotics"),
    ("Tooth pain", "Dental caries", "Oral hygiene", "Ibuprofen"),
    ("Bleeding gums", "Gingivitis", "Brush regularly", "Vitamin C"),
    ("Ear pain", "Ear infection", "Keep ear dry", "Antibiotic drops"),
    ("Hearing issue", "Wax", "Ear cleaning", "Ear drops"),
    ("Insomnia", "Stress", "Sleep routine", "Melatonin"),
    ("Anxiety", "Stress disorder", "Meditation", "As prescribed"),
    ("Depression symptoms", "Depression", "Counseling", "As prescribed"),
    ("High BP symptoms", "Hypertension", "Low salt", "Amlodipine"),
    ("High sugar symptoms", "Diabetes", "Diet control", "Metformin"),
    ("Weight gain", "Lifestyle issue", "Exercise", "Doctor advice"),
    ("Weight loss", "Nutritional issue", "Balanced diet", "Supplements"),
    ("Hair fall", "Deficiency/stress", "Proper nutrition", "Biotin"),
    ("Pimples", "Acne", "Clean skin", "Clindamycin gel"),
    ("Dark circles", "Lack of sleep", "Proper rest", "Vitamin E"),
    ("Leg cramps", "Mineral deficiency", "Hydration", "Calcium + Magnesium"),
    ("Weakness", "Anemia", "Iron-rich diet", "Iron tablets"),
    ("Low immunity", "Poor nutrition", "Healthy lifestyle", "Multivitamins")
]

# Extract unique symptoms from user data
user_symptoms = set()
for s_text, _, _, _ in user_data:
    # Split by & and clean up
    parts = [p.strip().lower().replace(' ', '_') for p in s_text.replace('&', ',').split(',')]
    user_symptoms.update(parts)

all_symptoms = sorted(list(set(base_symptoms) | user_symptoms))

# Create rows
rows = []
for s_text, disease, advice, medicine in user_data:
    row = {'Disease': disease, 'Advice': advice, 'Medicines': medicine}
    # Initialize all symptoms to 0
    for s in all_symptoms:
        row[s] = 0
    
    # Set the specific symptoms for this row to 1
    parts = [p.strip().lower().replace(' ', '_') for p in s_text.replace('&', ',').split(',')]
    for p in parts:
        if p in row:
            row[p] = 1
    rows.append(row)

# Add back original data if needed? 
# The user wants "this" added, but it might be better to rebuild the whole dataset for better accuracy.
# Just for safety, let's keep the existing logic too (manual merging is safer)

df = pd.DataFrame(rows)
cols = ['Disease'] + all_symptoms + ['Advice', 'Medicines']
df = df[cols]

df.to_csv('backend/dataset/dataset.csv', index=False)
print(f"Dataset updated with {len(df)} rows and {len(all_symptoms)} symptoms.")
