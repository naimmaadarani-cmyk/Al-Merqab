# -*- coding: utf-8 -*-
"""
============================================================
  theme_spacing_editor.py
------------------------------------------------------------
  محرر المسافات والأبعاد (Spacing, Dimensions, Borders).
  يقرأ المخطط (THEME_SCHEMA) ويولد الحقول الرقمية تلقائياً:
    • المسافات (Margins & Padding).
    • الأبعاد (عرض القائمة، ارتفاع الأزرار...).
    • الحواف (استدارة الزوايا، سُمك الحدود).
============================================================
"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QScrollArea
)

from ..core.theme_schema import THEME_SCHEMA
from .theme_editor_widgets import NumberEditorWidget


class SpacingEditorWidget(QWidget):
    # إشارة تُطلق عند تغيير أي رقم، تحمل القسم والمفتاح والقيمة الجديدة
    value_changed = pyqtSignal(str, str, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._editors = {}  # لتخزين مراجع للحقول لتحديثها لاحقاً
        self._build_ui()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(10)

        # 1. قسم المسافات (Spacing)
        if "spacing" in THEME_SCHEMA:
            self._build_section(
                main_layout,
                section_key="spacing",
                schema_data=THEME_SCHEMA["spacing"]
            )

        # 2. قسم الأبعاد (Dimensions)
        if "dimensions" in THEME_SCHEMA:
            self._build_section(
                main_layout,
                section_key="dimensions",
                schema_data=THEME_SCHEMA["dimensions"]
            )

        # 3. قسم الحواف (Borders)
        if "borders" in THEME_SCHEMA:
            self._build_section(
                main_layout,
                section_key="borders",
                schema_data=THEME_SCHEMA["borders"]
            )

        main_layout.addStretch()

    def _build_section(self, parent_layout, section_key: str, schema_data: dict):
        """يبني مجموعة (QGroupBox) لقسم معين"""
        group_title = schema_data.get("label", section_key)
        group = QGroupBox(group_title)
        
        # نمط المجموعة ليتناسب مع الوضع الداكن للمحرر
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
            default_val = prop_info.get("default", 0)
            min_val = prop_info.get("min", 0)
            max_val = prop_info.get("max", 100)
            
            # الأبعاد بالسالب غير منطقية، لذا نضع الحد الأدنى 0 إذا كان سالباً
            if min_val < 0:
                min_val = 0
                
            # تحديد اللاحقة (px) حسب النوع
            suffix = " px" if prop_info.get("type") == "int" else ""

            editor = NumberEditorWidget(
                title=label,
                initial_value=default_val,
                min_val=min_val,
                max_val=max_val,
                suffix=suffix
            )
            
            # ربط إشارة التغيير
            editor.value_changed.connect(
                lambda val, sk=section_key, pk=prop_key: self._on_value_changed(sk, pk, val)
            )
            
            # حفظ المرجع
            self._editors[(section_key, prop_key)] = editor
            group_layout.addWidget(editor)

        parent_layout.addWidget(group)

    def _on_value_changed(self, section: str, key: str, value: int):
        """يُطلق عند تغيير أي قيمة"""
        self.value_changed.emit(section, key, value)

    def load_theme_data(self, theme_data: dict):
        """تحديث كل الحقول عند اختيار ثيم جديد"""
        if not theme_data:
            return

        for section_key, prop_key in self._editors.keys():
            editor = self._editors[(section_key, prop_key)]
            # البحث عن القيمة في الثيم، وإن لم توجد نستخدم القيمة الافتراضية
            section_data = theme_data.get(section_key, {})
            val = section_data.get(prop_key)
            
            if val is None:
                # القيمة الافتراضية من المخطط
                default_val = THEME_SCHEMA.get(section_key, {}).get("items", {}).get(prop_key, {}).get("default", 0)
                val = default_val
                
            editor.set_value(int(val))

    def get_theme_values(self) -> dict:
        """جلب القيم الحالية من كل الحقول لتحديث كائن الثيم"""
        result = {}
        for (section_key, prop_key), editor in self._editors.items():
            if section_key not in result:
                result[section_key] = {}
            result[section_key][prop_key] = editor.spin.value()
        return result