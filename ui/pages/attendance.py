from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QPushButton, QDateEdit, QScrollArea,
    QLineEdit, QGraphicsDropShadowEffect
)
from PyQt5.QtCore import Qt, QDate, QTimer
from PyQt5.QtGui import QColor, QFont
import requests

API = "http://127.0.0.1:8000"

COLORS = {
    "primary": "#D4A017",
    "bg": "#F8FAFC",
    "card": "#FFFFFF",
    "text_dark": "#1E293B",
    "text_light": "#64748B",
    "success": "#10B981",
    "danger": "#EF4444",
    "warning": "#F59E0B",
    "border": "#E2E8F0"
}

class GlassCard(QFrame):
    def __init__(self, title, icon_text, color):
        super().__init__()
        self.setFixedHeight(140)
        self.setStyleSheet(f"background: {COLORS['card']}; border-radius: 16px; border: 1px solid {COLORS['border']};")
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 20))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        icon_lbl = QLabel(icon_text)
        icon_lbl.setStyleSheet(f"font-size: 20px; color: {color}; border: none;")
        
        self.value_lbl = QLabel("0")
        self.value_lbl.setStyleSheet(f"font: bold 36px 'Segoe UI'; color: {COLORS['text_dark']}; border: none;")
        self.value_lbl.setAlignment(Qt.AlignCenter)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"font: bold 12px 'Segoe UI'; color: {COLORS['text_light']}; letter-spacing: 1px; border: none;")
        title_lbl.setAlignment(Qt.AlignCenter)

        layout.addWidget(icon_lbl)
        layout.addWidget(self.value_lbl)
        layout.addWidget(title_lbl)

class AttendancePage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.load_data()
        
        # INCREASED REFRESH RATE: Updates every 5 seconds so mobile scans appear "live"
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.load_data)
        self.refresh_timer.start(5000) 

    def setup_ui(self):
        self.setStyleSheet(f"background-color: {COLORS['bg']};")
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- TOP NAVIGATION BAR ---
        nav_bar = QFrame()
        nav_bar.setFixedHeight(80)
        nav_bar.setStyleSheet(f"background: white; border-bottom: 1px solid {COLORS['border']};")
        nav_layout = QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(30, 0, 30, 0)

        logo_lbl = QLabel("SITE ATTENDANCE COMMAND")
        logo_lbl.setStyleSheet(f"font: bold 20px 'Segoe UI'; color: {COLORS['text_dark']};")
        nav_layout.addWidget(logo_lbl)
        
        nav_layout.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search worker name or ID...")
        self.search_input.setFixedWidth(280)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                padding: 10px 15px;
                border: 1px solid {COLORS['border']};
                border-radius: 10px;
                background: #F1F5F9;
            }}
        """)
        self.search_input.textChanged.connect(self.filter_table)
        nav_layout.addWidget(self.search_input)

        self.date_filter = QDateEdit()
        self.date_filter.setDate(QDate.currentDate())
        self.date_filter.setCalendarPopup(True)
        self.date_filter.setFixedWidth(140)
        self.date_filter.setStyleSheet(f"padding: 9px; border: 1px solid {COLORS['border']}; border-radius: 10px;")
        self.date_filter.dateChanged.connect(self.load_data)
        nav_layout.addWidget(self.date_filter)

        refresh_btn = QPushButton("RELOAD")
        refresh_btn.setFixedWidth(100)
        refresh_btn.setStyleSheet(f"background: {COLORS['primary']}; color: white; font-weight: bold; padding: 10px; border-radius: 10px;")
        refresh_btn.clicked.connect(self.load_data)
        nav_layout.addWidget(refresh_btn)
        
        main_layout.addWidget(nav_bar)

        # --- CONTENT AREA ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none;")
        
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(30, 30, 30, 30)
        container_layout.setSpacing(25)

        # Stats Cards
        stats_layout = QHBoxLayout()
        self.present_card = GlassCard("PRESENT", "●", COLORS['success'])
        self.absent_card = GlassCard("ABSENT", "●", COLORS['danger'])
        self.late_card = GlassCard("ON DUTY", "●", COLORS['warning'])
        stats_layout.addWidget(self.present_card)
        stats_layout.addWidget(self.absent_card)
        stats_layout.addWidget(self.late_card)
        container_layout.addLayout(stats_layout)

        # Table Section
        table_frame = QFrame()
        table_frame.setStyleSheet(f"background: white; border-radius: 15px; border: 1px solid {COLORS['border']};")
        table_vbox = QVBoxLayout(table_frame)
        table_vbox.setContentsMargins(0, 0, 0, 0)

        table_header = QLabel("  LIVE WORKER MOVEMENT LOGS")
        table_header.setStyleSheet(f"font: bold 14px; color: {COLORS['text_light']}; padding: 20px; border-bottom: 1px solid #F1F5F9;")
        table_vbox.addWidget(table_header)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["WORKER", "EMP CODE", "ASSIGNED SITE", "STATUS", "CLOCK IN", "CLOCK OUT"])
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setStyleSheet(f"""
            QTableWidget {{ border: none; background: white; }}
            QHeaderView::section {{ background: #F8FAFC; padding: 15px; border: none; color: {COLORS['text_light']}; font-weight: bold; }}
        """)
        
        table_vbox.addWidget(self.table)
        container_layout.addWidget(table_frame)
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def filter_table(self):
        search_text = self.search_input.text().lower()
        for i in range(self.table.rowCount()):
            name = self.table.item(i, 0).text().lower() if self.table.item(i, 0) else ""
            code = self.table.item(i, 1).text().lower() if self.table.item(i, 1) else ""
            self.table.setRowHidden(i, not (search_text in name or search_text in code))

    def load_data(self):
        date_str = self.date_filter.date().toString("yyyy-MM-dd")
        try:
            # Backend must implement this route to return calculated stats
            res = requests.get(f"{API}/attendance/today?date={date_str}", timeout=5)
            if res.status_code == 200:
                data = res.json()
                self.present_card.value_lbl.setText(str(data.get("present", 0)))
                self.absent_card.value_lbl.setText(str(data.get("absent", 0)))
                self.late_card.value_lbl.setText(str(data.get("on_duty", 0)))

                workers = data.get("workers", [])
                self.table.setRowCount(len(workers))

                for i, w in enumerate(workers):
                    status = w.get("status", "ABSENT").upper()
                    
                    self.table.setItem(i, 0, QTableWidgetItem(w.get("name", "Unknown")))
                    self.table.setItem(i, 1, QTableWidgetItem(w.get("employee_id", "---")))
                    self.table.setItem(i, 2, QTableWidgetItem(w.get("site_name", "Not Set")))

                    status_item = QTableWidgetItem(status)
                    color = COLORS['success'] if status == "PRESENT" else COLORS['danger']
                    status_item.setForeground(QColor(color))
                    status_item.setFont(QFont("Segoe UI", 9, QFont.Bold))
                    
                    self.table.setItem(i, 3, status_item)
                    self.table.setItem(i, 4, QTableWidgetItem(w.get("clock_in", "--:--")))
                    self.table.setItem(i, 5, QTableWidgetItem(w.get("clock_out", "--:--")))
                
                self.filter_table()
        except Exception as e:
            print(f"Sync Error: {e}")