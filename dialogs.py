"""
Dialogs for Classroom Management System.
Includes: Student Add/Edit Dialog, Score Entry Dialog, and About Dialog.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QDateEdit, QPushButton, QFormLayout, QMessageBox,
    QDialogButtonBox, QFrame, QDoubleSpinBox, QGroupBox, QScrollArea, QWidget
)
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtCore import Qt, QDate
import database
from khmer_romanizer import khmer_to_latin
import os

class StudentDialog(QDialog):
    def __init__(self, student_data=None, default_class="ថ្នាក់ទី 6A", parent=None):
        super().__init__(parent)
        self.student_data = student_data
        self.default_class = default_class
        self.is_edit = student_data is not None
        self.latin_manually_edited = bool(student_data and student_data.get('latin_name'))
        
        self.setWindowTitle("កែប្រែព័ត៌មានសិស្ស" if self.is_edit else "បន្ថែមសិស្សថ្មី")
        self.setFixedWidth(540)
        self.setMinimumHeight(480)
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 14, 16, 14)
        main_layout.setSpacing(10)

        # Header Title
        title_lbl = QLabel("កែប្រែព័ត៌មានសិស្ស" if self.is_edit else "បន្ថែមសិស្សថ្មី")
        title_lbl.setFont(QFont('Kantumruy Pro', 13, QFont.Bold))
        title_lbl.setStyleSheet("color: #0078d4;")
        main_layout.addWidget(title_lbl)

        # Scroll Area for Form
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("background: transparent;")

        scroll_content = QWidget()
        form_layout = QFormLayout(scroll_content)
        form_layout.setSpacing(10)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        def make_label(text):
            l = QLabel(text)
            l.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
            return l

        # Student Code
        self.code_input = QLineEdit()
        self.code_input.setFont(QFont('Segoe UI', 9))
        self.code_input.setPlaceholderText("ឧ. STU-048")
        
        # Khmer Name
        self.khmer_name_input = QLineEdit()
        self.khmer_name_input.setFont(QFont('Kantumruy Pro', 9))
        self.khmer_name_input.setPlaceholderText("បញ្ចូលឈ្មោះជាភាសាខ្មែរ")
        self.khmer_name_input.textChanged.connect(self.on_khmer_name_changed)

        # Latin Name (Auto-generated from Khmer name, with manual override support)
        self.latin_name_input = QLineEdit()
        self.latin_name_input.setFont(QFont('Segoe UI', 9))
        self.latin_name_input.setPlaceholderText("ឈ្មោះឡាតាំង (បំប្លែងស្វ័យប្រវត្តិ)")
        self.latin_name_input.textEdited.connect(self.on_latin_name_edited)

        self.btn_auto_latin = QPushButton(" ⚡ អូតូ")
        self.btn_auto_latin.setFont(QFont('Kantumruy Pro', 8, QFont.Bold))
        self.btn_auto_latin.setToolTip("ចុចដើម្បីបំប្លែងឈ្មោះខ្មែរទៅជាអក្សរឡាតាំងស្វ័យប្រវត្តិ")
        self.btn_auto_latin.setStyleSheet("""
            QPushButton {
                background-color: #f1f5f9;
                color: #0078d4;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QPushButton:hover {
                background-color: #e0f2fe;
                border-color: #0284c7;
            }
        """)
        self.btn_auto_latin.clicked.connect(self.force_romanize)

        latin_layout = QHBoxLayout()
        latin_layout.setContentsMargins(0, 0, 0, 0)
        latin_layout.setSpacing(6)
        latin_layout.addWidget(self.latin_name_input, 1)
        latin_layout.addWidget(self.btn_auto_latin)

        # Gender
        self.gender_combo = QComboBox()
        self.gender_combo.setFont(QFont('Kantumruy Pro', 9))
        self.gender_combo.setMinimumWidth(120)
        self.gender_combo.addItems(["ប្រុស", "ស្រី"])

        # Date of Birth
        self.dob_edit = QDateEdit()
        self.dob_edit.setFont(QFont('Segoe UI', 9))
        self.dob_edit.setCalendarPopup(True)
        self.dob_edit.setDisplayFormat("yyyy-MM-dd")
        self.dob_edit.setDate(QDate(2014, 1, 1))

        # Place of Birth (ទីកន្លែងកំណើត)
        self.pob_input = QLineEdit()
        self.pob_input.setFont(QFont('Kantumruy Pro', 9))
        self.pob_input.setPlaceholderText("ភូមិ / ឃុំ / ស្រុក / ខេត្ត...")

        # Class
        self.class_combo = QComboBox()
        self.class_combo.setFont(QFont('Kantumruy Pro', 9))
        self.class_combo.setMinimumWidth(140)
        self.class_combo.setEditable(True)
        classes = database.get_classes()
        for c in classes:
            self.class_combo.addItem(c['name'])
        
        # Phone
        self.phone_input = QLineEdit()
        self.phone_input.setFont(QFont('Segoe UI', 9))
        self.phone_input.setPlaceholderText("012 345 678")

        # Address
        self.address_input = QLineEdit()
        self.address_input.setFont(QFont('Kantumruy Pro', 9))
        self.address_input.setPlaceholderText("រាជធានីភ្នំពេញ / ខេត្ត...")

        # Father Information (ឪពុក និង មុខរបរ)
        self.father_name_input = QLineEdit()
        self.father_name_input.setFont(QFont('Kantumruy Pro', 9))
        self.father_name_input.setPlaceholderText("ឈ្មោះឪពុក")

        self.father_job_input = QLineEdit()
        self.father_job_input.setFont(QFont('Kantumruy Pro', 9))
        self.father_job_input.setPlaceholderText("មុខរបរឪពុក (ឧ. កសិករ, អាជីវករ...)")

        father_layout = QHBoxLayout()
        father_layout.addWidget(self.father_name_input, 3)
        f_lbl = QLabel("មុខរបរ:")
        f_lbl.setFont(QFont('Kantumruy Pro', 9))
        father_layout.addWidget(f_lbl)
        father_layout.addWidget(self.father_job_input, 3)

        # Mother Information (ម្តាយ និង មុខរបរ)
        self.mother_name_input = QLineEdit()
        self.mother_name_input.setFont(QFont('Kantumruy Pro', 9))
        self.mother_name_input.setPlaceholderText("ឈ្មោះម្តាយ")

        self.mother_job_input = QLineEdit()
        self.mother_job_input.setFont(QFont('Kantumruy Pro', 9))
        self.mother_job_input.setPlaceholderText("មុខរបរម្តាយ (ឧ. មេផ្ទះ, អាជីវករ...)")

        mother_layout = QHBoxLayout()
        mother_layout.addWidget(self.mother_name_input, 3)
        m_lbl = QLabel("មុខរបរ:")
        m_lbl.setFont(QFont('Kantumruy Pro', 9))
        mother_layout.addWidget(m_lbl)
        mother_layout.addWidget(self.mother_job_input, 3)

        # Add to form layout
        form_layout.addRow(make_label("អត្តលេខសិស្ស :"), self.code_input)
        form_layout.addRow(make_label("ឈ្មោះខ្មែរ * :"), self.khmer_name_input)
        form_layout.addRow(make_label("ឈ្មោះឡាតាំង :"), latin_layout)
        form_layout.addRow(make_label("ភេទ :"), self.gender_combo)
        form_layout.addRow(make_label("ថ្ងៃខែឆ្នាំកំណើត :"), self.dob_edit)
        form_layout.addRow(make_label("ទីកន្លែងកំណើត :"), self.pob_input)
        form_layout.addRow(make_label("ថ្នាក់រៀន :"), self.class_combo)
        form_layout.addRow(make_label("លេខទូរស័ព្ទ :"), self.phone_input)
        form_layout.addRow(make_label("អាសយដ្ឋានបច្ចុប្បន្ន :"), self.address_input)
        
        # Parent section line
        sep_line = QFrame()
        sep_line.setFrameShape(QFrame.HLine)
        sep_line.setFrameShadow(QFrame.Sunken)
        sep_line.setStyleSheet("color: #cbd5e1; margin: 4px 0;")
        form_layout.addRow(sep_line)

        parent_title = QLabel("ព័ត៌មានឪពុកម្តាយ ឬអាណាព្យាបាល")
        parent_title.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        parent_title.setStyleSheet("color: #0d47a1;")
        form_layout.addRow(parent_title)

        form_layout.addRow(make_label("ឪពុក និងមុខរបរ :"), father_layout)
        form_layout.addRow(make_label("ម្តាយ និងមុខរបរ :"), mother_layout)

        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)

        # Populate if editing
        if self.is_edit:
            self.code_input.setText(self.student_data.get('student_code', ''))
            self.khmer_name_input.setText(self.student_data.get('khmer_name', ''))
            self.latin_name_input.setText(self.student_data.get('latin_name', ''))
            g_idx = self.gender_combo.findText(self.student_data.get('gender', 'ប្រុស'))
            if g_idx >= 0:
                self.gender_combo.setCurrentIndex(g_idx)
            dob_str = self.student_data.get('dob', '2014-01-01')
            q_date = QDate.fromString(dob_str, "yyyy-MM-dd")
            if q_date.isValid():
                self.dob_edit.setDate(q_date)
            self.pob_input.setText(self.student_data.get('pob', ''))
            c_idx = self.class_combo.findText(self.student_data.get('class_name', self.default_class))
            if c_idx >= 0:
                self.class_combo.setCurrentIndex(c_idx)
            self.phone_input.setText(self.student_data.get('phone', ''))
            self.address_input.setText(self.student_data.get('address', ''))
            self.father_name_input.setText(self.student_data.get('father_name', ''))
            self.father_job_input.setText(self.student_data.get('father_job', ''))
            self.mother_name_input.setText(self.student_data.get('mother_name', ''))
            self.mother_job_input.setText(self.student_data.get('mother_job', ''))
        else:
            self.code_input.setText(database.get_next_student_code())
            c_idx = self.class_combo.findText(self.default_class)
            if c_idx >= 0:
                self.class_combo.setCurrentIndex(c_idx)
            elif self.default_class:
                self.class_combo.setEditText(self.default_class)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("បោះបង់")
        cancel_btn.setFont(QFont('Kantumruy Pro', 9))
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(" រក្សាទុក")
        save_btn.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 6px 20px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        save_btn.clicked.connect(self.save_data)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        main_layout.addLayout(btn_layout)

    def on_khmer_name_changed(self, text):
        clean = text.strip()
        if not clean:
            if not self.is_edit:
                self.latin_manually_edited = False
                self.latin_name_input.clear()
            return
        if not self.latin_manually_edited or not self.latin_name_input.text().strip():
            latin = khmer_to_latin(text)
            self.latin_name_input.blockSignals(True)
            self.latin_name_input.setText(latin)
            self.latin_name_input.blockSignals(False)

    def on_latin_name_edited(self, text):
        self.latin_manually_edited = bool(text.strip())

    def force_romanize(self):
        kh_text = self.khmer_name_input.text().strip()
        if kh_text:
            latin = khmer_to_latin(kh_text)
            self.latin_name_input.setText(latin)
            self.latin_manually_edited = False

    def save_data(self):
        khmer_name = self.khmer_name_input.text().strip()
        if not khmer_name:
            QMessageBox.warning(self, "ការផ្ទៀងផ្ទាត់", "សូមបញ្ចូលឈ្មោះសិស្សជាភាសាខ្មែរ!")
            self.khmer_name_input.setFocus()
            return

        code = self.code_input.text().strip()
        if not code:
            QMessageBox.warning(self, "ការផ្ទៀងផ្ទាត់", "សូមបញ្ចូលអត្តលេខសិស្ស!")
            return

        latin = self.latin_name_input.text().strip()
        gender = self.gender_combo.currentText()
        dob = self.dob_edit.date().toString("yyyy-MM-dd")
        pob = self.pob_input.text().strip()
        cls_name = self.class_combo.currentText().strip()
        phone = self.phone_input.text().strip()
        addr = self.address_input.text().strip()
        father_name = self.father_name_input.text().strip()
        father_job = self.father_job_input.text().strip()
        mother_name = self.mother_name_input.text().strip()
        mother_job = self.mother_job_input.text().strip()

        if self.is_edit:
            success, msg = database.update_student(
                self.student_data['id'], code, khmer_name, latin, gender, dob, cls_name,
                phone=phone, address=addr, pob=pob,
                father_name=father_name, father_job=father_job,
                mother_name=mother_name, mother_job=mother_job
            )
        else:
            success, msg = database.add_student(
                code, khmer_name, latin, gender, dob, cls_name,
                phone=phone, address=addr, pob=pob,
                father_name=father_name, father_job=father_job,
                mother_name=mother_name, mother_job=mother_job
            )

        if success:
            self.accept()
        else:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចរក្សាទុកទិន្នន័យបានទេ:\n{msg}")

class ScoreEntryDialog(QDialog):
    def __init__(self, student_row, exam_period="ខែវិច្ឆិកា", parent=None):
        super().__init__(parent)
        self.student_row = student_row
        self.exam_period = exam_period
        self.setWindowTitle(f"បញ្ចូលពិន្ទុ - {student_row['khmer_name']} ({student_row['class_name']})")
        self.setFixedWidth(440)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Header info
        hdr_lbl = QLabel(f"សិស្ស: {self.student_row['khmer_name']} | សម័យប្រឡង: {self.exam_period}")
        hdr_lbl.setFont(QFont('Kantumruy Pro', 11, QFont.Bold))
        hdr_lbl.setStyleSheet("color: #0078d4;")
        layout.addWidget(hdr_lbl)

        form = QFormLayout()
        form.setSpacing(8)

        self.spin_khmer = self.create_spinbox(self.student_row.get('khmer_lit', 80.0))
        self.spin_math = self.create_spinbox(self.student_row.get('math', 85.0))
        self.spin_phys = self.create_spinbox(self.student_row.get('physics', 80.0))
        self.spin_chem = self.create_spinbox(self.student_row.get('chemistry', 80.0))
        self.spin_bio = self.create_spinbox(self.student_row.get('biology', 85.0))
        self.spin_hist = self.create_spinbox(self.student_row.get('history', 85.0))
        self.spin_eng = self.create_spinbox(self.student_row.get('english', 85.0))

        def make_l(t):
            l = QLabel(t)
            l.setFont(QFont('Kantumruy Pro', 10))
            return l

        form.addRow(make_l("ភាសាខ្មែរ (Max 100):"), self.spin_khmer)
        form.addRow(make_l("គណិតវិទ្យា (Max 100):"), self.spin_math)
        form.addRow(make_l("រូបវិទ្យា (Max 100):"), self.spin_phys)
        form.addRow(make_l("គីមីវិទ្យា (Max 100):"), self.spin_chem)
        form.addRow(make_l("ជីវវិទ្យា (Max 100):"), self.spin_bio)
        form.addRow(make_l("ប្រវត្តិវិទ្យា (Max 100):"), self.spin_hist)
        form.addRow(make_l("ភាសាអង់គ្លេស (Max 100):"), self.spin_eng)

        layout.addLayout(form)

        # Live calculation box
        calc_box = QGroupBox("សង្ខេបលទ្ធផល")
        calc_box.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        calc_layout = QHBoxLayout(calc_box)
        
        self.total_lbl = QLabel("សរុប: 0")
        self.total_lbl.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        
        self.avg_lbl = QLabel("មធ្យមភាគ: 0.0")
        self.avg_lbl.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))

        self.grade_lbl = QLabel("និទ្ទេស: -")
        self.grade_lbl.setFont(QFont('Segoe UI', 11, QFont.Bold))
        self.grade_lbl.setStyleSheet("color: #16a34a;")

        calc_layout.addWidget(self.total_lbl)
        calc_layout.addWidget(self.avg_lbl)
        calc_layout.addWidget(self.grade_lbl)

        layout.addWidget(calc_box)
        self.recalc()

        # Connect signals
        for s in [self.spin_khmer, self.spin_math, self.spin_phys, self.spin_chem, self.spin_bio, self.spin_hist, self.spin_eng]:
            s.valueChanged.connect(self.recalc)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("បោះបង់")
        cancel_btn.setFont(QFont('Kantumruy Pro', 10))
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(" រក្សាទុកពិន្ទុ")
        save_btn.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 6px 18px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        save_btn.clicked.connect(self.save_scores)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def create_spinbox(self, val):
        sb = QDoubleSpinBox()
        sb.setFont(QFont('Segoe UI', 10))
        sb.setRange(0.0, 100.0)
        sb.setDecimals(1)
        sb.setSingleStep(1.0)
        sb.setValue(float(val) if val is not None else 80.0)
        return sb

    def recalc(self):
        tot = (self.spin_khmer.value() + self.spin_math.value() + self.spin_phys.value() +
               self.spin_chem.value() + self.spin_bio.value() + self.spin_hist.value() + self.spin_eng.value())
        avg = tot / 7.0
        self.total_lbl.setText(f"សរុប: {tot:.1f}")
        self.avg_lbl.setText(f"មធ្យមភាគ: {avg:.1f}")

        if avg >= 90:
            g = 'A'
        elif avg >= 80:
            g = 'B'
        elif avg >= 70:
            g = 'C'
        elif avg >= 60:
            g = 'D'
        elif avg >= 50:
            g = 'E'
        else:
            g = 'F'
        self.grade_lbl.setText(f"និទ្ទេស: {g}")

    def save_scores(self):
        success, msg = database.save_student_score(
            self.student_row['id'],
            self.student_row['class_name'],
            self.exam_period,
            self.spin_khmer.value(),
            self.spin_math.value(),
            self.spin_phys.value(),
            self.spin_chem.value(),
            self.spin_bio.value(),
            self.spin_hist.value(),
            self.spin_eng.value()
        )
        if success:
            self.accept()
        else:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចរក្សាទុកពិន្ទុបានទេ:\n{msg}")

class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("អំពីកម្មវិធី - Classroom Management System")
        self.setFixedSize(500, 360)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        # Logo and Title
        hdr_layout = QHBoxLayout()
        logo_lbl = QLabel()
        logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets', 'school_logo.png')
        if os.path.exists(logo_path):
            logo_lbl.setPixmap(QPixmap(logo_path).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        hdr_layout.addWidget(logo_lbl)

        title_vbox = QVBoxLayout()
        app_title = QLabel("ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន")
        app_title.setFont(QFont('Kantumruy Pro', 14, QFont.Bold))
        app_title.setStyleSheet("color: #0d47a1;")

        app_sub = QLabel("Classroom Management System (Version 1.0.0)")
        app_sub.setFont(QFont('Segoe UI', 10, QFont.Bold))
        app_sub.setStyleSheet("color: #475569;")

        title_vbox.addWidget(app_title)
        title_vbox.addWidget(app_sub)
        hdr_layout.addLayout(title_vbox)
        hdr_layout.addStretch()

        layout.addLayout(hdr_layout)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)

        # Description
        desc_lbl = QLabel("""
