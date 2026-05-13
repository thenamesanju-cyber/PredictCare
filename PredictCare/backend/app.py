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
    def find_one(self, query, **kwargs):
        data = self.data
        if "sort" in kwargs:
            field, direction = kwargs["sort"][0]
            data = sorted(self.data, key=lambda x: x.get(field, datetime.min), reverse=(direction == -1))
        for item in data:
            if all(item.get(k) == v for k, v in query.items()): return item
        return None
    def find(self, query=None):
        if query is None: return self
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
    def insert_one(self, document):
        if "_id" not in document:
            import uuid
            document["_id"] = str(uuid.uuid4())
        self.data.append(document)
    def sort(self, field, direction=-1):
        self.data.sort(key=lambda x: x.get(field, datetime.now()) if x.get(field) else datetime.min, reverse=(direction == -1))
        return self
    def limit(self, n): return MemoryCollection(self.data[:n])
    def count_documents(self, query):
        if not query: return len(self.data)
        return len([item for item in self.data if all(item.get(k) == v for k, v in query.items())])
    def delete_one(self, query):
        item = self.find_one(query)
        if item: self.data.remove(item)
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
    feedback_col = db['feedback']
    vitals_col = db['vitals']
    reminders_col = db['reminders']
    doctors_col = db['doctors']
    appointments_col = db['appointments']
    print("Connected to MongoDB successfully.")
except Exception as e:
    print("Using Memory Fallback (MongoDB Connectivity Error):", e)
    users_col = MemoryCollection()
    predictions_col = MemoryCollection()
    admin_logs_col = MemoryCollection()
    favorites_col = MemoryCollection()
    recent_views_col = MemoryCollection()
    scans_col = MemoryCollection()
    feedback_col = MemoryCollection()
    vitals_col = MemoryCollection()
    reminders_col = MemoryCollection()
    doctors_col = MemoryCollection()
    appointments_col = MemoryCollection()

def seed_doctors():
    if doctors_col.count_documents({}) == 0:
        sample_doctors = [
            {
                "name": "Dr. Sarah Johnson",
                "category": "Cardiologist",
                "rating": 4.9,
                "experience": "12 Years",
                "address": "Heart Center, Sector 45, Gurgaon",
                "status": "Online",
                "image": "https://img.freepik.com/free-photo/pleased-young-female-doctor-wearing-medical-coat-with-stethoscope-around-neck-standing-with-folded-arms-isolated-white-wall_231208-1300.jpg",
                "slots": ["10:00 AM", "11:30 AM", "02:00 PM", "04:30 PM"],
                "suggestions": "Maintain a low-sodium diet and monitor your blood pressure daily.",
                "distance": "1.2 km"
            },
            {
                "name": "Dr. Michael Chen",
                "category": "Neurologist",
                "rating": 4.8,
                "experience": "15 Years",
                "address": "Brain & Spine Clinic, DLF Phase 3",
                "status": "Online",
                "image": "https://img.freepik.com/free-photo/doctor-with-stethoscope-hands-pockets_23-2147661250.jpg",
                "slots": ["09:00 AM", "01:00 PM", "03:30 PM"],
                "suggestions": "Ensure at least 7-8 hours of sleep. Monitor for frequent headaches.",
                "distance": "2.5 km"
            },
            {
                "name": "Dr. Emily Williams",
                "category": "Pediatrician",
                "rating": 4.7,
                "experience": "8 Years",
                "address": "Kids Care, Sector 14, Gurgaon",
                "status": "Offline",
                "image": "https://img.freepik.com/free-photo/beautiful-young-female-doctor-looking-camera-office_23-2147822715.jpg",
                "slots": ["11:00 AM", "12:00 PM", "05:00 PM"],
                "suggestions": "Regular vaccinations and balanced diet are crucial for children.",
                "distance": "3.8 km"
            },
            {
                "name": "Dr. Rajesh Gupta",
                "category": "General Physician",
                "rating": 4.6,
                "experience": "20 Years",
                "address": "Family Health Clinic, South City 2",
                "status": "Online",
                "image": "https://img.freepik.com/free-photo/doctor-offering-medical-advice_23-2149334467.jpg",
                "slots": ["08:30 AM", "12:30 PM", "06:00 PM"],
                "suggestions": "Stay hydrated and maintain a regular exercise routine.",
                "distance": "0.5 km"
            },
            {
                "name": "Dr. Anita Desai",
                "category": "Orthopedic",
                "rating": 4.9,
                "experience": "10 Years",
                "address": "Bone & Joint Center, MG Road",
                "status": "Online",
                "image": "https://img.freepik.com/free-photo/friendly-female-doctor-white-coat-smiling-giving-advice_23-2149334444.jpg",
                "slots": ["10:30 AM", "02:30 PM", "04:00 PM"],
                "suggestions": "Maintain good posture and take Vitamin D supplements if needed.",
                "distance": "4.1 km"
            }
        ]
        for doc in sample_doctors:
            doctors_col.insert_one(doc)
        print("Doctors seeded successfully.")

seed_doctors()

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
        try:
            with open(os.path.join(MODEL_DIR, 'disease_symptoms.pkl'), 'rb') as f:
                d_symptoms = pickle.load(f)
        except:
            d_symptoms = {}
        return rf_model, dt_model, symptoms, advices, medicines, d_symptoms
    except Exception as e:
        print("Models not found or failed to load.", e)
        return None, None, [], {}, {}, {}

rf_model, dt_model, symptoms_list, advices_dict, medicines_dict, disease_symptoms_map = load_models()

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

@app.route('/medicine')
def medicine():
    return render_template('medicine.html')

@app.route('/health-monitor')
def health_monitor():
    if not session.get('user_logged_in'): return redirect(url_for('login'))
    return render_template('vitals.html')

@app.route('/reminders')
def reminders():
    if not session.get('user_logged_in'): return redirect(url_for('login'))
    return render_template('reminders.html')

