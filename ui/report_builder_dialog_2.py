# -*- coding: utf-8 -*-
"""
============================================================
  report_builder_dialog.py  — 🆕 منشئ التقارير المخصصة
  ----------------------------------------------------------
  نافذة منفصلة تتيح للمستخدم بناء تقرير مخصص بحرية كاملة:
    - اختيار الكيان (أشخاص / عائلات / فعاليات / تبرعات).
    - اختيار الأعمدة (Checkbox picker).
    - شروط ديناميكية بعوامل مقارنة متعددة.
    - تجميع (Group By) + ترتيب (Sort By).
    - حفظ / تحميل القوالب (JSON).
    - معاينة النتائج داخل النافذة + تصدير CSV.
  ----------------------------------------------------------
  ⭐ التصميم: كل قسم عبارة عن "بطاقة" من جزئين:
      - رأس ملوّن (QLabel) — يحوي العنوان فقط.
      - جسم (QFrame) — يحوي المحتوى.
    هذا يمنع تداخل العنوان مع الحدود نهائياً في RTL.
============================================================
"""

import csv
import json
import os
from datetime import datetime

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QComboBox, QLineEdit, QCheckBox,
    QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox, QFileDialog,
    QScrollArea, QSplitter,
)

from database.db_manager import db


# ============================================================
#  الثوابت (مطابقة للتصميم الموحّد)
# ============================================================
COLORS = {
    "primary": "#2563EB", "primary_hover": "#3B82F6", "primary_pressed": "#1D4ED8",
    "primary_light": "#DBEAFE",
    "success": "#10B981", "success_hover": "#34D399", "success_pressed": "#059669",
    "danger":  "#EF4444", "danger_hover":  "#F87171", "danger_pressed":  "#DC2626",
    "warning": "#F59E0B", "warning_hover": "#FBBF24", "warning_pressed": "#D97706",
    "purple":  "#8B5CF6", "purple_hover":  "#A78BFA", "purple_pressed":  "#7C3AED",
    "info":    "#0EA5E9",
    "bg": "#F4F6F9", "card": "#FFFFFF", "sidebar": "#1E2A3A",
    "border": "#E2E8F0", "text": "#1E2A3A", "text_muted": "#64748B",
}

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
def fs(s): return round(s * FONT_SCALE)


def btn_qss(bg, h, p, pad="8px 16px"):
    return f"""
        QPushButton {{
            background-color: {bg}; color: white; border: none;
            border-radius: 8px; padding: {pad};
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {h}; }}
        QPushButton:pressed {{ background-color: {p}; }}
        QPushButton:disabled {{ background-color: #CBD5E1; color: #64748B; }}
    """


def input_qss():
    return f"""
        QLineEdit, QComboBox {{
            background: white; border: 1px solid {COLORS['border']};
            border-radius: 6px; padding: 5px 8px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
            color: {COLORS['text']};
        }}
        QLineEdit:focus, QComboBox:focus {{
            border: 1px solid {COLORS['primary']};
        }}
    """


def card_header_qss(color=COLORS["primary"]):
    """QSS لرأس البطاقة (عنوان قسم)."""
    return f"""
        background: {color};
        color: white;
        padding: 10px 16px;
        border-top-left-radius: 10px;
        border-top-right-radius: 10px;
        font-family: "{FONT_FAMILY}";
        font-size: {fs(13)}px;
        font-weight: bold;
    """


def card_body_qss():
    """QSS لجسم البطاقة (محتوى قسم)."""
    return f"""
        QFrame {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-top: none;
            border-bottom-left-radius: 10px;
            border-bottom-right-radius: 10px;
        }}
    """


