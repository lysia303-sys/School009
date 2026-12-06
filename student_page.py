"""
Student Management Page (គ្រប់គ្រងសិស្ស) for Classroom Management System.
Features:
- Student listing with search & filters
- Add / Edit / Delete students
- Export student roster to CSV (UTF-8 BOM for Khmer Excel compatibility)
- Reset/Reload demo data
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFileDialog, QFrame
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, Signal

from ui.icons import create_action_icon
from ui.dialogs import StudentDialog
import database
import csv

class StudentPage(QWidget):
    data_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_font_size = 12
        self.init_ui()
        self.load_students()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(10)

        # Header bar
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("គ្រប់គ្រងបញ្ជីឈ្មោះសិស្ស")
        title_lbl.setFont(QFont('Kantumruy Pro', 13, QFont.Bold))
        title_lbl.setStyleSheet("color: #0078d4;")
        hdr_layout.addWidget(title_lbl)

        self.count_lbl = QLabel("សរុប: 0 នាក់")
        self.count_lbl.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        self.count_lbl.setStyleSheet("color: #475569;")
        hdr_layout.addWidget(self.count_lbl)
        hdr_layout.addStretch()

        # Font Size Selector in Header bar
        fs_lbl = QLabel("ទំហំអក្សរតារាង :")
        fs_lbl.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        fs_lbl.setStyleSheet("color: #334155;")
        hdr_layout.addWidget(fs_lbl)

        self.font_size_combo = QComboBox()
        self.font_size_combo.setFont(QFont('Kantumruy Pro', 9))
        self.font_size_combo.setFixedWidth(65)
        self.font_size_combo.addItems(["10", "11", "12", "13", "14", "16"])
        self.font_size_combo.setCurrentText("12")
        self.font_size_combo.currentTextChanged.connect(self.change_font_size)
        hdr_layout.addWidget(self.font_size_combo)

        main_layout.addLayout(hdr_layout)

        # Filter & Action toolbar
        toolbar = QFrame()
        toolbar.setObjectName("toolbar")
        toolbar.setStyleSheet("""
            QFrame#toolbar {
                background-color: #f8fafc;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 10px 12px;
            }
            QLabel {
                background: transparent;
                border: none;
                padding: 0px;
                color: #334155;
                font-family: 'Kantumruy Pro';
                font-size: 12pt;
                font-weight: bold;
            }
            QLineEdit {
                background-color: #ffffff;
                border: 1.5px solid #cbd5e1;
                border-radius: 6px;
                padding: 6px 12px;
                font-family: 'Kantumruy Pro';
                font-size: 12pt;
                min-height: 28px;
                color: #0f172a;
            }
            QLineEdit:focus {
                border-color: #0078d4;
            }
            QComboBox {
                background-color: #ffffff;
                border: 1.5px solid #cbd5e1;
                border-radius: 6px;
                padding: 6px 28px 6px 12px;
                font-family: 'Kantumruy Pro';
                font-size: 12pt;
                min-height: 28px;
                color: #0f172a;
            }
            QComboBox:focus {
                border-color: #0078d4;
            }
        """)
        tb_layout = QVBoxLayout(toolbar)
        tb_layout.setContentsMargins(0, 0, 0, 0)
        tb_layout.setSpacing(10)

        # Row 1: Filters (Search, Class, Gender)
        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(12)

        # Search bar
        self.search_input = QLineEdit()
        self.search_input.setFont(QFont('Kantumruy Pro', 12))
        self.search_input.setPlaceholderText(" ស្វែងរកឈ្មោះ ឬអត្តលេខ...")
        self.search_input.setMinimumWidth(260)
        self.search_input.textChanged.connect(self.load_students)
        row1_layout.addWidget(self.search_input)

        # Class Filter
        lbl_class = QLabel("ថ្នាក់ :")
        lbl_class.setFont(QFont('Kantumruy Pro', 12, QFont.Bold))
        row1_layout.addWidget(lbl_class)
        self.class_combo = QComboBox()
        self.class_combo.setFont(QFont('Kantumruy Pro', 12))
        self.class_combo.setMinimumWidth(130)
        self.class_combo.currentIndexChanged.connect(self.load_students)
        row1_layout.addWidget(self.class_combo)

        # Gender Filter
        lbl_gender = QLabel("ភេទ :")
        lbl_gender.setFont(QFont('Kantumruy Pro', 12, QFont.Bold))
        row1_layout.addWidget(lbl_gender)
        self.gender_combo = QComboBox()
        self.gender_combo.setFont(QFont('Kantumruy Pro', 12))
        self.gender_combo.setMinimumWidth(100)
        self.gender_combo.addItems(["ទាំងអស់", "ប្រុស", "ស្រី"])
        self.gender_combo.currentIndexChanged.connect(self.load_students)
        row1_layout.addWidget(self.gender_combo)

        row1_layout.addStretch()

        # Row 2: Action Buttons
        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(10)

        # Action Buttons
        self.add_btn = QPushButton(" បន្ថែមសិស្ស")
        self.add_btn.setIcon(create_action_icon('plus', '#ffffff', 18))
        self.add_btn.setFont(QFont('Kantumruy Pro', 12, QFont.Bold))
        self.add_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 6px;
                padding: 7px 18px;
                font-family: 'Kantumruy Pro';
                font-size: 12pt;
                font-weight: bold;
                min-height: 26px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        self.add_btn.clicked.connect(self.add_student)
        row2_layout.addWidget(self.add_btn)

        self.edit_btn = QPushButton(" កែប្រែ")
        self.edit_btn.setIcon(create_action_icon('edit', '#0f172a', 18))
        self.edit_btn.setFont(QFont('Kantumruy Pro', 12))
        self.edit_btn.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #0f172a;
                border: 1.5px solid #cbd5e1;
                border-radius: 6px;
                padding: 7px 16px;
                font-family: 'Kantumruy Pro';
                font-size: 12pt;
                min-height: 26px;
            }
            QPushButton:hover {
                background-color: #f1f5f9;
                border-color: #94a3b8;
            }
        """)
        self.edit_btn.clicked.connect(self.edit_selected_student)
        row2_layout.addWidget(self.edit_btn)

        self.delete_btn = QPushButton(" លុប")
        self.delete_btn.setIcon(create_action_icon('delete', '#dc2626', 18))
        self.delete_btn.setFont(QFont('Kantumruy Pro', 12))
        self.delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #fef2f2;
                color: #dc2626;
                border: 1.5px solid #fecaca;
                border-radius: 6px;
                padding: 7px 16px;
                font-family: 'Kantumruy Pro';
                font-size: 12pt;
                min-height: 26px;
            }
            QPushButton:hover {
                background-color: #fee2e2;
                border-color: #fca5a5;
            }
        """)
        self.delete_btn.clicked.connect(self.delete_selected_student)
        row2_layout.addWidget(self.delete_btn)

        self.export_btn = QPushButton(" នាំចេញ CSV")
        self.export_btn.setIcon(create_action_icon('export', '#0f172a', 18))
        self.export_btn.setFont(QFont('Kantumruy Pro', 12))
        self.export_btn.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #0f172a;
                border: 1.5px solid #cbd5e1;
                border-radius: 6px;
                padding: 7px 16px;
                font-family: 'Kantumruy Pro';
                font-size: 12pt;
                min-height: 26px;
            }
            QPushButton:hover {
                background-color: #f1f5f9;
                border-color: #94a3b8;
            }
        """)
        self.export_btn.clicked.connect(self.export_csv)
        row2_layout.addWidget(self.export_btn)

        row2_layout.addStretch()

        tb_layout.addLayout(row1_layout)
        tb_layout.addLayout(row2_layout)

        main_layout.addWidget(toolbar)

        # Student Table
        self.table = QTableWidget()
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels([
            "ល.រ", "អត្តលេខ", "ឈ្មោះខ្មែរ", "ឈ្មោះឡាតាំង",
            "ភេទ", "ថ្ងៃកំណើត", "ទីកន្លែងកំណើត", "ថ្នាក់",
            "លេខទូរស័ព្ទ", "ឪពុក (មុខរបរ)", "ម្តាយ (មុខរបរ)", "អាសយដ្ឋាន"
        ])
        self.table.setFont(QFont('Kantumruy Pro', self.current_font_size))
        self.table.horizontalHeader().setFont(QFont('Kantumruy Pro', self.current_font_size, QFont.Bold))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self.edit_selected_student)

        self.apply_table_font_size()

        main_layout.addWidget(self.table)

    def change_font_size(self, size_str):
        try:
            self.current_font_size = int(size_str)
            self.apply_table_font_size()
        except ValueError:
            pass

    def apply_table_font_size(self):
        sz = self.current_font_size
        self.table.setFont(QFont('Kantumruy Pro', sz))
        self.table.horizontalHeader().setFont(QFont('Kantumruy Pro', sz, QFont.Bold))
        padding_v = max(6, sz - 5)
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background: white;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                gridline-color: #f1f5f9;
                alternate-background-color: #f8fafc;
                font-size: {sz}pt;
            }}
            QHeaderView::section {{
                background-color: #0078d4;
                color: white;
                padding: {padding_v}px 6px;
                border: none;
                border-right: 1px solid #005a9e;
                font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
                font-size: {sz}pt;
                font-weight: bold;
            }}
            QTableWidget::item {{
                padding: 4px 6px;
                font-size: {sz}pt;
            }}
            QTableWidget::item:selected {{
                background-color: #dbeafe;
                color: #0f172a;
            }}
        """)
        row_height = max(34, 26 + sz)
        for r in range(self.table.rowCount()):
            self.table.setRowHeight(r, row_height)
            item_kh = self.table.item(r, 2)
            if item_kh:
                item_kh.setFont(QFont('Kantumruy Pro', sz, QFont.Bold))

        scale = sz / 10.0
        self.table.setColumnWidth(0, int(42 * scale))
        self.table.setColumnWidth(1, int(85 * scale))
        self.table.setColumnWidth(2, int(130 * scale))
        self.table.setColumnWidth(3, int(130 * scale))
        self.table.setColumnWidth(4, int(50 * scale))
        self.table.setColumnWidth(5, int(105 * scale))
        self.table.setColumnWidth(6, int(115 * scale))
        self.table.setColumnWidth(7, int(85 * scale))
        self.table.setColumnWidth(8, int(105 * scale))
        self.table.setColumnWidth(9, int(145 * scale))
        self.table.setColumnWidth(10, int(145 * scale))
        self.table.horizontalHeader().setSectionResizeMode(11, QHeaderView.Stretch)

    def populate_class_filter(self):
        current = self.class_combo.currentText()
        classes = database.get_classes()
        self.class_combo.blockSignals(True)
        self.class_combo.clear()
        self.class_combo.addItem("ទាំងអស់")
        for c in classes:
            self.class_combo.addItem(c['name'])
        
        idx = self.class_combo.findText(current)
        if idx >= 0:
            self.class_combo.setCurrentIndex(idx)
        else:
            self.class_combo.setCurrentIndex(0)
        self.class_combo.blockSignals(False)

    def load_students(self):
        if self.class_combo.count() == 0:
            self.populate_class_filter()

        search = self.search_input.text().strip()
        cls_name = self.class_combo.currentText()
        gender = self.gender_combo.currentText()

        students = database.get_students(
            class_name=cls_name,
            search=search if search else None,
            gender=gender
        )

        self.count_lbl.setText(f"សរុប: {len(students)} នាក់")
        self.table.setRowCount(len(students))

        for row_idx, s in enumerate(students):
            # Store ID in hidden role of row 0
            item_no = QTableWidgetItem(str(row_idx + 1))
            item_no.setTextAlignment(Qt.AlignCenter)
            item_no.setData(Qt.UserRole, s['id'])
            self.table.setItem(row_idx, 0, item_no)

            item_code = QTableWidgetItem(s['student_code'])
            item_code.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 1, item_code)

            item_kh = QTableWidgetItem(s['khmer_name'])
            item_kh.setFont(QFont('Kantumruy Pro', self.current_font_size, QFont.Bold))
            self.table.setItem(row_idx, 2, item_kh)

            item_en = QTableWidgetItem(s['latin_name'])
            self.table.setItem(row_idx, 3, item_en)

            item_gen = QTableWidgetItem(s['gender'])
            item_gen.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 4, item_gen)

            item_dob = QTableWidgetItem(s['dob'])
            item_dob.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 5, item_dob)

            item_pob = QTableWidgetItem(s.get('pob') or '')
            self.table.setItem(row_idx, 6, item_pob)

            item_cls = QTableWidgetItem(s['class_name'])
            item_cls.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 7, item_cls)

            item_phone = QTableWidgetItem(s['phone'])
            item_phone.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row_idx, 8, item_phone)

            # Father
            f_name = s.get('father_name') or ''
            f_job = s.get('father_job') or ''
            f_str = f"{f_name} ({f_job})" if (f_name and f_job) else (f_name or f_job or '-')
            item_father = QTableWidgetItem(f_str)
            self.table.setItem(row_idx, 9, item_father)

            # Mother
            m_name = s.get('mother_name') or ''
            m_job = s.get('mother_job') or ''
            m_str = f"{m_name} ({m_job})" if (m_name and m_job) else (m_name or m_job or '-')
            item_mother = QTableWidgetItem(m_str)
            self.table.setItem(row_idx, 10, item_mother)

            item_addr = QTableWidgetItem(s['address'])
            self.table.setItem(row_idx, 11, item_addr)

            self.table.setRowHeight(row_idx, max(34, 26 + self.current_font_size))

    def get_selected_student_id(self):
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return None
        row = selected_rows[0].row()
        return self.table.item(row, 0).data(Qt.UserRole)

    def add_student(self):
        default_cls = self.class_combo.currentText()
        if default_cls == 'ទាំងអស់' or not default_cls:
            classes = database.get_classes()
            default_cls = classes[0]['name'] if classes else 'ថ្នាក់ទី 6A'
        dialog = StudentDialog(default_class=default_cls, parent=self)
        if dialog.exec():
            added_class = dialog.class_combo.currentText().strip()
            # 1. Re-populate class filter dropdown with latest classes
            self.populate_class_filter()
            # 2. Select the added student's class so the new student is visible immediately
            idx = self.class_combo.findText(added_class)
            if idx >= 0:
                self.class_combo.setCurrentIndex(idx)
            else:
                self.class_combo.setCurrentIndex(0)
            # 3. Clear search query to ensure new student is shown
            self.search_input.clear()
            self.load_students()
            # 4. Scroll to and highlight the newly added student (last row)
            if self.table.rowCount() > 0:
                last_row = self.table.rowCount() - 1
                self.table.selectRow(last_row)
                self.table.scrollToItem(self.table.item(last_row, 0))
            self.data_changed.emit()
            name = dialog.khmer_name_input.text().strip()
            QMessageBox.information(self, "ជោគជ័យ", f"បានបន្ថែមសិស្ស «{name}» ({added_class}) ដោយជោគជ័យ!")

    def edit_selected_student(self):
        s_id = self.get_selected_student_id()
        if not s_id:
            QMessageBox.information(self, "ជូនដំណឹង", "សូមជ្រើសរើសសិស្សដែលត្រូវកែប្រែជាមុនសិន!")
            return
        stu = database.get_student_by_id(s_id)
        if stu:
            dialog = StudentDialog(student_data=stu, parent=self)
            if dialog.exec():
                self.populate_class_filter()
                self.load_students()
                self.data_changed.emit()
                name = dialog.khmer_name_input.text().strip()
                QMessageBox.information(self, "ជោគជ័យ", f"បានកែប្រែព័ត៌មានសិស្ស «{name}» ដោយជោគជ័យ!")

    def delete_selected_student(self):
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "ជូនដំណឹង", "សូមជ្រើសរើសសិស្សដែលត្រូវលុបជាមុនសិន!")
            return

        count = len(selected_rows)
        confirm = QMessageBox.question(
            self,
            "បញ្ជាក់ការលុបសិស្ស",
            f"តើអ្នកពិតជាចង់លុបសិស្សចំនួន {count} នាក់ចេញពីបញ្ជីមែនឬទេ?\n"
            "ទិន្នន័យវត្តមាន និងពិន្ទុរបស់សិស្សទាំងនោះក៏នឹងត្រូវលុបផងដែរ។",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        for item in selected_rows:
            row = item.row()
            s_id = self.table.item(row, 0).data(Qt.UserRole)
            if s_id:
                database.delete_student(s_id)

        self.load_students()
        self.data_changed.emit()

    def export_csv(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "នាំចេញបញ្ជីសិស្សជា CSV", "students_list.csv", "CSV Files (*.csv)"
        )
        if not file_path:
            return

        students = database.get_students(class_name=self.class_combo.currentText())
        try:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "ល.រ", "អត្តលេខ", "ឈ្មោះខ្មែរ", "ឈ្មោះឡាតាំង", "ភេទ", "ថ្ងៃខែឆ្នាំកំណើត",
                    "ទីកន្លែងកំណើត", "ថ្នាក់", "លេខទូរស័ព្ទ", "ឈ្មោះឪពុក", "មុខរបរឪពុក",
                    "ឈ្មោះម្តាយ", "មុខរបរម្តាយ", "អាសយដ្ឋាន"
                ])
                for idx, s in enumerate(students, start=1):
                    writer.writerow([
                        idx, s['student_code'], s['khmer_name'], s['latin_name'],
                        s['gender'], s['dob'], s.get('pob', ''), s['class_name'],
                        s['phone'], s.get('father_name', ''), s.get('father_job', ''),
                        s.get('mother_name', ''), s.get('mother_job', ''), s['address']
                    ])
            QMessageBox.information(self, "ជោគជ័យ", "បាននាំចេញបញ្ជីសិស្សទៅកាន់ឯកសារ CSV ដោយជោគជ័យ!")
        except Exception as e:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចនាំចេញឯកសារបានទេ:\n{str(e)}")