# ─── Medicine Knowledge Base ──────────────────────────────────────────────────
MEDICINE_DB = [
    {
        "name": "Paracetamol",
        "aliases": ["acetaminophen", "calpol", "tylenol", "dolo", "crocin", "panadol", "p500"],
        "category": "Analgesic / Antipyretic (Pain & Fever Relief)",
        "uses": "Treats mild to moderate pain (headache, toothache, backache, period pain) and reduces fever.",
        "why": "Taken to relieve pain quickly and safely, and to bring down high body temperature during fever or infections.",
        "how": "It works in the brain by blocking pain signals and reducing the chemicals that cause fever. It does NOT reduce swelling or inflammation.",
        "side_effects": "Usually very safe. Rare side effects include nausea, stomach upset, or skin rash. Overdose can damage the liver — never take more than the recommended amount.",
        "precautions": "Avoid alcohol while taking this. Do not take more than 4g per day. People with liver disease should use with caution. Check other medicines for hidden paracetamol."
    },
    {
        "name": "Ibuprofen",
        "aliases": ["brufen", "advil", "motrin", "nurofen", "combiflam"],
        "category": "NSAID (Non-Steroidal Anti-Inflammatory Drug)",
        "uses": "Treats pain, fever, swelling, and inflammation. Used for headaches, muscle pain, arthritis, dental pain, and menstrual cramps.",
        "why": "Taken when you have pain WITH swelling or inflammation — like sprains, joint pain, or a sore throat with swelling.",
        "how": "Blocks chemicals called prostaglandins that cause pain, fever, and swelling in the body.",
        "side_effects": "Stomach upset, heartburn, nausea, dizziness. Long-term use can cause stomach ulcers or kidney problems.",
        "precautions": "Always take with food. Avoid if you have stomach ulcers, kidney disease, or heart problems. Avoid in last 3 months of pregnancy."
    },
    {
        "name": "Amoxicillin",
        "aliases": ["amoxil", "trimox", "wymox", "mox", "novamox"],
        "category": "Antibiotic (Penicillin Type)",
        "uses": "Treats bacterial infections like throat infection (strep), ear infection, chest infection (pneumonia), and urinary tract infections (UTI).",
        "why": "Taken to kill bacteria and clear up infections. It does NOT work for viral infections like common cold or flu.",
        "how": "It destroys the protective wall of bacteria, causing them to break apart and die.",
        "side_effects": "Diarrhea, nausea, vomiting, skin rash, or allergic reaction. Serious allergy (anaphylaxis) is rare but possible.",
        "precautions": "Always complete the full course even if you feel better. Tell your doctor if you are allergic to penicillin. Avoid if you have kidney disease without dose adjustment."
    },
    {
        "name": "Metformin",
        "aliases": ["glucophage", "glycomet", "fortamet", "riomet"],
        "category": "Antidiabetic (Biguanide)",
        "uses": "Controls high blood sugar in people with Type 2 Diabetes. Sometimes used for PCOS (polycystic ovary syndrome).",
        "why": "Taken to keep blood sugar levels in a healthy range, which prevents damage to kidneys, eyes, and heart caused by diabetes.",
        "how": "Tells the liver to produce less glucose and helps the body use insulin more efficiently. Also slows sugar absorption from food.",
        "side_effects": "Nausea, diarrhea, stomach upset, metallic taste in the mouth (usually goes away after a few weeks). Rare but serious: lactic acidosis.",
        "precautions": "Take with food to reduce stomach side effects. Avoid alcohol. Monitor kidney function regularly. Stop before major surgery or scans with contrast dye."
    },
    {
        "name": "Atorvastatin",
        "aliases": ["lipitor", "torvast", "atorlip", "storvas"],
        "category": "Statin (Cholesterol-Lowering Medicine)",
        "uses": "Lowers bad cholesterol (LDL) and triglycerides in the blood. Reduces the risk of heart attack and stroke.",
        "why": "Taken to protect the heart and blood vessels by keeping cholesterol at safe levels.",
        "how": "Blocks an enzyme in the liver called HMG-CoA reductase that makes cholesterol. This forces the liver to absorb more LDL from the blood.",
        "side_effects": "Muscle pain or weakness, headache, joint pain, digestive upset. Rare: liver damage or severe muscle breakdown (rhabdomyolysis).",
        "precautions": "Avoid grapefruit juice — it can increase drug levels dangerously. Tell doctor about any unexplained muscle pain. Check liver and muscle enzymes regularly."
    },
    {
        "name": "Omeprazole",
        "aliases": ["prilosec", "losec", "omez", "zegerid", "pantoprazole"],
        "category": "Proton Pump Inhibitor (PPI / Acid Reducer)",
        "uses": "Treats heartburn, acid reflux (GERD), stomach ulcers, and excess stomach acid production.",
        "why": "Taken to reduce the acid that causes burning pain in the chest or stomach. Provides quick relief from acidity.",
        "how": "Blocks tiny pumps in the stomach wall (proton pumps) that produce acid. This significantly reduces acid levels in the stomach.",
        "side_effects": "Headache, nausea, diarrhea, stomach pain. Long-term use may lower Vitamin B12 and magnesium levels.",
        "precautions": "Take 30 minutes before a meal for best effect. Avoid long-term use without a doctor's supervision. Long-term use linked to bone density loss and kidney disease."
    },
    {
        "name": "Cetirizine",
        "aliases": ["zyrtec", "alerid", "cetzine", "reactine"],
        "category": "Antihistamine (Allergy Medicine)",
        "uses": "Treats allergies like hay fever (runny nose, sneezing, itchy eyes) and skin hives/rashes.",
        "why": "Taken to stop the body's allergic reaction and relieve itching, sneezing, and watery eyes.",
        "how": "Blocks histamine — the chemical your body releases during an allergic reaction. Less histamine = less allergy symptoms.",
        "side_effects": "Drowsiness (especially at high doses), dry mouth, headache, sore throat. Generally less drowsy than older antihistamines.",
        "precautions": "May cause drowsiness — do not drive after taking. Avoid alcohol. Take at bedtime if drowsiness is a concern. Adjust dose for kidney disease."
    },
    {
        "name": "Aspirin",
        "aliases": ["ecosprin", "disprin", "bayer aspirin", "acetylsalicylic acid"],
        "category": "Antiplatelet / NSAID (Pain & Blood Thinner)",
        "uses": "Reduces pain, fever, and inflammation. Low-dose aspirin is used daily to prevent heart attacks and strokes in high-risk patients.",
        "why": "Taken for pain relief or, more commonly in low doses, to thin the blood and prevent dangerous blood clots in the heart or brain.",
        "how": "Blocks prostaglandins (for pain/fever relief) and irreversibly stops platelets from clumping together to form clots.",
        "side_effects": "Stomach irritation, increased bleeding risk, nausea. High doses can cause ringing in the ears or stomach ulcers.",
        "precautions": "Do NOT give to children under 16 (risk of Reye's syndrome). Avoid if you have stomach ulcers, bleeding disorders, or asthma. Increases risk of bleeding — tell surgeon before any operation."
    },
    {
        "name": "Lisinopril",
        "aliases": ["zestril", "prinivil", "listril"],
        "category": "ACE Inhibitor (Blood Pressure Medicine)",
        "uses": "Treats high blood pressure (hypertension), heart failure, and protects kidneys in diabetic patients.",
        "why": "Taken to control blood pressure, reduce strain on the heart, and protect organs from damage caused by high blood pressure.",
        "how": "Blocks ACE (Angiotensin Converting Enzyme), which causes blood vessels to narrow. Blocking it relaxes and widens blood vessels, lowering blood pressure.",
        "side_effects": "Dry persistent cough (very common), dizziness, fatigue, headache. Rare but serious: angioedema (swelling of face/throat).",
        "precautions": "Do not use in pregnancy. Monitor potassium levels — avoid excess potassium in diet. Stop immediately if facial swelling occurs."
    },
    {
        "name": "Azithromycin",
        "aliases": ["zithromax", "zithrocin", "azithral", "z-pack"],
        "category": "Antibiotic (Macrolide)",
        "uses": "Treats respiratory infections (chest infection, sinusitis), skin infections, ear infections, and STIs like chlamydia.",
        "why": "A short-course (3–5 day) antibiotic that is effective and convenient for treating many common bacterial infections.",
        "how": "Stops bacteria from making proteins they need to grow and reproduce, eventually killing them.",
        "side_effects": "Nausea, diarrhea, stomach cramps, vomiting. Can rarely cause heart rhythm problems (QT prolongation).",
        "precautions": "Tell your doctor if you have heart problems or are on other medicines. Complete the full course. Take on an empty stomach for better absorption."
    },
    {
        "name": "Dextromethorphan",
        "aliases": ["benylin", "delsym", "robitussin", "cough syrup"],
        "category": "Cough Suppressant (Antitussive)",
        "uses": "Suppresses dry, irritating cough caused by colds, flu, or mild throat irritation.",
        "why": "Taken when a dry cough is persistent and tiring, especially at night, and you need relief to rest.",
        "how": "Acts on the cough centre in the brain to reduce the urge to cough.",
        "side_effects": "Dizziness, drowsiness, nausea. High doses can cause hallucinations (abuse risk).",
        "precautions": "Do not take with MAO inhibitors (antidepressants). Not for productive (wet) cough — coughing up mucus needs expectorants instead."
    },
    {
        "name": "Salbutamol",
        "aliases": ["albuterol", "ventolin", "asthalin", "proventil"],
        "category": "Bronchodilator (Asthma / COPD Rescue Inhaler)",
        "uses": "Treats and prevents bronchospasm (airway tightening) in asthma and COPD. Used as a quick-relief inhaler.",
        "why": "Taken when you feel short of breath, chest tightening, or wheezing — provides fast relief (within minutes).",
        "how": "Relaxes the muscles around the airways, making them wider so air can flow freely into and out of the lungs.",
        "side_effects": "Tremor (shaking hands), fast heartbeat, headache, dizziness, muscle cramps.",
        "precautions": "Do not overuse — if you need it more than twice a week, see your doctor. Not a replacement for controller inhalers (steroids) in chronic asthma."
    },
    {
        "name": "Prednisolone",
        "aliases": ["prednisone", "wysolone", "omnacortil"],
        "category": "Corticosteroid (Steroid Anti-Inflammatory)",
        "uses": "Treats severe asthma, allergic reactions, autoimmune diseases, arthritis, and inflammatory conditions.",
        "why": "Taken when the immune system is overreacting or causing damage — it suppresses the immune response and reduces severe inflammation.",
        "how": "Mimics cortisol (a natural hormone) to suppress the immune system and block chemicals that cause inflammation.",
        "side_effects": "Weight gain, increased blood sugar, sleep disturbance, mood changes, weakened immunity, bone thinning (with long-term use).",
        "precautions": "Never stop suddenly after long-term use — taper off gradually under doctor supervision. Avoid in active infections without antibiotic cover."
    },
    {
        "name": "Loperamide",
        "aliases": ["imodium", "eldoper", "lomotil"],
        "category": "Antidiarrheal",
        "uses": "Stops diarrhea by slowing down gut movement. Used for acute or traveller's diarrhea.",
        "why": "Taken when diarrhea is causing discomfort or dehydration and needs to be controlled quickly.",
        "how": "Acts on the gut's opioid receptors to slow intestinal movement, allowing the body to absorb more water from stool.",
        "side_effects": "Constipation, bloating, stomach cramps, dizziness.",
        "precautions": "Do NOT use if there is blood in stool or high fever — it could worsen bacterial diarrhea. Stay hydrated. Not for long-term use."
    },
    {
        "name": "Vitamin D",
        "aliases": ["cholecalciferol", "calciferol", "d3", "d-rise", "sunvit"],
        "category": "Vitamin / Nutritional Supplement",
        "uses": "Treats and prevents Vitamin D deficiency. Supports bone health, immune function, and muscle strength.",
        "why": "Taken when blood tests show low Vitamin D levels, which can cause bone weakness, fatigue, and poor immunity — especially common in people with limited sun exposure.",
        "how": "After absorption, it converts in the liver and kidney to its active form (calcitriol), which helps absorb calcium from food for strong bones and teeth.",
        "side_effects": "Generally very safe. Too much (overdose) can cause nausea, weakness, high calcium levels, and kidney damage.",
        "precautions": "Do not take very high doses without doctor advice. Take with a fatty meal for best absorption. Monitor calcium and D levels with regular blood tests."
    },
    {
        "name": "Pantoprazole",
        "aliases": ["protonix", "pan", "pantocid", "controloc"],
        "category": "Proton Pump Inhibitor (PPI / Acid Reducer)",
        "uses": "Treats acid reflux, GERD, stomach and duodenal ulcers, and Zollinger-Ellison syndrome.",
        "why": "Taken to reduce excess stomach acid, preventing heartburn, ulcers, and damage to the food pipe (esophagus).",
        "how": "Irreversibly blocks proton pumps in the stomach lining that are responsible for producing acid.",
        "side_effects": "Headache, diarrhea, nausea, flatulence. Long-term: low magnesium, low B12, increased fracture risk.",
        "precautions": "Take before breakfast. Avoid long-term use without monitoring. Tell your doctor if you have liver problems."
    },
    {
        "name": "Diclofenac",
        "aliases": ["voltaren", "voveran", "cataflam", "dicloran"],
        "category": "NSAID (Anti-Inflammatory / Pain Reliever)",
        "uses": "Treats arthritis, muscle pain, joint stiffness, menstrual cramps, dental pain, and sports injuries.",
        "why": "Taken for strong pain and inflammation relief, especially for joint and muscle conditions where ibuprofen may not be enough.",
        "how": "Blocks COX enzymes (COX-1 and COX-2) that produce prostaglandins — the chemicals that cause pain, fever, and swelling.",
        "side_effects": "Stomach irritation, nausea, headache, increased blood pressure, water retention. Risk of stomach ulcers and GI bleeding.",
        "precautions": "Always take with food. Avoid if you have heart disease, kidney problems, or stomach ulcers. Avoid long-term use without doctor supervision."
    },
    {
        "name": "Ranitidine",
        "aliases": ["zantac", "aciloc", "histac", "rantac"],
        "category": "H2 Blocker (Acid Reducer)",
        "uses": "Reduces stomach acid to treat heartburn, ulcers, and acid reflux. Now largely replaced by PPIs.",
        "why": "Taken to relieve heartburn and acid-related discomfort, especially before meals or at bedtime.",
        "how": "Blocks H2 receptors in the stomach lining that signal acid production, resulting in less acid.",
        "side_effects": "Headache, constipation, diarrhea, dizziness.",
        "precautions": "Previously recalled by FDA (2020) due to NDMA contamination concerns. Many prefer pantoprazole/omeprazole now. Consult your doctor."
    },
    {
        "name": "Montelukast",
        "aliases": ["singulair", "montair", "mntk"],
        "category": "Leukotriene Receptor Antagonist (Asthma / Allergy)",
        "uses": "Prevents asthma attacks and treats seasonal allergies (hay fever). Used preventively — not as a rescue inhaler.",
        "why": "Taken daily to keep airways open and prevent allergic reactions — especially helpful when antihistamines alone are not enough.",
        "how": "Blocks leukotriene chemicals (released during allergic reactions) that cause airway swelling, mucus production, and bronchoconstriction.",
        "side_effects": "Headache, stomach pain, tiredness. Important: can cause mood changes, depression, or suicidal thoughts in some people.",
        "precautions": "Monitor mood and mental health. Tell your doctor immediately if you notice behavioral changes. Do not use as a rescue medicine for sudden asthma attacks."
    },
    {
        "name": "Amlodipine",
        "aliases": ["norvasc", "stamlo", "amlip"],
        "category": "Calcium Channel Blocker (Blood Pressure / Angina)",
        "uses": "Treats high blood pressure and chest pain (angina). Reduces risk of heart attack and stroke.",
        "why": "Taken to relax and widen blood vessels so the heart doesn't have to work as hard to pump blood.",
        "how": "Blocks calcium from entering the muscle cells of the heart and blood vessel walls, causing them to relax and widen.",
        "side_effects": "Ankle or foot swelling (very common), flushing, headache, dizziness, palpitations.",
        "precautions": "Do not stop suddenly. Stand up slowly to avoid dizziness. Grapefruit juice can increase drug levels — avoid it."
    },
]

