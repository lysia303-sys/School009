"""
Icon generator for Classroom Management System using QPainter.
Produces crisp, resolution-independent vector icons without external file dependencies.
"""

from PySide6.QtGui import (
    QPixmap, QPainter, QColor, QPen, QBrush, QIcon, QPainterPath, QFont
)
from PySide6.QtCore import Qt, QRectF, QPointF

def create_home_icon(color='#1976d2', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    
    path = QPainterPath()
    # Roof
    path.moveTo(size * 0.5, size * 0.12)
    path.lineTo(size * 0.88, size * 0.45)
    path.lineTo(size * 0.76, size * 0.45)
    path.lineTo(size * 0.76, size * 0.88)
    path.lineTo(size * 0.58, size * 0.88)
    path.lineTo(size * 0.58, size * 0.58)
    path.lineTo(size * 0.42, size * 0.58)
    path.lineTo(size * 0.42, size * 0.88)
    path.lineTo(size * 0.24, size * 0.88)
    path.lineTo(size * 0.24, size * 0.45)
    path.lineTo(size * 0.12, size * 0.45)
    path.closeSubpath()

    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPath(path)
    p.end()
    return QIcon(pm)

def create_users_icon(color='#2e7d32', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))

    # Center person head
    p.drawEllipse(QRectF(size * 0.35, size * 0.14, size * 0.3, size * 0.3))
    # Center person body
    path_body = QPainterPath()
    path_body.moveTo(size * 0.22, size * 0.86)
    path_body.cubicTo(size * 0.22, size * 0.52, size * 0.78, size * 0.52, size * 0.78, size * 0.86)
    path_body.closeSubpath()
    p.drawPath(path_body)

    # Left person
    p.drawEllipse(QRectF(size * 0.12, size * 0.22, size * 0.22, size * 0.22))
    path_left = QPainterPath()
    path_left.moveTo(size * 0.05, size * 0.82)
    path_left.cubicTo(size * 0.05, size * 0.56, size * 0.4, size * 0.56, size * 0.4, size * 0.82)
    p.drawPath(path_left)

    # Right person
    p.drawEllipse(QRectF(size * 0.66, size * 0.22, size * 0.22, size * 0.22))
    path_right = QPainterPath()
    path_right.moveTo(size * 0.6, size * 0.82)
    path_right.cubicTo(size * 0.6, size * 0.56, size * 0.95, size * 0.56, size * 0.95, size * 0.82)
    p.drawPath(path_right)

    p.end()
    return QIcon(pm)

def create_attendance_icon(color='#2e7d32', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Rounded box
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(size * 0.12, size * 0.12, size * 0.76, size * 0.76), size * 0.18, size * 0.18)

    # White Checkmark
    pen = QPen(QColor('#ffffff'))
    pen.setWidthF(max(2.0, size * 0.11))
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)

    path = QPainterPath()
    path.moveTo(size * 0.28, size * 0.52)
    path.lineTo(size * 0.45, size * 0.68)
    path.lineTo(size * 0.72, size * 0.34)
    p.drawPath(path)

    p.end()
    return QIcon(pm)

def create_scores_icon(color='#e65100', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Orange book
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(size * 0.16, size * 0.12, size * 0.68, size * 0.76), size * 0.12, size * 0.12)

    # Bookmark / White Cross / Star
    pen = QPen(QColor('#ffffff'))
    pen.setWidthF(max(2.0, size * 0.1))
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)

    # Plus sign or ribbon
    p.drawLine(QPointF(size * 0.5, size * 0.3), QPointF(size * 0.5, size * 0.7))
    p.drawLine(QPointF(size * 0.3, size * 0.5), QPointF(size * 0.7, size * 0.5))

    p.end()
    return QIcon(pm)

def create_calendar_icon(color='#1976d2', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Body
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.8, size * 0.08))
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(size * 0.14, size * 0.2, size * 0.72, size * 0.68), size * 0.12, size * 0.12)

    # Top line
    p.drawLine(QPointF(size * 0.14, size * 0.42), QPointF(size * 0.86, size * 0.42))

    # Rings
    p.drawLine(QPointF(size * 0.32, size * 0.1), QPointF(size * 0.32, size * 0.24))
    p.drawLine(QPointF(size * 0.68, size * 0.1), QPointF(size * 0.68, size * 0.24))

    # Grid dots
    p.setBrush(QColor(color))
    p.setPen(Qt.NoPen)
    for x in [0.3, 0.5, 0.7]:
        for y in [0.55, 0.72]:
            p.drawEllipse(QRectF(size * (x - 0.04), size * (y - 0.04), size * 0.08, size * 0.08))

    p.end()
    return QIcon(pm)

