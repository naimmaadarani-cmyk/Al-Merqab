# -*- coding: utf-8 -*-
"""
============================================================
  reports_window.py  — النسخة الاحترافية الشاملة
  ----------------------------------------------------------
  🆕 التعديلات: 
      • استخدام CustomDateEdit المستورد من ui/custom_date_picker.py
        لحل مشكلة التقويم نهائياً في الثيمين.
============================================================
"""

import csv
import os
from datetime import datetime

from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QTextDocument
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox, QFileDialog,
    QScrollArea, QGroupBox, QLineEdit, QGridLayout,
    QApplication, QDialog
)

# 🆕 استيراد apply_local_style
from ui.main_window_utils import apply_local_style

# 🆕 استيراد حقل التاريخ المخصص
from ui.custom_date_picker import CustomDateEdit

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font as XLFont, Alignment as XLAlign, PatternFill
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

from services.person_service import person_service
from services.family_service import family_service
from services.relationship_service import relationship_service
from services.event_service import event_service
from services.invitation_service import invitation_service
from services.contribution_service import contribution_service

from ui.pagination_widget import PaginationBar

try:
    from ui.report_builder_dialog import ReportBuilderDialog
    HAS_REPORT_BUILDER = True
except ImportError:
    HAS_REPORT_BUILDER = False

# ============================================================
#  الثوابت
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

DEFAULT_REPORT_PAGE_SIZE = 50