def find_medicine(query):
    """Search MEDICINE_DB by name or alias (case-insensitive, partial match)."""
    q = query.lower().strip()
    # Exact or starts-with match first
    for med in MEDICINE_DB:
        if med['name'].lower() == q:
            return med
        for alias in med['aliases']:
            if alias == q:
                return med
    # Partial / contains match
    for med in MEDICINE_DB:
        if q in med['name'].lower():
            return med
        for alias in med['aliases']:
            if q in alias or alias in q:
                return med
    return None

@app.route('/api/medicine-info', methods=['POST'])
def medicine_info():
    data = request.json or {}
    query = data.get('name', '').strip()
    if not query:
        return {"found": False, "message": "Please enter a medicine name."}, 400

    med = find_medicine(query)
    if med:
        return {
            "found": True,
            "name": med['name'],
            "category": med['category'],
            "uses": med['uses'],
            "why": med['why'],
            "how": med['how'],
            "side_effects": med['side_effects'],
            "precautions": med['precautions'],
        }
    else:
        return {
            "found": False,
            "message": f"Sorry, I don't have information about '{query}'. Please check the spelling or try another medicine name."
        }

# ─── Severity / Duration helpers ─────────────────────────────────────────────
SEVERITY_WEIGHTS = {'low': 0.6, 'medium': 1.0, 'high': 1.5}