def create_report_icon(color='#1976d2', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))

    # 3 Ascending bars
    p.drawRoundedRect(QRectF(size * 0.15, size * 0.55, size * 0.18, size * 0.35), 2, 2)
    p.drawRoundedRect(QRectF(size * 0.41, size * 0.35, size * 0.18, size * 0.55), 2, 2)
    p.drawRoundedRect(QRectF(size * 0.67, size * 0.15, size * 0.18, size * 0.75), 2, 2)

    p.end()
    return QIcon(pm)

def create_settings_icon(color='#1976d2', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Gear
    pen = QPen(QColor(color))
    pen.setWidthF(max(2.0, size * 0.1))
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)

    p.drawEllipse(QRectF(size * 0.28, size * 0.28, size * 0.44, size * 0.44))

    # Teeth
    p.setPen(QPen(QColor(color), max(2.5, size * 0.12), Qt.SolidLine, Qt.RoundCap))
    import math
    for i in range(8):
        angle = i * (math.pi / 4.0)
        cx = size * 0.5
        cy = size * 0.5
        r1 = size * 0.28
        r2 = size * 0.44
        p.drawLine(QPointF(cx + r1 * math.cos(angle), cy + r1 * math.sin(angle)),
                    QPointF(cx + r2 * math.cos(angle), cy + r2 * math.sin(angle)))

    p.end()
    return QIcon(pm)

def create_info_icon(color='#1976d2', size=24):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Blue filled circle
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(size * 0.1, size * 0.1, size * 0.8, size * 0.8))

    # 'i' text
    p.setPen(QColor('#ffffff'))
    font = QFont('Segoe UI', int(size * 0.52), QFont.Bold)
    p.setFont(font)
    p.drawText(QRectF(0, -size * 0.04, size, size), Qt.AlignCenter, 'i')

    p.end()
    return QIcon(pm)

def create_trophy_icon(color='#8e24aa', size=48):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Cup body (Gold/Purple)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#ffb300')) # Warm gold

    cup = QPainterPath()
    cup.moveTo(size * 0.26, size * 0.16)
    cup.lineTo(size * 0.74, size * 0.16)
    cup.lineTo(size * 0.7, size * 0.52)
    cup.cubicTo(size * 0.68, size * 0.68, size * 0.32, size * 0.68, size * 0.3, size * 0.52)
    cup.closeSubpath()
    p.drawPath(cup)

    # Handles
    pen = QPen(QColor('#ffb300'), max(2.5, size * 0.08), Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(size * 0.14, size * 0.22, size * 0.2, size * 0.26), 90 * 16, 180 * 16)
    p.drawArc(QRectF(size * 0.66, size * 0.22, size * 0.2, size * 0.26), -90 * 16, 180 * 16)

    # Stem and Base
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#7b1fa2')) # Purple pedestal
    p.drawRect(QRectF(size * 0.44, size * 0.64, size * 0.12, size * 0.14))
    p.drawRoundedRect(QRectF(size * 0.28, size * 0.76, size * 0.44, size * 0.12), 3, 3)

    p.end()
    return pm

def create_check_badge_icon(size=48):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Green circle
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#2e7d32'))
    p.drawEllipse(QRectF(size * 0.1, size * 0.1, size * 0.8, size * 0.8))

    # White Checkmark
    pen = QPen(QColor('#ffffff'))
    pen.setWidthF(max(3.0, size * 0.11))
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)

    path = QPainterPath()
    path.moveTo(size * 0.3, size * 0.52)
    path.lineTo(size * 0.46, size * 0.68)
    path.lineTo(size * 0.72, size * 0.34)
    p.drawPath(path)

    p.end()
    return pm

def create_cross_badge_icon(size=48):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Red rounded square
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#d32f2f'))
    p.drawRoundedRect(QRectF(size * 0.12, size * 0.12, size * 0.76, size * 0.76), size * 0.18, size * 0.18)

    # White X
    pen = QPen(QColor('#ffffff'))
    pen.setWidthF(max(3.0, size * 0.11))
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)

    p.drawLine(QPointF(size * 0.32, size * 0.32), QPointF(size * 0.68, size * 0.68))
    p.drawLine(QPointF(size * 0.68, size * 0.32), QPointF(size * 0.32, size * 0.68))

    p.end()
    return pm

