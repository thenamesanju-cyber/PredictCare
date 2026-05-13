# PredictCare - Smart Healthcare Disease Prediction System

A complete smart healthcare application built with Flask (Python), Machine Learning (Scikit-Learn), and MongoDB. The system predicts diseases based on symptoms selected by the user, utilizing trained Random Forest and Decision Tree models.

## Project Structure

```text
PredictCare/
│
├── app.py                   # Main Flask application
├── ml_model.py              # Machine Learning model training script
├── requirements.txt         # Required Python packages
├── config.py                # Database and application configuration
├── README.md                # Project documentation
│
├── dataset/                 # Dataset directory
│   └── dataset.csv          # Sample Symptom-disease dataset
│
├── models/                  # Saved ML models (Generated after running ml_model.py)
│   ├── rf_model.pkl         # Random Forest Model
│   ├── dt_model.pkl         # Decision Tree Model
│   ├── symptoms.pkl         # Symptom mapping list
│   └── advices.pkl          # Advice dictionary mapping
│
├── static/                  # Static files (CSS, JS)
│   └── css/
│       └── style.css        # Custom CSS styles
│
└── templates/               # HTML templates
    ├── base.html            # Base application layout
    ├── index.html           # Home page
    ├── predict.html         # Form to choose symptoms
    ├── result.html          # Prediction results page
    ├── admin_login.html     # Secure login for admin
    └── admin_dashboard.html # Admin dashboard for retrain/view predictions
```

## Setup & Run Instructions

### 1. Prerequisites
- **Python 3.8+** installed on your system.
- **MongoDB** installed and actively running on your local machine (`mongodb://localhost:27017/`).

### 2. Install Dependencies
Open your terminal in the `PredictCare` folder, and run:
```bash
pip install -r requirements.txt
```

### 3. Generate Machine Learning Models
Before running the Flask app, you must train the initial Machine Learning models using the provided sample dataset. Run:
```bash
python ml_model.py
```
This will read `dataset/dataset.csv` and safely store `.pkl` models/dictionaries in the `models/` directory for fast loading.

### 4. Run the Application
Start the Flask application:
```bash
python app.py
```
By default, the application runs on `http://127.0.0.1:5000/`.

### 5. Accessing the System
- **User Portal:** Navigate to `http://127.0.0.1:5000/` and click "Start Prediction" to select symptoms. The result will display the highest confidence prediction with model accuracy details and health advice.
- **Admin Portal:** Navigate to `http://127.0.0.1:5000/admin/login`
  - **Username:** `admin`
  - **Password:** `admin123`
  - Inside the admin dashboard, you can view the chronological history of predictions tracking confidence limits, securely upload updated CSV datasets, and instantly retrain the ML models to track the real-time accuracy shift between Decision Tree vs Random Forest.
