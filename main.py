"""
Entry point for Classroom Management System (ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន).
PySide6 Windows Desktop Application.
"""

import sys
import os

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont, QIcon, QPalette, QColor
from PySide6.QtCore import Qt

import database
from ui.combo_helper import install_combo_enhancements
from ui.main_window import MainWindow

def main():
    # Enable High DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    # Automatically enhance all QComboBox widgets (Khmer rendering, no white-on-white, auto width)
    install_combo_enhancements()

    app = QApplication(sys.argv)
    app.setApplicationName("Classroom Management System")
    app.setApplicationDisplayName("Classroom Manager - ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន")
    app.setStyle("Fusion")

    # High-contrast palette to ensure any native menus or selections never render white-on-white
    palette = app.palette()
    palette.setColor(QPalette.Highlight, QColor("#0078d4"))
    palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.Base, QColor("#ffffff"))
    palette.setColor(QPalette.Text, QColor("#0f172a"))
    app.setPalette(palette)

    # Khmer font setup with Windows native fallbacks
    # Priority: Kantumruy Pro -> Khmer OS Battambang -> Leelawadee UI -> DaunPenh -> sans-serif
    # Note: Avoid using Segoe UI in the fallback chain for Khmer text because Windows Segoe UI
    # fallback fails to shape Khmer Unicode complex characters (causing dotted circles ◌ on subscripts/vowels).
    default_font = QFont()
    default_font.setFamilies([
        "Kantumruy Pro", "Khmer OS Battambang", "Leelawadee UI",
        "DaunPenh", "sans-serif"
    ])
    default_font.setPointSize(9)
    app.setFont(default_font)

    # Global Styling for Menus, Comboboxes, Headers, and Popups (High contrast, crisp Khmer rendering)
    app.setStyleSheet("""
        QHeaderView::section {
            font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
            font-size: 12pt;
            font-weight: bold;
        }
        QTableWidget, QTableView {
            font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
            font-size: 12pt;
        }
        QRadioButton {
            font-family: 'Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', sans-serif;
        }
        QMenuBar {
            background-color: #f1f5f9;
            color: #0f172a;
            border-bottom: 1px solid #cbd5e1;
            padding: 2px 4px;
        }
        QMenuBar::item {
            padding: 4px 10px;
            background: transparent;
            color: #0f172a;
        }
        QMenuBar::item:selected {
            background-color: #e2e8f0;
            color: #0078d4;
            border-radius: 4px;
        }
        QMenu {
            background-color: #ffffff;
            border: 1px solid #cbd5e1;
            padding: 4px;
            color: #0f172a;
        }
        QMenu::item {
            padding: 6px 22px 6px 14px;
            color: #0f172a;
            background-color: transparent;
            font-size: 9pt;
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
        QComboBox {
            background-color: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 4px;
            padding: 3px 26px 3px 10px;
            min-width: 120px;
            min-height: 25px;
            color: #0f172a;
            font-size: 9pt;
        }
        QComboBox:hover {
            border-color: #0078d4;
            background-color: #f8fafc;
        }
        QComboBox:focus {
            border: 1.5px solid #0078d4;
        }
        QComboBox::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 22px;
            border-left: 1px solid #e2e8f0;
            border-top-right-radius: 4px;
            border-bottom-right-radius: 4px;
            background-color: #f8fafc;
        }
        QComboBox::down-arrow {
            image: none;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 5px solid #475569;
            width: 0;
            height: 0;
        }
        QComboBox QAbstractItemView {
            background-color: #ffffff;
            color: #0f172a;
            border: 1.5px solid #0078d4;
            border-radius: 4px;
            selection-background-color: #0078d4;
            selection-color: #ffffff;
            outline: none;
            padding: 2px;
            min-width: 150px;
        }
    """)

    # Initialize SQLite database
    database.init_db()

    # Launch MainWindow
    window = MainWindow()
    window.show()

    sys.exit(app.exec())

if __name__ == '__main__':
    main()
