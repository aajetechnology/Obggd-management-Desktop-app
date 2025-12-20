from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QPushButton, QHeaderView, QFrame, QDateEdit, QScrollArea,
    QDialog, QGridLayout, QTextEdit, QGraphicsDropShadowEffect
)
from PyQt5.QtCore import Qt, QDate, QTimer, pyqtSignal, QUrl, QObject, QRunnable, QThreadPool
from PyQt5.QtGui import QColor, QFont, QPixmap, QDesktopServices
import requests

API_BASE = "http://127.0.0.1:8000"
LOG_ENDPOINT = f"{API_BASE}/log/"

# --- PROFESSIONAL STYLESHEET ---
STYLES = {
    "page_bg": "background-color: #F8FAFC;",
    "header_title": "font: bold 28px 'Segoe UI'; color: #0F172A;",
    "card": "background: white; border: 1px solid #E2E8F0; border-radius: 12px;",
    "table": """
        QTableWidget { background: white; border: none; font-size: 14px; color: #1E293B; }
        QTableWidget::item { border-bottom: 1px solid #F1F5F9; padding: 12px; }
        QHeaderView::section { 
            background: #F8FAFC; color: #64748B; font-weight: bold; 
            padding: 12px; border: none; border-bottom: 2px solid #E2E8F0;
            text-transform: uppercase; font-size: 11px;
        }
    """,
    "btn_gold": "background: #D4A017; color: white; padding: 10px 24px; border-radius: 8px; font-weight: bold; border: none;",
    "input": "padding: 10px; border: 1px solid #CBD5E1; border-radius: 8px; background: white;"
}

class WorkerSignals(QObject):
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

class Worker(QRunnable):
    def __init__(self, date_str=None):
        super().__init__()
        self.date_str = date_str
        self.signals = WorkerSignals()

    def run(self):
        try:
            # Matches log.py: date_str: Optional[str] = None
            params = {"date_str": self.date_str} if self.date_str else {}
            res = requests.get(LOG_ENDPOINT, params=params, timeout=15)
            res.raise_for_status()
            data = res.json()
            self.signals.finished.emit(data if isinstance(data, list) else [])
        except Exception as e:
            self.signals.error.emit(str(e))

