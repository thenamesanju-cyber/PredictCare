from pymongo import MongoClient
import os
import sys

# Add backend to path to import config
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))
import config

def seed_doctors():
    try:
        client = MongoClient(config.MONGO_URI)
        db = client[config.DB_NAME]
        doctors_col = db['doctors']
        
        # Clear existing doctors
        doctors_col.delete_many({})
        
        dummy_doctors = [
            {
                "name": "Dr. Sarah Johnson",
                "category": "General Physician",
                "experience": "12 Years",
                "rating": 4.8,
                "address": "Downtown Medical Center, 123 Main St",
                "lat": 40.7128,
                "lng": -74.0060,
                "contact": "+1 (555) 0123",
                "status": "Online",
                "image": "https://randomuser.me/api/portraits/women/44.jpg",
                "slots": ["09:00 AM", "10:30 AM", "02:00 PM", "04:30 PM"]
            },
            {
                "name": "Dr. Michael Chen",
                "category": "Cardiologist",
                "experience": "15 Years",
                "rating": 4.9,
                "address": "Heart & Vascular Clinic, 456 Park Ave",
                "lat": 40.7200,
                "lng": -74.0100,
                "contact": "+1 (555) 0124",
                "status": "Online",
                "image": "https://randomuser.me/api/portraits/men/32.jpg",
                "slots": ["11:00 AM", "01:00 PM", "03:30 PM"]
            },
            {
                "name": "Dr. Emily Davis",
                "category": "Pediatrician",
                "experience": "8 Years",
                "rating": 4.7,
                "address": "Kids Care Hospital, 789 Elm St",
                "lat": 40.7050,
                "lng": -73.9950,
                "contact": "+1 (555) 0125",
                "status": "Offline",
                "image": "https://randomuser.me/api/portraits/women/68.jpg",
                "slots": ["10:00 AM", "12:00 PM", "05:00 PM"]
            },
            {
                "name": "Dr. Robert Wilson",
                "category": "Neurologist",
                "experience": "20 Years",
                "rating": 5.0,
                "address": "Neuroscience Institute, 321 Oak Rd",
                "lat": 40.7300,
                "lng": -74.0200,
                "contact": "+1 (555) 0126",
                "status": "Online",
                "image": "https://randomuser.me/api/portraits/men/85.jpg",
                "slots": ["09:30 AM", "11:30 AM", "04:00 PM"]
            },
            {
                "name": "Dr. Jessica Lee",
                "category": "Orthopedic",
                "experience": "10 Years",
                "rating": 4.6,
                "address": "Bone & Joint Center, 654 Pine Blvd",
                "lat": 40.7150,
                "lng": -73.9800,
                "contact": "+1 (555) 0127",
                "status": "Online",
                "image": "https://randomuser.me/api/portraits/women/22.jpg",
                "slots": ["08:00 AM", "10:00 AM", "01:30 PM", "03:00 PM"]
            }
        ]
        
        doctors_col.insert_many(dummy_doctors)
        print("Successfully seeded doctors collection.")
        
    except Exception as e:
        print(f"Error seeding doctors: {e}")

if __name__ == "__main__":
    seed_doctors()
