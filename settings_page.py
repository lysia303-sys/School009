"""
Settings Page (ការកំណត់) for Classroom Management System.
Features:
- School profile configuration (School name, Academic year, Class master, Room)
- Class list management (Add/Remove classes)
- Database backup & Demo data reload
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QListWidget, QListWidgetItem, QGroupBox,
    QFormLayout, QMessageBox, QFileDialog, QFrame,
    QCheckBox, QScrollArea, QDialog, QPlainTextEdit, QApplication
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, Signal

from ui.icons import create_action_icon
import cloud_sync
import database
import shutil
import os

class SettingsPage(QWidget):
    settings_changed = Signal()
    cloud_config_changed = Signal()
    sync_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("background: transparent;")

        container = QWidget()
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(12)

        # Header Title
        hdr_layout = QHBoxLayout()
        title_lbl = QLabel("ការកំណត់ប្រព័ន្ធ និងព័ត៌មានទូទៅ")
        title_lbl.setFont(QFont('Kantumruy Pro', 13, QFont.Bold))
        title_lbl.setStyleSheet("color: #0078d4;")
        hdr_layout.addWidget(title_lbl)
        hdr_layout.addStretch()

        main_layout.addLayout(hdr_layout)

        # Top section: 2 columns (School Info & Class Management)
        cols_layout = QHBoxLayout()
        cols_layout.setSpacing(14)

        # Column 1: School Profile
        school_group = QGroupBox("ព័ត៌មានសាលារៀន និងថ្នាក់រៀន")
        school_group.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        sg_layout = QVBoxLayout(school_group)
        sg_layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(10)

        self.school_input = QLineEdit()
        self.school_input.setFont(QFont('Kantumruy Pro', 10))

        self.year_input = QLineEdit()
        self.year_input.setFont(QFont('Segoe UI', 10))

        self.teacher_input = QLineEdit()
        self.teacher_input.setFont(QFont('Kantumruy Pro', 10))

        self.room_input = QLineEdit()
        self.room_input.setFont(QFont('Kantumruy Pro', 10))

        def make_l(t):
            l = QLabel(t)
            l.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
            return l

        form.addRow(make_l("ឈ្មោះសាលារៀន :"), self.school_input)
        form.addRow(make_l("ឆ្នាំសិក្សា :"), self.year_input)
        form.addRow(make_l("ឈ្មោះគ្រូបន្ទុកថ្នាក់ :"), self.teacher_input)
        form.addRow(make_l("បន្ទប់រៀន :"), self.room_input)

        sg_layout.addLayout(form)

        save_school_btn = QPushButton(" រក្សាទុកព័ត៌មានទូទៅ")
        save_school_btn.setIcon(create_action_icon('save', '#ffffff', 14))
        save_school_btn.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        save_school_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        save_school_btn.clicked.connect(self.save_school_info)
        sg_layout.addWidget(save_school_btn, alignment=Qt.AlignRight)

        cols_layout.addWidget(school_group, 50)

        # Column 2: Manage Classes
        class_group = QGroupBox("គ្រប់គ្រងបញ្ជីថ្នាក់រៀន")
        class_group.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        cg_layout = QVBoxLayout(class_group)
        cg_layout.setSpacing(8)

        self.class_list = QListWidget()
        self.class_list.setFont(QFont('Kantumruy Pro', 10))
        cg_layout.addWidget(self.class_list)

        add_cls_layout = QHBoxLayout()
        self.new_class_input = QLineEdit()
        self.new_class_input.setFont(QFont('Kantumruy Pro', 9))
        self.new_class_input.setPlaceholderText("ឧ. ថ្នាក់ទី 8A")
        add_cls_layout.addWidget(self.new_class_input)

        add_cls_btn = QPushButton(" បន្ថែមថ្នាក់")
        add_cls_btn.setIcon(create_action_icon('plus', '#0f172a', 14))
        add_cls_btn.setFont(QFont('Kantumruy Pro', 9))
        add_cls_btn.clicked.connect(self.add_class)
        add_cls_layout.addWidget(add_cls_btn)

        del_cls_btn = QPushButton(" លុបថ្នាក់")
        del_cls_btn.setIcon(create_action_icon('delete', '#dc2626', 14))
        del_cls_btn.setFont(QFont('Kantumruy Pro', 9))
        del_cls_btn.setStyleSheet("color: #dc2626;")
        del_cls_btn.clicked.connect(self.delete_class)
        add_cls_layout.addWidget(del_cls_btn)

        cg_layout.addLayout(add_cls_layout)

        cols_layout.addWidget(class_group, 50)

        main_layout.addLayout(cols_layout)

        # Data Management Box
        data_group = QGroupBox("ការគ្រប់គ្រងទិន្នន័យ (Data Management)")
        data_group.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        dg_layout = QHBoxLayout(data_group)
        dg_layout.setContentsMargins(14, 12, 14, 12)
        dg_layout.setSpacing(12)

        backup_btn = QPushButton(" បម្រុងទុកទិន្នន័យ (Backup Database)")
        backup_btn.setIcon(create_action_icon('export', '#0f172a', 14))
        backup_btn.setFont(QFont('Kantumruy Pro', 9))
        backup_btn.clicked.connect(self.backup_database)
        dg_layout.addWidget(backup_btn)

        reset_demo_btn = QPushButton(" ផ្ទុកទិន្នន័យគំរូឡើងវិញ (Reset Demo Data)")
        reset_demo_btn.setIcon(create_action_icon('refresh', '#dc2626', 14))
        reset_demo_btn.setFont(QFont('Kantumruy Pro', 9))
        reset_demo_btn.setStyleSheet("color: #dc2626;")
        reset_demo_btn.clicked.connect(self.reset_demo_data)
        dg_layout.addWidget(reset_demo_btn)

        dg_layout.addStretch()

        main_layout.addWidget(data_group)

        # Cloud Sync Box (Supabase)
        cloud_group = QGroupBox("ការកំណត់ Cloud Sync (Supabase Database)")
        cloud_group.setFont(QFont('Kantumruy Pro', 10, QFont.Bold))
        cl_layout = QVBoxLayout(cloud_group)
        cl_layout.setContentsMargins(14, 12, 14, 12)
        cl_layout.setSpacing(10)

        cloud_form = QFormLayout()
        cloud_form.setSpacing(8)

        self.supabase_url_input = QLineEdit()
        self.supabase_url_input.setFont(QFont('Segoe UI', 9))
        self.supabase_url_input.setPlaceholderText("https://your-project-id.supabase.co")

        self.supabase_key_input = QLineEdit()
        self.supabase_key_input.setFont(QFont('Segoe UI', 9))
        self.supabase_key_input.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        self.supabase_key_input.setPlaceholderText("Supabase anon / publishable key")

        cloud_form.addRow(make_l("Supabase URL :"), self.supabase_url_input)
        cloud_form.addRow(make_l("Supabase Key :"), self.supabase_key_input)
        cl_layout.addLayout(cloud_form)

        self.auto_sync_chk = QCheckBox("បើកដំណើរការ Auto-Sync ស្វ័យប្រវត្តិ (ពេលបើកកម្មវិធី និងពេលមានការផ្លាស់ប្តូរទិន្នន័យ)")
        self.auto_sync_chk.setFont(QFont('Kantumruy Pro', 9))
        cl_layout.addWidget(self.auto_sync_chk)

        self.cloud_last_sync_lbl = QLabel("ស្ថានភាព: មិនទាន់បានកំណត់")
        self.cloud_last_sync_lbl.setFont(QFont('Kantumruy Pro', 9))
        self.cloud_last_sync_lbl.setStyleSheet("color: #475569;")
        cl_layout.addWidget(self.cloud_last_sync_lbl)

        cl_btn_layout = QHBoxLayout()
        cl_btn_layout.setSpacing(8)

        save_cloud_btn = QPushButton(" រក្សាទុកការកំណត់ Cloud")
        save_cloud_btn.setIcon(create_action_icon('save', '#ffffff', 14))
        save_cloud_btn.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        save_cloud_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border-radius: 4px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
        """)
        save_cloud_btn.clicked.connect(self.save_cloud_settings)
        cl_btn_layout.addWidget(save_cloud_btn)

        test_cloud_btn = QPushButton("សាកល្បងតភ្ជាប់")
        test_cloud_btn.setFont(QFont('Kantumruy Pro', 9))
        test_cloud_btn.clicked.connect(self.test_cloud_connection)
        cl_btn_layout.addWidget(test_cloud_btn)

        sync_now_btn = QPushButton(" Sync ឥឡូវនេះ")
        sync_now_btn.setIcon(create_action_icon('refresh', '#0f766e', 14))
        sync_now_btn.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        sync_now_btn.setStyleSheet("color: #0f766e;")
        sync_now_btn.clicked.connect(self.trigger_manual_sync)
        cl_btn_layout.addWidget(sync_now_btn)

        sql_btn = QPushButton("មើល SQL Schema")
        sql_btn.setFont(QFont('Kantumruy Pro', 9))
        sql_btn.clicked.connect(self.show_supabase_sql)
        cl_btn_layout.addWidget(sql_btn)

        cl_btn_layout.addStretch()
        cl_layout.addLayout(cl_btn_layout)

        main_layout.addWidget(cloud_group)
        main_layout.addStretch()

        scroll_area.setWidget(container)
        outer_layout.addWidget(scroll_area)

    def load_settings(self):
        s = database.get_settings()
        self.school_input.setText(s.get('school_name', 'សាលាបឋម និងអនុវិទ្យាល័យ ហ៊ុន សែន'))
        self.year_input.setText(s.get('academic_year', '2025-2026'))
        self.teacher_input.setText(s.get('teacher_name', 'លោកគ្រូ សុខ ចិន្តា'))
        self.room_input.setText(s.get('room', 'បន្ទប់ 102'))

        # Load classes
        self.class_list.clear()
        classes = database.get_classes()
        for c in classes:
            item = QListWidgetItem(f"{c['name']} (បន្ទប់: {c.get('room', '-')})")
            item.setData(Qt.UserRole, c['name'])
            self.class_list.addItem(item)

        # Load Cloud Sync settings
        cfg = cloud_sync.load_cloud_config()
        self.supabase_url_input.setText(cfg.get('supabase_url', ''))
        self.supabase_key_input.setText(cfg.get('supabase_key', ''))
        self.auto_sync_chk.setChecked(bool(cfg.get('auto_sync', True)))
        self.refresh_cloud_info_label(cfg)

    def refresh_cloud_info_label(self, cfg=None):
        cfg = cfg or cloud_sync.load_cloud_config()
        if not cloud_sync.is_configured(cfg):
            self.cloud_last_sync_lbl.setText("ស្ថានភាព: មិនទាន់បានកំណត់ Supabase URL និង Key ទេ (ប្រើប្រាស់ទិន្នន័យក្នុងម៉ាស៊ីន)")
            self.cloud_last_sync_lbl.setStyleSheet("color: #64748b;")
        else:
            last_s = cfg.get('last_sync') or 'មិនទាន់ធ្លាប់ Sync'
            self.cloud_last_sync_lbl.setText(f"ស្ថានភាព: បានភ្ជាប់ Supabase | Sync ចុងក្រោយ: {last_s}")
            self.cloud_last_sync_lbl.setStyleSheet("color: #15803d;")

    def _save_cloud_fields(self):
        cfg = cloud_sync.load_cloud_config()
        cfg['supabase_url'] = self.supabase_url_input.text().strip().rstrip('/')
        cfg['supabase_key'] = self.supabase_key_input.text().strip()
        cfg['auto_sync'] = self.auto_sync_chk.isChecked()
        saved = cloud_sync.save_cloud_config(cfg)
        self.refresh_cloud_info_label(saved)
        self.cloud_config_changed.emit()
        return saved

    def save_cloud_settings(self):
        self._save_cloud_fields()
        QMessageBox.information(self, "ជោគជ័យ", "បានរក្សាទុកការកំណត់ Supabase Cloud ដោយជោគជ័យ!")

    def test_cloud_connection(self):
        url = self.supabase_url_input.text().strip()
        key = self.supabase_key_input.text().strip()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            ok, msg = cloud_sync.test_connection(url, key)
        finally:
            QApplication.restoreOverrideCursor()
        if ok:
            self._save_cloud_fields()
            QMessageBox.information(self, "តភ្ជាប់ជោគជ័យ", msg)
        else:
            QMessageBox.warning(self, "បរាជ័យក្នុងការតភ្ជាប់", msg)

    def trigger_manual_sync(self):
        cfg = self._save_cloud_fields()
        if not cloud_sync.is_configured(cfg):
            QMessageBox.warning(self, "មិនទាន់កំណត់", "សូមបញ្ចូល Supabase URL និង Key ជាមុនសិន!")
            return
        self.sync_requested.emit()

    def show_supabase_sql(self):
        sql_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "supabase_schema.sql")
        sql_text = ""
        if os.path.exists(sql_path):
            with open(sql_path, "r", encoding="utf-8") as f:
                sql_text = f.read()

        dlg = QDialog(self)
        dlg.setWindowTitle("កូដ SQL សម្រាប់បង្កើតតារាងក្នុង Supabase")
        dlg.resize(640, 480)
        layout = QVBoxLayout(dlg)

        info = QLabel("សូមចម្លង (Copy) កូដខាងក្រោម ទៅដាក់ក្នុង Supabase Dashboard -> SQL Editor ហើយចុច Run៖")
        info.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        info.setWordWrap(True)
        layout.addWidget(info)

        editor = QPlainTextEdit(sql_text)
        editor.setReadOnly(True)
        editor.setFont(QFont('Consolas', 9))
        layout.addWidget(editor)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        copy_btn = QPushButton("ចម្លងកូដ (Copy SQL)")
        copy_btn.setFont(QFont('Kantumruy Pro', 9, QFont.Bold))
        copy_btn.clicked.connect(lambda: (QApplication.clipboard().setText(sql_text), QMessageBox.information(dlg, "ជោគជ័យ", "បានចម្លងកូដ SQL រួចរាល់!")))
        close_btn = QPushButton("បិទ")
        close_btn.setFont(QFont('Kantumruy Pro', 9))
        close_btn.clicked.connect(dlg.accept)
        btn_row.addWidget(copy_btn)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        dlg.exec()

    def save_school_info(self):
        database.save_setting('school_name', self.school_input.text().strip())
        database.save_setting('academic_year', self.year_input.text().strip())
        database.save_setting('teacher_name', self.teacher_input.text().strip())
        database.save_setting('room', self.room_input.text().strip())
        QMessageBox.information(self, "ជោគជ័យ", "បានរក្សាទុកព័ត៌មានទូទៅដោយជោគជ័យ!")
        self.settings_changed.emit()

    def add_class(self):
        c_name = self.new_class_input.text().strip()
        if not c_name:
            QMessageBox.warning(self, "ការផ្ទៀងផ្ទាត់", "សូមបញ្ចូលឈ្មោះថ្នាក់រៀន!")
            return
        success, msg = database.add_class(c_name)
        if success:
            self.new_class_input.clear()
            self.load_settings()
            self.settings_changed.emit()
        else:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចបន្ថែមថ្នាក់បានទេ:\n{msg}")

    def delete_class(self):
        cur_item = self.class_list.currentItem()
        if not cur_item:
            QMessageBox.information(self, "ជូនដំណឹង", "សូមជ្រើសរើសថ្នាក់ដែលត្រូវលុបជាមុនសិន!")
            return
        c_name = cur_item.data(Qt.UserRole)

        # Check total number of classes
        classes = database.get_classes()
        if len(classes) <= 1:
            QMessageBox.warning(
                self, "មិនអាចលុបបានទេ",
                "ប្រព័ន្ធត្រូវមានថ្នាក់រៀនយ៉ាងហោចណាស់ ១ ក្នុងបញ្ជី!"
            )
            return

        # Check how many students in this class
        stu_count = database.get_class_student_count(c_name)
        if stu_count > 0:
            confirm = QMessageBox.question(
                self, "បញ្ជាក់ការលុបថ្នាក់រៀន",
                f"⚠️ ការព្រមាន: ថ្នាក់ '{c_name}' កំពុងមានសិស្សចំនួន {stu_count} នាក់!\n\n"
                f"ប្រសិនបើអ្នកលុបថ្នាក់នេះ ទិន្នន័យសិស្ស វត្តមាន និងពិន្ទុទាំងអស់របស់ថ្នាក់នេះនឹងត្រូវលុបចេញពីប្រព័ន្ធដោយស្វ័យប្រវត្តិ។\n\n"
                f"តើអ្នកពិតជាចង់លុបថ្នាក់ '{c_name}' មែនឬទេ?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
        else:
            confirm = QMessageBox.question(
                self, "បញ្ជាក់ការលុបថ្នាក់រៀន",
                f"តើអ្នកពិតជាចង់លុបថ្នាក់ '{c_name}' មែនឬទេ?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )

        if confirm == QMessageBox.Yes:
            success, msg = database.delete_class(c_name)
            if success:
                self.load_settings()
                QMessageBox.information(self, "ជោគជ័យ", f"បានលុបថ្នាក់ '{c_name}' ដោយជោគជ័យ!")
                self.settings_changed.emit()
            else:
                QMessageBox.critical(self, "កំហុស", f"មិនអាចលុបថ្នាក់បានទេ:\n{msg}")

    def backup_database(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "បម្រុងទុកទិន្នន័យ", "classroom_backup.db", "SQLite Database (*.db)"
        )
        if not file_path:
            return
        try:
            shutil.copyfile(database.DB_PATH, file_path)
            QMessageBox.information(self, "ជោគជ័យ", "បានបម្រុងទុកទិន្នន័យដោយជោគជ័យ!")
        except Exception as e:
            QMessageBox.critical(self, "កំហុស", f"មិនអាចបម្រុងទុកទិន្នន័យបានទេ:\n{str(e)}")

    def reset_demo_data(self):
        confirm = QMessageBox.question(
            self, "បញ្ជាក់ការកំណត់ឡើងវិញ",
            "តើអ្នកពិតជាចង់កំណត់ទិន្នន័យទាំងអស់ទៅជាទិន្នន័យគំរូដើម (47 សិស្ស, 45 វត្តមាន, 2 អវត្តមាន) មែនឬទេ?",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm == QMessageBox.Yes:
            database.init_db(force_reset=True)
            self.load_settings()
            QMessageBox.information(self, "ជោគជ័យ", "បានផ្ទុកទិន្នន័យគំរូឡើងវិញដោយជោគជ័យ!")
            self.settings_changed.emit()
