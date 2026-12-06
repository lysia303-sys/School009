"""
Timetable Page (កាលវិភាគ) for Classroom Management System.
Features:
- Weekly visual timetable grid (Monday - Saturday)
- Class filter
- Add / Edit timetable slots
- Clear visual indicators for subjects, teachers, and rooms
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QDialog, QFormLayout, QLineEdit, QFrame
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, Signal

from ui.icons import create_action_icon
import database

class EditSlotDialog(QDialog):
    def __init__(self, class_name, day, slot, current_subject="", current_teacher="", current_room="", parent=None):
        super().__init__(parent)
        self.class_name = class_name
        self.day = day
        self.slot = slot
        self.setWindowTitle(f"កែប្រែកាលវិភាគ - {day} ({slot})")
        self.setFixedWidth(400)
        self.init_ui(current_subject, current_teacher, current_room)

    def init_ui(self, cur_subj, cur_teach, cur_rm):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        hdr = QLabel(f"ថ្នាក់: {self.class_name} | {self.day} ({self.slot})")
        hdr.setFont(QFont('Kantumruy Pro', 11, QFont.Bold))
        hdr.setStyleSheet("color: #0078d4;")
        layout.addWidget(hdr)

        form = QFormLayout()
        form.setSpacing(10)

        self.subject_input = QLineEdit(cur_subj)
        self.subject_input.setFont(QFont('Kantumruy Pro', 10))
        self.subject_input.setPlaceholderText("ឧ. ភាសាខ្មែរ, គណិតវិទ្យា...")

        self.teacher_input = QLineEdit(cur_teach)
        self.teacher_input.setFont(QFont('Kantumruy Pro', 10))
        self.teacher_input.setPlaceholderText("ឧ. លោកគ្រូ សុខ ចិន្តា")

        self.room_input = QLineEdit(cur_rm)
        self.room_input.setFont(QFont('Kantumruy Pro', 10))
        self.room_input.setPlaceholderText("ឧ. បន្ទប់ 102")

        def make_l(t):
            l = QLabel(t)
            l.setFont(QFont('Kantumruy Pro', 10))
            return l

        form.addRow(make_l("មុខវិជ្ជា :"), self.subject_input)
        form.addRow(make_l("គ្រូបង្រៀន :"), self.teacher_input)
        form.addRow(make_l("បន្ទប់រៀន :"), self.room_input)

        layout.addLayout(form)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("បោះបង់")
        cancel_btn.setFont(QFont('Kantumruy Pro', 10))
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(" រក្សាទុក")
        save_btn.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 6px 16px;
            }
        """)
        save_btn.clicked.connect(self.save)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def save(self):
        subj = self.subject_input.text().strip()
        teach = self.teacher_input.text().strip()
        room = self.room_input.text().strip()
        success, msg = database.save_timetable_slot(self.class_name, self.day, self.slot, subj, teach, room)
        if success:
            self.accept()
        else:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចរក្សាទុកបានទេ:\n{msg}")