def duration_multiplier(days_str):
    """Convert duration day-string to a 0.8–1.2 weight."""
    try:
        d = int(days_str)
    except (TypeError, ValueError):
        d = 2
    # Cap at 30 days, normalise to [0.8, 1.2]
    d = max(1, min(d, 30))
    return round(0.8 + (d / 30) * 0.4, 3)


@app.route('/predict', methods=['GET', 'POST'])
def predict():
    global rf_model, dt_model, symptoms_list, advices_dict, medicines_dict, disease_symptoms_map

    if not session.get('user_logged_in'):
        flash('Please login or register to use the prediction feature.', 'warning')
        return redirect(url_for('login'))

    res = load_models()
    if res[0]:
        rf_model, dt_model, symptoms_list, advices_dict, medicines_dict, disease_symptoms_map = res

    if not symptoms_list:
        flash('Models are not trained yet. Please ask the admin to train the model.', 'warning')
        return redirect(url_for('home'))

    if request.method == 'POST':
        selected_symptoms = request.form.getlist('symptoms')

        if not selected_symptoms:
            flash('Please select at least one symptom.', 'warning')
            return redirect(url_for('predict'))

        # ── Collect severity + duration per symptom ──────────────────────────
        symptom_meta = {}  # { symptom: {severity, duration_days, sev_weight, dur_mult} }
        for s in selected_symptoms:
            sev   = request.form.get(f'severity_{s}', 'medium')
            dur   = request.form.get(f'duration_{s}', '2')
            sev_w = SEVERITY_WEIGHTS.get(sev, 1.0)
            dur_m = duration_multiplier(dur)
            symptom_meta[s] = {
                'severity':       sev,
                'duration_days':  int(dur) if dur.isdigit() else 2,
                'sev_weight':     sev_w,
                'dur_multiplier': dur_m,
            }

        # ── Build binary input vector (standard 0/1 for RF) ───────────────────
        input_data = [0] * len(symptoms_list)
        for s in selected_symptoms:
            if s in symptoms_list:
                input_data[symptoms_list.index(s)] = 1

        if not rf_model:
            flash('Prediction model is not available. Please contact admin.', 'danger')
            return redirect(url_for('home'))

        input_df       = pd.DataFrame([input_data], columns=symptoms_list)
        prediction     = rf_model.predict(input_df)[0]
        all_probas     = rf_model.predict_proba(input_df)[0]   # probability per class
        raw_proba      = float(all_probas.max())

        # ── Weighted confidence score ─────────────────────────────────────────
        # Average severity-weight across selected symptoms
        avg_sev_weight = sum(m['sev_weight']     for m in symptom_meta.values()) / len(symptom_meta)
        avg_dur_mult   = sum(m['dur_multiplier'] for m in symptom_meta.values()) / len(symptom_meta)

        # Weighted score: RF probability * severity factor * duration factor
        weighted_raw = raw_proba * avg_sev_weight * avg_dur_mult

        # Normalise: blend 50% raw RF + 50% severity-weighted; cap at 99%
        blended      = (raw_proba * 0.55) + (min(weighted_raw, 1.0) * 0.45)
        confidence   = round(min(blended * 100, 99.0), 1)

        # ── Risk tier label ───────────────────────────────────────────────────
        counts = {'low': 0, 'medium': 0, 'high': 0}
        for m in symptom_meta.values():
            counts[m['severity']] += 1

        if counts['high'] >= 2 or (counts['high'] >= 1 and counts['medium'] >= 2):
            risk_tier = 'High'
        elif counts['medium'] >= 2 or counts['high'] >= 1:
            risk_tier = 'Moderate'
        else:
            risk_tier = 'Low'

        # Maximum duration across all symptoms
        max_duration = max(m['duration_days'] for m in symptom_meta.values())

        # ── Advice / Medicines ────────────────────────────────────────────────
        advice   = advices_dict.get(prediction,   'Consult a doctor for further advice.')   if isinstance(advices_dict,   dict) else 'Consult a doctor for further advice.'
        medicines = medicines_dict.get(prediction, 'Consult a doctor for prescribed medicines.') if isinstance(medicines_dict, dict) else 'Consult a doctor for prescribed medicines.'

        # ── Persist to DB ─────────────────────────────────────────────────────
        user_phone = session.get('user_phone')
        pred_record = {
            'user_phone':        user_phone,
            'symptoms':          selected_symptoms,
            'symptom_meta':      symptom_meta,
            'predicted_disease': prediction,
            'confidence':        confidence,
            'risk_tier':         risk_tier,
            'max_duration_days': max_duration,
            'timestamp':         datetime.now()
        }
        try:
            predictions_col.insert_one(pred_record)
        except Exception as e:
            print('DB Insert Error:', e)

        # ── XAI: Per-symptom feature importance contributions ────────────────
        # feature_importances_ is a global array over all features.
        # We extract importances only for the selected symptoms, then normalise.
        feature_importances = rf_model.feature_importances_

        raw_contributions = {}   # { symptom: raw_importance }
        for s in selected_symptoms:
            if s in symptoms_list:
                idx = symptoms_list.index(s)
                raw_contributions[s] = float(feature_importances[idx])
            else:
                raw_contributions[s] = 0.0

        total_importance = sum(raw_contributions.values()) or 1.0  # avoid div/0

        # Normalised contribution (0-100) — plain RF importance
        symptom_contributions = {
            s: round((v / total_importance) * 100, 1)
            for s, v in raw_contributions.items()
        }

        # Severity-adjusted contribution: weight by the symptom's severity factor
        sev_adjusted_raw = {
            s: raw_contributions[s] * symptom_meta.get(s, {}).get('sev_weight', 1.0)
            for s in selected_symptoms
        }
        sev_total = sum(sev_adjusted_raw.values()) or 1.0
        severity_adjusted_contributions = {
            s: round((v / sev_total) * 100, 1)
            for s, v in sev_adjusted_raw.items()
        }

        # Sort symptoms by severity-adjusted contribution descending
        sorted_contributions = sorted(
            severity_adjusted_contributions.items(),
            key=lambda x: x[1],
            reverse=True
        )

        # Label each symptom as primary / supporting / minor
        xai_labels = {}
        for i, (sym, pct) in enumerate(sorted_contributions):
            if i == 0 or pct >= 30:
                xai_labels[sym] = 'primary'
            elif pct >= 15:
                xai_labels[sym] = 'supporting'
            else:
                xai_labels[sym] = 'minor'

        # ── XAI: Top-3 alternative diagnoses ─────────────────────────────────
        classes = list(rf_model.classes_)
        # Build sorted list of (disease, probability%) excluding the top prediction
        all_disease_probs = sorted(
            [(cls, round(float(p) * 100, 1)) for cls, p in zip(classes, all_probas)],
            key=lambda x: x[1],
            reverse=True
        )
        # Skip the top prediction itself
        alternatives = [
            {'disease': d, 'probability': p}
            for d, p in all_disease_probs
            if d != prediction and p > 0
        ][:3]  # top 3

        # ── Confidence tier label ─────────────────────────────────────────────
        if confidence >= 80:
            confidence_tier = 'Very High'
        elif confidence >= 60:
            confidence_tier = 'High'
        elif confidence >= 40:
            confidence_tier = 'Moderate'
        else:
            confidence_tier = 'Low'

        # Natural-language XAI explanation string
        top_sym = sorted_contributions[0][0] if sorted_contributions else selected_symptoms[0]
        top_pct = sorted_contributions[0][1] if sorted_contributions else 0
        xai_explanation = (
            f"The model identified <strong>{prediction}</strong> because your reported symptoms "
            f"closely match its clinical profile. "
            f"<strong>{top_sym.replace('_', ' ').title()}</strong> was the strongest signal, "
            f"contributing <strong>{top_pct}%</strong> of the decision weight after severity adjustment. "
        )
        if len(sorted_contributions) > 1:
            second_sym = sorted_contributions[1][0]
            second_pct = sorted_contributions[1][1]
            xai_explanation += (
                f"<strong>{second_sym.replace('_', ' ').title()}</strong> added another "
                f"<strong>{second_pct}%</strong>. "
            )
        xai_explanation += (
            f"The Random Forest ensemble evaluated {len(rf_model.estimators_)} decision trees "
            f"and reached a raw model probability of <strong>{round(raw_proba * 100, 1)}%</strong>, "
            f"which was further adjusted by your symptom severity inputs to give the final "
            f"confidence of <strong>{confidence}%</strong>."
        )

        return render_template(
            'result.html',
            disease=prediction,
            confidence=confidence,
            confidence_tier=confidence_tier,
            advice=advice,
            medicines=medicines,
            symptoms=selected_symptoms,
            symptom_meta=symptom_meta,
            risk_tier=risk_tier,
            max_duration=max_duration,
            severity_counts=counts,
            # XAI data
            sorted_contributions=sorted_contributions,
            xai_labels=xai_labels,
            symptom_contributions=symptom_contributions,
            severity_adjusted_contributions=severity_adjusted_contributions,
            alternatives=alternatives,
            xai_explanation=xai_explanation,
            raw_proba=round(raw_proba * 100, 1),
            n_trees=len(rf_model.estimators_),
        )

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

