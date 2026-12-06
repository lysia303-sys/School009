"""
Scores & Ranking Management Page (ពិន្ទុ និងចំណាត់ថ្នាក់) for Classroom Management System.
Features:
- View student scores across 7 core subjects
- Auto-calculate Total, Average, Ranking, and Grade
- Enter and edit scores directly or via dialog
- Grade badges (A: Green, B: Blue, C: Cyan, D: Yellow, E: Orange, F: Red)
- Export grade sheet to CSV
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QFileDialog, QFrame
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, Signal

from ui.icons import create_action_icon
from ui.dialogs import ScoreEntryDialog
import database
import csv

class ScorePage(QWidget):
    scores_updated = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.load_scores()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(10)

        # Header Title
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("គ្រប់គ្រងពិន្ទុ និងចំណាត់ថ្នាក់សិស្ស")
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

        # Class selector
        tb_layout.addWidget(QLabel("ថ្នាក់ :"))
        self.class_combo = QComboBox()
        self.class_combo.setFont(QFont('Kantumruy Pro', 9))
        self.class_combo.setMinimumWidth(120)
        self.class_combo.currentIndexChanged.connect(self.load_scores)
        tb_layout.addWidget(self.class_combo)

        # Exam Period selector
        tb_layout.addWidget(QLabel("សម័យប្រឡង :"))
        self.exam_combo = QComboBox()
        self.exam_combo.setFont(QFont('Kantumruy Pro', 9))
        self.exam_combo.setMinimumWidth(130)
        self.exam_combo.addItems([
            "ខែវិច្ឆិកា", "ខែធ្នូ", "ខែមករា", "ខែកុម្ភៈ", "ប្រចាំឆមាសទី១", "ប្រចាំឆមាសទី២"
        ])
        self.exam_combo.currentIndexChanged.connect(self.load_scores)
        tb_layout.addWidget(self.exam_combo)

        tb_layout.addStretch()

        # Action Buttons
        self.edit_score_btn = QPushButton(" បញ្ចូល / កែប្រែពិន្ទុ")
        self.edit_score_btn.setIcon(create_action_icon('edit', '#ffffff', 14))
        self.edit_score_btn.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        self.edit_score_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 5px 12px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        self.edit_score_btn.clicked.connect(self.edit_selected_score)
        tb_layout.addWidget(self.edit_score_btn)

        self.export_btn = QPushButton(" នាំចេញតារាងពិន្ទុ (CSV)")
        self.export_btn.setIcon(create_action_icon('export', '#0f172a', 14))
        self.export_btn.setFont(QFont('Kantumruy Pro', 9))
        self.export_btn.clicked.connect(self.export_scores_csv)
        tb_layout.addWidget(self.export_btn)

        main_layout.addWidget(toolbar)

        # Summary Bar (Class Average & Top Score)
        summary_bar = QFrame()
        summary_bar.setStyleSheet("background: white; border: 1px solid #cbd5e1; border-radius: 4px;")
        sb_layout = QHBoxLayout(summary_bar)
        sb_layout.setContentsMargins(12, 6, 12, 6)

        self.class_avg_lbl = QLabel("មធ្យមភាគថ្នាក់: 0.0")
        self.class_avg_lbl.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.class_avg_lbl.setStyleSheet("color: #4a148c;")

        self.top_score_lbl = QLabel("ពិន្ទុខ្ពស់បំផុត: 0.0")
        self.top_score_lbl.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.top_score_lbl.setStyleSheet("color: #15803d;")

        self.pass_rate_lbl = QLabel("អត្រាជាប់: 100%")
        self.pass_rate_lbl.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.pass_rate_lbl.setStyleSheet("color: #0369a1;")

        sb_layout.addWidget(self.class_avg_lbl)
        sb_layout.addWidget(self.top_score_lbl)
        sb_layout.addWidget(self.pass_rate_lbl)
        sb_layout.addStretch()

        main_layout.addWidget(summary_bar)

        # Scores Table
        self.table = QTableWidget()
        self.table.setColumnCount(15)
        self.table.setHorizontalHeaderLabels([
            "ល.រ", "អត្តលេខ", "ឈ្មោះសិស្ស", "ភេទ",
            "ភាសាខ្មែរ", "គណិត", "រូបវិទ្យា", "គីមី",
            "ជីវវិទ្យា", "ប្រវត្តិ", "អង់គ្លេស",
            "សរុប", "មធ្យមភាគ", "ចំណាត់ថ្នាក់", "និទ្ទេស"
        ])
        self.table.setFont(QFont('Kantumruy Pro', 10))
        self.table.horizontalHeader().setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self.edit_selected_score)

        # Column widths
        self.table.setColumnWidth(0, 42)
        self.table.setColumnWidth(1, 80)
        self.table.setColumnWidth(2, 130)
        self.table.setColumnWidth(3, 50)
        for c in range(4, 11):
            self.table.setColumnWidth(c, 54)
        self.table.setColumnWidth(11, 62)
        self.table.setColumnWidth(12, 70)
        self.table.setColumnWidth(13, 75)
        self.table.horizontalHeader().setSectionResizeMode(14, QHeaderView.Stretch)

        self.table.setStyleSheet("""
            QTableWidget {
                background: white;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                gridline-color: #f1f5f9;
                alternate-background-color: #f8fafc;
                font-size: 10pt;
            }
            QHeaderView::section {
                background-color: #0078d4;
                color: white;
                padding: 6px;
                border: none;
                border-right: 1px solid #005a9e;
                font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
                font-size: 10pt;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 4px;
                font-size: 10pt;
            }
            QTableWidget::item:selected {
                background-color: #dbeafe;
                color: #0f172a;
            }
        """)

        main_layout.addWidget(self.table)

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

    def load_scores(self):
        if self.class_combo.count() == 0:
            self.populate_classes()

        cls_name = self.class_combo.currentText()
        exam_p = self.exam_combo.currentText()
        if not cls_name or not exam_p:
            return

        records = database.get_scores_for_class(cls_name, exam_p)
        self.current_records = records
        self.table.setRowCount(len(records))

        averages = []
        for row_idx, r in enumerate(records):
            # No.
            item_no = QTableWidgetItem(str(row_idx + 1))
            item_no.setTextAlignment(Qt.AlignCenter)
            item_no.setData(Qt.UserRole, r['id'])
            self.table.setItem(row_idx, 0, item_no)

            # Code
            item_code = QTableWidgetItem(r['student_code'])
            item_code.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 1, item_code)

            # Name
            item_name = QTableWidgetItem(r['khmer_name'])
            item_name.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
            self.table.setItem(row_idx, 2, item_name)

            # Gender
            item_gen = QTableWidgetItem(r['gender'])
            item_gen.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 3, item_gen)

            # Subjects
            subj_keys = ['khmer_lit', 'math', 'physics', 'chemistry', 'biology', 'history', 'english']
            for s_idx, k in enumerate(subj_keys, start=4):
                val = r.get(k)
                txt = f"{val:.1f}" if val is not None else "-"
                item_subj = QTableWidgetItem(txt)
                item_subj.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row_idx, s_idx, item_subj)

            # Total
            tot = r.get('total')
            tot_txt = f"{tot:.1f}" if tot is not None else "-"
            item_tot = QTableWidgetItem(tot_txt)
            item_tot.setTextAlignment(Qt.AlignCenter)
            item_tot.setFont(QFont('Segoe UI', 9, QFont.Bold))
            self.table.setItem(row_idx, 11, item_tot)

            # Average
            avg = r.get('average')
            avg_txt = f"{avg:.1f}" if avg is not None else "-"
            item_avg = QTableWidgetItem(avg_txt)
            item_avg.setTextAlignment(Qt.AlignCenter)
            item_avg.setFont(QFont('Segoe UI', 9, QFont.Bold))
            self.table.setItem(row_idx, 12, item_avg)
            if avg is not None:
                averages.append(avg)

            # Rank
            rnk = r.get('rank')
            rnk_txt = f"លេខ {rnk}" if rnk is not None else "-"
            item_rnk = QTableWidgetItem(rnk_txt)
            item_rnk.setTextAlignment(Qt.AlignCenter)
            if rnk in [1, 2, 3]:
                item_rnk.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
                item_rnk.setForeground(QColor('#b45309')) # Gold
            self.table.setItem(row_idx, 13, item_rnk)

            # Grade Badge
            grade = r.get('grade') or '-'
            badge = QLabel(grade)
            badge.setAlignment(Qt.AlignCenter)
            badge.setFont(QFont('Segoe UI', 10, QFont.Bold))
            
            colors = {
                'A': ("#dcfce7", "#15803d", "#86efac"),
                'B': ("#dbeafe", "#1d4ed8", "#93c5fd"),
                'C': ("#e0f2fe", "#0369a1", "#7dd3fc"),
                'D': ("#fef9c3", "#a16207", "#fde047"),
                'E': ("#ffedd5", "#c2410c", "#fdba74"),
                'F': ("#fee2e2", "#b91c1c", "#fca5a5")
            }
            bg_col, txt_col, bdr_col = colors.get(grade, ("#f1f5f9", "#475569", "#cbd5e1"))
            badge.setStyleSheet(f"""
                background-color: {bg_col};
                color: {txt_col};
                border: 1px solid {bdr_col};
                border-radius: 11px;
                padding: 1px 12px;
                margin: 3px 14px;
            """)
            self.table.setCellWidget(row_idx, 14, badge)

            self.table.setRowHeight(row_idx, 34)

        # Update summary labels
        if averages:
            cls_avg = sum(averages) / len(averages)
            max_avg = max(averages)
            pass_count = sum(1 for a in averages if a >= 50.0)
            pass_rate = (pass_count / len(averages)) * 100.0

            self.class_avg_lbl.setText(f"មធ្យមភាគថ្នាក់: {cls_avg:.1f}")
            self.top_score_lbl.setText(f"ពិន្ទុខ្ពស់បំផុត: {max_avg:.1f}")
            self.pass_rate_lbl.setText(f"អត្រាជាប់: {pass_rate:.1f}%")
        else:
            self.class_avg_lbl.setText("មធ្យមភាគថ្នាក់: 0.0")
            self.top_score_lbl.setText("ពិន្ទុខ្ពស់បំផុត: 0.0")
            self.pass_rate_lbl.setText("អត្រាជាប់: 0.0%")

    def edit_selected_score(self):
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "ជូនដំណឹង", "សូមជ្រើសរើសសិស្សដែលត្រូវបញ្ចូល ឬ កែប្រែពិន្ទុ!")
            return
        row = selected_rows[0].row()
        stu_record = self.current_records[row]
        dialog = ScoreEntryDialog(stu_record, exam_period=self.exam_combo.currentText(), parent=self)
        if dialog.exec():
            self.load_scores()
            self.scores_updated.emit()

    def export_scores_csv(self):
        cls_name = self.class_combo.currentText()
        exam_p = self.exam_combo.currentText()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "នាំចេញតារាងពិន្ទុជា CSV", f"scores_{cls_name}_{exam_p}.csv", "CSV Files (*.csv)"
        )
        if not file_path:
            return

        try:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "ល.រ", "អត្តលេខ", "ឈ្មោះសិស្ស", "ភេទ",
                    "ភាសាខ្មែរ", "គណិតវិទ្យា", "រូបវិទ្យា", "គីមីវិទ្យា",
                    "ជីវវិទ្យា", "ប្រវត្តិវិទ្យា", "ភាសាអង់គ្លេស",
                    "ពិន្ទុសរុប", "មធ្យមភាគ", "ចំណាត់ថ្នាក់", "និទ្ទេស"
                ])
                for idx, r in enumerate(self.current_records, start=1):
                    writer.writerow([
                        idx, r['student_code'], r['khmer_name'], r['gender'],
                        r.get('khmer_lit', ''), r.get('math', ''), r.get('physics', ''),
                        r.get('chemistry', ''), r.get('biology', ''), r.get('history', ''),
                        r.get('english', ''), r.get('total', ''), r.get('average', ''),
                        r.get('rank', ''), r.get('grade', '')
                    ])
            QMessageBox.information(self, "ជោគជ័យ", "បាននាំចេញតារាងពិន្ទុជោគជ័យ!")
        except Exception as e:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចនាំចេញឯកសារបានទេ:\n{str(e)}")
