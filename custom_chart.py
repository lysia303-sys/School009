"""
Custom QPainter Bar Chart Widget matching the reference image.
Features:
- Pixel-perfect Y-axis scaling (0 to 50 or dynamic)
- Light horizontal grid lines
- 3 distinct bars: មានវត្តមាន (Blue), អវត្តមាន (Red), សរុប (Green)
- Labels above each bar
- Clean Khmer typography
- Responsive to resizing and dynamic data updates
"""

from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QFontMetrics
from PySide6.QtCore import Qt, QRectF, QPointF

class AttendanceBarChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.present_count = 45
        self.absent_count = 2
        self.total_count = 47
        self.chart_title = "ស្ថិតិវត្តមានសិស្ស"
        self.setMinimumSize(320, 220)
        self.setStyleSheet("background: white;")

    def set_data(self, present, absent, total, title="ស្ថិតិវត្តមានសិស្ស"):
        self.present_count = present
        self.absent_count = absent
        self.total_count = total
        self.chart_title = title
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w = self.width()
        h = self.height()

        # Fill background white
        p.fillRect(0, 0, w, h, QColor('#ffffff'))

        # Title at top
        title_font = QFont('Kantumruy Pro', 12, QFont.Bold)
        p.setFont(title_font)
        p.setPen(QColor('#1e293b'))
        p.drawText(QRectF(0, 10, w, 26), Qt.AlignCenter, self.chart_title)

        # Plot margins
        left_margin = 45.0
        right_margin = 25.0
        top_margin = 45.0
        bottom_margin = 42.0

        plot_w = w - left_margin - right_margin
        plot_h = h - top_margin - bottom_margin

        if plot_w <= 10 or plot_h <= 10:
            p.end()
            return

        # Determine Y scale
        max_val = max(self.total_count, self.present_count, self.absent_count, 10)
        # Round up to multiple of 10
        y_max = ((int(max_val) // 10) + 1) * 10
        if y_max < 50:
            y_max = 50

        # Draw horizontal gridlines and Y-axis labels
        grid_font = QFont('Segoe UI', 9)
        p.setFont(grid_font)
        p.setPen(QColor('#475569'))

        step = 10 if y_max <= 60 else 20
        grid_pen = QPen(QColor('#cbd5e1'), 1, Qt.SolidLine)

        for val in range(0, y_max + 1, step):
            y_pos = top_margin + plot_h - (val / float(y_max)) * plot_h
            
            # Y label
            p.setPen(QColor('#1e293b'))
            p.drawText(QRectF(0, y_pos - 10, left_margin - 8, 20), Qt.AlignRight | Qt.AlignVCenter, str(val))

            # Grid line
            p.setPen(grid_pen)
            p.drawLine(QPointF(left_margin, y_pos), QPointF(left_margin + plot_w, y_pos))

        # Baseline
        base_pen = QPen(QColor('#334155'), 1.5, Qt.SolidLine)
        p.setPen(base_pen)
        baseline_y = top_margin + plot_h
        p.drawLine(QPointF(left_margin, baseline_y), QPointF(left_margin + plot_w, baseline_y))

        # Bars configuration
        # 1. មានវត្តមាន (Blue)
        # 2. អវត្តមាន (Red)
        # 3. សរុប (Green)
        bars = [
            {
                'label': 'មានវត្តមាន',
                'value': self.present_count,
                'color': QColor('#0084ff'),
                'border': QColor('#0069d9')
            },
            {
                'label': 'អវត្តមាន',
                'value': self.absent_count,
                'color': QColor('#e53935'),
                'border': QColor('#c62828')
            },
            {
                'label': 'សរុប',
                'value': self.total_count,
                'color': QColor('#2e7d32'),
                'border': QColor('#1b5e20')
            }
        ]

        bar_count = len(bars)
        slot_w = plot_w / float(bar_count)
        # Bar width around 45% of slot width, capped at ~60px
        bar_w = min(60.0, max(28.0, slot_w * 0.46))

        val_font = QFont('Segoe UI', 10, QFont.Bold)
        label_font = QFont('Kantumruy Pro', 10)

        for idx, bar in enumerate(bars):
            val = bar['value']
            slot_center_x = left_margin + (idx + 0.5) * slot_w
            bar_x = slot_center_x - (bar_w / 2.0)

            # Bar height
            bar_h = (val / float(y_max)) * plot_h
            bar_y = baseline_y - bar_h

            # Draw bar rectangle
            p.setPen(QPen(bar['border'], 1))
            p.setBrush(QBrush(bar['color']))
            p.drawRect(QRectF(bar_x, bar_y, bar_w, bar_h))

            # Draw value text above bar
            p.setFont(val_font)
            p.setPen(QColor('#0f172a'))
            p.drawText(QRectF(bar_x - 10, bar_y - 20, bar_w + 20, 18), Qt.AlignCenter, str(val))

            # Draw X label below bar
            p.setFont(label_font)
            p.setPen(QColor('#0f172a'))
            p.drawText(QRectF(slot_center_x - slot_w / 2.0, baseline_y + 6, slot_w, 24), Qt.AlignCenter, bar['label'])

        p.end()

class GradeDistributionChart(QWidget):
    """Visualizes Grade Distribution (A, B, C, D, E, F) for reports."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.grades = {'A': 12, 'B': 22, 'C': 9, 'D': 3, 'E': 1, 'F': 0}
        self.setMinimumSize(320, 200)

    def set_data(self, grade_dict):
        self.grades = grade_dict
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w = self.width()
        h = self.height()
        p.fillRect(0, 0, w, h, QColor('#ffffff'))

        # Title
        p.setFont(QFont('Kantumruy Pro', 11, QFont.Bold))
        p.setPen(QColor('#1e293b'))
        p.drawText(QRectF(0, 8, w, 24), Qt.AlignCenter, "ស្ថិតិនិទ្ទេសសិស្ស (Grade Distribution)")

        left = 40.0
        right = 20.0
        top = 38.0
        bottom = 35.0
        pw = w - left - right
        ph = h - top - bottom

        colors = {
            'A': QColor('#16a34a'),
            'B': QColor('#2563eb'),
            'C': QColor('#0284c7'),
            'D': QColor('#eab308'),
            'E': QColor('#f97316'),
            'F': QColor('#dc2626')
        }

        keys = ['A', 'B', 'C', 'D', 'E', 'F']
        max_val = max(max(self.grades.values(), default=1), 10)
        y_max = ((max_val // 5) + 1) * 5

        # Grid lines
        p.setFont(QFont('Segoe UI', 8))
        grid_pen = QPen(QColor('#e2e8f0'), 1)
        for v in range(0, y_max + 1, 5):
            y_pos = top + ph - (v / float(y_max)) * ph
            p.setPen(QColor('#64748b'))
            p.drawText(QRectF(0, y_pos - 8, left - 6, 16), Qt.AlignRight | Qt.AlignVCenter, str(v))
            p.setPen(grid_pen)
            p.drawLine(QPointF(left, y_pos), QPointF(left + pw, y_pos))

        base_y = top + ph
        p.setPen(QPen(QColor('#94a3b8'), 1.5))
        p.drawLine(QPointF(left, base_y), QPointF(left + pw, base_y))

        slot_w = pw / len(keys)
        bar_w = min(36.0, slot_w * 0.5)

        for idx, k in enumerate(keys):
            val = self.grades.get(k, 0)
            cx = left + (idx + 0.5) * slot_w
            bx = cx - bar_w / 2.0
            bh = (val / float(y_max)) * ph
            by = base_y - bh

            p.setPen(Qt.NoPen)
            p.setBrush(colors.get(k, QColor('#64748b')))
            p.drawRoundedRect(QRectF(bx, by, bar_w, bh), 3, 3)

            # Value
            p.setFont(QFont('Segoe UI', 9, QFont.Bold))
            p.setPen(QColor('#0f172a'))
            p.drawText(QRectF(bx - 10, by - 16, bar_w + 20, 16), Qt.AlignCenter, str(val))

            # Label
            p.setFont(QFont('Segoe UI', 10, QFont.Bold))
            p.drawText(QRectF(cx - slot_w / 2.0, base_y + 4, slot_w, 20), Qt.AlignCenter, k)

        p.end()