@app.route('/emergency')
def emergency():
    return render_template('emergencies.html')

@app.route('/api/doctors')
def get_doctors():
    category = request.args.get('category', 'All')
    query = {}
    if category != 'All':
        query['category'] = category
    
    docs = list(doctors_col.find(query))
    for doc in docs:
        doc['_id'] = str(doc['_id'])
    return {"doctors": docs}

@app.route('/api/book-appointment', methods=['POST'])
def book_appointment():
    if not session.get('user_logged_in'):
        return {"success": False, "message": "Please login to book an appointment."}, 401
    
    data = request.json or {}
    appointment = {
        "user_phone": session.get('user_phone'),
        "patient_name": data.get('patient_name') or session.get('temp_name', 'Patient'),
        "doctor_name": data.get('doctor_name'),
        "date": data.get('date'),
        "slot": data.get('slot'),
        "problem": data.get('problem', 'Emergency Consultation'),
        "timestamp": datetime.now(),
        "status": "Confirmed"
    }
    try:
        appointments_col.insert_one(appointment)
        return {"success": True, "message": f"Appointment with {data.get('doctor_name')} confirmed!"}
    except Exception as e:
        return {"success": False, "message": str(e)}, 500

@app.route('/appointments')
def view_appointments():
    if not session.get('user_logged_in'):
        return redirect(url_for('login'))
    
    user_phone = session.get('user_phone')
    user_appointments = list(appointments_col.find({"user_phone": user_phone}).sort("timestamp", -1))
    
    for appt in user_appointments:
        appt['_id'] = str(appt['_id'])
        if isinstance(appt.get('timestamp'), datetime):
            appt['timestamp_str'] = appt['timestamp'].strftime("%Y-%m-%d %H:%M")
        else:
            appt['timestamp_str'] = str(appt.get('timestamp'))

    return render_template('appointments.html', appointments=user_appointments)

@app.route('/video-consultation/<doctor_name>')
def video_consultation(doctor_name):
    if not session.get('user_logged_in'):
        return redirect(url_for('login'))
    return render_template('video_call.html', doctor_name=doctor_name)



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
    total_confidence = 0
    
    for p in all_preds:
        d = p.get('predicted_disease', 'Unknown')
        disease_counts[d] = disease_counts.get(d, 0) + 1
        total_confidence += p.get('confidence', 0)
    
    labels = list(disease_counts.keys())
    values = list(disease_counts.values())
    
    avg_conf = round(total_confidence / len(all_preds), 1) if all_preds else 0
    user_count = users_col.count_documents({})
    
    # Mock accuracy data (improvements over time) - keeping for chart visuals
    accuracy_data = [85, 87, 88, 91, 92, 94, 95]
    if all_preds:
        accuracy_data[-1] = int(avg_conf) # Set last point to real avg
    
    return {
        "diseases": {"labels": labels, "values": values},
        "accuracy": {"labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul"], "values": accuracy_data},
        "total_diagnoses": len(all_preds),
        "avg_confidence": avg_conf,
        "active_users": user_count
    }

@app.route('/api/all-reports')
def all_reports():
    is_admin = session.get('admin_logged_in')
    if not session.get('user_logged_in') and not is_admin:
        return {"error": "unauthorized"}, 401
    
    if is_admin:
        # Fetch all predicting history for all users
        cursor = predictions_col.find().sort("timestamp", -1)
    else:
        user_phone = session.get('user_phone')
        # Fetch all prediction history for this specific user
        cursor = predictions_col.find({"user_phone": user_phone}).sort("timestamp", -1)
        
    records = list(cursor) if hasattr(cursor, '__iter__') else []
    
    # Enrich with user info and medicine details
    reports_data = []
    for pred in records:
        phone = pred.get('user_phone', 'Unknown')
        user = users_col.find_one({"phone": phone})
        disease = pred.get('predicted_disease', 'Unknown')
        details = DISEASE_DETAILS.get(disease, {})
        
        reports_data.append({
            "user_name": user.get('name', phone) if user else phone,
            "age": user.get('age', 'N/A') if user else 'N/A',
            "symptoms": ", ".join([s.replace('_', ' ').capitalize() for s in pred.get('symptoms', [])]),
            "predicted_disease": disease,
            "confidence": pred.get('confidence', 'N/A'),
            "suggested_medicines": details.get('medicines', medicines_dict.get(disease, 'Consult a doctor.')),
            "date": pred.get('timestamp').strftime('%B %d, %Y') if pred.get('timestamp') else 'Unknown Date'
        })
        
    if reports_data:
        return {"success": True, "reports": reports_data}
    else:
        return {"success": False, "message": "No diagnosis history found."}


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
    
    data = request.json
    extracted_text = data.get('text', '').lower()
    
    match = None
    confidence = 0
    
    if extracted_text:
        # Fuzzy matching against MEDICINE_DB
        best_score = 0
        for med in MEDICINE_DB:
            # Check primary name
            if med['name'].lower() in extracted_text:
                match = med
                best_score = 100
                break
            # Check aliases
            for alias in med.get('aliases', []):
                if alias.lower() in extracted_text:
                    match = med
                    best_score = 95
                    break
        
        confidence = best_score
        
        if not match:
            # Try splitting words for broader matching
            words = extracted_text.split()
            for word in words:
                if len(word) < 4: continue
                for med in MEDICINE_DB:
                    if word in med['name'].lower() or any(word in a.lower() for a in med.get('aliases', [])):
                        match = med
                        confidence = 80
                        break
                if match: break

    # Fallback to random if no text was captured (for demo)
    if not match:
        import random
        # Create a more structured dummy for unknown scans
        if not extracted_text:
            return {"success": False, "message": "No text detected. Please scan the medicine label clearly."}
            
        return {
            "success": False,
            "message": "Medicine not recognized. Our AI could not find a match for the text on the package.",
            "detected_text": extracted_text
        }
    
    # Save scan to history if needed (optional)
    
    return {
        "success": True,
        "name": match['name'],
        "active_ingredient": match.get('category', 'N/A'),
        "purpose": match['uses'],
        "dosage": match.get('why', 'Consult a pharmacist for dosage.'),
        "how_it_works": match['how'],
        "side_effects": match['side_effects'],
        "precautions": match['precautions'],
        "confidence": confidence
    }
