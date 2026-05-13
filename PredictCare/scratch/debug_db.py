import sys
import os
sys.path.append(os.getcwd())
from backend.app import appointments_col
print(f"Total appointments: {appointments_col.count_documents({})}")
for appt in appointments_col.find({}):
    print(appt)
