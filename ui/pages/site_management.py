from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog
import requests
import qrcode
from io import BytesIO

# --- CONFIGURATION ---
API = "http://127.0.0.1:8000"
HEADERS = {}

# --- GLOBAL PROFESSIONAL STYLESHEET ---
STYLE_SHEET = """
    QWidget { 
        background-color: #F8FAFC; 
        font-family: 'Segoe UI', sans-serif; 
    }
    QLabel#PageTitle { 
        font: bold 24px; 
        color: #0F172A; 
    }
    QFrame#Card {
        background: white; 
        border-radius: 12px; 
        border: 1px solid #E2E8F0;
    }
    QTableWidget {
        background-color: white;
        gridline-color: #E2E8F0;
        border-radius: 8px;
        font-size: 13px;
    }
    QHeaderView::section {
        background-color: #F1F5F9;
        padding: 6px;
        border: none;
        font-weight: bold;
    }
    QLineEdit, QComboBox { 
        padding: 10px; 
        border: 1px solid #E2E8F0; 
        border-radius: 8px; 
        background: #FFFFFF; 
    }
    QPushButton#GoldBtn {
        background: #D4A017; color: black; border-radius: 8px; 
        padding: 10px; font: bold 13px;
    }
    QPushButton#DangerBtn {
        background: #FECDD3; color: #991B1B; border: 1px solid #FDA4AF;
        border-radius: 6px; padding: 5px; font-weight: bold;
    }
    QPushButton#SecondaryBtn {
        background: #FFFFFF; border: 1px solid #CBD5E1;
        border-radius: 8px; padding: 8px; color: black;
    }
"""