# ─── Health Monitoring & Vitals ────────────────────────────────────────────────
@app.route('/api/health/update', methods=['POST'])
def update_health():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    data = request.json
    user_phone = session.get('user_phone')
    
    # Calculate BMI
    weight = float(data.get('weight', 0))
    height = float(data.get('height', 0)) / 100 # convert cm to meters
    bmi = 0
    bmi_category = "Unknown"
    if height > 0:
        bmi = round(weight / (height * height), 1)
        if bmi < 18.5: bmi_category = "Underweight"
        elif bmi < 25: bmi_category = "Normal"
        elif bmi < 30: bmi_category = "Overweight"
        else: bmi_category = "Obese"
    
    record = {
        "user_phone": user_phone,
        "heart_rate": int(data.get('heart_rate', 0)),
        "bp_sys": int(data.get('bp_sys', 0)),
        "bp_dia": int(data.get('bp_dia', 0)),
        "temp": float(data.get('temp', 0)),
        "spo2": int(data.get('spo2', 0)),
        "glucose": int(data.get('glucose', 0)),
        "weight": weight,
        "height": data.get('height'),
        "bmi": bmi,
        "bmi_category": bmi_category,
        "steps": int(data.get('steps', 0)),
        "sleep": float(data.get('sleep', 0)),
        "timestamp": datetime.now()
    }
    vitals_col.insert_one(record)
    return {"status": "success", "record": { "id": str(record.get("_id")), "bmi": bmi, "category": bmi_category }}

@app.route('/api/health/edit', methods=['POST'])
def edit_health():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    data = request.json
    item_id = data.get('id')
    user_phone = session.get('user_phone')
    
    # Calculate BMI
    weight = float(data.get('weight', 0))
    height = float(data.get('height', 0)) / 100 # convert cm to meters
    bmi = 0
    bmi_category = "Unknown"
    if height > 0:
        bmi = round(weight / (height * height), 1)
        if bmi < 18.5: bmi_category = "Underweight"
        elif bmi < 25: bmi_category = "Normal"
        elif bmi < 30: bmi_category = "Overweight"
        else: bmi_category = "Obese"
    
    update_data = {
        "heart_rate": int(data.get('heart_rate', 0)),
        "bp_sys": int(data.get('bp_sys', 0)),
        "bp_dia": int(data.get('bp_dia', 0)),
        "temp": float(data.get('temp', 0)),
        "spo2": int(data.get('spo2', 0)),
        "glucose": int(data.get('glucose', 0)),
        "weight": weight,
        "height": data.get('height'),
        "bmi": bmi,
        "bmi_category": bmi_category,
        "steps": int(data.get('steps', 0)),
        "sleep": float(data.get('sleep', 0)),
        "last_updated": datetime.now()
    }
    
    try:
        if hasattr(vitals_col, 'data'):
            vitals_col.update_one({"_id": item_id, "user_phone": user_phone}, {"$set": update_data})
        else:
            from bson.objectid import ObjectId
            vitals_col.update_one({"_id": ObjectId(item_id), "user_phone": user_phone}, {"$set": update_data})
    except Exception as e:
        print("Edit Error:", e)
        vitals_col.update_one({"_id": item_id, "user_phone": user_phone}, {"$set": update_data})
        
    return {"status": "success"}

@app.route('/api/health/history')
def health_history():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    user_phone = session.get('user_phone')
    
    # Group results for charts (Last 10 records)
    history = list(vitals_col.find({"user_phone": user_phone}))
    history.sort(key=lambda x: x.get('timestamp', datetime.min), reverse=True)
    
    # JSON friendly conversion
    results = []
    for h in history[:10]:
        results.append({
            "heart_rate": h.get("heart_rate"),
            "bp": f"{h.get('bp_sys')}/{h.get('bp_dia')}",
            "bp_sys": h.get("bp_sys"),
            "temp": h.get("temp"),
            "spo2": h.get("spo2"),
            "glucose": h.get("glucose"),
            "weight": h.get("weight"),
            "bmi": h.get("bmi"),
            "steps": h.get("steps"),
            "sleep": h.get("sleep"),
            "id": str(h.get("_id")),
            "date": h.get("timestamp").strftime("%d %b") if h.get("timestamp") else "N/A"
        })
    return {"history": results[::-1]}


# ─── Medicine Reminders ───────────────────────────────────────────────────────
@app.route('/api/reminders/add', methods=['POST'])
def add_reminder():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    data = request.json
    user_phone = session.get('user_phone')
    
    reminder = {
        "user_phone": user_phone,
        "medicine": data.get('name'),
        "time": data.get('time'),
        "frequency": data.get('frequency'),
        "status": "Active",
        "created_at": datetime.now()
    }
    reminders_col.insert_one(reminder)
    return {"status": "success"}

@app.route('/api/reminders/edit', methods=['POST'])
def edit_reminder():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    data = request.json
    rem_id = data.get('id')
    user_phone = session.get('user_phone')
    
    update_data = {
        "medicine": data.get('name'),
        "time": data.get('time'),
        "frequency": data.get('frequency'),
        "last_updated": datetime.now()
    }
    
    try:
        if hasattr(reminders_col, 'data'):
            reminders_col.update_one({"_id": rem_id, "user_phone": user_phone}, {"$set": update_data})
        else:
            from bson.objectid import ObjectId
            reminders_col.update_one({"_id": ObjectId(rem_id), "user_phone": user_phone}, {"$set": update_data})
    except Exception as e:
        print("Edit Reminder Error:", e)
        reminders_col.update_one({"_id": rem_id, "user_phone": user_phone}, {"$set": update_data})
        
    return {"status": "success"}

@app.route('/api/reminders/list')
def list_reminders():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    user_phone = session.get('user_phone')
    rems = list(reminders_col.find({"user_phone": user_phone}))
    
    results = []
    for r in rems:
        results.append({
            "id": str(r.get("_id")),
            "name": r.get("medicine"),
            "time": r.get("time"),
            "frequency": r.get("frequency"),
            "status": r.get("status", "Active")
        })
    return {"reminders": results}

@app.route('/api/reminders/delete', methods=['POST'])
def delete_reminder():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    rem_id = request.json.get('id')
    user_phone = session.get('user_phone')
    
    if not rem_id:
        return {"error": "Missing ID"}, 400
        
    query = {"_id": rem_id, "user_phone": user_phone}
    
    try:
        if hasattr(reminders_col, 'data'):
            reminders_col.delete_one(query)
        else:
            from bson.objectid import ObjectId
            try:
                # Try with ObjectId first (normal case)
                reminders_col.delete_one({"_id": ObjectId(rem_id), "user_phone": user_phone})
            except:
                # Fallback to string ID
                reminders_col.delete_one(query)
    except Exception as e:
        print("Final Delete Error:", e)
        
    return {"status": "success"}

@app.route('/api/history/delete', methods=['POST'])
def delete_history():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    item_id = request.json.get('id')
    user_phone = session.get('user_phone')
    
    try:
        if hasattr(predictions_col, 'data'):
            predictions_col.delete_one({"_id": item_id, "user_phone": user_phone})
        else:
            from bson.objectid import ObjectId
            predictions_col.delete_one({"_id": ObjectId(item_id), "user_phone": user_phone})
    except Exception as e:
        print("Delete Error:", e)
        predictions_col.delete_one({"_id": item_id, "user_phone": user_phone})
        
    return {"status": "success"}

