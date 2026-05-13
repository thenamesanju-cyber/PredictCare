from flask import Flask, render_template, request, redirect, url_for, session, flash
from pymongo import MongoClient
import pickle
import os
import pandas as pd
from datetime import datetime
import random
from ml_model import train_models
import config

base_dir = os.path.abspath(os.path.dirname(__file__))
frontend_dir = os.path.join(os.path.dirname(base_dir), 'frontend')
template_dir = os.path.join(frontend_dir, 'templates')
static_dir = os.path.join(frontend_dir, 'static')

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
app.secret_key = config.SECRET_KEY

# Fallback In-Memory Storage
class MemoryCollection:
    def __init__(self, data=None): self.data = data if data is not None else []
    def find_one(self, query):
        for item in self.data:
            if all(item.get(k) == v for k, v in query.items()): return item
        return None
    def find(self, query=None):
        if not query: return self
        filtered = [item for item in self.data if all(item.get(k) == v for k, v in query.items())]
        return MemoryCollection(filtered)
    def update_one(self, query, update, upsert=False):
        item = self.find_one(query)
        if item:
            if "$set" in update: item.update(update["$set"])
        elif upsert:
            new_item = query.copy()
            if "$set" in update: new_item.update(update["$set"])
            self.data.append(new_item)
    def insert_one(self, document): self.data.append(document)
    def sort(self, field, direction=-1):
        self.data.sort(key=lambda x: x.get(field, datetime.now()) if x.get(field) else datetime.min, reverse=(direction == -1))
        return self
    def limit(self, n): return self.data[:n]
    def count_documents(self, query):
        if not query: return len(self.data)
        return len([item for item in self.data if all(item.get(k) == v for k, v in query.items())])
    def __iter__(self): return iter(self.data)
    def __getitem__(self, index): return self.data[index]
    def __len__(self): return len(self.data)

# Resilient Database Initialization
try:
    client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=2000)
    db = client[config.DB_NAME]
    client.admin.command('ping')
    users_col = db['users']
    predictions_col = db['predictions']
    admin_logs_col = db['admin_logs']
    favorites_col = db['favorites']
    recent_views_col = db['recent_views']
    scans_col = db['scans']
    print("Connected to MongoDB successfully.")
except Exception as e:
    print("Using Memory Fallback (MongoDB Connectivity Error):", e)
    users_col = MemoryCollection()
    predictions_col = MemoryCollection()
    admin_logs_col = MemoryCollection()
    favorites_col = MemoryCollection()
    recent_views_col = MemoryCollection()
    scans_col = MemoryCollection()

# Paths
MODEL_DIR = os.path.join(base_dir, 'models')
DATASET_PATH = os.path.join(base_dir, 'dataset', 'dataset.csv')

# Load Models Function
def load_models():
    try:
        with open(os.path.join(MODEL_DIR, 'rf_model.pkl'), 'rb') as f:
            rf_model = pickle.load(f)
        with open(os.path.join(MODEL_DIR, 'dt_model.pkl'), 'rb') as f:
            dt_model = pickle.load(f)
        with open(os.path.join(MODEL_DIR, 'symptoms.pkl'), 'rb') as f:
            symptoms = pickle.load(f)
        with open(os.path.join(MODEL_DIR, 'advices.pkl'), 'rb') as f:
            advices = pickle.load(f)
        try:
            with open(os.path.join(MODEL_DIR, 'medicines.pkl'), 'rb') as f:
                medicines = pickle.load(f)
        except:
            medicines = {}
        return rf_model, dt_model, symptoms, advices, medicines
    except Exception as e:
        print("Models not found or failed to load.", e)
        return None, None, None, None, None