កម្មវិធីគ្រប់គ្រងថ្នាក់រៀនសម្រាប់សាលារៀនកម្ពុជា
• គ្រប់គ្រងបញ្ជីឈ្មោះសិស្ស និងព័ត៌មានលម្អិត
• កត់ត្រាវត្តមានសិស្សប្រចាំថ្ងៃ និងតាមដានអវត្តមាន
• គ្រប់គ្រងការបញ្ចូលពិន្ទុ គណនាមធ្យមភាគ និងចំណាត់ថ្នាក់ស្វ័យប្រវត្តិ
• បង្ហាញស្ថិតិសង្ខេប និងក្រាហ្វិកងាយស្រួលយល់
• ពិនិត្យកាលវិភាគបង្រៀនប្រចាំសប្តាហ៍
• នាំចេញរបាយការណ៍ជាឯកសារ Excel / CSV
        """)
        desc_lbl.setFont(QFont('Kantumruy Pro', 9))
        desc_lbl.setStyleSheet("color: #334155; line-height: 1.5;")
        layout.addWidget(desc_lbl)

        layout.addStretch()

        # Close button
        btn_box = QHBoxLayout()
        btn_box.addStretch()
        close_btn = QPushButton("បិទ (Close)")
        close_btn.setFont(QFont('Kantumruy Pro', 10))
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 6px 20px;
            }
        """)
        close_btn.clicked.connect(self.accept)
        btn_box.addWidget(close_btn)
        layout.addLayout(btn_box)