class LogDetailDialog(QDialog):
    def __init__(self, log_data, parent=None):
        super().__init__(parent)
        self.setWindowFlags(self.windowFlags() | Qt.FramelessWindowHint)
        self.setMinimumSize(1000, 850)
        self.setStyleSheet("background: white; border: 2px solid #E2E8F0; border-radius: 15px;")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # --- CUSTOM TOP BAR WITH CLOSE BUTTON ---
        top_bar = QFrame()
        top_bar.setStyleSheet("background: #F8FAFC; border-bottom: 1px solid #E2E8F0; border-top-left-radius: 13px; border-top-right-radius: 13px;")
        top_bar_lay = QHBoxLayout(top_bar)
        
        title_lbl = QLabel("🔍  SITE LOG INSPECTION")
        title_lbl.setStyleSheet("font: bold 12px; color: #64748B; border: none;")
        top_bar_lay.addWidget(title_lbl)
        top_bar_lay.addStretch()
        
        close_x = QPushButton("✕")
        close_x.setFixedSize(35, 35)
        close_x.clicked.connect(self.reject)
        close_x.setStyleSheet("""
            QPushButton { border: none; font-size: 18px; color: #94A3B8; font-weight: bold; }
            QPushButton:hover { color: #EF4444; background: #FEE2E2; border-radius: 17px; }
        """)
        top_bar_lay.addWidget(close_x)
        main_layout.addWidget(top_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(40, 30, 40, 40)
        layout.setSpacing(20)

        # --- HEADER: EMPLOYEE NAME & SITE ---
        emp_name = log_data.get("name", "Unknown Worker").upper()
        emp_id = log_data.get("emp_id", "N/A")
        site_name = log_data.get("site_name", "Unknown Site")

        header_v = QVBoxLayout()
        name_display = QLabel(emp_name)
        name_display.setStyleSheet("font: bold 36px 'Segoe UI'; color: #0F172A; border: none;")
        
        site_display = QLabel(f"📍 SITE: {site_name}  •  EMPLOYEE ID: {emp_id}")
        site_display.setStyleSheet("font: bold 16px; color: #D4A017; border: none;")
        
        header_v.addWidget(name_display)
        header_v.addWidget(site_display)
        layout.addLayout(header_v)

        layout.addWidget(self.create_line())

        # Info Grid
        grid_frame = QFrame()
        grid_frame.setStyleSheet("background: #F8FAFC; border-radius: 10px; padding: 15px; border: 1px solid #F1F5F9;")
        grid = QGridLayout(grid_frame)
        
        info_data = [
            ("LOG ID", f"#{log_data.get('id')}"),
            ("SUBMITTED AT", log_data.get("submitted_at", "").replace("T", " ")[:19]),
            ("WEATHER", log_data.get("weather", "N/A").title())
        ]
        
        for i, (label, val) in enumerate(info_data):
            lbl = QLabel(label); lbl.setStyleSheet("font: bold 10px; color: #94A3B8; border: none;")
            v_lbl = QLabel(val); v_lbl.setStyleSheet("font: bold 14px; color: #1E293B; border: none;")
            grid.addWidget(lbl, 0, i)
            grid.addWidget(v_lbl, 1, i)
        layout.addWidget(grid_frame)

        # Work Description
        layout.addWidget(QLabel("WORK DESCRIPTION"))
        work_text = QTextEdit()
        work_text.setPlainText(log_data.get("work_done", "No description."))
        work_text.setReadOnly(True)
        work_text.setStyleSheet("border: 1px solid #E2E8F0; border-radius: 8px; padding: 15px; background: white;")
        work_text.setFixedHeight(120)
        layout.addWidget(work_text)

        # Materials
        mats = log_data.get("materials_used", [])
        if mats:
            layout.addWidget(QLabel(f"MATERIALS USED ({len(mats)})"))
            m_text = "\n".join([f"• {m['name']} ({m['quantity']})" if isinstance(m, dict) else f"• {m}" for m in mats])
            ml = QLabel(m_text)
            ml.setStyleSheet("background: #F0FDF4; color: #166534; padding: 15px; border-radius: 8px;")
            layout.addWidget(ml)

        # Gallery
        photos = log_data.get("photo_urls", [])
        if photos:
            layout.addWidget(QLabel(f"SITE PHOTOS ({len(photos)})"))
            photo_grid = QGridLayout()
            for i, url in enumerate(photos):
                full_url = url if url.startswith("http") else f"{API_BASE}{url}"
                img = QLabel("Loading...")
                img.setFixedSize(220, 220)
                img.setStyleSheet("border: 1px solid #E2E8F0; border-radius: 8px;")
                img.setCursor(Qt.PointingHandCursor)
                img.mousePressEvent = lambda e, u=full_url: QDesktopServices.openUrl(QUrl(u))
                QTimer.singleShot(100, lambda l=img, u=full_url: self.load_img(l, u))
                photo_grid.addWidget(img, i // 4, i % 4)
            layout.addLayout(photo_grid)

        scroll.setWidget(content)
        main_layout.addWidget(scroll)

        # Bottom Finish Button
        btn_lay = QHBoxLayout()
        btn_lay.setContentsMargins(0, 0, 40, 25)
        done_btn = QPushButton("Finish Review")
        done_btn.setFixedWidth(180)
        done_btn.setStyleSheet(STYLES["btn_gold"])
        done_btn.clicked.connect(self.accept)
        btn_lay.addStretch(); btn_lay.addWidget(done_btn)
        main_layout.addLayout(btn_lay)

    def create_line(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #E2E8F0;")
        return line

    def load_img(self, label, url):
        try:
            r = requests.get(url, timeout=5)
            pix = QPixmap()
            if pix.loadFromData(r.content):
                label.setPixmap(pix.scaled(220, 220, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
        except: label.setText("No Image")

class DailyLogsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.threadpool = QThreadPool()
        self.logs = []
        self.setup_ui()
        self.load_logs()
        QTimer.singleShot(30000, self.auto_refresh)

    def setup_ui(self):
        self.setStyleSheet(STYLES["page_bg"])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        header = QHBoxLayout()
        title_lbl = QLabel("Daily Site Logs")
        title_lbl.setStyleSheet(STYLES["header_title"])
        header.addWidget(title_lbl)
        header.addStretch()
        
        self.date_picker = QDateEdit()
        self.date_picker.setDate(QDate.currentDate())
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setStyleSheet(STYLES["input"])
        self.date_picker.dateChanged.connect(self.load_logs)
        header.addWidget(self.date_picker)
        
        refresh_btn = QPushButton("↻ Refresh")
        refresh_btn.setStyleSheet(STYLES["btn_gold"])
        refresh_btn.clicked.connect(self.load_logs)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        container = QFrame()
        container.setStyleSheet(STYLES["card"])
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20); shadow.setColor(QColor(0,0,0,15))
        container.setGraphicsEffect(shadow)
        
        cont_lay = QVBoxLayout(container)
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Worker Name", "Site Location", "Date", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setStyleSheet(STYLES["table"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.cellClicked.connect(self.show_detail)
        
        cont_lay.addWidget(self.table)
        layout.addWidget(container)

    def load_logs(self):
        date_str = self.date_picker.date().toString("yyyy-MM-dd")
        worker = Worker(date_str)
        worker.signals.finished.connect(self.display_logs)
        self.threadpool.start(worker)

    def display_logs(self, logs):
        self.logs = logs
        self.table.setRowCount(0)
        for log in logs:
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(f"#{log.get('id')}"))
            
            name_item = QTableWidgetItem(log.get("name", "Worker"))
            name_item.setFont(QFont("Segoe UI", 10, QFont.Bold))
            self.table.setItem(r, 1, name_item)
            
            site_item = QTableWidgetItem(log.get("site_name", "Unknown Site"))
            self.table.setItem(r, 2, site_item)
            
            self.table.setItem(r, 3, QTableWidgetItem(log.get("date")))
            
            status = QTableWidgetItem(log.get("weather", "Clear").title())
            status.setForeground(QColor("#B45309"))
            self.table.setItem(r, 4, status)

    def show_detail(self, row, col):
        if row < len(self.logs):
            LogDetailDialog(self.logs[row], self).exec_()

    def auto_refresh(self):
        self.load_logs()
        QTimer.singleShot(30000, self.auto_refresh)