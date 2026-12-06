"""
Custom styling and item delegate for QComboBox to support Khmer text rendering,
high contrast hover/selection (crisp white text on solid #0078d4 blue),
preventing text clipping or truncation.
"""

from PySide6.QtWidgets import QComboBox, QStyledItemDelegate, QStyle, QHeaderView
from PySide6.QtGui import QColor, QPainter, QFont
from PySide6.QtCore import Qt, QSize

class KhmerComboBoxDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        painter.save()
        is_active = bool(option.state & (QStyle.State_Selected | QStyle.State_MouseOver))
        
        # High contrast background
        if is_active:
            painter.fillRect(option.rect, QColor("#0078d4"))
            painter.setPen(QColor("#ffffff"))
        else:
            painter.fillRect(option.rect, QColor("#ffffff"))
            painter.setPen(QColor("#0f172a"))
            
        text = index.data(Qt.DisplayRole) or ""
        # Generous horizontal padding so text isn't pressed against edges
        text_rect = option.rect.adjusted(12, 0, -12, 0)
        painter.setFont(option.font)
        painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, text)
        painter.restore()

    def sizeHint(self, option, index):
        fm = option.fontMetrics
        text = index.data(Qt.DisplayRole) or ""
        w = fm.horizontalAdvance(text) + 36
        # Min height 30px to prevent clipping Khmer vowel/subscript diacritics
        h = max(fm.height() + 10, 30)
        return QSize(w, h)

_installed = False

def install_combo_enhancements():
    global _installed
    if _installed:
        return
    _installed = True

    _orig_combo_init = QComboBox.__init__
    def _patched_combo_init(self, *args, **kwargs):
        _orig_combo_init(self, *args, **kwargs)
        self.setItemDelegate(KhmerComboBoxDelegate(self))
        if self.view():
            self.view().setMouseTracking(True)
            self.view().setMinimumWidth(150)
    QComboBox.__init__ = _patched_combo_init

    _orig_show_popup = QComboBox.showPopup
    def _patched_show_popup(self):
        fm = self.fontMetrics()
        max_w = 150
        for i in range(self.count()):
            w = fm.horizontalAdvance(self.itemText(i)) + 40
            if w > max_w:
                max_w = w
        if self.view():
            self.view().setMinimumWidth(max_w)
        _orig_show_popup(self)
    QComboBox.showPopup = _patched_show_popup

    # Also automatically enhance all QHeaderView instances with native Khmer font priority
    _orig_header_init = QHeaderView.__init__
    def _patched_header_init(self, *args, **kwargs):
        _orig_header_init(self, *args, **kwargs)
        f = QFont()
        f.setFamilies(['Kantumruy Pro', 'Khmer OS Battambang', 'Leelawadee UI', 'DaunPenh', 'sans-serif'])
        f.setPointSize(10)
        f.setBold(True)
        self.setFont(f)
    QHeaderView.__init__ = _patched_header_init
