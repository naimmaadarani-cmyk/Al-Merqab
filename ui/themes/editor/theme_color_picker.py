# -*- coding: utf-8 -*-
"""
============================================================
  theme_color_picker.py
------------------------------------------------------------
  أداة مخصصة (Widget) لاختيار الألوان داخل محرر الثيمات.
  الميزات:
    • عرض مربع ملون يوضح اللون الحالي.
    • النقر على المربع يفتح لوحة الألوان (QColorDialog).
    • إمكانية كتابة كود اللون (HEX) يدوياً.
    • إرسال إشارة (Signal) عند تغير اللون لتحديث المعاينة فوراً.
============================================================
"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor, QRegularExpressionValidator
from PyQt5.QtCore import QRegularExpression
from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QPushButton, QLineEdit, QColorDialog
)


def _fixed_style(widget, qss):
    """نمط ثابت لا يتأثر بتبديل الثيمات."""
    try:
        from ui.cmd_theme import _ORIGINAL_SET_STYLE_SHEET
        original = _ORIGINAL_SET_STYLE_SHEET
    except Exception:
        original = None
    if original is not None:
        original(widget, qss)
    else:
        widget.setStyleSheet(qss)


class ColorPickerWidget(QWidget):
    # إشارة تُرسل عند تغير اللون (تحتوي على كود HEX الجديد)
    color_changed = pyqtSignal(str)

    def __init__(self, title: str, initial_color: str = "#FFFFFF", parent=None):
        super().__init__(parent)
        self._current_color = initial_color
        self._title = title
        
        self._build_ui()
        self.set_color(initial_color)

    def _build_ui(self):
        # التخطيط الرئيسي (أفقي)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(10)

        # 1. اسم الخاصية (التسمية)
        self.lbl_title = QLabel(self._title)
        self.lbl_title.setMinimumWidth(150)
        _fixed_style(self.lbl_title, """
            font-family: "Segoe UI";
            font-size: 13px;
            font-weight: bold;
            color: #111827;
        """)
        self.lbl_title.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(self.lbl_title)

        # 2. مربع اللون (زر قابل للنقر)
        self.btn_swatch = QPushButton()
        self.btn_swatch.setFixedSize(32, 32)
        self.btn_swatch.setCursor(Qt.PointingHandCursor)
        self.btn_swatch.setToolTip("انقر لاختيار لون جديد")
        self.btn_swatch.clicked.connect(self._open_color_dialog)
        layout.addWidget(self.btn_swatch)

        # 3. حقل نصي لكود HEX
        self.txt_hex = QLineEdit()
        self.txt_hex.setFixedWidth(100)
        self.txt_hex.setAlignment(Qt.AlignCenter)
        _fixed_style(self.txt_hex, """
            QLineEdit {
                background-color: #FFFFFF;
                color: #111827;
                border: 1px solid #D1D5DB;
                border-radius: 4px;
                padding: 4px;
                font-family: Consolas, monospace;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 1px solid #2563EB;
            }
        """)
        
        # منع كتابة أي شيء غير رموز HEX الصحيحة
        regex = QRegularExpression("^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$")
        validator = QRegularExpressionValidator(regex, self)
        self.txt_hex.setValidator(validator)
        
        # ربط حدث "الانتهاء من الكتابة" (Enter أو الخروج من الحقل) لتحديث اللون
        self.txt_hex.editingFinished.connect(self._on_hex_edited)
        
        layout.addWidget(self.txt_hex)
        layout.addStretch()

    def set_color(self, hex_color: str):
        """تعيين اللون الحالي وتحديث الواجهة"""
        if not QColor(hex_color).isValid():
            return

        self._current_color = hex_color.upper()
        
        # تحديث المربع الملون
        _fixed_style(self.btn_swatch, f"""
            QPushButton {{
                background-color: {self._current_color};
                border: 1px solid #9CA3AF;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                border: 1px solid #2563EB;
            }}
        """)
        
        # تحديث حقل النص (بدون إطلاق الحدث لتجنب الحلقات اللانهائية)
        self.txt_hex.blockSignals(True)
        self.txt_hex.setText(self._current_color)
        self.txt_hex.blockSignals(False)

    def get_color(self) -> str:
        """الحصول على اللون الحالي"""
        return self._current_color

    def _open_color_dialog(self):
        """فتح لوحة الألوان"""
        initial = QColor(self._current_color)
        color = QColorDialog.getColor(initial, self, f"اختر لون: {self._title}")
        
        if color.isValid():
            hex_color = color.name().upper()  # يعيد #RRGGBB
            self.set_color(hex_color)
            self.color_changed.emit(hex_color)

    def _on_hex_edited(self):
        """يُستدعى عند كتابة كود اللون يدوياً والضغط على Enter"""
        text = self.txt_hex.text().strip()
        
        # إذا كان النص قصيراً (3 أحرف) مثل #FFF، نحوله لصيغة كاملة #FFFFFF
        if len(text) == 4 and text.startswith("#"):
            text = "#" + text[1] + text[1] + text[2] + text[2] + text[3] + text[3]
            
        color = QColor(text)
        if color.isValid():
            hex_color = color.name().upper()
            if hex_color != self._current_color:
                self.set_color(hex_color)
                self.color_changed.emit(hex_color)
        else:
            # إذا كان النص غير صالح، نعيده للقيمة القديمة
            self.txt_hex.setText(self._current_color)


# ============================================================
#  للتجربة المباشرة (اختبار)
# ============================================================
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QVBoxLayout, QFrame

    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)

    # نافذة تجريبية داكنة
    window = QFrame()
    window.setStyleSheet("background-color: #1E293B;")
    window.setWindowTitle("اختبار اختيار الألوان")
    window.resize(400, 200)

    layout = QVBoxLayout(window)
    layout.setContentsMargins(20, 20, 20, 20)
    layout.setSpacing(15)

    # 1. اختيار لون الخلفية
    picker1 = ColorPickerWidget("خلفية النافذة", "#0F172A")
    layout.addWidget(picker1)

    # 2. اختيار اللون الأساسي
    picker2 = ColorPickerWidget("اللون الأساسي", "#D4AF37")
    layout.addWidget(picker2)

    # ربط الإشارة لطباعة اللون عند تغيره
    picker1.color_changed.connect(lambda c: print(f"تغير لون الخلفية إلى: {c}"))
    picker2.color_changed.connect(lambda c: print(f"تغير اللون الأساسي إلى: {c}"))

    window.show()
    sys.exit(app.exec_())