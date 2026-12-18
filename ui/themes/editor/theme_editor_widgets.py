# -*- coding: utf-8 -*-
"""
============================================================
  theme_editor_widgets.py
------------------------------------------------------------
  أدوات مخصصة تُستخدم داخل محرر الثيمات:
    1. LivePreviewWidget: لوحة معاينة حية تعرض شكل الأزرار والبطاقات.
    2. NumberEditorWidget: أداة لتعديل الأرقام (مثل الحواف، الخطوط).
    3. FontFamilyComboBox: قائمة منسدلة لاختيار نوع الخط.
============================================================
"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFontDatabase, QFont
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QSpinBox, QComboBox
)


# ═══════════════════════════════════════════════════════════
#  1. لوحة المعاينة الحية (Live Preview)
# ═══════════════════════════════════════════════════════════
class LivePreviewWidget(QFrame):
    """
    تعرض نموذجاً مصغراً لواجهة البرنامج (بطاقة، أزرار، حقول إدخال)
    ليتمكن المستخدم من رؤية تأثير الألوان قبل تطبيقها نهائياً.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LivePreviewFrame")
        self.setMinimumHeight(200)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        # عنوان المعاينة
        title = QLabel("المعاينة الحية (Live Preview)")
        title.setStyleSheet("font-weight: bold; font-size: 14px; color: #94A3B8;")
        layout.addWidget(title)

        # حاوية تشبه بطاقة
        self.card = QFrame()
        self.card.setObjectName("PreviewCard")
        card_layout = QVBoxLayout(self.card)
        card_layout.setSpacing(10)

        # نص داخل البطاقة
        self.lbl_text = QLabel("هذا نص تجريبي يوضح لون النص الأساسي.")
        self.lbl_text.setObjectName("PreviewText")
        card_layout.addWidget(self.lbl_text)

        # حقل إدخال
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("حقل إدخال تجريبي...")
        self.input_field.setObjectName("PreviewInput")
        card_layout.addWidget(self.input_field)

        # صف أزرار
        btn_layout = QHBoxLayout()
        
        self.btn_primary = QPushButton("زر أساسي (Accent)")
        self.btn_primary.setObjectName("PreviewBtnPrimary")
        
        self.btn_secondary = QPushButton("زر عادي")
        self.btn_secondary.setObjectName("PreviewBtnSecondary")
        
        btn_layout.addWidget(self.btn_primary)
        btn_layout.addWidget(self.btn_secondary)
        card_layout.addLayout(btn_layout)

        layout.addWidget(self.card)
        layout.addStretch()

    def update_preview(self, theme_data: dict):
        """تحديث ألوان المعاينة بناءً على بيانات الثيم الحالية"""
        if not theme_data or "colors" not in theme_data:
            return
            
        c = theme_data["colors"]
        
        # تطبيق الألوان على الإطار الرئيسي
        self.setStyleSheet(f"""
            QFrame#LivePreviewFrame {{
                background-color: {c.get('window_bg')};
                border: 1px dashed {c.get('border')};
                border-radius: 8px;
            }}
            QFrame#PreviewCard {{
                background-color: {c.get('card_bg')};
                border: 1px solid {c.get('border')};
                border-radius: 8px;
            }}
            QLabel#PreviewText {{
                color: {c.get('text_primary')};
                font-size: 13px;
            }}
            QLineEdit#PreviewInput {{
                background-color: {c.get('input_bg')};
                color: {c.get('text_primary')};
                border: 1px solid {c.get('border')};
                border-radius: 4px;
                padding: 6px;
            }}
            QPushButton#PreviewBtnPrimary {{
                background-color: {c.get('accent')};
                color: #FFFFFF;
                border: none;
                border-radius: 4px;
                padding: 8px;
                font-weight: bold;
            }}
            QPushButton#PreviewBtnSecondary {{
                background-color: transparent;
                color: {c.get('text_primary')};
                border: 1px solid {c.get('border')};
                border-radius: 4px;
                padding: 8px;
            }}
        """)


# ═══════════════════════════════════════════════════════════
#  2. أداة تعديل الأرقام (Number Editor)
# ═══════════════════════════════════════════════════════════
class NumberEditorWidget(QWidget):
    """
    أداة لتعديل الخصائص الرقمية (مثل: عرض القائمة، استدارة الحواف، حجم الخط).
    """
    value_changed = pyqtSignal(int)

    def __init__(self, title: str, initial_value: int, min_val: int = 0, max_val: int = 100, suffix: str = " px", parent=None):
        super().__init__(parent)
        self._build_ui(title, initial_value, min_val, max_val, suffix)

    def _build_ui(self, title, val, min_v, max_v, suffix):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)

        # التسمية
        lbl = QLabel(title)
        lbl.setMinimumWidth(150)
        lbl.setStyleSheet("color: #E2E8F0; font-weight: bold; font-size: 13px;")
        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(lbl)

        # حقل الرقم
        self.spin = QSpinBox()
        self.spin.setRange(min_v, max_v)
        self.spin.setValue(val)
        self.spin.setSuffix(suffix)
        self.spin.setStyleSheet("""
            QSpinBox {
                background-color: #0F172A;
                color: #E2E8F0;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 4px 8px;
                font-family: Consolas, monospace;
            }
            QSpinBox:focus { border: 1px solid #2563EB; }
        """)
        self.spin.valueChanged.connect(self.value_changed.emit)
        layout.addWidget(self.spin)
        layout.addStretch()

    def set_value(self, val: int):
        self.spin.blockSignals(True)
        self.spin.setValue(val)
        self.spin.blockSignals(False)


# ═══════════════════════════════════════════════════════════
#  3. أداة اختيار الخط (Font Family)
# ═══════════════════════════════════════════════════════════
class FontFamilyComboBox(QWidget):
    """أداة لاختيار نوع الخط من خطوط النظام المتاحة."""
    font_changed = pyqtSignal(str)

    def __init__(self, title: str, initial_font: str, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)

        lbl = QLabel(title)
        lbl.setMinimumWidth(150)
        lbl.setStyleSheet("color: #E2E8F0; font-weight: bold; font-size: 13px;")
        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(lbl)

        self.combo = QComboBox()
        self.combo.setStyleSheet("""
            QComboBox {
                background-color: #0F172A;
                color: #E2E8F0;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QComboBox:focus { border: 1px solid #2563EB; }
        """)
        
        # جلب خطوط النظام
        db = QFontDatabase()
        families = db.families()
        self.combo.addItems(families)
        
        # تحديد الخط الحالي
        idx = self.combo.findText(initial_font)
        if idx >= 0:
            self.combo.setCurrentIndex(idx)
            
        self.combo.currentTextChanged.connect(self.font_changed.emit)
        layout.addWidget(self.combo)
        layout.addStretch()