class TimetablePage(QWidget):
    timetable_updated = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.time_slots = [
            "07:00 - 08:00",
            "08:00 - 09:00",
            "09:15 - 10:15",
            "10:15 - 11:15",
            "13:30 - 14:30",
            "14:30 - 15:30"
        ]
        self.days = ["ច័ន្ទ", "អង្គារ", "ពុធ", "ព្រហស្បតិ៍", "សុក្រ", "សៅរ៍"]
        self.init_ui()
        self.load_timetable()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(10)

        # Header Title
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("កាលវិភាគបង្រៀន និងរៀនប្រចាំសប្តាហ៍")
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

        tb_layout.addWidget(QLabel("ថ្នាក់រៀន :"))
        self.class_combo = QComboBox()
        self.class_combo.setFont(QFont('Kantumruy Pro', 9))
        self.class_combo.setMinimumWidth(120)
        self.class_combo.currentIndexChanged.connect(self.load_timetable)
        tb_layout.addWidget(self.class_combo)

        tb_layout.addStretch()

        hint_lbl = QLabel("💡 ចុចពីរដង (Double click) លើប្រអប់ណាមួយដើម្បីកែប្រែមុខវិជ្ជា")
        hint_lbl.setFont(QFont('Kantumruy Pro', 9))
        hint_lbl.setStyleSheet("color: #64748b;")
        tb_layout.addWidget(hint_lbl)

        main_layout.addWidget(toolbar)

        # Timetable Grid
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ម៉ោងសិក្សា", "ថ្ងៃច័ន្ទ", "ថ្ងៃអង្គារ", "ថ្ងៃពុធ", "ថ្ងៃព្រហស្បតិ៍", "ថ្ងៃសុក្រ", "ថ្ងៃសៅរ៍"
        ])
        self.table.setFont(QFont('Kantumruy Pro', 9))
        self.table.horizontalHeader().setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self.on_cell_double_clicked)

        self.table.setColumnWidth(0, 115)
        for i in range(1, 7):
            self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)

        self.table.setStyleSheet("""
            QTableWidget {
                background: white;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                gridline-color: #e2e8f0;
            }
            QHeaderView::section {
                background-color: #0078d4;
                color: white;
                padding: 8px;
                border: none;
                border-right: 1px solid #005a9e;
                font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
                font-size: 9pt;
                font-weight: bold;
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

    def load_timetable(self):
        if self.class_combo.count() == 0:
            self.populate_classes()

        cls_name = self.class_combo.currentText()
        if not cls_name:
            return

        raw_slots = database.get_timetable_for_class(cls_name)
        # Organize by (slot, day)
        grid_data = {}
        for r in raw_slots:
            grid_data[(r['time_slot'], r['day_of_week'])] = r

        self.table.setRowCount(len(self.time_slots))

        for row_idx, slot in enumerate(self.time_slots):
            # Time column
            slot_item = QTableWidgetItem(slot)
            slot_item.setTextAlignment(Qt.AlignCenter)
            slot_item.setFont(QFont('Segoe UI', 9, QFont.Bold))
            slot_item.setBackground(QColor('#f8fafc'))
            self.table.setItem(row_idx, 0, slot_item)

            for col_idx, day in enumerate(self.days, start=1):
                item_data = grid_data.get((slot, day))
                cell_widget = QWidget()
                c_layout = QVBoxLayout(cell_widget)
                c_layout.setContentsMargins(4, 4, 4, 4)
                c_layout.setSpacing(2)
                c_layout.setAlignment(Qt.AlignCenter)

                if item_data and item_data.get('subject'):
                    subj_lbl = QLabel(item_data['subject'])
                    subj_lbl.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
                    subj_lbl.setStyleSheet("color: #0d47a1;")
                    c_layout.addWidget(subj_lbl)

                    teacher = item_data.get('teacher', '')
                    if teacher:
                        t_lbl = QLabel(teacher)
                        t_lbl.setFont(QFont('Kantumruy Pro', 8))
                        t_lbl.setStyleSheet("color: #475569;")
                        c_layout.addWidget(t_lbl)

                    room = item_data.get('room', '')
                    if room:
                        r_lbl = QLabel(room)
                        r_lbl.setFont(QFont('Segoe UI', 8))
                        r_lbl.setStyleSheet("color: #64748b;")
                        c_layout.addWidget(r_lbl)

                    cell_widget.setStyleSheet("""
                        background-color: #eff6ff;
                        border: 1px solid #bfdbfe;
                        border-radius: 4px;
                    """)
                else:
                    empty_lbl = QLabel("-")
                    empty_lbl.setStyleSheet("color: #94a3b8;")
                    c_layout.addWidget(empty_lbl)
                    cell_widget.setStyleSheet("background: white;")

                self.table.setCellWidget(row_idx, col_idx, cell_widget)

            self.table.setRowHeight(row_idx, 68)

    def on_cell_double_clicked(self, index):
        row = index.row()
        col = index.column()
        if col == 0:
            return # Don't edit time column

        slot = self.time_slots[row]
        day = self.days[col - 1]
        cls_name = self.class_combo.currentText()

        # Find existing data
        raw_slots = database.get_timetable_for_class(cls_name)
        cur_subj, cur_teach, cur_rm = "", "", ""
        for r in raw_slots:
            if r['time_slot'] == slot and r['day_of_week'] == day:
                cur_subj = r.get('subject', '')
                cur_teach = r.get('teacher', '')
                cur_rm = r.get('room', '')
                break

        dialog = EditSlotDialog(cls_name, day, slot, cur_subj, cur_teach, cur_rm, parent=self)
        if dialog.exec():
            self.load_timetable()
            self.timetable_updated.emit()
