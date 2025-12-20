from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QLineEdit, QDialog, QFormLayout, QMessageBox, QGraphicsDropShadowEffect
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor
import webbrowser
from core.api import (
    get_my_material_requests, approve_material_request,
    decline_material_request, get_all_pending_requests
)

# Shared Professional Styles
STYLES = {
    "card": """
        QFrame {
            background-color: white;
            border: 1px solid #E0E4E8;
            border-radius: 12px;
        }
    """,
    "btn_primary": "background: #2563EB; color: white; padding: 8px 16px; border-radius: 6px; font-weight: 600;",
    "btn_secondary": "background: #F1F5F9; color: #475569; padding: 8px 16px; border-radius: 6px; font-weight: 600;",
    "btn_success": "background: #10B981; color: white; padding: 8px 16px; border-radius: 6px; font-weight: 600;",
    "btn_danger": "background: #EF4444; color: white; padding: 8px 16px; border-radius: 6px; font-weight: 600;",
    "input": "padding: 10px; border: 1px solid #CBD5E1; border-radius: 6px; background: #F8FAFC; color: #1E293B;"
}

class RequestDetailsDialog(QDialog):
    """The Pop-up showing full details of the material request"""
    def __init__(self, req, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Full Request Details - #{req.get('id')}")
        self.setFixedWidth(450)
        self.setStyleSheet("background: white; border-radius: 10px;")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)

        title = QLabel("Material Request Information")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #0F172A;")
        layout.addWidget(title)

        # Details Container
        details_frame = QFrame()
        details_frame.setStyleSheet("background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px;")
        form = QFormLayout(details_frame)
        form.setContentsMargins(15, 15, 15, 15)
        form.setSpacing(12)

        # Styling helpers
        L_STYLE = "font-weight: bold; color: #64748B; font-size: 12px;"
        V_STYLE = "color: #1E293B; font-size: 14px; font-weight: 600;"

        def add_info(label, value):
            lbl = QLabel(label); lbl.setStyleSheet(L_STYLE)
            val = QLabel(str(value)); val.setStyleSheet(V_STYLE); val.setWordWrap(True)
            form.addRow(lbl, val)

        # Add Request Data
        add_info("MATERIAL:", req.get('material', 'N/A'))
        add_info("QUANTITY:", req.get('quantity', '0'))
        add_info("DATE:", req.get('requested_at', 'N/A')[:16].replace("T", " "))
        
        # Site Details
        add_info("SITE NAME:", req.get('site_name', 'Main Construction Site'))
        add_info("SITE ID:", f"SITE-{req.get('site_id', '001')}")
        
        # Employee Details
        add_info("EMPLOYEE:", req.get('employee_name', 'Unknown Worker'))
        add_info("EMP CODE:", req.get('emp_code', 'N/A'))
        
        if req.get('notes'):
            add_info("NOTES:", req.get('notes'))

        layout.addWidget(details_frame)

        close_btn = QPushButton("Close Details")
        close_btn.setStyleSheet(STYLES["btn_primary"])
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

class DeclineDialog(QDialog):
    def __init__(self, req_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Reason for Rejection")
        self.setFixedWidth(400)
        self.setStyleSheet("background: white;")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Decline Request")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1E293B;")
        layout.addWidget(title)

        self.reason_input = QLineEdit()
        self.reason_input.setPlaceholderText("e.g., Stock unavailable, Incorrect quantity...")
        self.reason_input.setStyleSheet(STYLES["input"])
        layout.addWidget(self.reason_input)

        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setStyleSheet("color: #64748B; font-weight: 600; border: none;")
        cancel_btn.clicked.connect(self.reject)
        
        ok_btn = QPushButton("Confirm Decline")
        ok_btn.setStyleSheet(STYLES["btn_danger"])
        ok_btn.clicked.connect(self.accept)
        
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(ok_btn)
        layout.addLayout(btn_layout)

    def get_reason(self):
        return self.reason_input.text().strip()