def create_users_badge_icon(size=48):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#1976d2'))

    # Main user
    p.drawEllipse(QRectF(size * 0.32, size * 0.14, size * 0.36, size * 0.36))
    path1 = QPainterPath()
    path1.moveTo(size * 0.18, size * 0.86)
    path1.cubicTo(size * 0.18, size * 0.54, size * 0.82, size * 0.54, size * 0.82, size * 0.86)
    path1.closeSubpath()
    p.drawPath(path1)

    # Side user
    p.drawEllipse(QRectF(size * 0.1, size * 0.25, size * 0.24, size * 0.24))
    path2 = QPainterPath()
    path2.moveTo(size * 0.04, size * 0.84)
    path2.cubicTo(size * 0.04, size * 0.58, size * 0.38, size * 0.58, size * 0.38, size * 0.84)
    p.drawPath(path2)

    p.end()
    return pm

def create_action_icon(action_type, color='#1976d2', size=20):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color), max(2.0, size * 0.1), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)

    if action_type == 'plus':
        p.drawLine(QPointF(size * 0.5, size * 0.2), QPointF(size * 0.5, size * 0.8))
        p.drawLine(QPointF(size * 0.2, size * 0.5), QPointF(size * 0.8, size * 0.5))
    elif action_type == 'edit':
        path = QPainterPath()
        path.moveTo(size * 0.68, size * 0.18)
        path.lineTo(size * 0.82, size * 0.32)
        path.lineTo(size * 0.36, size * 0.78)
        path.lineTo(size * 0.2, size * 0.82)
        path.lineTo(size * 0.24, size * 0.66)
        path.closeSubpath()
        p.drawPath(path)
    elif action_type == 'delete':
        # Trash can
        p.drawLine(QPointF(size * 0.2, size * 0.3), QPointF(size * 0.8, size * 0.3))
        p.drawLine(QPointF(size * 0.4, size * 0.18), QPointF(size * 0.6, size * 0.18))
        p.drawRoundedRect(QRectF(size * 0.28, size * 0.3, size * 0.44, size * 0.55), 2, 2)
        p.drawLine(QPointF(size * 0.42, size * 0.42), QPointF(size * 0.42, size * 0.72))
        p.drawLine(QPointF(size * 0.58, size * 0.42), QPointF(size * 0.58, size * 0.72))
    elif action_type == 'search':
        p.drawEllipse(QRectF(size * 0.18, size * 0.18, size * 0.46, size * 0.46))
        p.drawLine(QPointF(size * 0.54, size * 0.54), QPointF(size * 0.82, size * 0.82))
    elif action_type == 'refresh':
        p.drawArc(QRectF(size * 0.2, size * 0.2, size * 0.6, size * 0.6), 45 * 16, 270 * 16)
        p.drawLine(QPointF(size * 0.68, size * 0.2), QPointF(size * 0.82, size * 0.28))
        p.drawLine(QPointF(size * 0.82, size * 0.28), QPointF(size * 0.68, size * 0.36))
    elif action_type == 'save':
        p.drawRoundedRect(QRectF(size * 0.2, size * 0.2, size * 0.6, size * 0.6), 2, 2)
        p.drawRect(QRectF(size * 0.32, size * 0.2, size * 0.36, size * 0.24))
        p.drawRect(QRectF(size * 0.3, size * 0.54, size * 0.4, size * 0.26))
    elif action_type == 'export':
        p.drawLine(QPointF(size * 0.5, size * 0.18), QPointF(size * 0.5, size * 0.64))
        p.drawLine(QPointF(size * 0.32, size * 0.46), QPointF(size * 0.5, size * 0.64))
        p.drawLine(QPointF(size * 0.68, size * 0.46), QPointF(size * 0.5, size * 0.64))
        p.drawLine(QPointF(size * 0.2, size * 0.82), QPointF(size * 0.8, size * 0.82))

    p.end()
    return QIcon(pm)

def create_status_dot(color='#22c55e', size=16):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # Glow
    glow = QColor(color)
    glow.setAlpha(60)
    p.setPen(Qt.NoPen)
    p.setBrush(glow)
    p.drawEllipse(QRectF(0, 0, size, size))

    # Center dot
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(size * 0.2, size * 0.2, size * 0.6, size * 0.6))
    p.end()
    return pm
