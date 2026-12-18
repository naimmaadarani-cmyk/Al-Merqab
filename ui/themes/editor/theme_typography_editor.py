# -*- coding: utf-8 -*-
"""
============================================================
  theme_typography_editor.py
------------------------------------------------------------
  محرر الخطوط (Typography).
  يقرأ المخطط (THEME_SCHEMA) ويولد الحقول الخاصة بالخطوط:
    • نوع الخط (Font Family).
    • حجم الخط الأساسي، حجم العناوين، حجم الأزرار.
============================================================
"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox
)

from ..core.theme_schema import THEME_SCHEMA
from .theme_editor_widgets import NumberEditorWidget, FontFamilyComboBox


class TypographyEditorWidget(QWidget):
    # إشارة تُطلق عند تغيير أي خاصية خط، تحمل القسم والمفتاح والقيمة الجديدة
    value_changed = pyqtSignal(str, str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._editors = {}  # لتخزين مراجع للحقول
        self._build_ui()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(10)

        if "typography" not in THEME_SCHEMA:
            return

        schema_data = THEME_SCHEMA["typography"]
        
        group = QGroupBox(schema_data.get("label", "الخطوط"))
        group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 8px;
                margin-top: 14px;
                font-weight: bold;
                color: #2563EB;
                background-color: #1E293B;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        group_layout = QVBoxLayout(group)
        group_layout.setSpacing(8)

        items = schema_data.get("items", {})
        for prop_key, prop_info in items.items():
            label = prop_info.get("label", prop_key)
            prop_type = prop_info.get("type")
            default_val = prop_info.get("default")

            if prop_type == "font_family":
                # استخدام أداة اختيار الخط
                editor = FontFamilyComboBox(
                    title=label, 
                    initial_font=str(default_val)
                )
                editor.font_changed.connect(
                    lambda val, pk=prop_key: self._on_font_changed("typography", pk, val)
                )
                self._editors[prop_key] = editor
                group_layout.addWidget(editor)
                
            elif prop_type == "int":
                # استخدام أداة الأرقام لأحجام الخطوط
                editor = NumberEditorWidget(
                    title=label,
                    initial_value=int(default_val or 14),
                    min_val=prop_info.get("min", 8),
                    max_val=prop_info.get("max", 48),
                    suffix=" px"
                )
                editor.value_changed.connect(
                    lambda val, pk=prop_key: self._on_number_changed("typography", pk, val)
                )
                self._editors[prop_key] = editor
                group_layout.addWidget(editor)

        main_layout.addWidget(group)
        main_layout.addStretch()

    def _on_font_changed(self, section: str, key: str, value: str):
        self.value_changed.emit(section, key, value)

    def _on_number_changed(self, section: str, key: str, value: int):
        self.value_changed.emit(section, key, value)

    def load_theme_data(self, theme_data: dict):
        """تحديث كل الحقول عند اختيار ثيم جديد"""
        if not theme_data:
            return

        typo_data = theme_data.get("typography", {})
        
        for prop_key, editor in self._editors.items():
            val = typo_data.get(prop_key)
            if val is None:
                # إذا كانت القيمة مفقودة، نستخدم القيمة الافتراضية
                val = THEME_SCHEMA.get("typography", {}).get("items", {}).get(prop_key, {}).get("default")
                
            if isinstance(editor, FontFamilyComboBox):
                idx = editor.combo.findText(str(val))
                if idx >= 0:
                    editor.combo.blockSignals(True)
                    editor.combo.setCurrentIndex(idx)
                    editor.combo.blockSignals(False)
            elif isinstance(editor, NumberEditorWidget):
                editor.set_value(int(val or 14))

    def get_theme_values(self) -> dict:
        """جلب القيم الحالية من كل الحقول"""
        result = {}
        for prop_key, editor in self._editors.items():
            if isinstance(editor, FontFamilyComboBox):
                result[prop_key] = editor.combo.currentText()
            elif isinstance(editor, NumberEditorWidget):
                result[prop_key] = editor.spin.value()
        return result