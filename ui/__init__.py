def __init__(self, parent=None):
    super().__init__(parent)
    # NO TOKEN, NO PROBLEM
    self.current_site_id = None
    self.current_site_name = None
    self.qr_generated = False
    self.all_workers = []
    self.setup_ui()
    self.load_sites()
    self.load_all_workers()



# In your PyQt5 AttendancePage class
def __init__(self, parent=None):
    super().__init__(parent)
    self.setup_ui()
    self.load_data()
    
    # Update every 5 seconds so you see workers pop up immediately
    self.refresh_timer = QTimer(self)
    self.refresh_timer.timeout.connect(self.load_data)
    self.refresh_timer.start(5000)

    res = requests.get(f"{API}/attendance/today?date={date_str}", timeout=5)