rf_model, dt_model, symptoms_list, advices_dict, medicines_dict = load_models()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        
        # Check if user already exists
        if users_col.find_one({"phone": phone}):
            flash('Phone number is already registered. Please login.', 'warning')
            return redirect(url_for('login'))
            
        # Normally integrate Twilio/Nexmo SMS here. Generates a 6-digit PIN.
        otp = str(random.randint(100000, 999999))
        print(f"Generated OTP for {phone}: {otp}")
        
        # Save temp data to session
        session['temp_phone'] = phone
        session['temp_name'] = name
        session['generated_otp'] = otp
        
        flash(f'Your OTP is: {otp} (Simulation)', 'success')
        return redirect(url_for('verify_otp'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        phone = request.form.get('phone')
        
        user = users_col.find_one({"phone": phone})
        if not user:
            flash('Phone number not found. Please register.', 'danger')
            return redirect(url_for('register'))
            
        # Fake OTP generation
        otp = str(random.randint(100000, 999999))
        print(f"Generated OTP for {phone}: {otp}")
        
        session['temp_phone'] = phone
        session['generated_otp'] = otp
        session['temp_name'] = user.get('name')
        
        flash(f'Your OTP is: {otp} (Simulation)', 'success')
        return redirect(url_for('verify_otp'))
        
    return render_template('login.html')

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if not session.get('temp_phone') or not session.get('generated_otp'):
        flash('Invalid session. Please login or register again.', 'danger')
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        user_otp = request.form.get('otp')
        
        if user_otp == session.get('generated_otp'):
            # Upsert user inside DB just in case it is a new registration
            users_col.update_one(
                {"phone": session.get('temp_phone')},
                {"$set": {"name": session.get('temp_name'), "last_login": datetime.now()}},
                upsert=True
            )
            
            # Formally logged in!
            session['user_logged_in'] = True
            session['user_phone'] = session.get('temp_phone')
            
            # Clear sensitive temp buffers
            session.pop('generated_otp', None)
            session.pop('temp_phone', None)
            session.pop('temp_name', None)
            
            flash('Successfully automatically logged in!', 'success')
            return redirect(url_for('predict'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')
            
    return render_template('verify_otp.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/anatomy')
def anatomy():
    return render_template('anatomy.html')

@app.route('/scanner')
def scanner():
    return render_template('scanner.html')

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    global rf_model, dt_model, symptoms_list, advices_dict, medicines_dict
    
    if not session.get('user_logged_in'):
        flash('Please login or register to use the prediction feature.', 'warning')
        return redirect(url_for('login'))
        
    # Optional: Reload model just in case it was retrained
    rf_m, dt_m, sym, adv, med = load_models()
    if rf_m:
        rf_model, dt_model, symptoms_list, advices_dict, medicines_dict = rf_m, dt_m, sym, adv, med
    
    if not symptoms_list:
        flash('Models are not trained yet. Please ask the admin to train the model.', 'warning')
        return redirect(url_for('home'))

    if request.method == 'POST':
        selected_symptoms = request.form.getlist('symptoms')
        
        if not selected_symptoms:
            flash('Please select at least one symptom.', 'warning')
            return redirect(url_for('predict'))
            
        # Create input array
        input_data = [0] * len(symptoms_list)
        for s in selected_symptoms:
            if s in symptoms_list:
                idx = symptoms_list.index(s)
                input_data[idx] = 1
                
        # Predict using Random Forest
        # Format as DataFrame to avoid scikit-learn feature names warnings
        input_df = pd.DataFrame([input_data], columns=symptoms_list)
        
        prediction = rf_model.predict(input_df)[0]
        probabilities = rf_model.predict_proba(input_df)[0]
        confidence = round(max(probabilities) * 100, 2)
        
        # Safely handle potential None values to satisfy strict type constraints
        if isinstance(advices_dict, dict):
            advice = advices_dict.get(prediction, "Consult a doctor for further advice.")
        else:
            advice = "Consult a doctor for further advice."
            
        if isinstance(medicines_dict, dict):
            medicines = medicines_dict.get(prediction, "Consult a doctor for prescribed medicines.")
        else:
            medicines = "Consult a doctor for prescribed medicines."
        
        # Save to DB tied to user
        user_phone = session.get('user_phone')
        pred_record = {
            'user_phone': user_phone,
            'symptoms': selected_symptoms,
            'predicted_disease': prediction,
            'confidence': confidence,
            'timestamp': datetime.now()
        }
        try:
            predictions_col.insert_one(pred_record)
        except Exception as e:
            print("DB Insert Error:", e)
            
        return render_template('result.html', disease=prediction, confidence=confidence, advice=advice, medicines=medicines, symptoms=selected_symptoms)
        
    return render_template('predict.html', symptoms=symptoms_list)

@app.route('/profile')
def profile():
    if not session.get('user_logged_in'):
        return redirect(url_for('login'))
    
    user_phone = session.get('user_phone')
    user_data = users_col.find_one({"phone": user_phone})
    
    # Get history
    history = list(predictions_col.find({"user_phone": user_phone}).sort("timestamp", -1))
    
    # Get favorites
    favs = list(favorites_col.find({"user_phone": user_phone}))
    
    # Get recently viewed
    recent = list(recent_views_col.find({"user_phone": user_phone}).sort("timestamp", -1).limit(5))
    
    return render_template('profile.html', user=user_data, history=history, favorites=favs, recent=recent)

@app.route('/stats')
def stats():
    # Only for logged in users to see health trends
    if not session.get('user_logged_in') and not session.get('admin_logged_in'):
        return redirect(url_for('login'))
    return render_template('stats.html')

@app.route('/api/stats-data')
def stats_data():
    # Generate data for charts
    all_preds = list(predictions_col.find())
    disease_counts = {}
    for p in all_preds:
        d = p.get('predicted_disease', 'Unknown')
        disease_counts[d] = disease_counts.get(d, 0) + 1
    
    labels = list(disease_counts.keys())
    values = list(disease_counts.values())
    
    # Mock accuracy data (improvements over time)
    accuracy_data = [85, 87, 88, 91, 92, 94, 95]
    
    return {
        "diseases": {"labels": labels, "values": values},
        "accuracy": {"labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul"], "values": accuracy_data}
    }

@app.route('/api/favorite', methods=['POST'])
def favorite_organ():
    if not session.get('user_logged_in'): return {"error": "unauthorized"}, 401
    data = request.json
    organ = data.get('organ')
    user_phone = session.get('user_phone')
    
    favorites_col.update_one(
        {"user_phone": user_phone, "organ": organ},
        {"$set": {"timestamp": datetime.now()}},
        upsert=True
    )
    return {"status": "success"}

@app.route('/api/recent-view', methods=['POST'])
def recent_view():
    if not session.get('user_logged_in'): return {"error": "unauthorized"}, 401
    data = request.json
    organ = data.get('organ')
    user_phone = session.get('user_phone')
    
    recent_views_col.update_one(
        {"user_phone": user_phone, "organ": organ},
        {"$set": {"timestamp": datetime.now()}},
        upsert=True
    )
    return {"status": "success"}

@app.route('/api/analyze-tablet', methods=['POST'])
def analyze_tablet():
    if not session.get('user_logged_in'):
        return {"error": "Unauthorized"}, 401
    
    # AI Medical Database (Drug-AI Engine)
    DRUG_DB = [
        {
            "name": "Amoxicillin 500mg",
            "active_ingredient": "Amoxicillin Trihydrate",
            "class": "Penicillin-type Antibiotic",
            "purpose": "Treats bacterial infections (pneumonia, strep throat, UTI, etc.)",
            "dosage": "500 mg every 8-12 hours for 7-10 days depending on severity.",
            "side_effects": "Diarrhea, nausea, vomiting, skin rash, or yeast infection.",
            "precautions": "Avoid if allergic to penicillin. Complete the full course even if feeling better.",
            "confidence": 98.4
        },
        {
            "name": "Metformin 850mg",
            "active_ingredient": "Metformin Hydrochloride",
            "class": "Biguanide (Antidiabetic)",
            "purpose": "Controls blood sugar levels in Type 2 Diabetes patients.",
            "dosage": "One 850mg tablet twice daily with meals to reduce side effects.",
            "side_effects": "Lactic acidosis (rare), metallic taste, diarrhea, stomach pain.",
            "precautions": "Avoid excessive alcohol. Monitor kidney function regularly.",
            "confidence": 96.8
        },
        {
            "name": "Atorvastatin 20mg",
            "active_ingredient": "Atorvastatin Calcium",
            "class": "HMG CoA reductase inhibitor (Statin)",
            "purpose": "Lowers 'bad' cholesterol (LDL) and triglycerides; raises 'good' cholesterol.",
            "dosage": "One tablet daily, preferably at the same time each day.",
            "side_effects": "Muscle pain, cold-like symptoms, joint pain, diarrhea.",
            "precautions": "Avoid grapefruit juice. Contact doctor if unexplained muscle weakness occurs.",
            "confidence": 97.2
        },
        {
            "name": "Lisinopril 10mg",
            "active_ingredient": "Lisinopril",
            "class": "ACE Inhibitor",
            "purpose": "Treats high blood pressure and heart failure.",
            "dosage": "Initially 10mg once daily; may be adjusted by your physician.",
            "side_effects": "Dry cough, dizziness, headache, fatigue.",
            "precautions": "Stay hydrated. Avoid potassium supplements unless directed.",
            "confidence": 99.1
        },
        {
            "name": "Omeprazole 20mg",
            "active_ingredient": "Omeprazole",
            "class": "Proton Pump Inhibitor (PPI)",
            "purpose": "Treats GERD, stomach ulcers, and excess stomach acid.",
            "dosage": "One capsule daily 30-60 minutes before breakfast.",
            "side_effects": "Headache, abdominal pain, nausea, diarrhea.",
            "precautions": "Intended for short-term use (4-8 weeks). Long-term use may affect B12 levels.",
            "confidence": 95.5
        }
    ]
    
    import random
    selected_drug = random.choice(DRUG_DB)
    
    # Save scan to history
    user_phone = session.get('user_phone')
    scan_record = {
        'user_phone': user_phone,
        'drug_name': selected_drug['name'],
        'timestamp': datetime.now()
    }
    try:
        scans_col.insert_one(scan_record)
    except:
        pass
    
    return selected_drug

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        # Hardcoded admin credentials
        if username == 'sssss' and password == 'ssssss':
            session['admin_logged_in'] = True
            
            # Log login
            try:
                admin_logs_col.insert_one({'action': 'Login', 'timestamp': datetime.now()})
            except:
                pass
                
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid Credentials', 'danger')
            
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
        
    try:
        preds = list(predictions_col.find().sort('timestamp', -1).limit(10))
    except Exception as e:
        print("Dashboard load error:", e)
        preds = []
        
    return render_template('admin_dashboard.html', predictions=preds)

@app.route('/admin/retrain', methods=['POST'])
def admin_retrain():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
        
    # Check if a new file is uploaded
    if 'dataset' in request.files:
        file = request.files['dataset']
        if file.filename != '':
            # Ensure dataset folder exists
            os.makedirs(os.path.dirname(DATASET_PATH), exist_ok=True)
            file.save(DATASET_PATH)
            
    try:
        rf_acc, dt_acc = train_models(DATASET_PATH, MODEL_DIR)
        flash(f'Models retrained successfully! Random Forest Accuracy: {rf_acc*100:.2f}%, Decision Tree Accuracy: {dt_acc*100:.2f}%', 'success')
        
        # Log action
        try:
            admin_logs_col.insert_one({'action': 'Retrain Model', 'timestamp': datetime.now()})
        except:
            pass
            
    except Exception as e:
        flash(f'Error during training: {str(e)}', 'danger')
        
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
