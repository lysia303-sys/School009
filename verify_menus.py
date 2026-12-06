import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QKeyEvent, QColor
from PySide6.QtCore import Qt, QTimer, QEvent
from PIL import Image
import numpy as np

import main
from ui.main_window import MainWindow

def test_menus_and_combos():
    app = QApplication.instance()
    win = MainWindow()
    win.show()

    # Step 1: Test Dashboard class_combo popup
    combo = win.dashboard_page.class_combo
    print(f"[TEST 1] Testing class_combo with items: {[combo.itemText(i) for i in range(combo.count())]}")
    combo.showPopup()
    view = combo.view()
    
    # Check width
    print(f"  Combo width: {combo.width()}, Popup view width: {view.width()}")
    assert view.width() >= 150, f"Popup view too narrow: {view.width()}"

    # Press Key_Down to highlight item 1
    press_event = QKeyEvent(QEvent.KeyPress, Qt.Key_Down, Qt.NoModifier)
    release_event = QKeyEvent(QEvent.KeyRelease, Qt.Key_Down, Qt.NoModifier)
    QApplication.sendEvent(view, press_event)
    QApplication.sendEvent(view, release_event)

    pixmap_combo = view.grab()
    pixmap_combo.save("screenshot_combo_popup.png")
    print("  Saved screenshot_combo_popup.png")

    # Analyze combo screenshot
    arr_combo = np.array(Image.open("screenshot_combo_popup.png").convert("RGB"))
    blue_pixels = np.where((arr_combo[:, :, 0] == 0) & (arr_combo[:, :, 1] == 120) & (arr_combo[:, :, 2] == 212))
    assert len(blue_pixels[0]) > 500, f"Blue highlight not found! Count={len(blue_pixels[0])}"
    print(f"  [PASS] Combobox highlighted item has {len(blue_pixels[0])} #0078d4 blue pixels!")

    combo.hidePopup()

    # Step 2: Test QMenu popup
    print("[TEST 2] Testing QMenu")
    menubar = win.menuBar()
    actions = menubar.actions()
    data_menu = actions[1].menu() # "ទិន្នន័យ"
    data_menu.popup(win.mapToGlobal(win.pos()))
    menu_actions = data_menu.actions()
    data_menu.setActiveAction(menu_actions[0])

    pixmap_menu = data_menu.grab()
    pixmap_menu.save("screenshot_menu_popup.png")
    print("  Saved screenshot_menu_popup.png")

    arr_menu = np.array(Image.open("screenshot_menu_popup.png").convert("RGB"))
    menu_blue = np.where((arr_menu[:, :, 0] == 0) & (arr_menu[:, :, 1] == 120) & (arr_menu[:, :, 2] == 212))
    assert len(menu_blue[0]) > 500, f"Menu blue highlight not found! Count={len(menu_blue[0])}"
    print(f"  [PASS] QMenu active item has {len(menu_blue[0])} #0078d4 blue pixels!")

    data_menu.close()
    win.close()
    print("\n>>> ALL MENU & DROPDOWN TESTS PASSED PERFECTLY! <<<")
    app.quit()

if __name__ == "__main__":
    # Simulate main setup
    from ui.combo_helper import install_combo_enhancements
    install_combo_enhancements()
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    from PySide6.QtGui import QPalette
    palette = app.palette()
    palette.setColor(QPalette.Highlight, QColor("#0078d4"))
    palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.Base, QColor("#ffffff"))
    palette.setColor(QPalette.Text, QColor("#0f172a"))
    app.setPalette(palette)

    QTimer.singleShot(200, test_menus_and_combos)
    app.exec()