class MaterialRequestPage(QWidget):
    def __init__(self, current_user_role="manager", current_user_id="MGR001", parent=None):
        super().__init__(parent)
        self.current_user_role = current_user_role
        self.current_user_id = current_user_id
        self.setup_ui()
        self.start_auto_refresh()

    def setup_ui(self):
        self.setStyleSheet("background-color: #F1F5F9;")
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header_frame = QFrame()
        header_frame.setStyleSheet("background: white; border-bottom: 1px solid #E2E8F0;")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(30, 20, 30, 20)

        title = QLabel("Material Requests")
        title.setStyleSheet("font-size: 24px; font-weight: 800; color: #0F172A;")
        
        refresh_btn = QPushButton("↻ Refresh")
        refresh_btn.setFixedWidth(100)
        refresh_btn.setStyleSheet(STYLES["btn_secondary"])
        refresh_btn.clicked.connect(self.load_requests)

        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(refresh_btn)
        main_layout.addWidget(header_frame)

        # List Area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background: transparent;")
        
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setContentsMargins(30, 20, 30, 20)
        self.list_layout.setSpacing(15)
        self.list_layout.setAlignment(Qt.AlignTop)

        self.scroll.setWidget(self.container)
        main_layout.addWidget(self.scroll)

    def load_requests(self):
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        try:
            requests = get_all_pending_requests() if self.current_user_role == "manager" else get_my_material_requests(self.current_user_id)

            if not requests:
                empty = QLabel("All caught up! No pending requests.")
                empty.setStyleSheet("color: #94A3B8; font-size: 16px; margin-top: 50px;")
                empty.setAlignment(Qt.AlignCenter)
                self.list_layout.addWidget(empty)
                return

            for req in requests:
                card = self.create_request_card(req)
                self.list_layout.addWidget(card)
        except Exception as e:
            print(f"Error loading requests: {e}")

    def create_request_card(self, req):
        frame = QFrame()
        frame.setStyleSheet(STYLES["card"])
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15); shadow.setYOffset(4); shadow.setColor(QColor(0, 0, 0, 20))
        frame.setGraphicsEffect(shadow)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header Row
        top_row = QHBoxLayout()
        mat_label = QLabel(f"{req.get('material', 'N/A')}")
        mat_label.setStyleSheet("font-size: 18px; font-weight: 700; color: #1E293B;")
        
        qty_badge = QLabel(f"QTY: {req.get('quantity', '0')}")
        qty_badge.setStyleSheet("background: #E0E7FF; color: #4338CA; padding: 4px 10px; border-radius: 4px; font-weight: bold;")
        
        top_row.addWidget(mat_label)
        top_row.addStretch()
        top_row.addWidget(qty_badge)
        layout.addLayout(top_row)

        # Summary Info
        requester = QLabel(f"From: {req.get('employee_name', 'User')} • Site: {req.get('site_name', 'Main')}")
        requester.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 500;")
        layout.addWidget(requester)

        # Actions Row
        actions = QHBoxLayout()
        actions.setContentsMargins(0, 10, 0, 0)
        
        # 1. VIEW FULL DETAILS BUTTON
        view_btn = QPushButton("View Full Request")
        view_btn.setStyleSheet(STYLES["btn_secondary"])
        view_btn.clicked.connect(lambda: self.open_full_details(req))
        actions.addWidget(view_btn)

        status = req.get("status", "pending").lower()
        if status == "pending" and self.current_user_role == "manager":
            approve_btn = QPushButton("Approve")
            approve_btn.setStyleSheet(STYLES["btn_success"])
            approve_btn.clicked.connect(lambda: self.approve_request(req['id']))
            
            decline_btn = QPushButton("Decline")
            decline_btn.setStyleSheet(STYLES["btn_danger"])
            decline_btn.clicked.connect(lambda: self.open_decline_dialog(req['id']))
            
            actions.addWidget(approve_btn)
            actions.addWidget(decline_btn)
        else:
            status_lbl = QLabel(f"● {status.title()}")
            color = "#10B981" if status == "approved" else "#F59E0B"
            status_lbl.setStyleSheet(f"color: {color}; font-weight: bold; margin-left: 10px;")
            actions.addWidget(status_lbl)

        actions.addStretch()
        layout.addLayout(actions)
        return frame

    def open_full_details(self, req):
        """Opens the new detailed pop-up"""
        dialog = RequestDetailsDialog(req, self)
        dialog.exec_()

    def start_auto_refresh(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_requests)
        self.timer.start(30000)
        self.load_requests()

    def approve_request(self, rid):
        try:
            approve_material_request(rid)
            self.load_requests()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def open_decline_dialog(self, rid):
        dialog = DeclineDialog(rid, self)
        if dialog.exec_() == QDialog.Accepted:
            try:
                decline_material_request(rid, dialog.get_reason())
                self.load_requests()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))