class SiteManagementPage(QWidget):
    def __init__(self, parent=None, token=None):
        super().__init__(parent)
        global HEADERS
        HEADERS = {"Authorization": f"Bearer {token}"} if token else {}
        
        self.current_site_id = None
        self.current_site_name = "Site"
        self.qr_generated = False
        self.all_workers = []
        
        self.setStyleSheet(STYLE_SHEET)
        self.setup_ui()
        self.refresh_all_data()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # 1. HEADER
        header = QHBoxLayout()
        title = QLabel("Site Infrastructure & Employee Overview")
        title.setObjectName("PageTitle")
        header.addWidget(title)
        
        refresh_btn = QPushButton("Refresh All Data")
        refresh_btn.setObjectName("SecondaryBtn")
        refresh_btn.clicked.connect(self.refresh_all_data)
        header.addWidget(refresh_btn)
        main_layout.addLayout(header)

        # 2. TOP TABLES SECTION
        tables_row = QHBoxLayout()
        
        # All Employees Table
        emp_vbox = QVBoxLayout()
        emp_vbox.addWidget(QLabel("<b>ALL REGISTERED STAFF</b>"))
        self.emp_table = QTableWidget()
        self.emp_table.setColumnCount(3)
        self.emp_table.setHorizontalHeaderLabels(["Emp Code", "Name", "Role"])
        self.emp_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        emp_vbox.addWidget(self.emp_table)
        tables_row.addLayout(emp_vbox, 1)

        # Active Sites Table
        site_vbox = QVBoxLayout()
        site_vbox.addWidget(QLabel("<b>ACTIVE SITES & CONTROL</b>"))
        self.site_table = QTableWidget()
        self.site_table.setColumnCount(4)
        self.site_table.setHorizontalHeaderLabels(["ID", "Site Name", "Workers", "Action"])
        self.site_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        site_vbox.addWidget(self.site_table)
        tables_row.addLayout(site_vbox, 2)
        
        main_layout.addLayout(tables_row)

        # 3. SPLIT BODY
        body = QHBoxLayout()

        # LEFT: New Site Reg
        left_panel = QVBoxLayout()
        reg_card = QFrame(); reg_card.setObjectName("Card")
        reg_lay = QVBoxLayout(reg_card)
        reg_lay.addWidget(QLabel("<b>NEW SITE REGISTRATION</b>"))
        self.site_name_in = QLineEdit(); self.site_name_in.setPlaceholderText("Site Name")
        self.site_loc_in = QLineEdit(); self.site_loc_in.setPlaceholderText("Location")
        reg_btn = QPushButton("Create Site"); reg_btn.setObjectName("GoldBtn")
        reg_btn.clicked.connect(self.register_site)
        reg_lay.addWidget(self.site_name_in); reg_lay.addWidget(self.site_loc_in); reg_lay.addWidget(reg_btn)
        
        # Site Selector for Assignment
        sel_card = QFrame(); sel_card.setObjectName("Card")
        sel_lay = QVBoxLayout(sel_card)
        sel_lay.addWidget(QLabel("<b>ASSIGNMENT SELECTOR</b>"))
        self.site_combo = QComboBox()
        self.site_combo.currentIndexChanged.connect(self.on_site_changed)
        sel_lay.addWidget(self.site_combo)
        
        left_panel.addWidget(reg_card)
        left_panel.addWidget(sel_card)
        left_panel.addStretch()
        body.addLayout(left_panel, 1)

        # RIGHT: Worker Matrix & QR
        right_panel = QVBoxLayout()
        
        work_card = QFrame(); work_card.setObjectName("Card")
        work_lay = QVBoxLayout(work_card)
        matrix_box = QHBoxLayout()
        
        self.available_list = QListWidget(); self.available_list.setSelectionMode(QListWidget.MultiSelection)
        self.assigned_list = QListWidget()
        
        v_btns = QVBoxLayout()
        self.btn_assign = QPushButton("Assign →"); self.btn_assign.setObjectName("GoldBtn")
        self.btn_assign.clicked.connect(self.assign_workers)
        self.btn_revoke = QPushButton("Revoke"); self.btn_revoke.setObjectName("DangerBtn")
        self.btn_revoke.clicked.connect(self.unassign_workers)
        v_btns.addWidget(self.btn_assign); v_btns.addWidget(self.btn_revoke)
        
        matrix_box.addWidget(self.available_list)
        matrix_box.addLayout(v_btns)
        matrix_box.addWidget(self.assigned_list)
        work_lay.addLayout(matrix_box)
        right_panel.addWidget(work_card)

        # QR Code Section
        qr_card = QFrame(); qr_card.setObjectName("Card")
        qr_lay = QHBoxLayout(qr_card)
        self.qr_label = QLabel("SELECT SITE"); self.qr_label.setFixedSize(140, 140)
        self.qr_label.setStyleSheet("background: #F1F5F9; border-radius: 8px;")
        self.qr_label.setAlignment(Qt.AlignCenter)
        
        qr_info = QVBoxLayout()
        qr_info.addWidget(QLabel("<b>Site Access QR Code</b>"))
        qr_btns = QHBoxLayout()
        gen_btn = QPushButton("Generate"); gen_btn.setObjectName("GoldBtn")
        gen_btn.clicked.connect(self.generate_qr)
        dl_btn = QPushButton("Save PNG"); dl_btn.setObjectName("SecondaryBtn")
        dl_btn.clicked.connect(self.download_qr)
        qr_btns.addWidget(gen_btn); qr_btns.addWidget(dl_btn)
        qr_info.addLayout(qr_btns)
        
        qr_lay.addWidget(self.qr_label); qr_lay.addLayout(qr_info)
        right_panel.addWidget(qr_card)
        
        body.addLayout(right_panel, 2)
        main_layout.addLayout(body)

    # --- COMPATIBILITY ALIASES (Fixes 'AttributeError' in main_window.py) ---
    def load_sites(self):
        self.load_sites_to_table_and_combo()

    def load_all_workers(self):
        self.load_master_employees()

    # --- LOGIC ---
    def refresh_all_data(self):
        self.load_master_employees()
        self.load_sites_to_table_and_combo()

    def load_master_employees(self):
        try:
            res = requests.get(f"{API}/users/", headers=HEADERS)
            if res.ok:
                users = res.json()
                self.emp_table.setRowCount(len(users))
                self.all_workers = users
                for i, u in enumerate(users):
                    self.emp_table.setItem(i, 0, QTableWidgetItem(u.get('emp_code')))
                    self.emp_table.setItem(i, 1, QTableWidgetItem(u.get('name')))
                    self.emp_table.setItem(i, 2, QTableWidgetItem(u.get('role')))
        except: pass

    def load_sites_to_table_and_combo(self):
        try:
            res = requests.get(f"{API}/sites/all", headers=HEADERS)
            if res.ok:
                sites = res.json()
                self.site_table.setRowCount(len(sites))
                self.site_combo.clear()
                self.site_combo.addItem("— Select for Assignment —", None)

                for i, s in enumerate(sites):
                    sid = s['id']
                    self.site_table.setItem(i, 0, QTableWidgetItem(str(sid)))
                    self.site_table.setItem(i, 1, QTableWidgetItem(s['site_name']))
                    
                    a_res = requests.get(f"{API}/attendance/assignments/{sid}", headers=HEADERS)
                    count = len(a_res.json()) if a_res.ok else 0
                    self.site_table.setItem(i, 2, QTableWidgetItem(f"{count} Workers"))
                    
                    btn = QPushButton("Delete")
                    btn.setObjectName("DangerBtn")
                    btn.clicked.connect(lambda checked, _id=sid: self.delete_site(_id))
                    self.site_table.setCellWidget(i, 3, btn)
                    
                    self.site_combo.addItem(s['site_name'], sid)
        except: pass

    def delete_site(self, site_id):
        confirm = QMessageBox.question(self, "Delete Site", "Confirm deletion?", QMessageBox.Yes | QMessageBox.No)
        if confirm == QMessageBox.Yes:
            res = requests.delete(f"{API}/sites/{site_id}", headers=HEADERS)
            if res.ok:
                self.refresh_all_data()

    def register_site(self):
        name = self.site_name_in.text(); loc = self.site_loc_in.text()
        if not name or not loc: return
        res = requests.post(f"{API}/sites/create", data={"name": name, "location": loc}, headers=HEADERS)
        if res.ok:
            self.site_name_in.clear(); self.site_loc_in.clear()
            self.refresh_all_data()

    def on_site_changed(self):
        sid = self.site_combo.currentData()
        if sid:
            self.current_site_id = sid
            self.current_site_name = self.site_combo.currentText()
            self.load_assignment_lists()

    def load_assignment_lists(self):
        self.available_list.clear(); self.assigned_list.clear()
        if not self.current_site_id: return
        try:
            res = requests.get(f"{API}/attendance/assignments/{self.current_site_id}", headers=HEADERS)
            assigned_codes = {str(e.get("employee_id")) for e in res.json()} if res.ok else set()
            for w in self.all_workers:
                code = str(w.get("emp_code"))
                item = QListWidgetItem(f"{w.get('name')} ({code})")
                item.setData(Qt.UserRole, code)
                if code in assigned_codes: self.assigned_list.addItem(item)
                else: self.available_list.addItem(item)
        except: pass

    def assign_workers(self):
        if not self.current_site_id: return
        for item in self.available_list.selectedItems():
            code = item.data(Qt.UserRole)
            requests.post(f"{API}/attendance/assign", data={"emp_code": code, "site_id": self.current_site_id}, headers=HEADERS)
        self.load_assignment_lists()

    def unassign_workers(self):
        if not self.current_site_id: return
        for item in self.assigned_list.selectedItems():
            code = item.data(Qt.UserRole)
            requests.post(f"{API}/attendance/assign", data={"emp_code": code, "site_id": 0}, headers=HEADERS)
        self.load_assignment_lists()

    def generate_qr(self):
        if not self.current_site_id: return
        data = f"OBGGD:SITE:{self.current_site_name}|ID:{self.current_site_id}"
        qr = qrcode.make(data)
        buf = BytesIO(); qr.save(buf, format="PNG")
        pix = QPixmap(); pix.loadFromData(buf.getvalue())
        self.qr_label.setPixmap(pix.scaled(140, 140, Qt.KeepAspectRatio))
        self.qr_generated = True

    def download_qr(self):
        if self.qr_generated:
            path, _ = QFileDialog.getSaveFileName(self, "Save QR", f"QR_{self.current_site_name}.png", "PNG (*.png)")
            if path: self.qr_label.pixmap().save(path)