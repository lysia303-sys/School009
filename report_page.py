"""
Reports & Analytics Page (របាយការណ៍) for Classroom Management System.
Features:
- Academic summary metrics
- Top outstanding students (តារាងកិត្តិយស - Top 10)
- Grade distribution chart
- Export consolidated report
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QFrame, QMessageBox, QFileDialog, QSplitter
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt

from ui.icons import create_action_icon, create_trophy_icon
from ui.custom_chart import GradeDistributionChart
import database
import csv

class ReportPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.load_report_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(10)

        # Header Title
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("របាយការណ៍ និងស្ថិតិទូទៅ")
        title_lbl.setFont(QFont('Kantumruy Pro', 13, QFont.Bold))
        title_lbl.setStyleSheet("color: #0078d4;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        main_layout.addLayout(hdr_layout)

        # Toolbar
        toolbar = QFrame()
        toolbar.setStyleSheet("""
            QFrame {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 6px;
            }
        """)
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(6, 4, 6, 4)
        tb_layout.setSpacing(8)

        tb_layout.addWidget(QLabel("ថ្នាក់ :"))
        self.class_combo = QComboBox()
        self.class_combo.setFont(QFont('Kantumruy Pro', 9))
        self.class_combo.setMinimumWidth(120)
        self.class_combo.currentIndexChanged.connect(self.load_report_data)
        tb_layout.addWidget(self.class_combo)

        tb_layout.addWidget(QLabel("សម័យប្រឡង :"))
        self.exam_combo = QComboBox()
        self.exam_combo.setFont(QFont('Kantumruy Pro', 9))
        self.exam_combo.setMinimumWidth(130)
        self.exam_combo.addItems(["ខែវិច្ឆិកា", "ខែធ្នូ", "ប្រចាំឆមាសទី១", "ប្រចាំឆមាសទី២"])
        self.exam_combo.currentIndexChanged.connect(self.load_report_data)
        tb_layout.addWidget(self.exam_combo)

        tb_layout.addStretch()

        self.export_btn = QPushButton(" នាំចេញរបាយការណ៍ (CSV)")
        self.export_btn.setIcon(create_action_icon('export', '#0f172a', 14))
        self.export_btn.setFont(QFont('Kantumruy Pro', 9))
        self.export_btn.clicked.connect(self.export_report)
        tb_layout.addWidget(self.export_btn)

        main_layout.addWidget(toolbar)

        # KPI Metrics Cards
        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(10)

        def make_kpi(title, val_str, color, bg):
            f = QFrame()
            f.setStyleSheet(f"background-color: {bg}; border: 1.5px solid {color}; border-radius: 6px;")
            l = QVBoxLayout(f)
            l.setContentsMargins(12, 8, 12, 8)
            v_lbl = QLabel(val_str)
            v_lbl.setFont(QFont('Segoe UI', 18, QFont.Bold))
            v_lbl.setStyleSheet(f"color: {color};")
            t_lbl = QLabel(title)
            t_lbl.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
            t_lbl.setStyleSheet(f"color: {color};")
            l.addWidget(v_lbl)
            l.addWidget(t_lbl)
            return f, v_lbl

        self.kpi1_frame, self.kpi_total_lbl = make_kpi("សិស្សសរុប", "47", "#0d47a1", "#e1f0fe")
        self.kpi2_frame, self.kpi_att_lbl = make_kpi("អត្រាវត្តមានមធ្យម", "95.7%", "#1b5e20", "#e6f9ed")
        self.kpi3_frame, self.kpi_avg_lbl = make_kpi("មធ្យមភាគថ្នាក់", "85.6", "#4a148c", "#f3e8ff")
        self.kpi4_frame, self.kpi_top_lbl = make_kpi("សិស្សនិទ្ទេស A", "12", "#c2410c", "#ffedd5")

        kpi_layout.addWidget(self.kpi1_frame)
        kpi_layout.addWidget(self.kpi2_frame)
        kpi_layout.addWidget(self.kpi3_frame)
        kpi_layout.addWidget(self.kpi4_frame)

        main_layout.addLayout(kpi_layout)

        # Content Splitter (Top Students Table on Left, Grade Chart on Right)
        content_layout = QHBoxLayout()
        content_layout.setSpacing(10)

        # Left: Top Outstanding Students
        left_box = QFrame()
        left_box.setStyleSheet("background: white; border: 1.5px solid #cbd5e1; border-radius: 6px;")
        l_vbox = QVBoxLayout(left_box)
        l_vbox.setContentsMargins(0, 0, 0, 0)
        l_vbox.setSpacing(0)

        top_hdr = QFrame()
        top_hdr.setStyleSheet("background: #0078d4; border-top-left-radius: 5px; border-top-right-radius: 5px;")
        top_hdr.setFixedHeight(34)
        th_l = QHBoxLayout(top_hdr)
        th_l.setContentsMargins(10, 0, 10, 0)
        t_title = QLabel("🏆 តារាងកិត្តិយសសិស្សឆ្នើម (Top 10)")
        t_title.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        t_title.setStyleSheet("color: white;")
        th_l.addWidget(t_title)
        l_vbox.addWidget(top_hdr)

        self.top_table = QTableWidget()
        self.top_table.setColumnCount(5)
        self.top_table.setHorizontalHeaderLabels(["ចំណាត់ថ្នាក់", "អត្តលេខ", "ឈ្មោះសិស្ស", "មធ្យមភាគ", "និទ្ទេស"])
        self.top_table.setFont(QFont('Kantumruy Pro', 10))
        self.top_table.horizontalHeader().setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.top_table.verticalHeader().setVisible(False)
        self.top_table.setAlternatingRowColors(True)
        self.top_table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.top_table.setColumnWidth(0, 95)
        self.top_table.setColumnWidth(1, 85)
        self.top_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.top_table.setColumnWidth(3, 85)
        self.top_table.setColumnWidth(4, 75)

        self.top_table.setStyleSheet("""
            QTableWidget {
                border: none;
                gridline-color: #f1f5f9;
                alternate-background-color: #f8fafc;
                font-size: 10pt;
            }
            QHeaderView::section {
                background-color: #f1f5f9;
                color: #1e293b;
                padding: 6px;
                border: none;
                border-bottom: 1.5px solid #cbd5e1;
                font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
                font-size: 10pt;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 4px 6px;
                font-size: 10pt;
            }
        """)

        l_vbox.addWidget(self.top_table)
        content_layout.addWidget(left_box, 55)

        # Right: Grade Distribution Chart
        right_box = QFrame()
        right_box.setStyleSheet("background: white; border: 1.5px solid #cbd5e1; border-radius: 6px;")
        r_vbox = QVBoxLayout(right_box)
        r_vbox.setContentsMargins(0, 0, 0, 0)
        r_vbox.setSpacing(0)

        r_hdr = QFrame()
        r_hdr.setStyleSheet("background: #0078d4; border-top-left-radius: 5px; border-top-right-radius: 5px;")
        r_hdr.setFixedHeight(34)
        rh_l = QHBoxLayout(r_hdr)
        rh_l.setContentsMargins(10, 0, 10, 0)
        rt_title = QLabel("📊 ក្រាហ្វិកបំណែងចែកនិទ្ទេស")
        rt_title.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        rt_title.setStyleSheet("color: white;")
        rh_l.addWidget(rt_title)
        r_vbox.addWidget(r_hdr)

        self.chart = GradeDistributionChart()
        r_vbox.addWidget(self.chart)

        content_layout.addWidget(right_box, 45)

        main_layout.addLayout(content_layout)

    def populate_classes(self):
        current = self.class_combo.currentText()
        classes = database.get_classes()
        self.class_combo.blockSignals(True)
        self.class_combo.clear()
        for c in classes:
            self.class_combo.addItem(c['name'])
        idx = self.class_combo.findText(current if current else 'ថ្នាក់ទី 6A')
        if idx >= 0:
            self.class_combo.setCurrentIndex(idx)
        elif self.class_combo.count() > 0:
            self.class_combo.setCurrentIndex(0)
        self.class_combo.blockSignals(False)

    def load_report_data(self):
        if self.class_combo.count() == 0:
            self.populate_classes()

        cls_name = self.class_combo.currentText()
        exam_p = self.exam_combo.currentText()
        if not cls_name:
            return

        # Fetch score records
        records = database.get_scores_for_class(cls_name, exam_p)
        total_students = len(records)
        self.kpi_total_lbl.setText(str(total_students))

        # Calculate Grade Counts and Averages
        grade_counts = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'E': 0, 'F': 0}
        averages = []

        for r in records:
            g = r.get('grade') or ''
            if g in grade_counts:
                grade_counts[g] += 1
            if r.get('average') is not None:
                averages.append(r['average'])

        cls_avg = sum(averages) / len(averages) if averages else 0.0
        self.kpi_avg_lbl.setText(f"{cls_avg:.1f}")
        self.kpi_top_lbl.setText(str(grade_counts['A']))

        # Update Chart
        self.chart.set_data(grade_counts)

        # Update Top 10 Table
        top_10 = sorted(records, key=lambda x: x.get('total') or 0, reverse=True)[:10]
        self.top_table.setRowCount(len(top_10))

        for row_idx, r in enumerate(top_10):
            rank_str = f"🥇 លេខ ១" if row_idx == 0 else (f"🥈 លេខ ២" if row_idx == 1 else (f"🥉 លេខ ៣" if row_idx == 2 else f"លេខ {row_idx + 1}"))
            item_rank = QTableWidgetItem(rank_str)
            item_rank.setTextAlignment(Qt.AlignCenter)
            item_rank.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
            if row_idx < 3:
                item_rank.setForeground(QColor('#b45309'))
            self.top_table.setItem(row_idx, 0, item_rank)

            item_code = QTableWidgetItem(r['student_code'])
            item_code.setTextAlignment(Qt.AlignCenter)
            self.top_table.setItem(row_idx, 1, item_code)

            item_name = QTableWidgetItem(r['khmer_name'])
            item_name.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
            self.top_table.setItem(row_idx, 2, item_name)

            avg_val = r.get('average')
            avg_txt = f"{avg_val:.1f}" if avg_val is not None else "-"
            item_avg = QTableWidgetItem(avg_txt)
            item_avg.setTextAlignment(Qt.AlignCenter)
            item_avg.setFont(QFont('Segoe UI', 10, QFont.Bold))
            self.top_table.setItem(row_idx, 3, item_avg)

            item_g = QTableWidgetItem(r.get('grade') or '-')
            item_g.setTextAlignment(Qt.AlignCenter)
            item_g.setFont(QFont('Segoe UI', 10, QFont.Bold))
            item_g.setForeground(QColor('#15803d'))
            self.top_table.setItem(row_idx, 4, item_g)

            self.top_table.setRowHeight(row_idx, 34)

            self.top_table.setRowHeight(row_idx, 30)

    def export_report(self):
        cls_name = self.class_combo.currentText()
        exam_p = self.exam_combo.currentText()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "នាំចេញរបាយការណ៍ជា CSV", f"report_{cls_name}_{exam_p}.csv", "CSV Files (*.csv)"
        )
        if not file_path:
            return

        records = database.get_scores_for_class(cls_name, exam_p)
        try:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(["របាយការណ៍លទ្ធផលសិក្សាសង្ខេប"])
                writer.writerow(["ថ្នាក់:", cls_name, "សម័យប្រឡង:", exam_p])
                writer.writerow([])
                writer.writerow(["ចំណាត់ថ្នាក់", "អត្តលេខ", "ឈ្មោះសិស្ស", "ភេទ", "ពិន្ទុសរុប", "មធ្យមភាគ", "និទ្ទេស"])
                for idx, r in enumerate(records, start=1):
                    writer.writerow([
                        idx, r['student_code'], r['khmer_name'], r['gender'],
                        r.get('total', ''), r.get('average', ''), r.get('grade', '')
                    ])
            QMessageBox.information(self, "ជោគជ័យ", "បាននាំចេញរបាយការណ៍ជោគជ័យ!")
        except Exception as e:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចនាំចេញឯកសារបានទេ:\n{str(e)}")
