# -*- coding: utf-8 -*-
"""
update_gauge.py — مؤشرا تنزيل دائريان بجانب بعضهما.

  • الأيسر: قوس دائري غير محدد (Indeterminate) يدور باستمرار.
  • الأيمن: دائرة مقطّعة محددة (Determinate) تمتلئ من 0 إلى 100.

في منتصف كل دائرة تظهر النسبة المئوية.
"""

from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import QPainter, QPen, QColor
from PyQt5.QtWidgets import QWidget, QSizePolicy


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
        # حجم ثابت كي لا تتمدد الدائرتان وتتباعدا داخل التخطيط
        self.setFixedSize(320, 180)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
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
        self._angle = (self._angle + 7) % 360
        steps = (8, 1, 3)   # سريع، بطيء، متوسط
        phase = 0 if self._value < 45 else (1 if self._value < 70 else 2)
        self._value = min(100, self._value + steps[phase])
        self.update()

    def _circle_rect(self, side):
        # تُحسب المواضع من العرض الثابت 320 لا من عرض النافذة،
        # فتظل الدائرتان متجاورتين بفجوة ثابتة 30 بكسل في المنتصف.
        diameter = 130
        gap = 30
        left_start = (self.width() - (diameter * 2 + gap)) // 2
        left = left_start + side * (diameter + gap)
        top = (self.height() - diameter) // 2
        return QRect(left, top, diameter, diameter)

    def _center_text(self, painter, rect):
        font = painter.font()
        font.setBold(True)
        font.setPointSize(16)
        painter.setFont(font)
        painter.setPen(self._text)
        painter.drawText(rect, Qt.AlignCenter, f"{self._value}%")
        small = painter.font()
        small.setPointSize(9)
        painter.setFont(small)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        left_rect = self._circle_rect(0)
        right_rect = self._circle_rect(1)

        # ── الدائرة غير المحددة ──
        painter.setPen(QPen(self._track, 10, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(left_rect, 0, 5760)
        painter.setPen(QPen(self._accent, 10, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(left_rect, int(self._angle * 16), 92 * 16)
        self._center_text(painter, left_rect)

        # ── الدائرة المقطّعة المحددة ──
        filled = round(self._value / 100 * self.SEGMENTS)
        segment_span = 360 / self.SEGMENTS
        for index in range(self.SEGMENTS):
            start = int(index * segment_span * 16)
            span = int((segment_span - 4) * 16)
            color = self._accent if index < filled else self._track
            painter.setPen(QPen(color, 10, Qt.SolidLine, Qt.RoundCap))
            painter.drawArc(right_rect, start, span)
        self._center_text(painter, right_rect)
