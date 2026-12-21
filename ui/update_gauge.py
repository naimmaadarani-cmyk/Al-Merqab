# -*- coding: utf-8 -*-
"""
update_gauge.py — مؤشر تنزيل التحديث.

شريطان في عنصر واحد:
  • قوس نصف دائري غير محدد (Indeterminate) يدور باستمرار.
  • شريط مقطّع محدد (Determinate) يمتلئ من 0 إلى 100.
"""

from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import QPainter, QPen, QColor, QBrush
from PyQt5.QtWidgets import QWidget


class UpdateGauge(QWidget):
    SEGMENTS = 20

    def __init__(self, accent="#10B981", track="#E2E8F0", text="#1E2A3A",
                 parent=None):
        super().__init__(parent)
        self._accent = QColor(accent)
        self._track = QColor(track)
        self._text = QColor(text)
        self._value = 0
        self._angle = 0
        self._running = False
        self.setMinimumSize(280, 150)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._value = 0
        self._angle = 0
        self._running = True
        self._timer.start()
        self.show()

    def stop(self):
        self._timer.stop()
        self._running = False
        self.hide()

    def set_value(self, value):
        self._value = max(0, min(100, int(value)))
        self.update()

    def value(self):
        return self._value

    def is_running(self):
        return self._running

    def _tick(self):
        self._angle = (self._angle + 8) % 180
        # ثلاث مراحل: سريع، بطيء، متوسط
        steps = (8, 1, 3)
        phase = 0 if self._value < 45 else (1 if self._value < 70 else 2)
        self._value = min(100, self._value + steps[phase])
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        width, height = self.width(), self.height()

        # القوس نصف الدائري
        arc_rect = QRect(30, 4, width - 60, max(40, height - 78))
        track_pen = QPen(self._track, 11, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(track_pen)
        painter.drawArc(arc_rect, 180 * 16, 180 * 16)
        active = QPen(self._accent, 11, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(active)
        painter.drawArc(arc_rect, int((180 + self._angle) * 16), 46 * 16)

        painter.setPen(self._text)
        font = painter.font()
        font.setBold(True)
        font.setPointSize(10)
        painter.setFont(font)
        painter.drawText(
            QRect(0, arc_rect.bottom() - 6, width, 24),
            Qt.AlignCenter, f"{self._value}%")

        # الشريط المقطّع
        bar_y = height - 28
        margin = 14
        gap = 3
        segment_width = (width - 2 * margin - gap * (self.SEGMENTS - 1)) \
            / self.SEGMENTS
        filled = round(self._value / 100 * self.SEGMENTS)
        for index in range(self.SEGMENTS):
            rect = QRect(
                int(margin + index * (segment_width + gap)), bar_y,
                max(2, int(segment_width)), 13)
            color = self._accent if index < filled else self._track
            painter.fillRect(rect, QBrush(color))