# ============================================================
#  تعريف الكيانات والحقول (Whitelist للأمان)
# ============================================================
ENTITIES = {
    "persons": {
        "label": "👥  الأشخاص",
        "table": "persons",
        "order_default": "full_name",
        "fields": {
            "id":                    ("#",                   "int"),
            "full_name":             ("الاسم الكامل",       "text"),
            "first_name":            ("الاسم الأول",        "text"),
            "father_name":           ("اسم الأب",           "text"),
            "family_name":           ("اسم العائلة",        "text"),
            "mother_name":           ("اسم الأم",           "text"),
            "registration_number":   ("رقم السجل",          "text"),
            "gender":                ("الجنس",              "choice",
                                      {"male": "ذكر", "female": "أنثى"}),
            "birth_date":            ("تاريخ الميلاد",      "date"),
            "phone":                 ("الهاتف",             "text"),
            "region":                ("المنطقة",            "text"),
            "marital_status":        ("الحالة الاجتماعية",  "text"),
            "education_status":      ("التعليم",            "text"),
            "occupation":            ("المهنة",             "text"),
            "workplace":             ("مكان العمل",         "text"),
        },
        "default_columns": ["full_name", "father_name", "mother_name",
                            "phone", "region", "occupation"],
    },

    "families": {
        "label": "🏠  العائلات",
        "table": "families",
        "order_default": "name",
        "fields": {
            "id":              ("#",             "int"),
            "name":            ("اسم العائلة",   "text"),
            "origin_region":   ("المنطقة",       "text"),
        },
        "default_columns": ["name", "origin_region"],
    },

    "events": {
        "label": "🎉  الفعاليات",
        "table": "events",
        "order_default": "event_date",
        "fields": {
            "id":                    ("#",               "int"),
            "title":                 ("العنوان",         "text"),
            "event_type":            ("النوع",           "choice", {
                "celebration": "احتفال",
                "social": "مناسبة اجتماعية",
                "public": "فعالية عامة",
                "family": "فعالية عائلية",
                "youth": "فعالية شبابية",
                "educational": "نشاط تعليمي",
                "initiative": "مبادرة مجتمعية",
                "donation": "حملة تبرع",
                "other": "أخرى",
            }),
            "event_date":            ("التاريخ",         "date"),
            "event_time":            ("الوقت",           "text"),
            "location":              ("المكان",          "text"),
            "status":                ("الحالة",          "choice", {
                "planned": "مخططة",
                "ongoing": "جارية",
                "done": "منتهية",
                "cancelled": "ملغاة",
            }),
            "responsible_person_id": ("معرف المسؤول",    "int"),
            "description":           ("الوصف",           "text"),
        },
        "default_columns": ["title", "event_type", "event_date",
                            "location", "status"],
    },

    "contributions": {
        "label": "💰  التبرعات",
        "table": "contributions",
        "order_default": "contribution_date",
        "fields": {
            "id":                   ("#",              "int"),
            "person_id":            ("معرف المتبرع",   "int"),
            "event_id":             ("معرف الفعالية",  "int"),
            "contribution_type":    ("نوع التبرع",     "text"),
            "amount":               ("المبلغ",         "int"),
            "currency":             ("العملة",         "text"),
            "contribution_date":    ("التاريخ",        "date"),
            "notes":                ("ملاحظات",        "text"),
        },
        "default_columns": ["contribution_type", "amount",
                            "currency", "contribution_date"],
    },
}


# عوامل المقارنة (Whitelist)
OPERATORS = {
    "=":          "يساوي",
    "!=":         "لا يساوي",
    ">":          "أكبر من",
    ">=":         "أكبر من أو يساوي",
    "<":          "أصغر من",
    "<=":         "أصغر من أو يساوي",
    "contains":   "يحتوي على",
    "starts":     "يبدأ بـ",
    "ends":       "ينتهي بـ",
    "is_null":    "فارغ",
    "is_not_null":"ليس فارغاً",
}

OP_NO_VALUE = {"is_null", "is_not_null"}


