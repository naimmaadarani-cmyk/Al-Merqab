# -*- coding: utf-8 -*-
"""
============================================================
  main_window_table_widgets.py
  ----------------------------------------------------------
  Widgets مُوسِّعة لـ QTableWidget / QHeaderView:

      • WrappingTableWidget
          - Enter ينتقل للخلية التالية القابلة للتحرير
          - أسهم ← → تلفّ ضمن الصف نفسه (تدعم RTL)
          - يدعم "صف فلتر" ثابت أعلى الجدول (row 0)

      • HidableHeaderView
          - رأس جدول مرسوم يدوياً (QPainter)
          - زر ✕ على كل عمود لإخفائه
          - تأثير hover على الزر
          - يطلق إشارة column_hide_requested(int)

  ⚠️  لا يوجد منطق MainWindow هنا.

  يعتمد على:
      • main_window_utils  (FONT_FAMILY)
============================================================
"""

from PyQt5.QtCore import (
    Qt, QRect, pyqtSignal,
)
from PyQt5.QtGui import (
    QColor, QPen, QPainter,
)
from PyQt5.QtWidgets import (
    QTableWidget, QHeaderView, QAbstractItemView,
)

from .main_window_utils import FONT_FAMILY


# ============================================================
#  WrappingTableWidget — جدول يدعم Enter والتنقل الدائري
# ============================================================
class WrappingTableWidget(QTableWidget):
    """
    QTableWidget مع سلوكيات إضافية:

      1. Enter على خلية قابلة للتحرير → يفتح المحرر
      2. Enter على خلية غير قابلة → يستدعي enter_handler (إن وُجد)
      3. أسهم ← → تلفّ داخل الصف (من آخر عمود لأوله والعكس)
      4. يدعم صف فلتر ثابت (row 0) — Enter عليه لا يفعل شيئاً
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._filter_row = -1
        self._enter_handler = None

    def set_filter_row(self, row: int):
        """تعيين رقم الصف الذي يحتوي على الفلاتر (يُستثنى من Enter)."""
        self._filter_row = row

    def set_enter_handler(self, handler):
        """
        تعيين دالة تُستدعى عند Enter على خلية غير قابلة للتحرير.
        يجب أن تُعيد True إذا تعاملت مع الحدث، False إذا لم تفعل.
        التوقيع: handler(row, col) -> bool
        """
        self._enter_handler = handler

    def keyPressEvent(self, event):
        # ─── Enter ───
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            # إذا كنا في وضع التحرير → Enter يُنهي التحرير عادةً
            if self.state() == QAbstractItemView.EditingState:
                super().keyPressEvent(event)
                return

            row = self.currentRow()
            col = self.currentColumn()

            # على صف الفلتر أو بلا صف → تجاهل
            if row == self._filter_row or row < 0:
                event.accept()
                return

            # إذا وُجد enter_handler → جرّبه أولاً
            if self._enter_handler is not None:
                try:
                    if self._enter_handler(row, col):
                        event.accept()
                        return
                except Exception as e:
                    print(f"[enter_handler] {e}")

            # إذا كانت الخلية قابلة للتحرير → افتح المحرر
            index = self.model().index(row, col)
            if index.isValid() and (index.flags() & Qt.ItemIsEditable):
                self.edit(index)
                event.accept()
                return

            super().keyPressEvent(event)
            return

        # ─── أسهم ← → (لفّ دائري) ───
        if (event.key() in (Qt.Key_Left, Qt.Key_Right)
                and not event.modifiers()):
            row = self.currentRow()
            col = self.currentColumn()
            if row >= 1 and col >= 0:
                n = self.columnCount()
                visible = [c for c in range(n) if not self.isColumnHidden(c)]
                if visible:
                    is_rtl = (self.layoutDirection() == Qt.RightToLeft)
                    if is_rtl:
                        next_key = Qt.Key_Left
                        prev_key = Qt.Key_Right
                    else:
                        next_key = Qt.Key_Right
                        prev_key = Qt.Key_Left

                    # من آخر عمود → انتقل لأوله
                    if event.key() == next_key and col == visible[-1]:
                        self.setCurrentCell(row, visible[0])
                        return
                    # من أول عمود → انتقل لآخره
                    if event.key() == prev_key and col == visible[0]:
                        self.setCurrentCell(row, visible[-1])
                        return

        super().keyPressEvent(event)


# ============================================================
#  HidableHeaderView — رأس جدول بزر ✕ لإخفاء الأعمدة
# ============================================================
class HidableHeaderView(QHeaderView):
    """
    QHeaderView مرسوم يدوياً — يعرض:
      • خلفية ملوّنة + نص أبيض
      • خط فاصل بين الأعمدة
      • زر ✕ صغير على كل عمود (عدا العمود 0)
      • تأثير hover على الزر (يتحول لأحمر)

    الإشارة:
        column_hide_requested(int) — تُطلق عند النقر على ✕
    """

    column_hide_requested = pyqtSignal(int)

    BTN_SIZE = 22
    BTN_MARGIN = 5

    def __init__(self, orientation=Qt.Horizontal, parent=None,
                 bg_color="#065F46",
                 border_color="#047857",
                 text_color="#FFFFFF",
                 font_size=12):
        super().__init__(orientation, parent)
        self._bg_color = bg_color
        self._border_color = border_color
        self._text_color = text_color
        self._font_size = font_size
        self._hovered_index = -1
        self.setSectionsClickable(True)
        self.setMouseTracking(True)
        self.setFixedHeight(50)
        self.setDefaultAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setHighlightSections(False)
        self.setFocusPolicy(Qt.NoFocus)
        self.setStyleSheet(
            f"QHeaderView {{ background-color: {bg_color}; border: none; }}"
        )
        self.viewport().setAutoFillBackground(True)
        _pal = self.viewport().palette()
        _pal.setColor(self.viewport().backgroundRole(), QColor(bg_color))
        self.viewport().setPalette(_pal)

    # --------------------------------------------------------
    def _hide_btn_rect(self, section_rect):
        """يحسب مستطيل زر ✕ داخل قسم معيّن."""
        x = section_rect.left() + self.BTN_MARGIN
        y = section_rect.top() + (section_rect.height() - self.BTN_SIZE) // 2
        return QRect(x, y, self.BTN_SIZE, self.BTN_SIZE)

    # --------------------------------------------------------
    def paintSection(self, painter, rect, logicalIndex):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, False)

        # خلفية القسم
        painter.fillRect(rect.adjusted(0, 0, 1, 1), QColor(self._bg_color))

        # خط فاصل يمين
        painter.setPen(QPen(QColor(self._border_color), 1))
        painter.drawLine(rect.topRight(), rect.bottomRight())

        # إعداد الخط
        painter.setPen(QPen(QColor(self._text_color)))
        font = painter.font()
        font.setBold(True)
        font.setPixelSize(self._font_size)
        font.setFamily(FONT_FAMILY)
        painter.setFont(font)

        # قراءة نص العنوان
        try:
            text = self.model().headerData(
                logicalIndex, self.orientation(), Qt.DisplayRole
            ) or ""
        except Exception:
            text = ""

        # مستطيل النص (يُزاح لترك مساحة لزر ✕)
        text_rect = QRect(rect)
        if logicalIndex > 0:
            text_rect.setLeft(rect.left() + self.BTN_SIZE + self.BTN_MARGIN + 6)
        text_rect.adjust(6, 0, -6, 0)
        painter.drawText(text_rect, Qt.AlignCenter, str(text))

        # زر ✕ (لكل عمود عدا 0)
        if logicalIndex > 0:
            btn_rect = self._hide_btn_rect(rect)
            is_hovered = (logicalIndex == self._hovered_index)
            radius = 5
            if is_hovered:
                # hovered → أحمر مليء
                painter.setBrush(QColor("#DC2626"))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(btn_rect, radius, radius)
            else:
                # عادي → خلفية شفافة + حدود بيضاء
                painter.setBrush(QColor(255, 255, 255, 55))
                painter.setPen(QPen(QColor(255, 255, 255, 230), 1.5))
                painter.drawRoundedRect(btn_rect, radius, radius)

            # رسم ✕
            painter.setPen(QPen(QColor("white"), 2.2, Qt.SolidLine, Qt.RoundCap))
            m = 6
            r = btn_rect.adjusted(m, m, -m, -m)
            painter.drawLine(r.topLeft(), r.bottomRight())
            painter.drawLine(r.topRight(), r.bottomLeft())

        painter.restore()

    # --------------------------------------------------------
    def _index_at_hide_btn(self, pos):
        """يُعيد index العمود إذا كان pos داخل زر ✕، وإلا -1."""
        idx = self.logicalIndexAt(pos)
        if idx <= 0:
            return -1
        x_left = self.sectionViewportPosition(idx)
        w = self.sectionSize(idx)
        section_rect = QRect(x_left, 0, w, self.height())
        if self._hide_btn_rect(section_rect).contains(pos):
            return idx
        return -1

    # --------------------------------------------------------
    def mouseMoveEvent(self, event):
        idx = self._index_at_hide_btn(event.pos())
        if idx != self._hovered_index:
            self._hovered_index = idx
            self.viewport().update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        if self._hovered_index != -1:
            self._hovered_index = -1
            self.viewport().update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            idx = self._index_at_hide_btn(event.pos())
            if idx > 0:
                self.column_hide_requested.emit(idx)
                self._hovered_index = -1
                self.viewport().update()
                return
        super().mousePressEvent(event)


# ============================================================
#  ما يُصدَّر
# ============================================================
__all__ = [
    "WrappingTableWidget",
    "HidableHeaderView",
]