def btn_qss(bg, h, p, pad="9px 16px"):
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
            border-radius: 6px; padding: 6px 10px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
            color: {COLORS['text']};
        }}
        QLineEdit:focus, QComboBox:focus {{
            border: 1px solid {COLORS['primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 22px; }}
    """

def table_qss():
    return f"""
        QTableWidget {{
            background: {COLORS['card']}; border: 1px solid {COLORS['border']};
            border-radius: 10px; gridline-color: {COLORS['border']};
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
            selection-background-color: {COLORS['primary']}; selection-color: white;
        }}
        QHeaderView::section {{
            background: {COLORS['primary']}; color: white;
            padding: 10px 6px; border: none;
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
        }}
        QTableWidget::item {{ padding: 6px; }}
    """

# ============================================================
#  قائمة التقارير والفلاتر
# ============================================================
REPORTS = {
    "persons":                    "👥  قائمة الأشخاص",
    "persons_with_reg":           "🔢  الأعضاء حسب رقم السجل",
    "persons_without_reg":        "❓  أشخاص بلا رقم سجل",
    "persons_without_father":     "👨  أشخاص بلا أب",
    "persons_without_mother":     "👩  أشخاص بلا أم",
    "persons_without_family":     "👪  أشخاص بلا عائلة",
    "persons_team":               "⭐  المسؤولون (الفريق)",
    "persons_by_engagement":      "🔥  الأشخاص حسب التفاعل",
    "persons_summary_region":     "📍  ملخص الأشخاص حسب المنطقة",
    "persons_summary_occupation": "💼  ملخص الأشخاص حسب المهنة",
    "families":                   "🏠  قائمة العائلات",
    "relations_missing":          "🔗  أشخاص بلا علاقات",
    "relations_father_only":      "👨  لهم أب فقط",
    "relations_mother_only":      "👩  لهم أم فقط",
    "relations_without_siblings": "👬  أشخاص بلا إخوة",
    "relations_couples_no_kids":  "💑  أزواج بلا أبناء",
    "relations_missing_parents":  "⚠️  آباء بأسماء بلا ربط",
    "events":                     "🎉  قائمة الفعاليات",
    "events_with_stats":          "📊  الفعاليات + إحصاءات الدعوات",
    "events_without_responsible": "⚠️  فعاليات بلا مسؤول",
    "events_comparison":          "📈  مقارنة الفعاليات",
    "events_summary_type":        "📊  ملخص أنواع الفعاليات",
    "events_summary_status":      "📊  ملخص حالات الفعاليات",
    "invitations":                "📨  جميع الدعوات",
    "attendance":                 "✅  تقرير الحضور التفصيلي",
    "absentees":                  "❌  المدعوون الغائبون",
    "never_invited":              "🚫  أشخاص لم يُدعَوا",
    "never_attended":             "😴  دُعوا ولم يحضروا",
    "attendance_by_person":       "🏆  الأكثر التزاماً بالحضور",
    "team_activity":              "👔  نشاط المسؤولين",
    "contributions":              "💰  جميع التبرعات",
    "stats_persons":              "📈  إحصاءات الأشخاص",
    "stats_events":               "📈  إحصاءات الفعاليات",
    "stats_relations":            "📈  إحصاءات العلاقات",
}

REPORT_FILTERS = {
    "persons":                    {"search", "gender", "marital", "education", "region", "age"},
    "persons_with_reg":           {"search", "region"},
    "persons_without_reg":        {"search", "region"},
    "persons_without_father":     {"search", "region"},
    "persons_without_mother":     {"search", "region"},
    "persons_without_family":     {"search", "region"},
    "persons_team":               {"search", "region"},
    "persons_by_engagement":      {"search", "region"},
    "persons_summary_region":     {"search", "date"},
    "persons_summary_occupation": {"search", "date"},
    "families":                   {"search", "region"},
    "relations_missing":          {"search", "region"},
    "relations_father_only":      {"search", "region"},
    "relations_mother_only":      {"search", "region"},
    "relations_without_siblings": {"search", "region"},
    "relations_couples_no_kids":  {"search"},
    "relations_missing_parents":  {"search", "region"},
    "events":                     {"search", "date", "status"},
    "events_with_stats":          {"search", "date", "status"},
    "events_without_responsible": {"search", "date", "status"},
    "events_comparison":          {"search", "date", "status"},
    "events_summary_type":        {"search", "date"},
    "events_summary_status":      {"search", "date"},
    "invitations":                {"search", "date"},
    "attendance":                 {"search", "date"},
    "absentees":                  {"search", "date"},
    "never_invited":              {"search", "region"},
    "never_attended":             {"search", "region"},
    "attendance_by_person":       {"search", "region"},
    "team_activity":              {"search"},
    "contributions":              {"search", "date"},
    "stats_persons":              set(),
    "stats_events":               set(),
    "stats_relations":            set(),
}

# ============================================================
#  النافذة
# ============================================================
class ReportsWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        apply_local_style(self, f"background-color: {COLORS['bg']};")

        self.current_key = None
        self.current_headers = []
        self.raw_data = []
        self.filtered_data = []
        self.row_converter = None
        self.is_stats_report = False

        self._build_ui()
        self._generate_report()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        self._build_toolbar(root)
        self._build_filters(root)
        self._build_info_bar(root)
        self._build_content(root)
        self._build_export_bar(root)

    def _build_toolbar(self, parent):
        bar = QHBoxLayout()
        bar.setSpacing(10)

        title = QLabel("📋  التقارير")
        apply_local_style(title, f"font-family: '{FONT_FAMILY}'; font-size: {fs(16)}px; font-weight: bold; color: {COLORS['primary']};")
        bar.addWidget(title)
        bar.addSpacing(20)

        lbl = QLabel("نوع التقرير:")
        apply_local_style(lbl, f"font-family: '{FONT_FAMILY}'; font-size: {fs(12)}px;")
        bar.addWidget(lbl)

        self.report_combo = QComboBox()
        self.report_combo.setMinimumWidth(280)
        for key, label in REPORTS.items():
            self.report_combo.addItem(label, key)
        apply_local_style(self.report_combo, input_qss())
        self.report_combo.currentIndexChanged.connect(self._on_report_changed)
        bar.addWidget(self.report_combo)

        gen_btn = QPushButton("🔄  تحديث")
        gen_btn.setCursor(Qt.PointingHandCursor)
        apply_local_style(gen_btn, btn_qss(COLORS["primary"], COLORS["primary_hover"], COLORS["primary_pressed"]))
        gen_btn.clicked.connect(self._generate_report)
        bar.addWidget(gen_btn)

        self.toggle_filters_btn = QPushButton("🔽  إخفاء الفلاتر")
        self.toggle_filters_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_filters_btn.setCheckable(True)
        self.toggle_filters_btn.setChecked(True)
        apply_local_style(self.toggle_filters_btn, btn_qss(COLORS["purple"], COLORS["purple_hover"], COLORS["purple_pressed"]))
        self.toggle_filters_btn.clicked.connect(self._toggle_filters)
        bar.addWidget(self.toggle_filters_btn)

        self.builder_btn = QPushButton("📝  منشئ التقارير")
        self.builder_btn.setCursor(Qt.PointingHandCursor)
        apply_local_style(self.builder_btn, btn_qss(COLORS["info"], "#38BDF8", "#0284C7"))
        self.builder_btn.clicked.connect(self._open_report_builder)
        if not HAS_REPORT_BUILDER:
            self.builder_btn.setEnabled(False)
            self.builder_btn.setToolTip("يتطلب وجود ui/report_builder_dialog.py")
        bar.addWidget(self.builder_btn)

        bar.addStretch()
        parent.addLayout(bar)

    def _build_filters(self, parent):
        self.filters_box = QGroupBox("🎛️  الفلاتر")
        apply_local_style(self.filters_box, f"""
            QGroupBox {{
                background: {COLORS['card']}; border: 1px solid {COLORS['border']};
                border-radius: 10px; margin-top: 14px; padding-top: 10px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
                color: {COLORS['text']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin; subcontrol-position: top right;
                padding: 0 8px; left: 12px;
            }}
        """)

        grid = QGridLayout(self.filters_box)
        grid.setContentsMargins(14, 14, 14, 14)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        # بحث عام
        grid.addWidget(QLabel("بحث عام:"), 0, 0)
        self.f_search = QLineEdit()
        self.f_search.setPlaceholderText("اسم / هاتف / رقم سجل ...")
        apply_local_style(self.f_search, input_qss())
        self.f_search.returnPressed.connect(self._apply_filters)
        grid.addWidget(self.f_search, 0, 1, 1, 2)

        # من تاريخ (باستخدام CustomDateEdit)
        grid.addWidget(QLabel("من تاريخ:"), 0, 3)
        self.f_date_from = CustomDateEdit(initial_date=QDate(1927, 1, 1))
        self.f_date_from.setToolTip("اختر تاريخ البداية")
        self.f_date_from.dateChanged.connect(self._apply_filters)
        grid.addWidget(self.f_date_from, 0, 4)

        # إلى تاريخ (باستخدام CustomDateEdit)
        grid.addWidget(QLabel("إلى تاريخ:"), 0, 5)
        self.f_date_to = CustomDateEdit(initial_date=QDate.currentDate())
        self.f_date_to.setToolTip("اختر تاريخ النهاية")
        self.f_date_to.dateChanged.connect(self._apply_filters)
        grid.addWidget(self.f_date_to, 0, 6)

        # الجنس
        grid.addWidget(QLabel("الجنس:"), 1, 0)
        self.f_gender = QComboBox()
        self.f_gender.addItem("الكل", "")
        self.f_gender.addItem("ذكر", "male")
        self.f_gender.addItem("أنثى", "female")
        apply_local_style(self.f_gender, input_qss())
        grid.addWidget(self.f_gender, 1, 1)

        # الحالة الاجتماعية
        grid.addWidget(QLabel("الحالة الاجتماعية:"), 1, 2)
        self.f_marital = QComboBox()
        self.f_marital.addItem("الكل", "")
        for label, val in [("أعزب", "single"), ("متزوج", "married"), ("مطلق", "divorced"), ("أرمل", "widowed")]:
            self.f_marital.addItem(label, val)
        apply_local_style(self.f_marital, input_qss())
        grid.addWidget(self.f_marital, 1, 3)

        # التعليم
        grid.addWidget(QLabel("التعليم:"), 1, 4)
        self.f_education = QComboBox()
        self.f_education.addItem("الكل", "")
        for label, val in [("طالب", "student"), ("موظف", "employee"), ("جامعي", "university"), ("خريج", "graduate"), ("غير متعلم", "illiterate")]:
            self.f_education.addItem(label, val)
        apply_local_style(self.f_education, input_qss())
        grid.addWidget(self.f_education, 1, 5)

        # المنطقة
        grid.addWidget(QLabel("المنطقة:"), 1, 6)
        self.f_region = QLineEdit()
        self.f_region.setPlaceholderText("اكتب المنطقة...")
        apply_local_style(self.f_region, input_qss())
        grid.addWidget(self.f_region, 1, 7)

        # العمر
        grid.addWidget(QLabel("من عمر:"), 2, 0)
        self.f_age_min = QLineEdit()
        self.f_age_min.setPlaceholderText("0")
        apply_local_style(self.f_age_min, input_qss())
        grid.addWidget(self.f_age_min, 2, 1)

        grid.addWidget(QLabel("إلى عمر:"), 2, 2)
        self.f_age_max = QLineEdit()
        self.f_age_max.setPlaceholderText("120")
        apply_local_style(self.f_age_max, input_qss())
        grid.addWidget(self.f_age_max, 2, 3)

        # حالة الفعالية
        grid.addWidget(QLabel("حالة الفعالية:"), 2, 4)
        self.f_status = QComboBox()
        self.f_status.addItem("الكل", "")
        for label, val in [("مخططة", "planned"), ("جارية", "ongoing"), ("منتهية", "done"), ("ملغاة", "cancelled")]:
            self.f_status.addItem(label, val)
        apply_local_style(self.f_status, input_qss())
        grid.addWidget(self.f_status, 2, 5)

        # أزرار الفلاتر
        btn_box = QHBoxLayout()
        apply_btn = QPushButton("🔍  تطبيق")
        apply_btn.setCursor(Qt.PointingHandCursor)
        apply_local_style(apply_btn, btn_qss(COLORS["success"], COLORS["success_hover"], COLORS["success_pressed"], pad="7px 14px"))
        apply_btn.clicked.connect(self._apply_filters)
        btn_box.addWidget(apply_btn)

        clear_btn = QPushButton("🗑️  مسح")
        clear_btn.setCursor(Qt.PointingHandCursor)
        apply_local_style(clear_btn, btn_qss(COLORS["danger"], COLORS["danger_hover"], COLORS["danger_pressed"], pad="7px 14px"))
        clear_btn.clicked.connect(self._clear_filters)
        btn_box.addWidget(clear_btn)

        btn_widget = QWidget()
        btn_widget.setLayout(btn_box)
        grid.addWidget(btn_widget, 2, 6, 1, 2)

        parent.addWidget(self.filters_box)

    def _build_info_bar(self, parent):
        self.info_lbl = QLabel("")
        apply_local_style(self.info_lbl, f"""
            background: {COLORS['primary']}; color: white;
            padding: 10px 15px; border-radius: 8px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
        """)
        parent.addWidget(self.info_lbl)

    def _build_content(self, parent):
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        apply_local_style(self.scroll, "QScrollArea { border: none; background: transparent; }")

        self.container = QWidget()
        apply_local_style(self.container, f"background: {COLORS['bg']};")
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(8)

        self.scroll.setWidget(self.container)
        parent.addWidget(self.scroll, 1)

    def _build_export_bar(self, parent):
        bar = QHBoxLayout()
        bar.setSpacing(8)

        lbl = QLabel("📤  تصدير:")
        apply_local_style(lbl, f"font-family: '{FONT_FAMILY}'; font-size: {fs(12)}px; font-weight: bold; color: {COLORS['text']};")
        bar.addWidget(lbl)

        btn_specs = [
            ("💾  Excel", COLORS["success"],  self._export_excel),
            ("📄  PDF",   COLORS["danger"],   self._export_pdf),
            ("📋  CSV",   COLORS["primary"],  self._export_csv),
            ("🖨️  طباعة", COLORS["warning"],  self._print_report),
            ("📎  نسخ",   COLORS["purple"],   self._copy_to_clipboard),
        ]
        for text, color, handler in btn_specs:
            btn = QPushButton(text)
            btn.setCursor(Qt.PointingHandCursor)
            apply_local_style(btn, btn_qss(color, self._lighten(color), self._darken(color), pad="8px 14px"))
            btn.clicked.connect(handler)
            bar.addWidget(btn)

        bar.addStretch()
        parent.addLayout(bar)

    @staticmethod
    def _lighten(hex_color):
        return {
            COLORS["success"]: COLORS["success_hover"],
            COLORS["danger"]:  COLORS["danger_hover"],
            COLORS["primary"]: COLORS["primary_hover"],
            COLORS["warning"]: COLORS["warning_hover"],
            COLORS["purple"]:  COLORS["purple_hover"],
            COLORS["info"]:    "#38BDF8",
        }.get(hex_color, hex_color)

    @staticmethod
    def _darken(hex_color):
        return {
            COLORS["success"]: COLORS["success_pressed"],
            COLORS["danger"]:  COLORS["danger_pressed"],
            COLORS["primary"]: COLORS["primary_pressed"],
            COLORS["warning"]: COLORS["warning_pressed"],
            COLORS["purple"]:  COLORS["purple_pressed"],
            COLORS["info"]:    "#0284C7",
        }.get(hex_color, hex_color)

    def _open_report_builder(self):
        if not HAS_REPORT_BUILDER:
            QMessageBox.warning(self, "ميزة غير متاحة", "لم يتم العثور على ملف ui/report_builder_dialog.py")
            return
        try:
            dlg = ReportBuilderDialog(parent=self)
            dlg.exec_()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل فتح منشئ التقارير:\n{e}")

    def _toggle_filters(self):
        visible = self.toggle_filters_btn.isChecked()
        self.filters_box.setVisible(visible)
        self.toggle_filters_btn.setText("🔽  إخفاء الفلاتر" if visible else "🔼  إظهار الفلاتر")

    def _update_filters_visibility(self, key):
        supported = REPORT_FILTERS.get(key, set())
        show_any = bool(supported)

        self.f_search.setEnabled("search" in supported)
        
        # حقل التاريخ يبقى متاحاً في كل التقارير حتى تعمل نافذة التقويم المنبثقة
        self.f_date_from.setEnabled(True)
        self.f_date_to.setEnabled(True)
        self.f_date_from.setToolTip("اختر تاريخ البداية")
        self.f_date_to.setToolTip("اختر تاريخ النهاية")

        self.f_gender.setEnabled("gender" in supported)
        self.f_marital.setEnabled("marital" in supported)
        self.f_education.setEnabled("education" in supported)
        self.f_region.setEnabled("region" in supported)
        self.f_age_min.setEnabled("age" in supported)
        self.f_age_max.setEnabled("age" in supported)
        self.f_status.setEnabled("status" in supported)

        self.filters_box.setVisible(show_any)

    def _on_report_changed(self):
        self._generate_report()

    def _generate_report(self):
        self._clear_container()
        self.current_key = self.report_combo.currentData()
        self._update_filters_visibility(self.current_key)

        self.raw_data = []
        self.filtered_data = []
        self.current_headers = []
        self.row_converter = None
        self.is_stats_report = False

        try:
            method = self._report_dispatch().get(self.current_key)
            if method is None:
                self._show_message("لا يوجد تقرير بهذا النوع.")
                return
            method()
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._show_message(f"⚠️ حدث خطأ أثناء توليد التقرير:\n{e}")
            return

        if not self.is_stats_report:
            self._apply_filters()

    def _report_dispatch(self):
        return {
            "persons":                    self._report_persons,
            "persons_with_reg":           self._report_persons_with_reg,
            "persons_without_reg":        self._report_persons_without_reg,
            "persons_without_father":     self._report_persons_without_father,
            "persons_without_mother":     self._report_persons_without_mother,
            "persons_without_family":     self._report_persons_without_family,
            "persons_team":               self._report_team,
            "persons_by_engagement":      self._report_persons_by_engagement,
            "persons_summary_region":     self._report_summary_region,
            "persons_summary_occupation": self._report_summary_occupation,
            "families":                   self._report_families,
            "relations_missing":          self._report_relations_missing,
            "relations_father_only":      self._report_relations_father_only,
            "relations_mother_only":      self._report_relations_mother_only,
            "relations_without_siblings": self._report_relations_without_siblings,
            "relations_couples_no_kids":  self._report_couples_no_kids,
            "relations_missing_parents":  self._report_relations_missing_parents,
            "events":                     self._report_events,
            "events_with_stats":          self._report_events_with_stats,
            "events_without_responsible": self._report_events_without_responsible,
            "events_comparison":          self._report_events_comparison,
            "events_summary_type":        self._report_events_summary_type,
            "events_summary_status":      self._report_events_summary_status,
            "invitations":                self._report_invitations,
            "attendance":                 self._report_attendance,
            "absentees":                  self._report_absentees,
            "never_invited":              self._report_never_invited,
            "never_attended":             self._report_never_attended,
            "attendance_by_person":       self._report_attendance_by_person,
            "team_activity":              self._report_team_activity,
            "contributions":              self._report_contributions,
            "stats_persons":              self._report_stats_persons,
            "stats_events":               self._report_stats_events,
            "stats_relations":            self._report_stats_relations,
        }

    def _get_filter_values(self):
        date_from = self.f_date_from.get_date_string() if self.f_date_from.isEnabled() else ""
        date_to = self.f_date_to.get_date_string() if self.f_date_to.isEnabled() else ""
        
        return {
            "search": self.f_search.text().strip().lower(),
            "date_from": date_from,
            "date_to": date_to,
            "gender": self.f_gender.currentData() if self.f_gender.isEnabled() else "",
            "marital": self.f_marital.currentData() if self.f_marital.isEnabled() else "",
            "education": self.f_education.currentData() if self.f_education.isEnabled() else "",
            "region": self.f_region.text().strip() if self.f_region.isEnabled() else "",
            "age_min": self.f_age_min.text().strip() if self.f_age_min.isEnabled() else "",
            "age_max": self.f_age_max.text().strip() if self.f_age_max.isEnabled() else "",
            "status": self.f_status.currentData() if self.f_status.isEnabled() else "",
        }

    def _apply_filters(self):
        if self.is_stats_report:
            return
        f = self._get_filter_values()
        supported = REPORT_FILTERS.get(self.current_key, set())

        result = []
        for item in self.raw_data:
            if "search" in supported and f["search"]:
                hay = " ".join(str(item.get(k, "") or "") for k in (
                    "full_name", "first_name", "father_name", "family_name",
                    "mother_name", "registration_number", "phone", "alt_phone",
                    "title", "location", "person_name", "event_title",
                    "name", "origin_region", "region", "occupation",
                    "event_type", "status", "label",
                )).lower()
                if f["search"] not in hay:
                    continue

            if "gender" in supported and f["gender"]:
                if item.get("gender") != f["gender"]: continue
            if "marital" in supported and f["marital"]:
                if item.get("marital_status") != f["marital"]: continue
            if "education" in supported and f["education"]:
                if item.get("education_status") != f["education"]: continue
            if "region" in supported and f["region"]:
                region = str(item.get("region") or item.get("origin_region") or "").lower()
                if f["region"].lower() not in region: continue

            if "age" in supported and (f["age_min"] or f["age_max"]):
                age = item.get("_age")
                if age is None: continue
                try:
                    if f["age_min"] and age < int(f["age_min"]): continue
                    if f["age_max"] and age > int(f["age_max"]): continue
                except ValueError: pass

            if "status" in supported and f["status"]:
                if item.get("status") != f["status"]: continue

            if "date" in supported:
                raw_date = (
                    item.get("event_date") or item.get("birth_date") or item.get("contribution_date") or ""
                )
                if raw_date:
                    if f["date_from"] and str(raw_date) < f["date_from"]: continue
                    if f["date_to"] and str(raw_date) > f["date_to"]: continue

            result.append(item)

        self.filtered_data = result
        self._render_table()

    def _clear_filters(self):
        self.f_search.clear()
        # منع تحديث مزدوج أثناء إعادة ضبط التاريخ (الإشارة تُطلق من set_date)
        self.f_date_from.blockSignals(True)
        self.f_date_to.blockSignals(True)
        self.f_date_from.set_date(QDate(1927, 1, 1))
        self.f_date_to.set_date(QDate.currentDate())
        self.f_date_from.blockSignals(False)
        self.f_date_to.blockSignals(False)
        self.f_gender.setCurrentIndex(0)
        self.f_marital.setCurrentIndex(0)
        self.f_education.setCurrentIndex(0)
        self.f_region.clear()
        self.f_age_min.clear()
        self.f_age_max.clear()
        self.f_status.setCurrentIndex(0)
        self._apply_filters()

    def _clear_container(self):
        while self.container_layout.count():
            item = self.container_layout.takeAt(0)
            w = item.widget()
            if w: w.deleteLater()

    def _show_message(self, text, color=None):
        color = color or COLORS["warning"]
        lbl = QLabel(text)
        lbl.setAlignment(Qt.AlignCenter)
        apply_local_style(lbl, f"""
            background: {COLORS['card']}; color: {color};
            padding: 40px; border-radius: 10px;
            border: 1px dashed {COLORS['border']};
            font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px;
        """)
        self.container_layout.addWidget(lbl)
        self.container_layout.addStretch()
        self.info_lbl.setText(text)

    def _render_table(self):
        self._clear_container()

        if not self.filtered_data:
            self._show_message("لا توجد بيانات مطابقة للفلاتر الحالية.")
            return

        table = QTableWidget()
        table.setColumnCount(len(self.current_headers))
        table.setHorizontalHeaderLabels(self.current_headers)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)
        apply_local_style(table, table_qss())
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        pager = PaginationBar(page_size=DEFAULT_REPORT_PAGE_SIZE)

        def render():
            table.setRowCount(0)
            self._counter["i"] = 0
            page_rows = pager.page_slice(self.filtered_data)
            for item in page_rows:
                try:
                    row = self.row_converter(item) if self.row_converter else item
                except Exception:
                    row = ["—"] * len(self.current_headers)
                r = table.rowCount()
                table.insertRow(r)
                for c, val in enumerate(row):
                    it = QTableWidgetItem(str(val))
                    it.setTextAlignment(Qt.AlignCenter)
                    table.setItem(r, c, it)
            table.resizeRowsToContents()

        def on_page_changed(_): render()
        def on_page_size_changed(_):
            pager.reset(len(self.filtered_data))
            render()

        pager.page_changed.connect(on_page_changed)
        pager.page_size_changed.connect(on_page_size_changed)
        pager.reset(len(self.filtered_data))
        render()

        self.container_layout.addWidget(table, 1)
        self.container_layout.addWidget(pager)

        self._update_info_bar(
            total=len(self.raw_data),
            filtered=len(self.filtered_data),
            visible=min(pager.page_size(), len(self.filtered_data)),
        )

    def _update_info_bar(self, total, filtered, visible):
        self.info_lbl.setText(f"📊  إجمالي: {total}   •   مرئي: {visible}   •   مُصفّى: {filtered}")

    # ========================================================
    #  تقارير الأشخاص
    # ========================================================
    def _report_persons(self):
        persons = person_service.list_all()
        for p in persons: p["_age"] = person_service.age_of(p["id"])
        self.current_headers = ["#", "الاسم", "الأب", "الأم", "رقم السجل", "الجنس", "الميلاد", "العمر", "الهاتف", "المنطقة", "المهنة", "التعليم"]
        gender_ar = {"male": "ذكر", "female": "أنثى"}
        def conv(p):
            return [p["id"], p.get("full_name") or "—", p.get("father_name") or "—", p.get("mother_name") or "—", p.get("registration_number") or "—", gender_ar.get(p.get("gender"), "—"), p.get("birth_date") or "—", p.get("_age") if p.get("_age") is not None else "—", p.get("phone") or "—", p.get("region") or "—", p.get("occupation") or "—", p.get("education_status") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_persons_with_reg(self):
        try: persons = person_service.get_persons_by_registration("")
        except Exception: persons = [p for p in person_service.list_all() if (p.get("registration_number") or "").strip()]
        self.current_headers = ["#", "رقم السجل", "الاسم", "الأب", "العائلة", "المنطقة", "الهاتف"]
        def conv(p):
            return [p["id"], p.get("registration_number") or "—", p.get("full_name") or "—", p.get("father_name") or "—", p.get("family_name") or "—", p.get("region") or "—", p.get("phone") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_persons_without_reg(self):
        try: persons = person_service.get_persons_without_registration()
        except Exception: persons = [p for p in person_service.list_all() if not (p.get("registration_number") or "").strip()]
        self.current_headers = ["#", "الاسم", "الأب", "العائلة", "المنطقة", "الهاتف"]
        def conv(p):
            return [p["id"], p.get("full_name") or "—", p.get("father_name") or "—", p.get("family_name") or "—", p.get("region") or "—", p.get("phone") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_persons_without_father(self):
        try: persons = person_service.get_persons_without_father()
        except Exception: persons = [p for p in person_service.list_all() if not (p.get("father_name") or "").strip() and not p.get("father_id")]
        self.current_headers = ["#", "الاسم", "الأم", "المنطقة", "رقم السجل"]
        def conv(p):
            return [p["id"], p.get("full_name") or "—", p.get("mother_name") or "—", p.get("region") or "—", p.get("registration_number") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_persons_without_mother(self):
        try: persons = person_service.get_persons_without_mother()
        except Exception: persons = [p for p in person_service.list_all() if not (p.get("mother_name") or "").strip() and not p.get("mother_id")]
        self.current_headers = ["#", "الاسم", "الأب", "المنطقة", "رقم السجل"]
        def conv(p):
            return [p["id"], p.get("full_name") or "—", p.get("father_name") or "—", p.get("region") or "—", p.get("registration_number") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_persons_without_family(self):
        try: persons = person_service.get_persons_without_family()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الهاتف", "المنطقة", "رقم السجل"]
        def conv(p):
            return [p["id"], p.get("full_name") or "—", p.get("phone") or "—", p.get("region") or "—", p.get("registration_number") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_team(self):
        persons = [p for p in person_service.list_all_with_team_marker() if p.get("_is_team")]
        self.current_headers = ["#", "الاسم", "الهاتف", "المنطقة", "المسؤوليات"]
        def conv(p):
            try:
                roles = person_service.get_roles(p["id"])
                roles_str = ", ".join(r.get("role_name", "") for r in roles) or "—"
            except Exception: roles_str = "—"
            return [p["id"], p.get("full_name") or "—", p.get("phone") or "—", p.get("region") or "—", roles_str]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_persons_by_engagement(self):
        try: persons = person_service.get_persons_by_engagement("any")
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        order = {"high": 0, "important": 1, "medium": 2, "low": 3}
        persons = sorted(persons, key=lambda p: (order.get(p.get("events_engagement"), 9), p.get("full_name") or ""))
        self.current_headers = ["#", "الاسم", "التفاعل", "الهاتف", "المنطقة", "الاستجابة", "المشاركة"]
        def conv(p):
            return [p["id"], p.get("full_name") or "—", p.get("events_engagement") or "—", p.get("phone") or "—", p.get("region") or "—", p.get("invitation_response") or "—", p.get("activities_participation") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_summary_region(self):
        try: rows = person_service.get_persons_summary_by_region()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        data = [{"region": r.get("region") or "—", "count": r.get("count") or 0} for r in rows]
        self.current_headers = ["#", "المنطقة", "عدد الأشخاص"]
        def conv(r): return [self._idx(), r["region"], r["count"]]
        self.raw_data = data
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_summary_occupation(self):
        try: rows = person_service.get_persons_summary_by_occupation()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        data = [{"occupation": r.get("occupation") or "—", "count": r.get("count") or 0} for r in rows]
        self.current_headers = ["#", "المهنة", "عدد الأشخاص"]
        def conv(r): return [self._idx(), r["occupation"], r["count"]]
        self.raw_data = data
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_families(self):
        try: families = family_service.list_all()
        except Exception as e: return self._show_message(f"تعذّر جلب العائلات: {e}")
        self.current_headers = ["#", "الاسم", "المنطقة", "عدد الأعضاء", "رب العائلة"]
        def conv(f):
            try:
                head = family_service.get_head(f["id"])
                head_name = head["full_name"] if head else "—"
            except Exception: head_name = "—"
            try: cnt = family_service.count_members(f["id"])
            except Exception: cnt = "—"
            return [f.get("id"), f.get("name") or "—", f.get("origin_region") or "—", cnt, head_name]
        self.raw_data = families
        self.row_converter = conv
        self._apply_filters()

    def _report_events(self):
        events = event_service.list_all()
        self._fill_events(events, with_stats=False)

    def _report_events_with_stats(self):
        events = event_service.list_all()
        self._fill_events(events, with_stats=True)

    def _fill_events(self, events, with_stats):
        type_ar = dict(event_service.EVENT_TYPES)
        status_ar = dict(event_service.STATUSES)
        if with_stats:
            self.current_headers = ["#", "العنوان", "النوع", "التاريخ", "المكان", "الحالة", "المدعوون", "استجابوا", "حضروا", "نسبة الحضور %"]
        else:
            self.current_headers = ["#", "العنوان", "النوع", "التاريخ", "المكان", "الحالة"]
        def conv(e):
            base = [e["id"], e.get("title") or "—", type_ar.get(e.get("event_type"), e.get("event_type") or "—"), e.get("event_date") or "—", e.get("location") or "—", status_ar.get(e.get("status"), e.get("status") or "—")]
            if with_stats:
                try: s = invitation_service.statistics(event_id=e["id"])
                except Exception: s = {"total": 0, "responded": 0, "attended": 0, "attendance_rate": 0}
                base += [s.get("total", 0), s.get("responded", 0), s.get("attended", 0), s.get("attendance_rate", 0)]
            return base
        self.raw_data = events
        self.row_converter = conv
        self._apply_filters()

    def _report_events_without_responsible(self):
        try: events = event_service.get_events_without_responsible()
        except Exception: events = [e for e in event_service.list_all() if not e.get("responsible_person_id")]
        type_ar = dict(event_service.EVENT_TYPES)
        status_ar = dict(event_service.STATUSES)
        self.current_headers = ["#", "العنوان", "النوع", "التاريخ", "الحالة", "المكان"]
        def conv(e):
            return [e["id"], e.get("title") or "—", type_ar.get(e.get("event_type"), e.get("event_type") or "—"), e.get("event_date") or "—", status_ar.get(e.get("status"), e.get("status") or "—"), e.get("location") or "—"]
        self.raw_data = events
        self.row_converter = conv
        self._apply_filters()

    def _report_events_comparison(self):
        try: rows = invitation_service.get_all_events_summary()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        status_ar = dict(event_service.STATUSES)
        for r in rows: r["_status_ar"] = status_ar.get(r.get("status"), r.get("status") or "—")
        self.current_headers = ["#", "الفعالية", "التاريخ", "الحالة", "المدعوون", "استجابوا", "حضروا", "نسبة الاستجابة %", "نسبة الحضور %"]
        def conv(r):
            return [self._idx(), r.get("event_title") or "—", r.get("event_date") or "—", r.get("_status_ar") or "—", r.get("invited", 0), r.get("responded", 0), r.get("attended", 0), r.get("response_rate", 0), r.get("attendance_rate", 0)]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_events_summary_type(self):
        try: rows = event_service.get_events_summary_by_type()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "النوع", "عدد الفعاليات"]
        def conv(r): return [self._idx(), r.get("label") or r.get("event_type") or "—", r.get("count") or 0]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_events_summary_status(self):
        try: rows = event_service.get_events_summary_by_status()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الحالة", "عدد الفعاليات"]
        def conv(r): return [self._idx(), r.get("label") or r.get("status") or "—", r.get("count") or 0]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_relations_missing(self):
        try: persons = relationship_service.get_persons_without_relations()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الهاتف", "المنطقة", "رقم السجل"]
        def conv(p): return [p["id"], p.get("full_name") or "—", p.get("phone") or "—", p.get("region") or "—", p.get("registration_number") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_relations_father_only(self):
        try: persons = relationship_service.get_persons_with_father_only()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الأب", "المنطقة", "رقم السجل"]
        def conv(p): return [p["id"], p.get("full_name") or "—", p.get("father_name") or "—", p.get("region") or "—", p.get("registration_number") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_relations_mother_only(self):
        try: persons = relationship_service.get_persons_with_mother_only()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الأم", "المنطقة", "رقم السجل"]
        def conv(p): return [p["id"], p.get("full_name") or "—", p.get("mother_name") or "—", p.get("region") or "—", p.get("registration_number") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_relations_without_siblings(self):
        try: persons = relationship_service.get_persons_without_siblings()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الأب", "الأم", "الهاتف", "المنطقة"]
        def conv(p): return [p["id"], p.get("full_name") or "—", p.get("father_name") or "—", p.get("mother_name") or "—", p.get("phone") or "—", p.get("region") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_couples_no_kids(self):
        try: rows = relationship_service.get_couples_without_children()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الزوج/الزوجة (1)", "هاتف (1)", "الزوج/الزوجة (2)", "هاتف (2)"]
        def conv(r): return [self._idx(), r["person_name"], r["person_phone"], r["spouse_name"], r["spouse_phone"]]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_relations_missing_parents(self):
        try: persons = relationship_service.get_persons_with_missing_parents()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "اسم الأب", "اسم الأم", "ربط الأب", "ربط الأم", "المنطقة"]
        def conv(p):
            return [p["id"], p.get("full_name") or "—", p.get("father_name") or "—", p.get("mother_name") or "—", "✓" if p.get("father_id") else "✗", "✓" if p.get("mother_id") else "✗", p.get("region") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_invitations(self):
        rows = []
        for e in event_service.list_all():
            try: invs = invitation_service.get_by_event(e["id"])
            except Exception: continue
            for inv in invs:
                rows.append({"id": inv.get("id"), "event_title": e.get("title") or "—", "event_date": e.get("event_date") or "—", "person_name": inv.get("person_name") or "—", "phone": inv.get("person_phone") or "—", "invited": inv.get("invited"), "responded": inv.get("responded"), "attended": inv.get("attended"), "priority": inv.get("priority") or "—"})
        self.current_headers = ["#", "الفعالية", "التاريخ", "الاسم", "الهاتف", "دُعي", "استجاب", "حضر", "الأولوية"]
        def conv(r):
            return [r["id"], r["event_title"], r["event_date"], r["person_name"], r["phone"], "✓" if r["invited"] else "—", "✓" if r["responded"] else "—", "✓" if r["attended"] else "—", r["priority"]]
        self.raw_data = rows
        self.row_converter = conv
        self._apply_filters()

    def _report_attendance(self):
        rows = []
        for e in event_service.list_all():
            try: invs = invitation_service.get_by_event(e["id"])
            except Exception: continue
            for inv in invs:
                rows.append({"event_title": e.get("title") or "—", "event_date": e.get("event_date") or "—", "person_name": inv.get("person_name") or "—", "phone": inv.get("person_phone") or "—", "invited": inv.get("invited"), "responded": inv.get("responded"), "attended": inv.get("attended"), "priority": inv.get("priority") or "—", "notes": inv.get("notes") or "—"})
        self.current_headers = ["#", "الفعالية", "التاريخ", "الاسم", "الهاتف", "دُعي", "استجاب", "حضر", "الأولوية", "ملاحظات"]
        def conv(r):
            return [self._idx(), r["event_title"], r["event_date"], r["person_name"], r["phone"], "✓" if r["invited"] else "—", "✓" if r["responded"] else "—", "✓" if r["attended"] else "—", r["priority"], r["notes"]]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_absentees(self):
        rows = []
        for e in event_service.list_all():
            try: invs = invitation_service.get_by_event(e["id"])
            except Exception: continue
            for inv in invs:
                if inv.get("invited") and not inv.get("attended"):
                    rows.append({"event_title": e.get("title") or "—", "event_date": e.get("event_date") or "—", "person_name": inv.get("person_name") or "—", "phone": inv.get("person_phone") or "—", "responded": inv.get("responded")})
        self.current_headers = ["#", "الفعالية", "التاريخ", "الاسم", "الهاتف", "استجاب"]
        def conv(r):
            return [self._idx(), r["event_title"], r["event_date"], r["person_name"], r["phone"], "✓" if r["responded"] else "—"]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_never_invited(self):
        try: persons = invitation_service.get_never_invited_persons()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الهاتف", "المنطقة", "رقم السجل"]
        def conv(p): return [p["id"], p.get("full_name") or "—", p.get("phone") or "—", p.get("region") or "—", p.get("registration_number") or "—"]
        self.raw_data = persons
        self.row_converter = conv
        self._apply_filters()

    def _report_never_attended(self):
        try: rows = invitation_service.get_never_attended_persons()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الهاتف", "المنطقة", "عدد الدعوات", "عدد الحضور"]
        def conv(r): return [self._idx(), r.get("full_name") or "—", r.get("phone") or "—", r.get("region") or "—", r.get("invitations_count", 0), r.get("attended_count", 0)]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_attendance_by_person(self):
        try: rows = invitation_service.get_attendance_by_person()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        self.current_headers = ["#", "الاسم", "الهاتف", "المنطقة", "عدد الدعوات", "استجابوا", "حضروا", "نسبة الالتزام %"]
        def conv(r): return [self._idx(), r.get("full_name") or "—", r.get("phone") or "—", r.get("region") or "—", r.get("invitations_count", 0), r.get("responded_count", 0), r.get("attended_count", 0), r.get("attendance_rate", 0)]
        self.raw_data = rows
        self.row_converter = self._with_index(conv)
        self._apply_filters()

    def _report_team_activity(self):
        try: ids = person_service.get_team_member_ids()
        except Exception as e: return self._show_message(f"تعذّر جلب البيانات: {e}")
        rows = []
        for pid in ids:
            person = person_service.get(pid)
            if not person: continue
            try: events_led = len(event_service.list_by_responsible(pid))
            except Exception: events_led = 0
            try:
                roles = person_service.get_roles(pid)
                roles_count = len(roles)
                roles_names = ", ".join(r.get("role_name", "") for r in roles) or "—"
            except Exception:
                roles_count = 0
                roles_names = "—"
            rows.append({"id": pid, "full_name": person.get("full_name") or "—", "phone": person.get("phone") or "—", "region": person.get("region") or "—", "events_led": events_led, "roles_count": roles_count, "roles_names": roles_names, "total_activity": events_led + roles_count})
        rows.sort(key=lambda r: -r["total_activity"])
        self.current_headers = ["#", "الاسم", "الهاتف", "المنطقة", "فعاليات مسؤول عنها", "عدد الأدوار", "الأدوار", "إجمالي النشاط"]
        def conv(r):
            return [r["id"], r["full_name"], r["phone"], r["region"], r["events_led"], r["roles_count"], r["roles_names"], r["total_activity"]]
        self.raw_data = rows
        self.row_converter = conv
        self._apply_filters()

    def _report_contributions(self):
        try: contribs = contribution_service.list_all()
        except Exception as e: return self._show_message(f"تعذّر جلب التبرعات: {e}")
        self.current_headers = ["#", "الشخص", "الفعالية", "النوع", "المبلغ", "العملة", "التاريخ", "ملاحظات"]
        def conv(c):
            return [c.get("id"), c.get("person_name") or "—", c.get("event_title") or "—", c.get("contribution_type") or "—", c.get("amount") if c.get("amount") is not None else "—", c.get("currency") or "—", c.get("contribution_date") or "—", c.get("notes") or "—"]
        self.raw_data = contribs
        self.row_converter = conv
        self._apply_filters()

    def _report_stats_persons(self):
        self.is_stats_report = True
        try:
            s = person_service.statistics()
            data = {"إجمالي الأشخاص": s["total_persons"], "ذكور": s["males"], "إناث": s["females"], "أعضاء الفريق (مسؤولون)": s.get("team_members", 0), "أشخاص لديهم رقم سجل": s.get("persons_with_registration", 0), "أشخاص بلا رقم سجل": s.get("persons_without_registration", 0), "أشخاص لديهم اسم أم": s.get("persons_with_mother_name", 0), "أطفال (<18)": s["by_age_group"]["children"], "شباب (18-25)": s["by_age_group"]["youth"], "بالغون (26-40)": s["by_age_group"]["adults"], "متوسط (41-60)": s["by_age_group"]["middle"], "كبار السن (>60)": s["by_age_group"]["seniors"]}
            self._render_stats_cards(data, COLORS["primary"])
            self.current_headers = ["البند", "القيمة"]
            self.raw_data = [{"البند": k, "القيمة": v} for k, v in data.items()]
            self.row_converter = lambda r: [r["البند"], r["القيمة"]]
            self.info_lbl.setText("📈  إحصاءات الأشخاص")
        except Exception as e: self._show_message(f"⚠️ خطأ في الإحصاءات: {e}")

    def _report_stats_events(self):
        self.is_stats_report = True
        try:
            s = event_service.statistics()
            inv = invitation_service.statistics()
            data = {"إجمالي الفعاليات": s["total_events"], "فعاليات قادمة": s["upcoming"], "فعاليات منتهية": s["past"], "فعاليات لها مسؤول": s.get("with_responsible", 0), "إجمالي الدعوات": inv["total"], "استجابوا": inv["responded"], "حضروا": inv["attended"], "نسبة الاستجابة %": inv["response_rate"], "نسبة الحضور %": inv["attendance_rate"]}
            self._render_stats_cards(data, COLORS["success"])
            self.current_headers = ["البند", "القيمة"]
            self.raw_data = [{"البند": k, "القيمة": v} for k, v in data.items()]
            self.row_converter = lambda r: [r["البند"], r["القيمة"]]
            self.info_lbl.setText("📈  إحصاءات الفعاليات")
        except Exception as e: self._show_message(f"⚠️ خطأ في الإحصاءات: {e}")

    def _report_stats_relations(self):
        self.is_stats_report = True
        try:
            r = relationship_service.statistics()
            data = {"علاقات الوالدين": r["total_parent_relations"], "علاقات الزواج": r["total_spouse_relations"], "علاقات الأخوة": r["total_sibling_relations"], "أشخاص لديهم أبناء": r["persons_with_children"], "أشخاص لديهم زوج/زوجة": r["persons_with_spouse"], "علاقات غير مؤكدة": r["unconfirmed_relations"]}
            self._render_stats_cards(data, COLORS["purple"])
            self.current_headers = ["البند", "القيمة"]
            self.raw_data = [{"البند": k, "القيمة": v} for k, v in data.items()]
            self.row_converter = lambda r: [r["البند"], r["القيمة"]]
            self.info_lbl.setText("📈  إحصاءات العلاقات")
        except Exception as e: self._show_message(f"⚠️ خطأ في الإحصاءات: {e}")

    def _render_stats_cards(self, data, color):
        frame = QWidget()
        layout = QVBoxLayout(frame)
        layout.setSpacing(8)
        for k, v in data.items():
            card = QFrame()
            apply_local_style(card, f"QFrame {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 10px; }}")
            row = QHBoxLayout(card)
            row.setContentsMargins(15, 10, 15, 10)
            lbl = QLabel(str(k))
            apply_local_style(lbl, f"font-family: '{FONT_FAMILY}'; font-size: {fs(12)}px; color: {COLORS['text']};")
            row.addWidget(lbl, 1)
            val = QLabel(str(v))
            apply_local_style(val, f"font-family: '{FONT_FAMILY}'; font-size: {fs(14)}px; font-weight: bold; color: {color};")
            row.addWidget(val)
            layout.addWidget(card)
        layout.addStretch()
        self.container_layout.addWidget(frame)

    _counter = {"i": 0}
    def _idx(self):
        self._counter["i"] += 1
        return self._counter["i"]
    def _with_index(self, conv):
        def wrapper(row):
            self._counter["i"] += 1
            return [self._counter["i"]] + conv(row)[1:]
        return wrapper

    # ========================================================
    #  دوال التصدير
    # ========================================================
    def _get_export_rows(self):
        if self.is_stats_report:
            headers = self.current_headers
            rows = [self.row_converter(r) for r in self.raw_data]
            return headers, rows
        if not self.filtered_data: return [], []
        headers = self.current_headers
        rows = []
        self._counter["i"] = 0
        for item in self.filtered_data:
            try: row = self.row_converter(item) if self.row_converter else item
            except Exception: row = ["—"] * len(headers)
            rows.append(row)
        return headers, rows

    def _check_exportable(self):
        h, r = self._get_export_rows()
        if not r:
            QMessageBox.warning(self, "تنبيه", "لا توجد بيانات للتصدير.")
            return False
        return True

    def _export_csv(self):
        if not self._check_exportable(): return
        headers, rows = self._get_export_rows()
        default = f"report_{self.current_key}_{datetime.now():%Y%m%d_%H%M}.csv"
        path, _ = QFileDialog.getSaveFileName(self, "حفظ CSV", default, "CSV Files (*.csv)")
        if not path: return
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(headers)
                w.writerows(rows)
            QMessageBox.information(self, "تم", f"تم الحفظ:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التصدير:\n{e}")

    def _export_excel(self):
        if not HAS_OPENPYXL:
            QMessageBox.warning(self, "مكتبة مفقودة", "مكتبة openpyxl غير مثبّتة.\n\npip install openpyxl")
            return
        if not self._check_exportable(): return
        headers, rows = self._get_export_rows()
        default = f"report_{self.current_key}_{datetime.now():%Y%m%d_%H%M}.xlsx"
        path, _ = QFileDialog.getSaveFileName(self, "حفظ Excel", default, "Excel Files (*.xlsx)")
        if not path: return
        try:
            wb = Workbook()
            ws = wb.active
            ws.title = "التقرير"
            ws.sheet_view.rightToLeft = True
            header_font = XLFont(bold=True, color="FFFFFF", name="Segoe UI", size=12)
            header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
            header_align = XLAlign(horizontal="center", vertical="center", wrap_text=True)
            for c, h in enumerate(headers, 1):
                cell = ws.cell(row=1, column=c, value=h)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
            for r_idx, row in enumerate(rows, 2):
                for c_idx, val in enumerate(row, 1):
                    cell = ws.cell(row=r_idx, column=c_idx, value=val)
                    cell.alignment = XLAlign(horizontal="center", vertical="center")
            for c_idx, h in enumerate(headers, 1):
                max_len = len(str(h))
                for row in rows[:100]:
                    if c_idx - 1 < len(row):
                        max_len = max(max_len, len(str(row[c_idx - 1])))
                ws.column_dimensions[get_column_letter(c_idx)].width = min(max_len + 4, 45)
            wb.save(path)
            QMessageBox.information(self, "تم", f"تم الحفظ:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التصدير:\n{e}")

    def _export_pdf(self):
        if not self._check_exportable(): return
        default = f"report_{self.current_key}_{datetime.now():%Y%m%d_%H%M}.pdf"
        path, _ = QFileDialog.getSaveFileName(self, "حفظ PDF", default, "PDF Files (*.pdf)")
        if not path: return
        try:
            html = self._build_html()
            doc = QTextDocument()
            doc.setHtml(html)
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(path)
            printer.setPageSize(QPrinter.A4)
            doc.print_(printer)
            QMessageBox.information(self, "تم", f"تم الحفظ:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التصدير:\n{e}")

    def _print_report(self):
        if not self._check_exportable(): return
        try:
            printer = QPrinter(QPrinter.HighResolution)
            dlg = QPrintDialog(printer, self)
            dlg.setWindowTitle("طباعة التقرير")
            if dlg.exec_() != QPrintDialog.Accepted: return
            html = self._build_html()
            doc = QTextDocument()
            doc.setHtml(html)
            doc.print_(printer)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل الطباعة:\n{e}")

    def _copy_to_clipboard(self):
        if not self._check_exportable(): return
        headers, rows = self._get_export_rows()
        lines = ["\t".join(str(h) for h in headers)]
        for row in rows: lines.append("\t".join(str(x) for x in row))
        text = "\n".join(lines)
        QApplication.clipboard().setText(text)
        QMessageBox.information(self, "تم", f"تم نسخ {len(rows)} صفًا إلى الحافظة.")

    def _build_html(self):
        headers, rows = self._get_export_rows()
        title = REPORTS.get(self.current_key, "تقرير")
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        th = "".join(f'<th style="background:#2563EB;color:#fff;padding:6px;border:1px solid #94A3B8;font-size:11px;">{h}</th>' for h in headers)
        trs = []
        for i, row in enumerate(rows):
            bg = "#F8FAFC" if i % 2 == 0 else "#FFFFFF"
            tds = "".join(f'<td style="padding:5px;border:1px solid #CBD5E1;font-size:10px;text-align:center;">{v}</td>' for v in row)
            trs.append(f'<tr style="background:{bg};">{tds}</tr>')
        html = f"""
        <html dir="rtl"><head><meta charset="utf-8">
        <style>
            body {{ font-family: 'Segoe UI', Arial; direction: rtl; }}
            h2 {{ color: #1E2A3A; margin: 0; }}
            .meta {{ color: #64748B; font-size: 11px; margin-bottom: 8px; }}
            table {{ border-collapse: collapse; width: 100%; }}
        </style></head>
        <body>
            <h2>📋 {title}</h2>
            <div class="meta">التاريخ: {now} &nbsp;•&nbsp; عدد السجلات: {len(rows)}</div>
            <table>
                <thead><tr>{th}</tr></thead>
                <tbody>{''.join(trs)}</tbody>
            </table>
        </body></html>
        """
        return html