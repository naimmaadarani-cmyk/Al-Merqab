# -*- coding: utf-8 -*-
"""
============================================================
  main_window_delegates.py
  ----------------------------------------------------------
  ثلاثة delegates (مناديب تحرير) لخلايا الجداول:

      • ComboDelegate           — قائمة منسدلة بقيم ثابتة
      • DynamicComboDelegate    — قائمة منسدلة بقيم من DB
      • CustomDynamicDelegate   — قائمة منسدلة لحقل مخصص

  ⚠️  لا يوجد منطق MainWindow هنا — هذه مكوّنات جدول بحتة.

  يعتمد على:
      • main_window_utils  (COLORS, FONT_FAMILY, fs)
      • services.person_service
      • services.custom_field_service (اختياري)
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QStyledItemDelegate, QComboBox, QCompleter,
)

from .main_window_utils import COLORS, FONT_FAMILY, fs


# ============================================================
#  استيراد خدمة الحقول المخصصة — قد تكون غير متوفرة
# ============================================================
try:
    from services.custom_field_service import custom_field_service
    HAS_CUSTOM_FIELDS = True
except ImportError as e:
    HAS_CUSTOM_FIELDS = False
    custom_field_service = None
    print(f"[delegates] ⚠️ custom_field_service غير متاح: {e}")


from services.person_service import person_service


# ============================================================
#  ComboDelegate — قائمة منسدلة بقيم ثابتة
# ============================================================
class ComboDelegate(QStyledItemDelegate):
    """
    يعرض قائمة منسدلة ثابتة داخل خلية الجدول.
    المعاملات: choices = [(اسم_عربي, كود), ...]
    """

    def __init__(self, choices, parent=None):
        super().__init__(parent)
        self.choices = list(choices or [])

    def _editor_qss(self):
        return f"""
            QComboBox {{
                background: #FFFFFF;
                border: 2px solid #10B981;
                border-radius: 6px;
                padding: 4px 26px 4px 8px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {COLORS['text']};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 22px;
                border-left: 1px solid #D1FAE5;
                background: #F0FDF4;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }}
            QComboBox QAbstractItemView {{
                background: white;
                border: 1px solid #A7F3D0;
                selection-background-color: #10B981;
                selection-color: white;
                padding: 4px;
                outline: none;
            }}
        """

    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        combo.setStyleSheet(self._editor_qss())
        combo.setMinimumHeight(34)
        for ar, code in self.choices:
            combo.addItem(ar, code)
        return combo

    def setEditorData(self, editor, index):
        code = index.data(Qt.UserRole + 1)
        idx = 0
        for j, (ar, c) in enumerate(self.choices):
            if c == code:
                idx = j
                break
        editor.blockSignals(True)
        editor.setCurrentIndex(idx)
        editor.blockSignals(False)

    def setModelData(self, editor, model, index):
        code = editor.currentData()
        text = editor.currentText()
        model.setData(index, text, Qt.DisplayRole)
        model.setData(index, code, Qt.UserRole + 1)


# ============================================================
#  DynamicComboDelegate — قائمة منسدلة بقيم من DB
# ============================================================
class DynamicComboDelegate(QStyledItemDelegate):
    """
    يعرض قائمة منسدلة بقيم فريدة تُقرأ من person_service.
    قابلة للتحرير اليدوي (مع completer للبحث).
    المعاملات: field_key = اسم الحقل (مثلاً "region")
    """

    def __init__(self, field_key, parent=None):
        super().__init__(parent)
        self.field_key = field_key
        self._values = []
        self._refresh_values()

    def _refresh_values(self):
        try:
            self._values = list(
                person_service.get_distinct_values(self.field_key) or []
            )
        except Exception as e:
            print(f"[DynamicComboDelegate] {self.field_key}: {e}")
            self._values = []

    def _editor_qss(self):
        return f"""
            QComboBox {{
                background: #FFFFFF;
                border: 2px solid #10B981;
                border-radius: 6px;
                padding: 4px 26px 4px 8px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {COLORS['text']};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 22px;
                border-left: 1px solid #D1FAE5;
                background: #F0FDF4;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }}
            QComboBox QAbstractItemView {{
                background: white;
                border: 1px solid #A7F3D0;
                selection-background-color: #10B981;
                selection-color: white;
                padding: 4px;
                outline: none;
            }}
        """

    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        combo.setEditable(True)
        combo.setInsertPolicy(QComboBox.NoInsert)
        combo.setStyleSheet(self._editor_qss())
        combo.setMinimumHeight(34)
        for v in self._values:
            combo.addItem(str(v))
        completer = QCompleter(
            [combo.itemText(i) for i in range(combo.count())], combo
        )
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        completer.setCompletionMode(QCompleter.PopupCompletion)
        combo.setCompleter(completer)
        return combo

    def setEditorData(self, editor, index):
        text = index.data(Qt.DisplayRole) or ""
        editor.blockSignals(True)
        editor.setEditText(str(text))
        editor.blockSignals(False)

    def setModelData(self, editor, model, index):
        text = editor.currentText().strip()
        model.setData(index, text, Qt.DisplayRole)
        model.setData(index, text, Qt.UserRole + 1)


# ============================================================
#  CustomDynamicDelegate — قائمة منسدلة لحقل مخصص
# ============================================================
class CustomDynamicDelegate(QStyledItemDelegate):
    """
    يعرض قائمة منسدلة بقيم فريدة لحقل مخصص من custom_field_service.
    المعاملات: field_id = معرّف الحقل المخصص
    """

    def __init__(self, field_id, parent=None):
        super().__init__(parent)
        self.field_id = field_id
        self._values = []
        self._refresh_values()

    def _refresh_values(self):
        if not HAS_CUSTOM_FIELDS:
            self._values = []
            return
        try:
            self._values = custom_field_service.get_distinct_values(
                self.field_id
            )
        except Exception as e:
            print(f"[CustomDynamicDelegate] {self.field_id}: {e}")
            self._values = []

    def _editor_qss(self):
        return f"""
            QComboBox {{
                background: #FFFFFF;
                border: 2px solid #10B981;
                border-radius: 6px;
                padding: 4px 26px 4px 8px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {COLORS['text']};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 22px;
                border-left: 1px solid #D1FAE5;
                background: #F0FDF4;
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }}
            QComboBox QAbstractItemView {{
                background: white;
                border: 1px solid #A7F3D0;
                selection-background-color: #10B981;
                selection-color: white;
                padding: 4px;
                outline: none;
            }}
        """

    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        combo.setEditable(True)
        combo.setInsertPolicy(QComboBox.NoInsert)
        combo.setStyleSheet(self._editor_qss())
        combo.setMinimumHeight(34)
        for v in self._values:
            combo.addItem(str(v))
        completer = QCompleter(
            [combo.itemText(i) for i in range(combo.count())], combo
        )
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        completer.setCompletionMode(QCompleter.PopupCompletion)
        combo.setCompleter(completer)
        return combo

    def setEditorData(self, editor, index):
        text = index.data(Qt.DisplayRole) or ""
        editor.blockSignals(True)
        editor.setEditText(str(text))
        editor.blockSignals(False)

    def setModelData(self, editor, model, index):
        text = editor.currentText().strip()
        model.setData(index, text, Qt.DisplayRole)
        model.setData(index, text, Qt.UserRole + 1)


# ============================================================
#  ما يُصدَّر
# ============================================================
__all__ = [
    "ComboDelegate",
    "DynamicComboDelegate",
    "CustomDynamicDelegate",
    "HAS_CUSTOM_FIELDS",
]