@app.route('/api/vitals/delete', methods=['POST'])
def delete_vitals():
    if not session.get('user_logged_in'): return {"error": "Unauthorized"}, 401
    item_id = request.json.get('id')
    user_phone = session.get('user_phone')
    
    try:
        if hasattr(vitals_col, 'data'):
            vitals_col.delete_one({"_id": item_id, "user_phone": user_phone})
        else:
            from bson.objectid import ObjectId
            # Vitals might use ObjectId or something else
            vitals_col.delete_one({"_id": ObjectId(item_id), "user_phone": user_phone})
    except Exception as e:
        print("Delete Error:", e)
        vitals_col.delete_one({"_id": item_id, "user_phone": user_phone})
        
    return {"status": "success"}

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
        # Fetch predictions
        preds = list(predictions_col.find().sort('timestamp', -1).limit(20))
        
        # Fetch all users for a quick mapping and for the user list
        users = list(users_col.find().sort('last_login', -1))
        user_map = {u['phone']: u.get('name', 'N/A') for u in users}
        
        # Enrich predictions with user names
        for p in preds:
            p['user_name'] = user_map.get(p.get('user_phone'), 'Unknown')
            
    except Exception as e:
        print("Dashboard load error:", e)
        preds = []
        users = []
        
    return render_template('admin_dashboard.html', predictions=preds, users=users, feedbacks=list(feedback_col.find().sort('created_at', -1)))

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if not session.get('user_logged_in'):
        flash('Please login to view or submit feedback.', 'warning')
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        rating = request.form.get('rating')
        message = request.form.get('message', '').strip()
        user_phone = session.get('user_phone')
        
        # Fetch user name
        user = users_col.find_one({"phone": user_phone})
        user_name = user.get('name', 'Anonymous User') if user else 'Anonymous User'

        if not rating or not message:
            flash('Both rating and message are required.', 'danger')
        else:
            try:
                feedback_col.insert_one({
                    'user_id': user_phone,
                    'username': user_name,
                    'rating': int(rating),
                    'message': message,
                    'created_at': datetime.now()
                })
                flash('Your review has been submitted successfully!', 'success')
            except Exception as e:
                flash(f'Error submitting feedback: {str(e)}', 'danger')
            return redirect(url_for('feedback'))

    feedbacks = list(feedback_col.find().sort('created_at', -1))
    return render_template('feedback.html', feedbacks=feedbacks)

