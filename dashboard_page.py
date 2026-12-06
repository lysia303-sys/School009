"""
Dashboard Page (ផ្ទាំងដើម) for Classroom Management System.
Matches the reference image with 4 summary cards, live student list, and attendance bar chart.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QFrame, QComboBox, QPushButton
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, Signal

from ui.icons import (
    create_users_badge_icon, create_check_badge_icon,
    create_cross_badge_icon, create_trophy_icon,
    create_report_icon, create_action_icon
)
from ui.custom_chart import AttendanceBarChart
import database

class StatCard(QFrame):
    def __init__(self, icon_pixmap, number_str, label_str, bg_color, border_color, text_color, parent=None):
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setStyleSheet(f"""
            QFrame#statCard {{
                background-color: {bg_color};
                border: 1.5px solid {border_color};
                border-radius: 8px;
            }}
        """)
        self.setFixedHeight(88)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        # Icon
        self.icon_lbl = QLabel()
        self.icon_lbl.setPixmap(icon_pixmap.scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.icon_lbl.setFixedSize(48, 48)
        self.icon_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.icon_lbl)

        # Numbers & Text
        val_layout = QVBoxLayout()
        val_layout.setSpacing(2)
        val_layout.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)

        self.num_lbl = QLabel(number_str)
        self.num_lbl.setFont(QFont('Segoe UI', 20, QFont.Bold))
        self.num_lbl.setStyleSheet(f"color: {text_color}; background: transparent;")
        val_layout.addWidget(self.num_lbl)

        self.text_lbl = QLabel(label_str)
        self.text_lbl.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.text_lbl.setStyleSheet(f"color: {text_color}; background: transparent;")
        val_layout.addWidget(self.text_lbl)

        layout.addLayout(val_layout)
        layout.addStretch()

    def update_values(self, number_str):
        self.num_lbl.setText(str(number_str))

class DashboardPage(QWidget):
    # Signals to navigate to other tabs
    navigate_to_students = Signal()
    navigate_to_attendance = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_class = 'ថ្នាក់ទី 6A'
        self.init_ui()
        self.refresh_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 10, 12, 10)
        main_layout.setSpacing(10)

        # Top Section: ស្ថិតិសង្ខេប Title with Class Switcher
        top_header_layout = QHBoxLayout()
        
        # Icon + Title
        title_icon = QLabel()
        title_icon.setPixmap(create_action_icon('save', '#1565c0', 22).pixmap(22, 22))
        
        title_lbl = QLabel("ស្ថិតិសង្ខេប")
        title_lbl.setFont(QFont('Kantumruy Pro', 13, QFont.Bold))
        title_lbl.setStyleSheet("color: #0f172a;")
        
        top_header_layout.addWidget(title_icon)
        top_header_layout.addWidget(title_lbl)
        top_header_layout.addStretch()

        # Class Switcher
        class_lbl = QLabel("ជ្រើសរើសថ្នាក់ :")
        class_lbl.setFont(QFont('Kantumruy Pro', 10))
        self.class_combo = QComboBox()
        self.class_combo.setFont(QFont('Kantumruy Pro', 10))
        self.class_combo.setMinimumWidth(130)
        self.class_combo.currentIndexChanged.connect(self.on_class_changed)
        
        refresh_btn = QPushButton(" ធ្វើបច្ចុប្បន្នភាព")
        refresh_btn.setIcon(create_action_icon('refresh', '#1565c0', 16))
        refresh_btn.setFont(QFont('Kantumruy Pro', 9))
        refresh_btn.clicked.connect(self.refresh_data)

        top_header_layout.addWidget(class_lbl)
        top_header_layout.addWidget(self.class_combo)
        top_header_layout.addWidget(refresh_btn)

        main_layout.addLayout(top_header_layout)

        # 4 Stat Cards
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(10)

        # 1. Total (Blue)
        self.card_total = StatCard(
            create_users_badge_icon(48), "47", "ចំនួនសិស្សសរុប",
            "#e1f0fe", "#b8daf9", "#0d47a1"
        )
        # 2. Present (Green)
        self.card_present = StatCard(
            create_check_badge_icon(48), "45", "មានវត្តមាន",
            "#e6f9ed", "#bbf0cd", "#1b5e20"
        )
        # 3. Absent (Red)
        self.card_absent = StatCard(
            create_cross_badge_icon(48), "2", "អវត្តមាន",
            "#ffebee", "#ffd0d5", "#b71c1c"
        )
        # 4. Average Score (Purple)
        self.card_avg = StatCard(
            create_trophy_icon('#8e24aa', 48), "85.6", "មធ្យមភាគ (%)",
            "#f3e8ff", "#e3cffc", "#4a148c"
        )

        cards_layout.addWidget(self.card_total)
        cards_layout.addWidget(self.card_present)
        cards_layout.addWidget(self.card_absent)
        cards_layout.addWidget(self.card_avg)

        main_layout.addLayout(cards_layout)

        # Middle Content Section: Split into Left (Student List) and Right (Bar Chart)
        middle_layout = QHBoxLayout()
        middle_layout.setSpacing(10)

        # ==========================================
        # Left Box: បញ្ជីសិស្ស
        # ==========================================
        left_box = QFrame()
        left_box.setObjectName("studentBox")
        left_box.setStyleSheet("""
            QFrame#studentBox {
                background: white;
                border: 1.5px solid #cbd5e1;
                border-radius: 6px;
            }
        """)
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        # Header bar of table
        table_hdr = QFrame()
        table_hdr.setStyleSheet("background: #0078d4; border-top-left-radius: 5px; border-top-right-radius: 5px;")
        table_hdr.setFixedHeight(34)
        th_layout = QHBoxLayout(table_hdr)
        th_layout.setContentsMargins(10, 0, 10, 0)
        
        self.table_title_lbl = QLabel(f"បញ្ជីសិស្ស ({self.current_class})")
        self.table_title_lbl.setFont(QFont('Kantumruy Pro', 11, QFont.Bold))
        self.table_title_lbl.setStyleSheet("color: white;")
        th_layout.addWidget(self.table_title_lbl)
        th_layout.addStretch()

        left_layout.addWidget(table_hdr)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ល.រ", "ឈ្មោះសិស្ស", "ភេទ", "ស្ថានភាព"])
        self.table.setFont(QFont('Kantumruy Pro', 10))
        self.table.horizontalHeader().setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        # Adjust column widths
        self.table.setColumnWidth(0, 48)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setColumnWidth(2, 60)
        self.table.setColumnWidth(3, 110)

        self.table.setStyleSheet("""
            QTableWidget {
                border: none;
                background-color: white;
                gridline-color: #f1f5f9;
                alternate-background-color: #f8fafc;
                font-size: 10pt;
            }
            QHeaderView::section {
                background-color: #f8fafc;
                color: #1e293b;
                padding: 6px;
                border: none;
                border-bottom: 1.5px solid #cbd5e1;
                border-right: 1px solid #e2e8f0;
                font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
                font-size: 10pt;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 4px 6px;
                border-bottom: 1px solid #f1f5f9;
                font-size: 10pt;
            }
            QTableWidget::item:selected {
                background-color: #e0f2fe;
                color: #0f172a;
            }
        """)

        left_layout.addWidget(self.table)
        middle_layout.addWidget(left_box, 55)

        # ==========================================
        # Right Box: ក្រាហ្វិកសង្ខេប
        # ==========================================
        right_box = QFrame()
        right_box.setObjectName("chartBox")
        right_box.setStyleSheet("""
            QFrame#chartBox {
                background: white;
                border: 1.5px solid #cbd5e1;
                border-radius: 6px;
            }
        """)
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Header bar of chart
        chart_hdr = QFrame()
        chart_hdr.setStyleSheet("background: #0078d4; border-top-left-radius: 5px; border-top-right-radius: 5px;")
        chart_hdr.setFixedHeight(34)
        ch_layout = QHBoxLayout(chart_hdr)
        ch_layout.setContentsMargins(10, 0, 10, 0)
        
        chart_title_hdr = QLabel("ក្រាហ្វិកសង្ខេប")
        chart_title_hdr.setFont(QFont('Kantumruy Pro', 11, QFont.Bold))
        chart_title_hdr.setStyleSheet("color: white;")
        ch_layout.addWidget(chart_title_hdr)
        ch_layout.addStretch()

        right_layout.addWidget(chart_hdr)

        # Chart Widget
        self.chart = AttendanceBarChart()
        right_layout.addWidget(self.chart)

        middle_layout.addWidget(right_box, 45)

        main_layout.addLayout(middle_layout)

    def populate_classes(self):
        classes = database.get_classes()
        self.class_combo.blockSignals(True)
        self.class_combo.clear()
        self.class_combo.addItem("ទាំងអស់")
        for c in classes:
            self.class_combo.addItem(c['name'])
        
        idx = self.class_combo.findText(self.current_class)
        if idx >= 0:
            self.class_combo.setCurrentIndex(idx)
        elif self.class_combo.count() > 0:
            self.class_combo.setCurrentIndex(0)
            self.current_class = self.class_combo.currentText()
            self.table_title_lbl.setText(f"បញ្ជីសិស្ស ({self.current_class})")
        else:
            self.current_class = ""
            self.table_title_lbl.setText("បញ្ជីសិស្ស")
        self.class_combo.blockSignals(False)

    def on_class_changed(self, idx):
        cls_name = self.class_combo.currentText()
        if cls_name:
            self.current_class = cls_name
            self.table_title_lbl.setText(f"បញ្ជីសិស្ស ({self.current_class})")
            self.refresh_data()

    def refresh_data(self):
        self.populate_classes()
        stats = database.get_dashboard_stats(self.current_class)

        # Update cards
        self.card_total.update_values(stats['total'])
        self.card_present.update_values(stats['present'])
        self.card_absent.update_values(stats['absent'])
        self.card_avg.update_values(stats['avg_score'])

        # Update Chart
        self.chart.set_data(stats['present'], stats['absent'], stats['total'])

        # Populate Student Table
        students = stats['students']
        self.table.setRowCount(len(students))

        for row_idx, stu in enumerate(students):
            # No.
            no_item = QTableWidgetItem(str(row_idx + 1))
            no_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 0, no_item)

            # Name
            name_item = QTableWidgetItem(stu['khmer_name'])
            name_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.table.setItem(row_idx, 1, name_item)

            # Gender
            gender_item = QTableWidgetItem(stu['gender'])
            gender_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 2, gender_item)

            # Status Badge Pill
            status_str = stu['status']
            badge = QLabel(status_str)
            badge.setAlignment(Qt.AlignCenter)
            badge.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
            
            if status_str == 'មានវត្តមាន':
                badge.setStyleSheet("""
                    background-color: #d1fae5;
                    color: #065f46;
                    border: 1px solid #a7f3d0;
                    border-radius: 11px;
                    padding: 2px 8px;
                    margin: 3px 6px;
                """)
            elif status_str == 'អវត្តមាន':
                badge.setStyleSheet("""
                    background-color: #fee2e2;
                    color: #991b1b;
                    border: 1px solid #fecaca;
                    border-radius: 11px;
                    padding: 2px 8px;
                    margin: 3px 6px;
                """)
            else: # ច្បាប់
                badge.setStyleSheet("""
                    background-color: #fef3c7;
                    color: #92400e;
                    border: 1px solid #fde68a;
                    border-radius: 11px;
                    padding: 2px 8px;
                    margin: 3px 6px;
                """)

            self.table.setCellWidget(row_idx, 3, badge)
            self.table.setRowHeight(row_idx, 34)
            self.table.setRowHeight(row_idx, 32)
