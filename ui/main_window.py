# ui/main_window.py — YOUR ORIGINAL NAVBAR + NO AUTH + 100% WORKING
from PyQt5.QtWidgets import QMainWindow, QTabWidget
from PyQt5.QtCore import QTimer
from .pages.material_requests import MaterialRequestPage
from .pages.attendance import AttendancePage
from .pages.site_management import SiteManagementPage
from .pages.daily_logs import DailyLogsPage

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OBGGD MANAGER")
        self.setGeometry(100, 100, 1000, 700)

        # === YOUR ORIGINAL NAVBAR — EXACTLY AS YOU WROTE IT ===
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #ddd; border-radius: 8px; }
            QTabBar::tab {
                background: #f0f0f0;
                padding: 12px 20px;
                margin: 2px;
                border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            }
            QTabBar::tab:selected { background: #E67E22; color: white; font-weight: bold; }
        """)

        # NO TOKEN — ALL PAGES WORK WITHOUT AUTH
        self.material_page = MaterialRequestPage()
        self.attendance_page = AttendancePage()
        self.site_page = SiteManagementPage(parent=self)        # ← No token
        self.logs_page = DailyLogsPage()

        tabs.addTab(self.material_page, "Requests")
        tabs.addTab(self.attendance_page, "Attendance")
        tabs.addTab(self.logs_page, "Daily Logs")
        tabs.addTab(self.site_page, "Site & QR")

        self.setCentralWidget(tabs)

        # YOUR ORIGINAL REFRESH LOGIC — UNCHANGED
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(30000)

    def refresh(self):
        current_tab = self.centralWidget().currentIndex()
        if current_tab == 0:
            self.material_page.load_requests()
        elif current_tab == 1:
            self.attendance_page.load_data()
        elif current_tab == 2:
            self.logs_page.load_logs()
        elif current_tab == 3:
            self.site_page.load_sites()
            self.site_page.load_all_workers()

    