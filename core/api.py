# core/api.py — ADD THESE EXACT FUNCTIONS (MUST MATCH UI)

import requests
from PyQt5.QtWidgets import QMessageBox

API_BASE = "http://127.0.0.1:8000"

def get_my_material_requests(emp_id):
    """Worker: Get my own requests"""
    try:
        r = requests.get(f"{API_BASE}/material/my-requests/{emp_id}", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"API Error (my requests): {e}")
        return []

def get_all_pending_requests():
    """Manager: Get all pending requests directly from the backend"""
    try:
        # This now matches your backend: @router.get("/pending")
        # and correctly uses the prefix /material
        r = requests.get(f"{API_BASE}/material/pending", timeout=10)
        r.raise_for_status()
        
        # The backend now returns a list of dictionaries with employee names
        return r.json() 
    except Exception as e:
        print(f"Manager fetch error: {e}")
        return []

def approve_material_request(req_id):
    """Manager approves request"""
    try:
        r = requests.post(f"{API_BASE}/material/approve/{req_id}", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        QMessageBox.critical(None, "Error", f"Approve failed: {e}")
        raise

def decline_material_request(req_id, reason):
    """Manager declines with reason"""
    try:
        r = requests.post(
            f"{API_BASE}/material/decline/{req_id}",
            json={"reason": reason},
            timeout=10
        )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        QMessageBox.critical(None, "Error", f"Decline failed: {e}")
        raise