# ============================================================
#  مجلد القوالب
# ============================================================
def _templates_dir():
    """يُرجع مسار مجلد حفظ القوالب (ينشئه إن لم يوجد)."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base, "templates", "reports")
    try:
        os.makedirs(path, exist_ok=True)
    except Exception:
        pass
    return path


# ============================================================
#  النافذة
# ============================================================
class ReportBuilderDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setWindowTitle("📝  منشئ التقارير المخصصة")
        self.setMinimumSize(1100, 720)
        self.resize(1350, 900)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")

        self._result_headers: list = []
        self._result_rows: list = []
        self._conditions: list = []

        self._build_ui()

        try:
            self.showMaximized()
        except Exception:
            pass

    # ========================================================
    #  ⭐ بطاقة بعنوان منفصل (بديل QGroupBox)
    # ========================================================
    def _make_card(self, title: str,
                   header_color: str = None) -> tuple:
        """
        يُنشئ بطاقة من جزئين:
          - رأس ملوّن يحوي العنوان.
          - جسم فارغ للمحتوى.
        يُعيد (container, body_widget).
        """
        color = header_color or COLORS["primary"]

        container = QWidget()
        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        # الرأس (عنوان)
        header = QLabel(title)
        header.setStyleSheet(card_header_qss(color))
        v.addWidget(header)

        # الجسم (المحتوى)
        body = QFrame()
        body.setStyleSheet(card_body_qss())
        v.addWidget(body, 1)

        return container, body

    # ========================================================
    #  البناء
    # ========================================================
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(12)

        # ── العنوان الرئيسي ──
        header = QLabel("📝  منشئ التقارير المخصصة")
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet(f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {COLORS['primary']}, stop:1 {COLORS['purple']});
            color: white; padding: 14px; border-radius: 10px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(15)}px;
            font-weight: bold;
        """)
        root.addWidget(header)

        # ── Splitter أفقي ──
        splitter = QSplitter(Qt.Horizontal)

        # ▸ الجهة اليمنى: الإعدادات
        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
        )

        settings_widget = QWidget()
        settings_widget.setStyleSheet(f"background: {COLORS['bg']};")
        s_layout = QVBoxLayout(settings_widget)
        s_layout.setContentsMargins(0, 0, 8, 0)
        s_layout.setSpacing(12)

        self._build_entity_section(s_layout)
        self._build_columns_section(s_layout)
        self._build_conditions_section(s_layout)
        self._build_group_sort_section(s_layout)

        settings_scroll.setWidget(settings_widget)
        splitter.addWidget(settings_scroll)

        # ▸ الجهة اليسرى: المعاينة
        preview_widget = QWidget()
        preview_widget.setStyleSheet(f"background: {COLORS['bg']};")
        p_layout = QVBoxLayout(preview_widget)
        p_layout.setContentsMargins(8, 0, 0, 0)
        p_layout.setSpacing(10)

        self._build_preview_section(p_layout)
        splitter.addWidget(preview_widget)

        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 6)
        splitter.setSizes([500, 850])

        root.addWidget(splitter, 1)

        # ── الأزرار السفلية ──
        self._build_bottom_bar(root)

        # تعبئة أولية
        self._on_entity_changed()

    # ---------- Entity Section ----------
    def _build_entity_section(self, parent):
        card, body = self._make_card("① اختر الكيان", COLORS["primary"])
        lay = QHBoxLayout(body)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        lbl = QLabel("الكيان:")
        lbl.setStyleSheet(
            f"font-family: \"{FONT_FAMILY}\"; font-size: {fs(12)}px;"
        )
        lay.addWidget(lbl)

        self.entity_combo = QComboBox()
        for key, info in ENTITIES.items():
            self.entity_combo.addItem(info["label"], key)
        self.entity_combo.setStyleSheet(input_qss())
        self.entity_combo.setMinimumHeight(38)
        self.entity_combo.currentIndexChanged.connect(self._on_entity_changed)
        lay.addWidget(self.entity_combo, 1)

        parent.addWidget(card)

    # ---------- Columns Section ----------
    def _build_columns_section(self, parent):
        card, body = self._make_card("② اختر الأعمدة", COLORS["primary"])
        outer = QVBoxLayout(body)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(10)

        # شريط أدوات (تحديد الكل / إلغاء)
        tools = QHBoxLayout()
        tools.setSpacing(8)
        tools.addStretch()

        sel_all = QPushButton("☑  الكل")
        sel_all.setCursor(Qt.PointingHandCursor)
        sel_all.setStyleSheet(btn_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], pad="6px 14px"
        ))
        sel_all.clicked.connect(lambda: self._set_all_columns(True))
        tools.addWidget(sel_all)

        sel_none = QPushButton("☐  لا شيء")
        sel_none.setCursor(Qt.PointingHandCursor)
        sel_none.setStyleSheet(btn_qss(
            COLORS["text_muted"], "#94A3B8", "#64748B", pad="6px 14px"
        ))
        sel_none.clicked.connect(lambda: self._set_all_columns(False))
        tools.addWidget(sel_none)
        outer.addLayout(tools)

        # شبكة الـ Checkboxes
        self.columns_grid = QGridLayout()
        self.columns_grid.setHorizontalSpacing(14)
        self.columns_grid.setVerticalSpacing(8)
        outer.addLayout(self.columns_grid)

        self.column_checkboxes = {}
        parent.addWidget(card)

    # ---------- Conditions Section ----------
    def _build_conditions_section(self, parent):
        card, body = self._make_card("③ الشروط", COLORS["success"])
        outer = QVBoxLayout(body)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(10)

        # رأس + زر إضافة
        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        lbl = QLabel("أضف شروطاً لتصفية البيانات:")
        lbl.setStyleSheet(
            f"font-family: \"{FONT_FAMILY}\"; font-size: {fs(11)}px;"
            f"color: {COLORS['text_muted']};"
        )
        hdr.addWidget(lbl)
        hdr.addStretch()

        add_btn = QPushButton("➕  إضافة شرط")
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.setStyleSheet(btn_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], pad="6px 14px"
        ))
        add_btn.clicked.connect(self._add_condition_row)
        hdr.addWidget(add_btn)
        outer.addLayout(hdr)

        # حاوية الشروط
        self.conditions_container = QWidget()
        self.conditions_layout = QVBoxLayout(self.conditions_container)
        self.conditions_layout.setContentsMargins(0, 0, 0, 0)
        self.conditions_layout.setSpacing(8)
        self.conditions_layout.addStretch()
        outer.addWidget(self.conditions_container)

        parent.addWidget(card)

    # ---------- Group & Sort Section ----------
    def _build_group_sort_section(self, parent):
        card, body = self._make_card("④ التجميع والترتيب", COLORS["purple"])
        grid = QGridLayout(body)
        grid.setContentsMargins(14, 12, 14, 12)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        # Group By
        self.group_by_cb = QCheckBox("تجميع حسب:")
        self.group_by_cb.setStyleSheet(
            f"font-family: \"{FONT_FAMILY}\"; font-size: {fs(12)}px;"
        )
        self.group_by_cb.stateChanged.connect(self._on_group_by_toggled)
        grid.addWidget(self.group_by_cb, 0, 0)

        self.group_by_combo = QComboBox()
        self.group_by_combo.setStyleSheet(input_qss())
        self.group_by_combo.setMinimumHeight(36)
        self.group_by_combo.setEnabled(False)
        grid.addWidget(self.group_by_combo, 0, 1)

        # Sort By
        sort_lbl = QLabel("ترتيب حسب:")
        sort_lbl.setStyleSheet(
            f"font-family: \"{FONT_FAMILY}\"; font-size: {fs(12)}px;"
        )
        grid.addWidget(sort_lbl, 0, 2)

        self.sort_by_combo = QComboBox()
        self.sort_by_combo.setStyleSheet(input_qss())
        self.sort_by_combo.setMinimumHeight(36)
        grid.addWidget(self.sort_by_combo, 0, 3)

        self.sort_dir_combo = QComboBox()
        self.sort_dir_combo.addItem("تصاعدي", "ASC")
        self.sort_dir_combo.addItem("تنازلي", "DESC")
        self.sort_dir_combo.setStyleSheet(input_qss())
        self.sort_dir_combo.setMinimumHeight(36)
        grid.addWidget(self.sort_dir_combo, 0, 4)

        # Limit
        limit_lbl = QLabel("الحد الأقصى:")
        limit_lbl.setStyleSheet(
            f"font-family: \"{FONT_FAMILY}\"; font-size: {fs(12)}px;"
        )
        grid.addWidget(limit_lbl, 1, 0)

        self.limit_edit = QLineEdit("1000")
        self.limit_edit.setStyleSheet(input_qss())
        self.limit_edit.setMinimumHeight(36)
        self.limit_edit.setMaximumWidth(120)
        grid.addWidget(self.limit_edit, 1, 1)

        parent.addWidget(card)

    # ---------- Preview Section ----------
    def _build_preview_section(self, parent):
        card, body = self._make_card("⑤ المعاينة", COLORS["warning"])
        outer = QVBoxLayout(body)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(10)

        self.preview_info = QLabel("لم يتم التوليد بعد.")
        self.preview_info.setStyleSheet(f"""
            background: {COLORS['primary_light']};
            color: {COLORS['primary']};
            padding: 8px 12px; border-radius: 6px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            font-weight: bold;
        """)
        outer.addWidget(self.preview_info)

        self.preview_table = QTableWidget()
        self.preview_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.preview_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.preview_table.setAlternatingRowColors(True)
        self.preview_table.verticalHeader().setVisible(False)
        self.preview_table.setStyleSheet(f"""
            QTableWidget {{
                background: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                gridline-color: {COLORS['border']};
                font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
                selection-background-color: {COLORS['primary']};
                selection-color: white;
            }}
            QHeaderView::section {{
                background: {COLORS['primary']}; color: white;
                padding: 10px 6px; border: none;
                font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
                font-weight: bold;
            }}
        """)
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        outer.addWidget(self.preview_table, 1)

        parent.addWidget(card, 1)

    # ---------- Bottom Bar ----------
    def _build_bottom_bar(self, parent):
        bar = QHBoxLayout()
        bar.setSpacing(8)

        # تصدير CSV
        self.export_csv_btn = QPushButton("📋  تصدير CSV")
        self.export_csv_btn.setCursor(Qt.PointingHandCursor)
        self.export_csv_btn.setMinimumHeight(42)
        self.export_csv_btn.setStyleSheet(btn_qss(
            COLORS["info"], "#38BDF8", "#0284C7", pad="10px 18px"
        ))
        self.export_csv_btn.clicked.connect(self._export_csv)
        self.export_csv_btn.setEnabled(False)
        bar.addWidget(self.export_csv_btn)

        bar.addStretch()

        # قوالب
        self.load_template_btn = QPushButton("📂  تحميل قالب")
        self.load_template_btn.setCursor(Qt.PointingHandCursor)
        self.load_template_btn.setMinimumHeight(42)
        self.load_template_btn.setStyleSheet(btn_qss(
            COLORS["warning"], COLORS["warning_hover"],
            COLORS["warning_pressed"], pad="10px 18px"
        ))
        self.load_template_btn.clicked.connect(self._load_template)
        bar.addWidget(self.load_template_btn)

        self.save_template_btn = QPushButton("💾  حفظ قالب")
        self.save_template_btn.setCursor(Qt.PointingHandCursor)
        self.save_template_btn.setMinimumHeight(42)
        self.save_template_btn.setStyleSheet(btn_qss(
            COLORS["purple"], COLORS["purple_hover"],
            COLORS["purple_pressed"], pad="10px 18px"
        ))
        self.save_template_btn.clicked.connect(self._save_template)
        bar.addWidget(self.save_template_btn)

        # توليد / إغلاق
        self.generate_btn = QPushButton("🔄  توليد")
        self.generate_btn.setCursor(Qt.PointingHandCursor)
        self.generate_btn.setMinimumHeight(42)
        self.generate_btn.setStyleSheet(btn_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], pad="10px 22px"
        ))
        self.generate_btn.clicked.connect(self._generate)
        bar.addWidget(self.generate_btn)

        close_btn = QPushButton("✖  إغلاق")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setMinimumHeight(42)
        close_btn.setStyleSheet(btn_qss(
            COLORS["danger"], COLORS["danger_hover"],
            COLORS["danger_pressed"], pad="10px 22px"
        ))
        close_btn.clicked.connect(self.reject)
        bar.addWidget(close_btn)

        parent.addLayout(bar)

    # ========================================================
    #  منطق الكيان
    # ========================================================
    def _current_entity(self) -> str:
        return self.entity_combo.currentData()

    def _entity_info(self) -> dict:
        return ENTITIES.get(self._current_entity(), {})

    def _on_entity_changed(self):
        """يُعيد بناء الأعمدة والقوائم عندما يتغير الكيان."""
        info = self._entity_info()
        fields = info.get("fields", {})

        self._rebuild_columns(fields, info.get("default_columns", []))

        self.group_by_combo.clear()
        self.sort_by_combo.clear()
        for field, meta in fields.items():
            label = meta[0]
            self.group_by_combo.addItem(label, field)
            self.sort_by_combo.addItem(label, field)

        default_order = info.get("order_default")
        if default_order:
            idx = self.sort_by_combo.findData(default_order)
            if idx >= 0:
                self.sort_by_combo.setCurrentIndex(idx)

        self._clear_all_conditions()
        self._clear_preview()

    def _rebuild_columns(self, fields: dict, defaults: list):
        """يعيد بناء شبكة الـ Checkboxes."""
        while self.columns_grid.count():
            item = self.columns_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.column_checkboxes.clear()

        row, col = 0, 0
        for field, meta in fields.items():
            label = meta[0]
            cb = QCheckBox(label)
            cb.setStyleSheet(
                f"font-family: \"{FONT_FAMILY}\"; font-size: {fs(11)}px;"
            )
            cb.setChecked(field in defaults)
            self.columns_grid.addWidget(cb, row, col)
            self.column_checkboxes[field] = cb

            col += 1
            if col >= 3:
                col = 0
                row += 1

    def _set_all_columns(self, checked: bool):
        for cb in self.column_checkboxes.values():
            cb.setChecked(checked)

    def _get_selected_columns(self) -> list:
        return [f for f, cb in self.column_checkboxes.items() if cb.isChecked()]

    # ========================================================
    #  الشروط
    # ========================================================
    def _add_condition_row(self):
        row_widget = QFrame()
        row_widget.setStyleSheet(f"""
            QFrame {{
                background: {COLORS['bg']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
            }}
        """)
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(10, 8, 10, 8)
        row_layout.setSpacing(8)

        # حقل
        field_combo = QComboBox()
        field_combo.setStyleSheet(input_qss())
        field_combo.setMinimumHeight(34)
        fields = self._entity_info().get("fields", {})
        for f, meta in fields.items():
            field_combo.addItem(meta[0], f)
        row_layout.addWidget(field_combo, 2)

        # عامل
        op_combo = QComboBox()
        op_combo.setStyleSheet(input_qss())
        op_combo.setMinimumHeight(34)
        for op, ar in OPERATORS.items():
            op_combo.addItem(ar, op)
        row_layout.addWidget(op_combo, 2)

        # قيمة
        value_edit = QLineEdit()
        value_edit.setStyleSheet(input_qss())
        value_edit.setMinimumHeight(34)
        value_edit.setPlaceholderText("القيمة...")
        row_layout.addWidget(value_edit, 3)

        # زر حذف
        del_btn = QPushButton("🗑")
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.setFixedWidth(42)
        del_btn.setMinimumHeight(34)
        del_btn.setStyleSheet(btn_qss(
            COLORS["danger"], COLORS["danger_hover"],
            COLORS["danger_pressed"], pad="4px 8px"
        ))
        row_layout.addWidget(del_btn)

        # تعطيل/تفعيل حقل القيمة حسب العامل
        def on_op_changed(_):
            op = op_combo.currentData()
            value_edit.setEnabled(op not in OP_NO_VALUE)
            if op in OP_NO_VALUE:
                value_edit.clear()
        op_combo.currentIndexChanged.connect(on_op_changed)
        on_op_changed(0)

        def on_del():
            self._remove_condition_widget(row_widget)

        del_btn.clicked.connect(on_del)

        idx = self.conditions_layout.count() - 1
        self.conditions_layout.insertWidget(idx, row_widget)

        self._conditions.append({
            "widget": row_widget,
            "field": field_combo,
            "op": op_combo,
            "value": value_edit,
        })

    def _remove_condition_widget(self, row_widget):
        self._conditions = [
            c for c in self._conditions if c["widget"] is not row_widget
        ]
        row_widget.setParent(None)
        row_widget.deleteLater()

    def _clear_all_conditions(self):
        for c in list(self._conditions):
            c["widget"].setParent(None)
            c["widget"].deleteLater()
        self._conditions.clear()

    def _get_conditions(self) -> list:
        out = []
        for c in self._conditions:
            op = c["op"].currentData()
            val = c["value"].text().strip() if c["value"].isEnabled() else ""
            if op not in OP_NO_VALUE and not val:
                continue
            out.append({
                "field": c["field"].currentData(),
                "op": op,
                "value": val,
            })
        return out

    # ========================================================
    #  Group By
    # ========================================================
    def _on_group_by_toggled(self):
        self.group_by_combo.setEnabled(self.group_by_cb.isChecked())

    # ========================================================
    #  بناء SQL (آمن — كل الحقول مُبيضة)
    # ========================================================
    def _build_sql(self):
        entity = self._current_entity()
        info = ENTITIES.get(entity)
        if not info:
            return None, None

        table = info["table"]
        all_fields = info["fields"]

        columns = self._get_selected_columns()
        if not columns:
            raise ValueError("اختر عموداً واحداً على الأقل.")

        for c in columns:
            if c not in all_fields:
                raise ValueError(f"عمود غير مسموح: {c}")

        if self.group_by_cb.isChecked():
            group_field = self.group_by_combo.currentData()
            if group_field not in all_fields:
                raise ValueError("حقل التجميع غير مسموح.")
            select = f"{group_field} AS g, COUNT(*) AS c"
            group_clause = f" GROUP BY {group_field}"
        else:
            select = ", ".join(columns)
            group_clause = ""

        sql = f"SELECT {select} FROM {table}"
        params = []

        conds = self._get_conditions()
        clauses = []
        for cond in conds:
            f = cond["field"]
            if f not in all_fields:
                continue
            op = cond["op"]
            val = cond["value"]

            if op == "is_null":
                clauses.append(f"{f} IS NULL")
            elif op == "is_not_null":
                clauses.append(f"{f} IS NOT NULL")
            elif op == "contains":
                clauses.append(f"{f} LIKE ?")
                params.append(f"%{val}%")
            elif op == "starts":
                clauses.append(f"{f} LIKE ?")
                params.append(f"{val}%")
            elif op == "ends":
                clauses.append(f"{f} LIKE ?")
                params.append(f"%{val}")
            elif op in ("=", "!=", ">", ">=", "<", "<="):
                clauses.append(f"{f} {op} ?")
                params.append(val)

        if clauses:
            sql += " WHERE " + " AND ".join(clauses)

        sql += group_clause

        if not self.group_by_cb.isChecked():
            sort_field = self.sort_by_combo.currentData()
            if sort_field and sort_field in all_fields:
                direction = self.sort_dir_combo.currentData()
                sql += f" ORDER BY {sort_field} {direction}"

        try:
            limit = int(self.limit_edit.text().strip() or "1000")
            limit = max(1, min(limit, 100000))
        except ValueError:
            limit = 1000
        sql += f" LIMIT {limit}"

        return sql, params

    # ========================================================
    #  التوليد
    # ========================================================
    def _generate(self):
        try:
            sql, params = self._build_sql()
        except ValueError as e:
            QMessageBox.warning(self, "تحقق من الإدخال", str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل بناء الاستعلام:\n{e}")
            return

        if not sql:
            QMessageBox.warning(self, "تنبيه", "لم يتم بناء الاستعلام.")
            return

        try:
            rows = db.fetch_all(sql, tuple(params))
        except Exception as e:
            QMessageBox.critical(self, "خطأ في قاعدة البيانات",
                                 f"فشل تنفيذ الاستعلام:\n{e}\n\nالاستعلام:\n{sql}")
            return

        if self.group_by_cb.isChecked():
            g_field = self.group_by_combo.currentData()
            g_label = self._entity_info()["fields"][g_field][0]
            headers = [g_label, "العدد"]
            out_rows = [[r.get("g", "—"), r.get("c", 0)] for r in rows]
        else:
            cols = self._get_selected_columns()
            headers = [self._entity_info()["fields"][c][0] for c in cols]
            out_rows = [[r.get(c, "—") for c in cols] for r in rows]

        self._result_headers = headers
        self._result_rows = out_rows
        self._render_preview(headers, out_rows)

    # ========================================================
    #  المعاينة
    # ========================================================
    def _clear_preview(self):
        self.preview_table.setRowCount(0)
        self.preview_table.setColumnCount(0)
        self.preview_info.setText("لم يتم التوليد بعد.")
        self.export_csv_btn.setEnabled(False)
        self._result_headers = []
        self._result_rows = []

    def _render_preview(self, headers, rows):
        self.preview_table.setRowCount(0)
        self.preview_table.setColumnCount(len(headers))
        self.preview_table.setHorizontalHeaderLabels(headers)
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        preview_rows = rows[:100]
        for r_data in preview_rows:
            r = self.preview_table.rowCount()
            self.preview_table.insertRow(r)
            for c, val in enumerate(r_data):
                it = QTableWidgetItem(str(val if val is not None else "—"))
                it.setTextAlignment(Qt.AlignCenter)
                self.preview_table.setItem(r, c, it)

        total = len(rows)
        shown = len(preview_rows)
        msg = f"✅  إجمالي الصفوف: {total}"
        if shown < total:
            msg += f"   •   (يُعرض أول {shown} في المعاينة)"
        self.preview_info.setText(msg)

        self.export_csv_btn.setEnabled(total > 0)

    # ========================================================
    #  القوالب (JSON)
    # ========================================================
    def _template_path_to_dict(self, path: str) -> dict:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_template(self):
        data = {
            "entity": self._current_entity(),
            "columns": self._get_selected_columns(),
            "conditions": self._get_conditions(),
            "group_by": self.group_by_combo.currentData() if self.group_by_cb.isChecked() else None,
            "sort_by": self.sort_by_combo.currentData(),
            "sort_dir": self.sort_dir_combo.currentData(),
            "limit": self.limit_edit.text().strip(),
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "version": 1,
        }

        default_dir = _templates_dir()
        default_name = os.path.join(
            default_dir,
            f"template_{data['entity']}_{datetime.now():%Y%m%d_%H%M}.json"
        )
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ قالب التقرير", default_name, "JSON Files (*.json)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, "تم", f"تم حفظ القالب:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل الحفظ:\n{e}")

    def _load_template(self):
        default_dir = _templates_dir()
        path, _ = QFileDialog.getOpenFileName(
            self, "تحميل قالب التقرير", default_dir, "JSON Files (*.json)"
        )
        if not path:
            return

        try:
            data = self._template_path_to_dict(path)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل قراءة القالب:\n{e}")
            return

        entity = data.get("entity")
        if entity not in ENTITIES:
            QMessageBox.warning(self, "قالب غير صالح",
                                f"الكيان «{entity}» غير معروف.")
            return

        idx = self.entity_combo.findData(entity)
        if idx >= 0:
            self.entity_combo.setCurrentIndex(idx)

        cols = set(data.get("columns", []))
        for f, cb in self.column_checkboxes.items():
            cb.setChecked(f in cols)

        gb = data.get("group_by")
        if gb:
            self.group_by_cb.setChecked(True)
            idx = self.group_by_combo.findData(gb)
            if idx >= 0:
                self.group_by_combo.setCurrentIndex(idx)
        else:
            self.group_by_cb.setChecked(False)

        sb = data.get("sort_by")
        if sb:
            idx = self.sort_by_combo.findData(sb)
            if idx >= 0:
                self.sort_by_combo.setCurrentIndex(idx)
        sd = data.get("sort_dir")
        if sd:
            idx = self.sort_dir_combo.findData(sd)
            if idx >= 0:
                self.sort_dir_combo.setCurrentIndex(idx)

        lim = data.get("limit")
        if lim:
            self.limit_edit.setText(str(lim))

        self._clear_all_conditions()
        for cond in data.get("conditions", []):
            self._add_condition_row()
            w = self._conditions[-1]
            idx = w["field"].findData(cond.get("field"))
            if idx >= 0:
                w["field"].setCurrentIndex(idx)
            idx = w["op"].findData(cond.get("op"))
            if idx >= 0:
                w["op"].setCurrentIndex(idx)
            if cond.get("value"):
                w["value"].setText(str(cond["value"]))

        QMessageBox.information(self, "تم", "تم تحميل القالب.")

    # ========================================================
    #  تصدير CSV
    # ========================================================
    def _export_csv(self):
        if not self._result_rows:
            QMessageBox.warning(self, "تنبيه", "لا توجد نتائج للتصدير.")
            return

        default = f"custom_report_{self._current_entity()}_{datetime.now():%Y%m%d_%H%M}.csv"
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ CSV", default, "CSV Files (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(self._result_headers)
                w.writerows(self._result_rows)
            QMessageBox.information(self, "تم", f"تم الحفظ:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التصدير:\n{e}")

    # ========================================================
    #  API عام
    # ========================================================
    def get_result(self):
        return self._result_headers, self._result_rows