@app.route('/admin/feedback/delete/<feedback_id>')
def delete_feedback(feedback_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    try:
        from bson.objectid import ObjectId
        # Check if feedback_id is valid ObjectId for real Mongo
        if hasattr(feedback_col, 'data'): # Memory fallback
             feedback_col.delete_one({'_id': feedback_id})
        else:
             feedback_col.delete_one({'_id': ObjectId(feedback_id)})
             
        flash('Feedback deleted successfully.', 'info')
    except Exception as e:
        # If not using Mongo or ID is not ObjectId, try direct string match (for memory fallback)
        try:
            feedback_col.delete_one({'_id': feedback_id})
            flash('Feedback deleted successfully.', 'info')
        except:
            flash('Error deleting feedback.', 'danger')
            
    return redirect(url_for('admin_dashboard'))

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

# ─── AI Medical Assistant Core Logic ──────────────────────────────────────────

DISEASE_DETAILS = {
    "Viral fever": {
        "prediction": "This could be a viral infection. If untreated, symptoms may worsen and cause dehydration or weakness.",
        "seriousness": "Moderate",
        "medicines": "Paracetamol, Crocin, Dolo 650 (commonly prescribed for fever and pain).",
        "home_remedies": "Drink plenty of water, take rest, and use warm fluids like soup or herbal tea.",
        "prevention": [
            "Maintain good hygiene",
            "Eat healthy food",
            "Stay hydrated",
            "Avoid contact with infected people",
            "Get proper sleep"
        ],
        "when_doctor": "If fever lasts more than 3 days, temperature is very high, or severe symptoms appear."
    },
    "Common cold": {
        "prediction": "Commonly caused by rhinoviruses. If untreated, it can lead to secondary infections like sinusitis or ear infections.",
        "seriousness": "Low",
        "medicines": "Antihistamines (Cetirizine), Decongestants (Phenylephrine), or Vitamin C supplements.",
        "home_remedies": "Steam inhalation, gargling with salt water, and drinking honey-ginger tea.",
        "prevention": [
            "Wash your hands frequently",
            "Avoid touching your face",
            "Maintain social distance from sick people",
            "Keep your surroundings clean",
            "Boost your immunity with vitamins"
        ],
        "when_doctor": "Seek help if you have breathing difficulty, severe throat pain, or symptoms lasting over 10 days."
    },
    "Tension headache": {
        "prediction": "Often caused by stress, posture, or dehydration. If chronic, it can lead to sleep disorders or increased stress.",
        "seriousness": "Low",
        "medicines": "Ibuprofen, Aspirin, or Paracetamol.",
        "home_remedies": "Rest in a dark, quiet room, use a cold compress on your forehead, and stay hydrated.",
        "prevention": [
            "Manage stress level",
            "Maintain good posture",
            "Get regular sleep",
            "Limit caffeine and alcohol",
            "Do neck stretches daily"
        ],
        "when_doctor": "If the headache is sudden and severe (worst headache of your life) or accompanied by confusion or fever."
    },
    "Gastritis": {
        "prediction": "Inflammation of the stomach lining. Untreated, it can lead to stomach ulcers or bleeding.",
        "seriousness": "Moderate",
        "medicines": "Antacids (Digene), Proton Pump Inhibitors (Omeprazole, Pantoprazole).",
        "home_remedies": "Eat smaller, frequent meals, avoid spicy/acidic food, and drink coconut water.",
        "prevention": [
            "Avoid spicy and oily foods",
            "Limit alcohol and smoking",
            "Don't skip meals",
            "Manage stress",
            "Wash hands before eating"
        ],
        "when_doctor": "If you experience severe abdominal pain, persistent vomiting, or dark stools."
    },
    "Diabetes": {
        "prediction": "High blood sugar levels. If untreated, it can cause heart disease, kidney failure, and nerve damage.",
        "seriousness": "High",
        "medicines": "Metformin, Insulin (if prescribed), Gliclazide (as per doctor's specific advice).",
        "home_remedies": "Monitor blood sugar levels regularly, eat high-fiber foods, and stay active.",
        "prevention": [
            "Maintain a healthy weight",
            "Exercise regularly",
            "Reduce sugar and refined carb intake",
            "Quit smoking",
            "Drink plenty of water"
        ],
        "when_doctor": "If you have unexplained weight loss, extreme thirst, or blurred vision."
    },
    "Hypertension": {
        "prediction": "High blood pressure. If untreated, it significantly increases the risk of heart attack, stroke, and kidney disease.",
        "seriousness": "High",
        "medicines": "Amlodipine, Lisinopril, Losartan (commonly prescribed for BP control).",
        "home_remedies": "Reduce salt intake, practice meditation, and eat potassium-rich foods like bananas.",
        "prevention": [
            "Reduce sodium (salt) in diet",
            "Manage stress through yoga or meditation",
            "Exercise at least 30 minutes daily",
            "Limit alcohol consumption",
            "Maintain a healthy BMI"
        ],
        "when_doctor": "If you experience severe chest pain, severe headache with blurred vision, or shortness of breath."
    },
    "Indigestion": {
        "prediction": "Discomfort in the upper abdomen. Usually temporary, but can be a sign of underlying issues if frequent.",
        "seriousness": "Low",
        "medicines": "Antacids, Pepto-Bismol, or Simethicone for gas.",
        "home_remedies": "Drink peppermint tea, ginger water, or warm water with lemon.",
        "prevention": [
            "Avoid overeating",
            "Chew food thoroughly",
            "Don't lie down immediately after eating",
            "Identify and avoid trigger foods",
            "Maintain a healthy weight"
        ],
        "when_doctor": "If indigestion lasts more than 2 weeks or is accompanied by weight loss or difficulty swallowing."
    },
    "Anemia": {
        "prediction": "Lack of healthy red blood cells. Can lead to extreme fatigue, heart palpitations, and weakened immunity if untreated.",
        "seriousness": "Moderate",
        "medicines": "Iron supplements, Folic acid, Vitamin B12.",
        "home_remedies": "Eat iron-rich foods (spinach, dates, pomegranate) and Vitamin C foods to help iron absorption.",
        "prevention": [
            "Eat iron-rich foods daily",
            "Include Vitamin C in your meals",
            "Avoid drinking tea/coffee with meals",
            "Get regular health check-ups",
            "Manage menstrual health for women"
        ],
        "when_doctor": "If you feel constantly exhausted, have pale skin, or experience shortness of breath."
    }
}

def format_medical_assistant_response(disease_name):
    """Formats the response according to the 6-point Medical Assistant structure."""
    details = DISEASE_DETAILS.get(disease_name)
    
    # Generic Fallback using pickles if not in hardcoded dict
    if not details:
        # Find closest match if possible or use database info
        advice = advices_dict.get(disease_name, "Ensure rest and monitor your symptoms closely.")
        # Clean up medicine string (the user requested no dosage)
        raw_meds = medicines_dict.get(disease_name, "Consult a medical professional for prescribed medicines.")
        
        details = {
            "prediction": f"This condition could lead to further discomfort or complications if the underlying cause is not addressed.",
            "seriousness": "Moderate",
            "medicines": raw_meds,
            "home_remedies": "Stay hydrated, prioritize sleep, and use mild over-the-counter relief if appropriate.",
            "prevention": [
                "Maintain good hygiene practices",
                "Follow a balanced and nutritious diet",
                "Stay active and exercise regularly",
                "Avoid exposure to known irritants or infected persons",
                "Schedule regular health check-ups"
            ],
            "when_doctor": "Seek professional medical help if symptoms persist for more than 48-72 hours or if they become severe."
        }

    resp = f"### 1. Possible Disease / Condition\n**{disease_name}**\n\n"
    resp += f"### 2. Medical Prediction\n{details['prediction']}\n\n**Seriousness Level:** `{details['seriousness']}`\n\n"
    resp += f"### 3. Suggested Medicines\n{details['medicines']}\n*(Note: Always consult a doctor for exact dosage.)*\n\n"
    resp += f"### 4. Home Remedies\n{details['home_remedies']}\n\n"
    
    resp += "### 5. Prevention Tips\n"
    for tip in details['prevention']:
        resp += f"* {tip}\n"
    resp += "\n"
    
    resp += f"### 6. When to See a Doctor\n{details['when_doctor']}\n\n"
    resp += "---\n⚠️ **Disclaimer:** *This AI Medical Assistant provides general health information only and is not a substitute for professional medical advice. Please consult a qualified doctor for any medical concerns.*"
    return resp

@app.route('/api/chatbot', methods=['POST'])
def chatbot_response():
    data = request.json
    user_message = data.get('message', '').lower().strip()
    
    # --- 0. EMERGENCY DETECTION (Highest Priority) ---
    emergency_keywords = [
        "heart attack", "chest pain", "severe pain", "unconscious", 
        "cannot breathe", "breathing problem", "breathing difficulty",
        "stroke", "seizure", "heavy bleeding", "emergency", "help me"
    ]
    if any(k in user_message for k in emergency_keywords):
        resp = "⚠️ **EMERGENCY DETECTED!** ⚠️\n\n"
        resp += "Your symptoms appear to be life-threatening. Please **remain calm** and click the **[RED EMERGENCY BUTTON]** below immediately to request an ambulance and find the nearest hospital.\n\n"
        resp += "1. Ask someone nearby for help.\n"
        resp += "2. Sit or lie down in a safe position.\n"
        resp += "3. Wait for medical assistance."
        return {"message": resp, "is_emergency": True}

    # --- 1. SESSION-BASED HISTORY ---
    if 'chat_history' not in session:
        session['chat_history'] = []
    
    session['chat_history'].append({"role": "user", "message": user_message})
    if len(session['chat_history']) > 12:
        session['chat_history'] = session['chat_history'][-12:]
    
    user_name = "there"
    last_prediction = None
    if session.get('user_logged_in'):
        user_phone = session.get('user_phone')
        user = users_col.find_one({"phone": user_phone})
        if user: user_name = user.get('name', 'there')
        
        try:
            latest_cursor = predictions_col.find({"user_phone": user_phone}).sort("timestamp", -1).limit(1)
            last_prediction = list(latest_cursor)[0] if latest_cursor else None
        except:
            last_prediction = None

    # --- 2. GREETINGS & PERSONALIZATION ---
    greetings = ["hello", "hi", "hey", "hola", "greetings", "good morning", "good afternoon"]
    if any(g == user_message for g in greetings):
        resp = f"👋 Hello **{user_name}**, I am your **AI Medical Assistant**. I'm here to help you understand possible health conditions based on your symptoms.\n\n"
        if last_prediction:
            resp += f"I see your last assessment was for **{last_prediction['predicted_disease']}**. "
            resp += "How are you feeling today? You can describe any new symptoms or ask me about a specific condition."
        else:
            resp += "How can I assist you with your health today? Please describe your symptoms (e.g., 'I have a fever and headache'), or ask about a specific disease."
        return {"message": resp}

    # --- 3. MEDICINE LOOKUP (Specific) ---
    chatbot_med_match = find_medicine(user_message)
    # Only trigger if they haven't mentioned symptoms and specifically asking about a medicine
    if chatbot_med_match and not any(s.replace('_', ' ') in user_message for s in (symptoms_list or [])):
        m = chatbot_med_match
        resp  = f"💊 **{m['name']}** — *{m['category']}*\n\n"
        resp += f"✅ **Uses:** {m['uses']}\n\n"
        resp += f"❓ **Why taken:** {m['why']}\n\n"
        resp += f"⚙️ **How it works:** {m['how']}\n\n"
        resp += f"⚠️ **Side Effects:** {m['side_effects']}\n\n"
        resp += f"🛡️ **Precautions:** {m['precautions']}\n\n"
        resp += "---\n📍 *For full details, visit the **Medicine Info** page.*\n\n"
        resp += "⚠️ *Disclaimer: This is for educational purposes only. Always consult a doctor.*"
        return {"message": resp}

    # --- 4. SYMPTOM ANALYSIS & DISEASE LOOKUP (The Core Request) ---
    
    # Check for direct disease mention
    matched_disease = None
    if disease_symptoms_map:
        for disease in disease_symptoms_map:
            if disease.lower() in user_message:
                matched_disease = disease
                break
    
    # If no direct disease mention, look for symptoms
    detected_symptoms = []
    if not matched_disease and symptoms_list and rf_model:
        for s in symptoms_list:
            clean_s = s.replace('_', ' ')
            # Check for exact symptom or very close match
            if clean_s in user_message:
                detected_symptoms.append(s)
        
        if detected_symptoms:
            input_data = [0] * len(symptoms_list)
            for s in detected_symptoms:
                idx = symptoms_list.index(s)
                input_data[idx] = 1
            input_df = pd.DataFrame([input_data], columns=symptoms_list)
            matched_disease = rf_model.predict(input_df)[0]

    # If we found a disease (either matched or predicted)
    if matched_disease:
        final_resp = format_medical_assistant_response(matched_disease)
        session['chat_history'].append({"role": "bot", "message": final_resp})
        session.modified = True
        return {"message": final_resp}

    # --- 5. FALLBACKS ---
    fallback_responses = {
        "fever": "Viral fever",
        "cold": "Common cold",
        "headache": "Tension headache",
        "stomach": "Gastritis",
        "diabetes": "Diabetes",
        "blood pressure": "Hypertension",
        "indigestion": "Indigestion",
        "anemia": "Anemia"
    }
    
    for kw, disease_key in fallback_responses.items():
        if kw in user_message:
            final_resp = format_medical_assistant_response(disease_key)
            session['chat_history'].append({"role": "bot", "message": final_resp})
            session.modified = True
            return {"message": final_resp}

    # Final Catch-all
    response_text = "🤔 I'm not quite sure how to analyze that specific query. \n\nAs your **AI Medical Assistant**, I can identify possible diseases based on symptoms (like 'fever' or 'stomach pain') or provide detailed info on specific conditions. \n\nHow can I help you today?"
    disclaimer = "\n\n---\n⚠️ **Disclaimer:** This information is not a substitute for professional medical advice."
    
    final_resp = response_text + disclaimer
    session['chat_history'].append({"role": "bot", "message": final_resp})
    session.modified = True
    
    return {"message": final_resp}

@app.route('/api/chatbot/clear', methods=['POST'])
def clear_chatbot():
    session.pop('chat_history', None)
    return {"status": "success"}

if __name__ == '__main__':
    app.run(debug=True)
