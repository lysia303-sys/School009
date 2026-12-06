"""
Main Application Window for Classroom Management System (ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន).
Features:
- Windows Desktop Application Styling (clean, professional, non-flashy)
- Top Menu Bar (ផ្ទាំងដើម, ទិន្នន័យ, របាយការណ៍, ជំនួយ)
- Header Banner with School Logo, Title, and Chalkboard illustration
- Left Navigation Sidebar with icons and Version 1.0.0 footer
- Central QStackedWidget for all views
- Bottom Status Bar with live date & time in Khmer and system status indicator
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QStackedWidget, QMenuBar, QMenu, QStatusBar,
    QFrame, QButtonGroup, QApplication, QSizePolicy
)
from PySide6.QtGui import (
    QFont, QColor, QPixmap, QIcon, QAction, QPainter, QLinearGradient
)
from PySide6.QtCore import Qt, QTimer, QDateTime, QDate, QTime, QThread, Signal

import os
import cloud_sync
from ui.icons import (
    create_home_icon, create_users_icon, create_attendance_icon,
    create_scores_icon, create_calendar_icon, create_report_icon,
    create_settings_icon, create_info_icon, create_status_dot,
    create_action_icon
)
from ui.dashboard_page import DashboardPage
from ui.student_page import StudentPage
from ui.attendance_page import AttendancePage
from ui.score_page import ScorePage
from ui.timetable_page import TimetablePage
from ui.report_page import ReportPage
from ui.settings_page import SettingsPage
from ui.dialogs import AboutDialog

class HeaderBanner(QFrame):
    """Header Banner matching the reference image."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(110)
        self.setObjectName("headerBanner")
        self.banner_pixmap = None
        banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets', 'banner.png')
        if os.path.exists(banner_path):
            self.banner_pixmap = QPixmap(banner_path)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w = self.width()
        h = self.height()

        # Background gradient matching banner edge colors
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor('#d6e8fb'))
        grad.setColorAt(0.5, QColor('#eaf3fd'))
        grad.setColorAt(1.0, QColor('#d8ebfc'))
        p.fillRect(0, 0, w, h, grad)

        if self.banner_pixmap and not self.banner_pixmap.isNull():
            # Scale to fit banner height and draw centered
            bw = self.banner_pixmap.width()
            bh = self.banner_pixmap.height()
            scaled_w = int(bw * (h / float(bh)))
            if scaled_w > w:
                scaled_pix = self.banner_pixmap.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                p.drawPixmap(0, 0, scaled_pix)
            else:
                scaled_pix = self.banner_pixmap.scaled(scaled_w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                x_offset = (w - scaled_pix.width()) // 2
                p.drawPixmap(x_offset, 0, scaled_pix)

        # Bottom 1px divider
        p.setPen(QColor('#b8d6f7'))
        p.drawLine(0, h - 1, w, h - 1)
        p.end()

class NavButton(QPushButton):
    """Left sidebar navigation button with active state styling."""
    def __init__(self, text, icon, parent=None):
        super().__init__(text, parent)
        self.setIcon(icon)
        self.setIconSize(self.iconSize())
        self.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.setCheckable(True)
        self.setFixedHeight(44)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding-left: 14px;
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                color: #1e293b;
                margin: 2px 8px;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                color: #0f172a;
            }
            QPushButton:checked {
                background-color: #cce3fd;
                border: 1.5px solid #90caf9;
                color: #0d47a1;
            }
        """)

class CloudSyncWorker(QThread):
    finished_sync = Signal(bool, str, bool)

    def run(self):
        ok, msg, changed = cloud_sync.sync_now()
        self.finished_sync.emit(ok, msg, changed)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Classroom Manager")
        self.resize(1120, 720)
        self.setMinimumSize(960, 620)
        self._sync_worker = None
        self._pending_resync = False
        self._manual_sync_feedback = False
        
        # Application icon
        app_icon = create_home_icon('#0078d4', 32)
        self.setWindowIcon(app_icon)

        self.init_ui()
        self.init_menu_bar()
        self.init_status_bar()
        self.init_cloud_sync()

    def init_ui(self):
        # Central Container
        central_widget = QWidget()
        central_widget.setStyleSheet("background-color: #f8fafc;")
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Top Header Banner
        self.banner = HeaderBanner()
        root_layout.addWidget(self.banner)

        # 2. Body Area (Sidebar on Left, StackedWidget on Right)
        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # Sidebar Frame
        sidebar_frame = QFrame()
        sidebar_frame.setObjectName("sidebarFrame")
        sidebar_frame.setFixedWidth(200)
        sidebar_frame.setStyleSheet("""
            QFrame#sidebarFrame {
                background-color: #edf2f7;
                border-right: 1.5px solid #cbd5e1;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar_frame)
        sidebar_layout.setContentsMargins(0, 8, 0, 8)
        sidebar_layout.setSpacing(3)

        self.btn_group = QButtonGroup(self)
        self.btn_group.setExclusive(True)

        # Sidebar navigation items
        self.btn_dashboard = NavButton(" ផ្ទាំងដើម", create_home_icon('#1976d2', 22))
        self.btn_students = NavButton(" គ្រប់គ្រងសិស្ស", create_users_icon('#16a34a', 22))
        self.btn_attendance = NavButton(" វត្តមានសិស្ស", create_attendance_icon('#16a34a', 22))
        self.btn_scores = NavButton(" ពិន្ទុ និងចំណាត់ថ្នាក់", create_scores_icon('#ea580c', 22))
        self.btn_timetable = NavButton(" កាលវិភាគ", create_calendar_icon('#0284c7', 22))
        self.btn_reports = NavButton(" របាយការណ៍", create_report_icon('#2563eb', 22))
        self.btn_settings = NavButton(" ការកំណត់", create_settings_icon('#475569', 22))

        nav_buttons = [
            self.btn_dashboard, self.btn_students, self.btn_attendance,
            self.btn_scores, self.btn_timetable, self.btn_reports, self.btn_settings
        ]

        for idx, btn in enumerate(nav_buttons):
            self.btn_group.addButton(btn, idx)
            sidebar_layout.addWidget(btn)
            btn.clicked.connect(lambda checked, i=idx: self.switch_page(i))

        # Bottom spacer
        sidebar_layout.addStretch()

        # Bottom Info Button: អំពីកម្មវិធី / Version 1.0.0
        about_frame = QFrame()
        about_frame.setStyleSheet("border-top: 1px solid #cbd5e1; margin-top: 6px;")
        ab_l = QVBoxLayout(about_frame)
        ab_l.setContentsMargins(6, 6, 6, 6)
        ab_l.setSpacing(1)

        self.btn_about = QPushButton(" អំពីកម្មវិធី")
        self.btn_about.setIcon(create_info_icon('#0078d4', 20))
        self.btn_about.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        self.btn_about.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding-left: 12px;
                background-color: transparent;
                border: none;
                color: #0078d4;
                height: 28px;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-radius: 4px;
            }
        """)
        self.btn_about.clicked.connect(self.show_about_dialog)
        ab_l.addWidget(self.btn_about)

        ver_lbl = QLabel("Version 1.0.0")
        ver_lbl.setFont(QFont('Segoe UI', 8))
        ver_lbl.setStyleSheet("color: #64748b; padding-left: 36px;")
        ab_l.addWidget(ver_lbl)

        sidebar_layout.addWidget(about_frame)
        body_layout.addWidget(sidebar_frame)

        # Central Stacked Pages
        self.stacked_widget = QStackedWidget()
        self.dashboard_page = DashboardPage()
        self.student_page = StudentPage()
        self.attendance_page = AttendancePage()
        self.score_page = ScorePage()
        self.timetable_page = TimetablePage()
        self.report_page = ReportPage()
        self.settings_page = SettingsPage()

        self.stacked_widget.addWidget(self.dashboard_page)   # 0
        self.stacked_widget.addWidget(self.student_page)     # 1
        self.stacked_widget.addWidget(self.attendance_page)  # 2
        self.stacked_widget.addWidget(self.score_page)       # 3
        self.stacked_widget.addWidget(self.timetable_page)   # 4
        self.stacked_widget.addWidget(self.report_page)      # 5
        self.stacked_widget.addWidget(self.settings_page)    # 6

        body_layout.addWidget(self.stacked_widget, 1)
        root_layout.addLayout(body_layout, 1)

        # Connect inter-page signals
        self.student_page.data_changed.connect(self.on_data_mutated)
        self.attendance_page.attendance_saved.connect(self.on_attendance_saved)
        self.score_page.scores_updated.connect(self.on_data_mutated)
        self.timetable_page.timetable_updated.connect(self.on_data_mutated)
        self.settings_page.settings_changed.connect(self.on_data_mutated)
        self.settings_page.cloud_config_changed.connect(self.update_cloud_status_indicator)
        self.settings_page.sync_requested.connect(lambda: self.trigger_cloud_sync(manual=True))

        # Set initial page
        self.btn_dashboard.setChecked(True)
        self.stacked_widget.setCurrentIndex(0)

    def init_menu_bar(self):
        menubar = self.menuBar()
        menubar.setFont(QFont('Kantumruy Pro', 9))
        menubar.setStyleSheet("""
            QMenuBar {
                background-color: #f1f5f9;
                color: #0f172a;
                border-bottom: 1px solid #cbd5e1;
                padding: 2px 4px;
            }
            QMenuBar::item {
                padding: 4px 10px;
                background: transparent;
            }
            QMenuBar::item:selected {
                background-color: #e2e8f0;
                border-radius: 4px;
            }
            QMenu {
                background-color: #ffffff;
                border: 1px solid #cbd5e1;
                padding: 4px 0px;
                color: #0f172a;
            }
            QMenu::item {
                padding: 6px 24px 6px 14px;
                color: #0f172a;
                background-color: transparent;
                font-family: 'Kantumruy Pro';
            }
            QMenu::item:selected, QMenu::item:hover {
                background-color: #0078d4;
                color: #ffffff;
            }
            QMenu::separator {
                height: 1px;
                background-color: #e2e8f0;
                margin: 4px 6px;
            }
        """)

        # 1. ផ្ទាំងដើម Menu
        home_menu = menubar.addMenu("ផ្ទាំងដើម")
        act_home = QAction("ទៅកាន់ផ្ទាំងដើម", self)
        act_home.triggered.connect(lambda: self.switch_page(0))
        home_menu.addAction(act_home)
        act_refresh = QAction("ធ្វើបច្ចុប្បន្នភាពទិន្នន័យ", self)
        act_refresh.triggered.connect(self.sync_all_data)
        home_menu.addAction(act_refresh)
        act_cloud_sync = QAction("Sync ទិន្នន័យ Cloud ឥឡូវនេះ", self)
        act_cloud_sync.triggered.connect(lambda: self.trigger_cloud_sync(manual=True))
        home_menu.addAction(act_cloud_sync)
        home_menu.addSeparator()
        act_exit = QAction("ចាកចេញ", self)
        act_exit.triggered.connect(self.close)
        home_menu.addAction(act_exit)

        # 2. ទិន្នន័យ Menu
        data_menu = menubar.addMenu("ទិន្នន័យ")
        act_stu = QAction("គ្រប់គ្រងបញ្ជីសិស្ស", self)
        act_stu.triggered.connect(lambda: self.switch_page(1))
        data_menu.addAction(act_stu)

        act_att = QAction("កត់ត្រាវត្តមានសិស្ស", self)
        act_att.triggered.connect(lambda: self.switch_page(2))
        data_menu.addAction(act_att)

        act_score = QAction("គ្រប់គ្រងពិន្ទុ និងចំណាត់ថ្នាក់", self)
        act_score.triggered.connect(lambda: self.switch_page(3))
        data_menu.addAction(act_score)

        act_tt = QAction("កាលវិភាគបង្រៀន", self)
        act_tt.triggered.connect(lambda: self.switch_page(4))
        data_menu.addAction(act_tt)

        # 3. របាយការណ៍ Menu
        report_menu = menubar.addMenu("របាយការណ៍")
        act_rep = QAction("របាយការណ៍ និងស្ថិតិទូទៅ", self)
        act_rep.triggered.connect(lambda: self.switch_page(5))
        report_menu.addAction(act_rep)

        # 4. ជំនួយ Menu
        help_menu = menubar.addMenu("ជំនួយ")
        act_set = QAction("ការកំណត់ប្រព័ន្ធ", self)
        act_set.triggered.connect(lambda: self.switch_page(6))
        help_menu.addAction(act_set)
        help_menu.addSeparator()
        act_about = QAction("អំពីកម្មវិធី (About)", self)
        act_about.triggered.connect(self.show_about_dialog)
        help_menu.addAction(act_about)

    def init_status_bar(self):
        status_bar = self.statusBar()
        status_bar.setFont(QFont('Kantumruy Pro', 9))
        status_bar.setStyleSheet("""
            QStatusBar {
                background-color: #f1f5f9;
                color: #334155;
                border-top: 1px solid #cbd5e1;
                padding: 3px 10px;
            }
        """)

        # Left status: Calendar & Clock
        self.date_time_lbl = QLabel()
        self.date_time_lbl.setFont(QFont('Kantumruy Pro', 9))
        self.date_time_lbl.setStyleSheet("color: #1e293b;")
        status_bar.addWidget(self.date_time_lbl)

        # Right status: System & Cloud Sync indicator
        status_widget = QWidget()
        s_layout = QHBoxLayout(status_widget)
        s_layout.setContentsMargins(0, 0, 10, 0)
        s_layout.setSpacing(6)

        self.cloud_dot_lbl = QLabel()
        self.cloud_dot_lbl.setPixmap(create_status_dot('#16a34a', 16))
        
        self.cloud_status_lbl = QLabel("ប្រព័ន្ធដំណើរការធម្មតា")
        self.cloud_status_lbl.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        self.cloud_status_lbl.setStyleSheet("color: #166534;")

        self.quick_sync_btn = QPushButton(" ☁ Sync")
        self.quick_sync_btn.setFont(QFont('Kantumruy Pro', 8, QFont.Bold))
        self.quick_sync_btn.setCursor(Qt.PointingHandCursor)
        self.quick_sync_btn.setStyleSheet("""
            QPushButton {
                background-color: #e0f2fe;
                color: #0369a1;
                border: 1px solid #bae6fd;
                border-radius: 4px;
                padding: 2px 8px;
            }
            QPushButton:hover {
                background-color: #bae6fd;
            }
        """)
        self.quick_sync_btn.clicked.connect(lambda: self.trigger_cloud_sync(manual=True))

        s_layout.addWidget(self.cloud_dot_lbl)
        s_layout.addWidget(self.cloud_status_lbl)
        s_layout.addWidget(self.quick_sync_btn)
        status_bar.addPermanentWidget(status_widget)

        # Setup clock timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

    def update_clock(self):
        now = QDateTime.currentDateTime()
        d = now.date()
        t = now.time()

        # Khmer Date & Time matching screenshot:
        # "ថ្ងៃនេះ : 21 ខែ 11 ឆ្នាំ 2026   ម៉ោង : 10:30:15 AM"
        ampm = "AM" if t.hour() < 12 else "PM"
        hour_12 = t.hour() % 12
        if hour_12 == 0:
            hour_12 = 12

        date_str = f"📅  ថ្ងៃនេះ : {d.day():02d} ខែ {d.month():02d} ឆ្នាំ {d.year()}   ម៉ោង : {hour_12:02d}:{t.minute():02d}:{t.second():02d} {ampm}"
        self.date_time_lbl.setText(date_str)

    def switch_page(self, index):
        self.stacked_widget.setCurrentIndex(index)
        buttons = [
            self.btn_dashboard, self.btn_students, self.btn_attendance,
            self.btn_scores, self.btn_timetable, self.btn_reports, self.btn_settings
        ]
        if 0 <= index < len(buttons):
            buttons[index].setChecked(True)

        # Flush any pending auto-saves before leaving page
        self.attendance_page.flush_pending_save()

        # Refresh page content
        if index == 0:
            self.dashboard_page.populate_classes()
            self.dashboard_page.refresh_data()
        elif index == 1:
            self.student_page.populate_class_filter()
            self.student_page.load_students()
        elif index == 2:
            self.attendance_page.populate_classes()
            self.attendance_page.load_attendance()
        elif index == 3:
            self.score_page.populate_classes()
            self.score_page.load_scores()
        elif index == 4:
            self.timetable_page.populate_classes()
            self.timetable_page.load_timetable()
        elif index == 5:
            self.report_page.populate_classes()
            self.report_page.load_report_data()
        elif index == 6:
            self.settings_page.load_settings()

    def init_cloud_sync(self):
        self.cloud_sync_timer = QTimer(self)
        self.cloud_sync_timer.setSingleShot(True)
        self.cloud_sync_timer.setInterval(1500)
        self.cloud_sync_timer.timeout.connect(lambda: self.trigger_cloud_sync(manual=False))

        self.periodic_sync_timer = QTimer(self)
        self.periodic_sync_timer.setInterval(60000)
        self.periodic_sync_timer.timeout.connect(self._on_periodic_sync)
        self.periodic_sync_timer.start()

        self.update_cloud_status_indicator()
        cfg = cloud_sync.load_cloud_config()
        if cloud_sync.is_configured(cfg) and cfg.get('auto_sync', True):
            QTimer.singleShot(600, lambda: self.trigger_cloud_sync(manual=False))

    def update_cloud_status_indicator(self):
        cfg = cloud_sync.load_cloud_config()
        if not cloud_sync.is_configured(cfg):
            self.cloud_dot_lbl.setPixmap(create_status_dot('#64748b', 16))
            self.cloud_status_lbl.setText("រក្សាទុកក្នុងម៉ាស៊ីន (មិនទាន់កំណត់ Cloud)")
            self.cloud_status_lbl.setStyleSheet("color: #475569;")
        else:
            last_s = cfg.get('last_sync')
            suffix = f" ({last_s[-8:]})" if last_s else ""
            self.cloud_dot_lbl.setPixmap(create_status_dot('#16a34a', 16))
            self.cloud_status_lbl.setText(f"Cloud Sync: រួចរាល់{suffix}")
            self.cloud_status_lbl.setStyleSheet("color: #166534;")

    def schedule_cloud_sync(self):
        cfg = cloud_sync.load_cloud_config()
        if cloud_sync.is_configured(cfg) and cfg.get('auto_sync', True):
            self.cloud_sync_timer.start()

    def _on_periodic_sync(self):
        cfg = cloud_sync.load_cloud_config()
        if cloud_sync.is_configured(cfg) and cfg.get('auto_sync', True):
            self.trigger_cloud_sync(manual=False)

    def trigger_cloud_sync(self, manual=False):
        cfg = cloud_sync.load_cloud_config()
        if not cloud_sync.is_configured(cfg):
            if manual:
                self.switch_page(6)
            return

        if self._sync_worker is not None and self._sync_worker.isRunning():
            self._pending_resync = True
            return

        self._manual_sync_feedback = manual
        self.cloud_dot_lbl.setPixmap(create_status_dot('#0284c7', 16))
        self.cloud_status_lbl.setText("កំពុង Sync Cloud...")
        self.cloud_status_lbl.setStyleSheet("color: #0369a1;")
        self.quick_sync_btn.setEnabled(False)

        self._sync_worker = CloudSyncWorker(self)
        self._sync_worker.finished_sync.connect(self._on_cloud_sync_finished)
        self._sync_worker.start()

    def _on_cloud_sync_finished(self, ok, msg, changed_local):
        self.quick_sync_btn.setEnabled(True)
        if ok:
            self.update_cloud_status_indicator()
            if hasattr(self, 'settings_page'):
                self.settings_page.refresh_cloud_info_label()
            if changed_local:
                skip_att = (
                    self.stacked_widget.currentIndex() == 2
                    and self.attendance_page.auto_save_timer.isActive()
                )
                self.sync_all_data(skip_attendance=skip_att)
        else:
            self.cloud_dot_lbl.setPixmap(create_status_dot('#d97706', 16))
            self.cloud_status_lbl.setText("Cloud ក្រៅបណ្តាញ (រក្សាទុកក្នុងម៉ាស៊ីន)")
            self.cloud_status_lbl.setStyleSheet("color: #b45309;")

        if self._manual_sync_feedback:
            from PySide6.QtWidgets import QMessageBox
            if ok:
                QMessageBox.information(self, "Cloud Sync", msg)
            else:
                QMessageBox.warning(self, "Cloud Sync", msg)
            self._manual_sync_feedback = False

        if self._pending_resync:
            self._pending_resync = False
            self.trigger_cloud_sync(manual=False)

    def on_data_mutated(self):
        self.sync_all_data()
        self.schedule_cloud_sync()

    def on_attendance_saved(self):
        self.dashboard_page.populate_classes()
        self.dashboard_page.refresh_data()
        self.report_page.populate_classes()
        self.report_page.load_report_data()
        self.schedule_cloud_sync()

    def sync_all_data(self, skip_attendance=False):
        self.dashboard_page.populate_classes()
        self.dashboard_page.refresh_data()
        self.student_page.populate_class_filter()
        self.student_page.load_students()
        if not skip_attendance:
            self.attendance_page.populate_classes()
            self.attendance_page.load_attendance()
        self.score_page.populate_classes()
        self.score_page.load_scores()
        self.timetable_page.populate_classes()
        self.timetable_page.load_timetable()
        self.report_page.populate_classes()
        self.report_page.load_report_data()

    def closeEvent(self, event):
        self.attendance_page.flush_pending_save()
        if hasattr(self, 'cloud_sync_timer'):
            self.cloud_sync_timer.stop()
        if hasattr(self, 'periodic_sync_timer'):
            self.periodic_sync_timer.stop()
        if self._sync_worker is not None and self._sync_worker.isRunning():
            self._sync_worker.wait(3000)
        cfg = cloud_sync.load_cloud_config()
        if cloud_sync.is_configured(cfg) and cfg.get('auto_sync', True):
            try:
                cloud_sync.sync_now()
            except Exception:
                pass
        super().closeEvent(event)

    def show_about_dialog(self):
        dialog = AboutDialog(self)
        dialog.exec()
