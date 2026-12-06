"""
Attendance Management Page (វត្តមានសិស្ស) for Classroom Management System.
Features:
- Date picker with calendar
- Class filter
- Quick batch marking (All Present, All Absent)
- Interactive attendance buttons per student (វត្តមាន, អវត្តមាន, ច្បាប់)
- Notes for reasons of absence
- Live stats for the selected day
- Save to database & sync with Dashboard
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QDateEdit,
    QComboBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFrame, QButtonGroup, QRadioButton,
    QLineEdit, QFileDialog
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, QDate, Signal, QTimer

from ui.icons import create_action_icon, create_check_badge_icon
import database
import csv

class AttendancePage(QWidget):
    attendance_saved = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.row_controls = []
        self._loaded_date_str = None
        self._loaded_class_name = None
        self.auto_save_timer = QTimer(self)
        self.auto_save_timer.setSingleShot(True)
        self.auto_save_timer.setInterval(600)
        self.auto_save_timer.timeout.connect(self.auto_save_attendance)
        self.init_ui()
        self.load_attendance()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(10)

        # Header Title
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("គ្រប់គ្រងវត្តមានសិស្សប្រចាំថ្ងៃ")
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

        # Date Picker
        tb_layout.addWidget(QLabel("កាលបរិច្ឆេទ :"))
        self.date_edit = QDateEdit()
        self.date_edit.setFont(QFont('Segoe UI', 9))
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.dateChanged.connect(self.load_attendance)
        tb_layout.addWidget(self.date_edit)

        # Class Picker
        tb_layout.addWidget(QLabel("ថ្នាក់ :"))
        self.class_combo = QComboBox()
        self.class_combo.setFont(QFont('Kantumruy Pro', 9))
        self.class_combo.setMinimumWidth(120)
        self.class_combo.currentIndexChanged.connect(self.load_attendance)
        tb_layout.addWidget(self.class_combo)

        tb_layout.addStretch()

        # Batch Buttons
        self.mark_all_present_btn = QPushButton(" វត្តមានទាំងអស់")
        self.mark_all_present_btn.setIcon(create_action_icon('save', '#16a34a', 14))
        self.mark_all_present_btn.setFont(QFont('Kantumruy Pro', 9))
        self.mark_all_present_btn.setStyleSheet("""
            QPushButton {
                background-color: #ecfdf5;
                color: #065f46;
                border: 1px solid #a7f3d0;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QPushButton:hover {
                background-color: #d1fae5;
            }
        """)
        self.mark_all_present_btn.clicked.connect(self.mark_all_present)
        tb_layout.addWidget(self.mark_all_present_btn)

        self.mark_all_absent_btn = QPushButton(" អវត្តមានទាំងអស់")
        self.mark_all_absent_btn.setFont(QFont('Kantumruy Pro', 9))
        self.mark_all_absent_btn.setStyleSheet("""
            QPushButton {
                background-color: #fef2f2;
                color: #991b1b;
                border: 1px solid #fecaca;
                border-radius: 4px;
                padding: 5px 10px;
            }
            QPushButton:hover {
                background-color: #fee2e2;
            }
        """)
        self.mark_all_absent_btn.clicked.connect(self.mark_all_absent)
        tb_layout.addWidget(self.mark_all_absent_btn)

        # Save Button
        self.save_btn = QPushButton(" រក្សាទុកវត្តមាន")
        self.save_btn.setIcon(create_action_icon('save', '#ffffff', 14))
        self.save_btn.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 5px 14px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        self.save_btn.clicked.connect(self.save_attendance)
        tb_layout.addWidget(self.save_btn)

        # Export Button
        self.export_btn = QPushButton(" នាំចេញ CSV")
        self.export_btn.setIcon(create_action_icon('export', '#0f172a', 14))
        self.export_btn.setFont(QFont('Kantumruy Pro', 9))
        self.export_btn.clicked.connect(self.export_attendance_csv)
        tb_layout.addWidget(self.export_btn)

        main_layout.addWidget(toolbar)

        # Summary Badges Bar
        summary_bar = QFrame()
        summary_bar.setStyleSheet("background: white; border: 1px solid #cbd5e1; border-radius: 4px;")
        sb_layout = QHBoxLayout(summary_bar)
        sb_layout.setContentsMargins(12, 6, 12, 6)

        self.total_stat = QLabel("សរុប: 0")
        self.total_stat.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.total_stat.setStyleSheet("color: #0d47a1;")

        self.present_stat = QLabel("មានវត្តមាន: 0")
        self.present_stat.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.present_stat.setStyleSheet("color: #1b5e20;")

        self.absent_stat = QLabel("អវត្តមាន: 0")
        self.absent_stat.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.absent_stat.setStyleSheet("color: #b71c1c;")

        self.perm_stat = QLabel("ច្បាប់: 0")
        self.perm_stat.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.perm_stat.setStyleSheet("color: #b45309;")

        sb_layout.addWidget(self.total_stat)
        sb_layout.addWidget(self.present_stat)
        sb_layout.addWidget(self.absent_stat)
        sb_layout.addWidget(self.perm_stat)
        sb_layout.addStretch()

        self.status_save_lbl = QLabel("")
        self.status_save_lbl.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        self.status_save_lbl.setStyleSheet("color: #16a34a;")
        sb_layout.addWidget(self.status_save_lbl)

        main_layout.addWidget(summary_bar)

        # Attendance Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "ល.រ", "អត្តលេខ", "ឈ្មោះសិស្ស", "ភេទ", "ស្ថានភាពវត្តមាន", "មូលហេតុ / ចំណាំផ្សេងៗ"
        ])
        self.table.setFont(QFont('Kantumruy Pro', 12))
        self.table.horizontalHeader().setFont(QFont('Kantumruy Pro', 12, QFont.Bold))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.table.setColumnWidth(0, 48)
        self.table.setColumnWidth(1, 95)
        self.table.setColumnWidth(2, 165)
        self.table.setColumnWidth(3, 58)
        self.table.setColumnWidth(4, 310)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)

        self.table.setStyleSheet("""
            QTableWidget {
                background: white;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                gridline-color: #f1f5f9;
                alternate-background-color: #f8fafc;
                font-size: 12pt;
            }
            QHeaderView::section {
                background-color: #0078d4;
                color: white;
                padding: 7px 6px;
                border: none;
                border-right: 1px solid #005a9e;
                font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
                font-size: 12pt;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 4px 6px;
                font-size: 12pt;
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

    def flush_pending_save(self):
        if self.auto_save_timer.isActive():
            self.auto_save_timer.stop()
            self.auto_save_attendance()

    def load_attendance(self):
        self.flush_pending_save()

        if self.class_combo.count() == 0:
            self.populate_classes()

        date_str = self.date_edit.date().toString("yyyy-MM-dd")
        cls_name = self.class_combo.currentText()
        if not cls_name:
            return

        self._loaded_date_str = date_str
        self._loaded_class_name = cls_name
        self.status_save_lbl.setText("")

        records = database.get_attendance_for_date(cls_name, date_str)
        self.table.setRowCount(len(records))

        self.row_controls = []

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
            item_name.setFont(QFont('Kantumruy Pro', 12, QFont.Bold))
            self.table.setItem(row_idx, 2, item_name)

            # Gender
            item_gen = QTableWidgetItem(r['gender'])
            item_gen.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 3, item_gen)

            # Attendance Status Buttons (Present, Absent, Permission)
            status_widget = QWidget()
            s_layout = QHBoxLayout(status_widget)
            s_layout.setContentsMargins(4, 2, 4, 2)
            s_layout.setSpacing(6)

            bg = QButtonGroup(status_widget)

            rb_present = QRadioButton("មានវត្តមាន")
            rb_present.setFont(QFont('Kantumruy Pro', 10))
            rb_present.setStyleSheet("QRadioButton { color: #065f46; font-weight: bold; font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', sans-serif; }")

            rb_absent = QRadioButton("អវត្តមាន")
            rb_absent.setFont(QFont('Kantumruy Pro', 10))
            rb_absent.setStyleSheet("QRadioButton { color: #991b1b; font-weight: bold; font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', sans-serif; }")

            rb_perm = QRadioButton("ច្បាប់")
            rb_perm.setFont(QFont('Kantumruy Pro', 10))
            rb_perm.setStyleSheet("QRadioButton { color: #92400e; font-weight: bold; font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', sans-serif; }")

            bg.addButton(rb_present, 1)
            bg.addButton(rb_absent, 2)
            bg.addButton(rb_perm, 3)

            status = r.get('status', 'មានវត្តមាន')
            if status == 'អវត្តមាន':
                rb_absent.setChecked(True)
            elif status == 'ច្បាប់':
                rb_perm.setChecked(True)
            else:
                rb_present.setChecked(True)

            rb_present.toggled.connect(self.on_attendance_modified)
            rb_absent.toggled.connect(self.on_attendance_modified)
            rb_perm.toggled.connect(self.on_attendance_modified)

            s_layout.addWidget(rb_present)
            s_layout.addWidget(rb_absent)
            s_layout.addWidget(rb_perm)
            self.table.setCellWidget(row_idx, 4, status_widget)

            # Notes
            notes_edit = QLineEdit(r.get('notes', ''))
            notes_edit.setFont(QFont('Kantumruy Pro', 10))
            notes_edit.setPlaceholderText("ចំណាំ...")
            notes_edit.textChanged.connect(self.on_attendance_modified)
            self.table.setCellWidget(row_idx, 5, notes_edit)

            self.table.setRowHeight(row_idx, 38)

            self.row_controls.append({
                'student_id': r['id'],
                'student_code': r['student_code'],
                'khmer_name': r['khmer_name'],
                'gender': r['gender'],
                'bg': bg,
                'rb_present': rb_present,
                'rb_absent': rb_absent,
                'rb_perm': rb_perm,
                'notes_edit': notes_edit
            })

        self.update_summary_labels()

    def on_attendance_modified(self):
        self.update_summary_labels()
        self.status_save_lbl.setText("កំពុងរក្សាទុក...")
        self.status_save_lbl.setStyleSheet("color: #0284c7;")
        self.auto_save_timer.start()

    def auto_save_attendance(self):
        if not hasattr(self, 'row_controls') or not self.row_controls:
            return
        date_str = self._loaded_date_str or self.date_edit.date().toString("yyyy-MM-dd")
        cls_name = self._loaded_class_name or self.class_combo.currentText()
        if not cls_name:
            return

        records_to_save = []
        for c in self.row_controls:
            if c['rb_present'].isChecked():
                st = 'មានវត្តមាន'
            elif c['rb_absent'].isChecked():
                st = 'អវត្តមាន'
            else:
                st = 'ច្បាប់'
            notes = c['notes_edit'].text().strip()
            records_to_save.append((c['student_id'], date_str, cls_name, st, notes))

        success, msg = database.save_attendance_batch(records_to_save)
        if success:
            self.status_save_lbl.setText("✓ បានរក្សាទុកស្វ័យប្រវត្តិ")
            self.status_save_lbl.setStyleSheet("color: #16a34a;")
            self.attendance_saved.emit()

    def update_summary_labels(self):
        total = len(self.row_controls)
        p_count = sum(1 for c in self.row_controls if c['rb_present'].isChecked())
        a_count = sum(1 for c in self.row_controls if c['rb_absent'].isChecked())
        perm_count = sum(1 for c in self.row_controls if c['rb_perm'].isChecked())

        self.total_stat.setText(f"សរុប: {total} នាក់")
        self.present_stat.setText(f"មានវត្តមាន: {p_count} នាក់")
        self.absent_stat.setText(f"អវត្តមាន: {a_count} នាក់")
        self.perm_stat.setText(f"ច្បាប់: {perm_count} នាក់")

    def mark_all_present(self):
        for c in self.row_controls:
            c['rb_present'].setChecked(True)
        self.on_attendance_modified()

    def mark_all_absent(self):
        for c in self.row_controls:
            c['rb_absent'].setChecked(True)
        self.on_attendance_modified()

    def save_attendance(self):
        self.auto_save_timer.stop()
        date_str = self.date_edit.date().toString("yyyy-MM-dd")
        cls_name = self.class_combo.currentText()

        records_to_save = []
        for c in self.row_controls:
            if c['rb_present'].isChecked():
                st = 'មានវត្តមាន'
            elif c['rb_absent'].isChecked():
                st = 'អវត្តមាន'
            else:
                st = 'ច្បាប់'
            notes = c['notes_edit'].text().strip()
            records_to_save.append((c['student_id'], date_str, cls_name, st, notes))

        success, msg = database.save_attendance_batch(records_to_save)
        if success:
            self.status_save_lbl.setText("✓ បានរក្សាទុក")
            self.status_save_lbl.setStyleSheet("color: #16a34a;")
            QMessageBox.information(self, "ជោគជ័យ", "បានរក្សាទុកវត្តមានដោយជោគជ័យ!")
            self.attendance_saved.emit()
        else:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចរក្សាទុកវត្តមានបានទេ:\n{msg}")

    def export_attendance_csv(self):
        date_str = self.date_edit.date().toString("yyyy-MM-dd")
        cls_name = self.class_combo.currentText()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "នាំចេញវត្តមានជា CSV", f"attendance_{cls_name}_{date_str}.csv", "CSV Files (*.csv)"
        )
        if not file_path:
            return

        try:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(["ល.រ", "អត្តលេខ", "ឈ្មោះសិស្ស", "ភេទ", "កាលបរិច្ឆេទ", "ថ្នាក់", "ស្ថានភាពវត្តមាន", "មូលហេតុ"])
                for idx, c in enumerate(self.row_controls, start=1):
                    if c['rb_present'].isChecked():
                        st = 'មានវត្តមាន'
                    elif c['rb_absent'].isChecked():
                        st = 'អវត្តមាន'
                    else:
                        st = 'ច្បាប់'
                    notes = c['notes_edit'].text().strip()
                    writer.writerow([idx, c['student_code'], c['khmer_name'], c['gender'], date_str, cls_name, st, notes])
            QMessageBox.information(self, "ជោគជ័យ", "បាននាំចេញទិន្នន័យវត្តមានជោគជ័យ!")
        except Exception as e:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចនាំចេញឯកសារបានទេ:\n{str(e)}")
