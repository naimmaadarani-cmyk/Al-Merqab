# -*- coding: utf-8 -*-
"""
============================================================
  charts_window.py  (نسخة محسّنة — تفاصيل مكتوبة + تصدير PDF)
  ----------------------------------------------------------
  - رسوم بيانية + قسم تفاصيل مكتوبة أسفل الرسوم.
  - زر «حفظ PDF» يولّد تقريرًا كاملًا (رسوم + أرقام).
  - فئة «غير محدد» في الحالة الاجتماعية والتعليمية.
============================================================
"""

import sys
from pathlib import Path
from io import BytesIO
from datetime import datetime

from PyQt5.QtCore import Qt, QUrl, QTimer
from PyQt5.QtGui import QTextDocument, QImage, QFont
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QMessageBox, QSizePolicy, QGridLayout,
    QFileDialog
)

# ============================================================
#  matplotlib
# ============================================================
try:
    import matplotlib
    matplotlib.use("Qt5Agg")
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


# ============================================================
#  معالجة النص العربي
# ============================================================
HAS_ARABIC = False
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_ARABIC = True
except ImportError:
    HAS_ARABIC = False


def ar(text):
    if text is None:
        return ""
    text = str(text)
    if not text:
        return ""
    if HAS_ARABIC:
        try:
            reshaped = arabic_reshaper.reshape(text)
            return get_display(reshaped)
        except Exception:
            pass
    return text[::-1]


def _find_arabic_font():
    candidates = [
        "Segoe UI", "Tahoma", "Arial", "Times New Roman",
        "Amiri", "Noto Naskh Arabic", "Noto Sans Arabic",
        "DejaVu Sans", "FreeSans",
    ]
    try:
        available = {f.name for f in font_manager.fontManager.ttflist}
    except Exception:
        available = set()
    for name in candidates:
        if name in available:
            return name
    return None


ARABIC_FONT = None


def setup_matplotlib():
    global ARABIC_FONT
    if not HAS_MATPLOTLIB:
        return
    ARABIC_FONT = _find_arabic_font()
    if ARABIC_FONT:
        plt.rcParams["font.family"] = "sans-serif"
        plt.rcParams["font.sans-serif"] = [
            ARABIC_FONT, "Segoe UI", "Tahoma", "Arial", "DejaVu Sans"
        ]
    else:
        plt.rcParams["font.family"] = "sans-serif"
        plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.size"] = fs(10)
    plt.rcParams["axes.titlesize"] = fs(13)
    plt.rcParams["axes.labelsize"] = fs(11)
    plt.rcParams["xtick.labelsize"] = fs(10)
    plt.rcParams["ytick.labelsize"] = fs(10)
    plt.rcParams["figure.facecolor"] = COLORS["card"]
    plt.rcParams["axes.facecolor"] = COLORS["card"]
    plt.rcParams["axes.edgecolor"] = COLORS["border"]
    plt.rcParams["axes.grid"] = True
    plt.rcParams["grid.color"] = COLORS["border"]
    plt.rcParams["grid.linewidth"] = 0.5
    plt.rcParams["grid.alpha"] = 0.6


# ============================================================
#  الثيم
# ============================================================
COLORS = {
    "primary":  "#2563EB", "primary_hover":  "#3B82F6", "primary_pressed":  "#1D4ED8",
    "success":  "#10B981", "success_hover":  "#34D399", "success_pressed":  "#059669",
    "danger":   "#EF4444", "danger_hover":   "#F87171", "danger_pressed":   "#DC2626",
    "warning":  "#F59E0B", "warning_hover":  "#FBBF24", "warning_pressed":  "#D97706",
    "purple":   "#8B5CF6", "purple_hover":   "#A78BFA", "purple_pressed":   "#7C3AED",
    "pink":     "#EC4899",
    "teal":     "#14B8A6",
    "indigo":   "#6366F1",
    "bg":       "#F4F6F9", "card": "#FFFFFF", "sidebar": "#065F46",
    "border":   "#E2E8F0", "text": "#1E2A3A", "text_muted": "#64748B",
}

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5

def fs(size):
    return round(size * FONT_SCALE)


CHART_COLORS = [
    "#2563EB", "#10B981", "#F59E0B", "#8B5CF6",
    "#EF4444", "#14B8A6", "#EC4899", "#6366F1",
    "#06B6D4", "#F97316", "#84CC16", "#A855F7",
]


from services.person_service import person_service
from services.family_service import family_service
from services.event_service import event_service
from services.invitation_service import invitation_service


# ============================================================
#  بطاقة رسم
# ============================================================
class ChartCard(QFrame):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            ChartCard {{
                background-color: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        self.setMinimumHeight(340)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel(title)
        header.setStyleSheet(f"""
            background-color: {COLORS['sidebar']};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px;
            font-weight: bold;
            padding: 10px 18px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;
        """)
        layout.addWidget(header)

        self.chart_container = QWidget()
        self.chart_container.setStyleSheet(f"background: {COLORS['card']};")
        self.chart_layout = QVBoxLayout(self.chart_container)
        self.chart_layout.setContentsMargins(10, 10, 10, 10)
        layout.addWidget(self.chart_container, 1)

    def add_canvas(self, canvas):
        self.chart_layout.addWidget(canvas)


# ============================================================
#  بطاقة تفاصيل مكتوبة
# ============================================================
class DetailsCard(QFrame):
    def __init__(self, title, items, color=None, parent=None):
        super().__init__(parent)
        color = color or COLORS["primary"]
        self.setStyleSheet(f"""
            DetailsCard {{
                background-color: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel(title)
        header.setStyleSheet(f"""
            background-color: {color};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            font-weight: bold;
            padding: 9px 16px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;
        """)
        layout.addWidget(header)

        body = QWidget()
        body.setStyleSheet(f"background-color: {COLORS['card']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(16, 10, 16, 12)
        bl.setSpacing(6)

        if not items:
            empty = QLabel("— لا توجد بيانات —")
            empty.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {COLORS['text_muted']};
                font-style: italic;
                padding: 6px 0;
            """)
            bl.addWidget(empty)
        else:
            for k, v in items:
                row = QHBoxLayout()
                row.setSpacing(10)

                key_lbl = QLabel(str(k))
                key_lbl.setStyleSheet(f"""
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(11)}px;
                    color: {COLORS['text_muted']};
                    background: transparent;
                """)
                key_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                row.addWidget(key_lbl, 1)

                val_lbl = QLabel(str(v))
                val_lbl.setStyleSheet(f"""
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(11)}px;
                    font-weight: bold;
                    color: {color};
                    background: transparent;
                """)
                val_lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                row.addWidget(val_lbl)

                bl.addLayout(row)

        layout.addWidget(body)


# ============================================================
#  صفحة الرسوم
# ============================================================
class ChartsWindow(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")

        self._canvases = []
        self._last_stats = None

        setup_matplotlib()
        self._build_ui()

        if not HAS_MATPLOTLIB:
            self._show_missing_matplotlib()
        else:
            self.refresh()
        # بعد اكتمال بناء البطاقات أحيانًا تُطبَّق أنماطها لاحقًا
        QTimer.singleShot(0, self._apply_theme_styles)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        title = QLabel("📈  الرسوم البيانية للإحصاءات")
        title.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(15)}px;
            font-weight: bold;
            color: {COLORS['text']};
        """)
        toolbar.addWidget(title)

        if not HAS_ARABIC:
            warn = QLabel("⚠️  نص عربي غير مثالي — نفّذ:  pip install arabic-reshaper python-bidi")
            warn.setStyleSheet(f"""
                background-color: #FEF3C7;
                color: #92400E;
                border: 1px solid #F59E0B;
                border-radius: 6px;
                padding: 6px 12px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(10)}px;
                font-weight: bold;
            """)
            toolbar.addWidget(warn)

        toolbar.addStretch()

        refresh_btn = QPushButton("🔄  تحديث")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setStyleSheet(self._btn_qss(
            COLORS["primary"], COLORS["primary_hover"], COLORS["primary_pressed"]
        ))
        refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(refresh_btn)

        pdf_btn = QPushButton("📄  حفظ PDF")
        pdf_btn.setCursor(Qt.PointingHandCursor)
        pdf_btn.setStyleSheet(self._btn_qss(
            COLORS["danger"], COLORS["danger_hover"], COLORS["danger_pressed"]
        ))
        pdf_btn.clicked.connect(self.export_pdf)
        toolbar.addWidget(pdf_btn)

        export_btn = QPushButton("💾  حفظ الرسوم (PNG)")
        export_btn.setCursor(Qt.PointingHandCursor)
        export_btn.setStyleSheet(self._btn_qss(
            COLORS["success"], COLORS["success_hover"], COLORS["success_pressed"]
        ))
        export_btn.clicked.connect(self.save_all_charts)
        toolbar.addWidget(export_btn)

        root.addLayout(toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.container = QWidget()
        self.container.setStyleSheet(f"background-color: {COLORS['bg']};")
        self.grid = QGridLayout(self.container)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(15)

        scroll.setWidget(self.container)
        root.addWidget(scroll, 1)

    def _btn_qss(self, bg, h, p, pad="10px 18px"):
        return f"""
            QPushButton {{
                background-color: {bg}; color: white; border: none;
                border-radius: 8px; padding: {pad};
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {h}; }}
            QPushButton:pressed {{ background-color: {p}; }}
        """

    def _show_missing_matplotlib(self):
        msg = QLabel(
            "⚠️  مكتبة matplotlib غير مثبتة.\n\n"
            "افتح الطرفية ونفّذ:\n\n"
            "    pip install matplotlib arabic-reshaper python-bidi"
        )
        msg.setAlignment(Qt.AlignCenter)
        msg.setStyleSheet(f"""
            background-color: #FEF3C7;
            color: #92400E;
            border: 1px solid #F59E0B;
            border-radius: 12px;
            padding: 40px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px;
            font-weight: bold;
        """)
        self.grid.addWidget(msg, 0, 0, 1, 2)

    def _clear_grid(self):
        for canvas in self._canvases:
            try:
                canvas.figure.clf()
                plt.close(canvas.figure)
            except Exception:
                pass
        self._canvases.clear()

        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def refresh(self):
        if not HAS_MATPLOTLIB:
            return

        self._clear_grid()

        p_stats = person_service.statistics()
        f_stats = family_service.statistics()
        e_stats = event_service.statistics()
        i_stats = invitation_service.statistics()

        self._last_stats = (p_stats, f_stats, e_stats, i_stats)

        self.grid.addWidget(self._gender_chart(p_stats), 0, 0)
        self.grid.addWidget(self._age_chart(p_stats), 0, 1)
        self.grid.addWidget(self._education_chart(p_stats), 1, 0)
        self.grid.addWidget(self._marital_chart(p_stats), 1, 1)
        self.grid.addWidget(self._occupations_chart(p_stats), 2, 0, 1, 2)
        self.grid.addWidget(self._regions_chart(p_stats), 3, 0, 1, 2)
        self.grid.addWidget(self._engagement_chart(p_stats), 4, 0, 1, 2)
        self.grid.addWidget(self._families_chart(f_stats), 5, 0, 1, 2)
        self.grid.addWidget(self._event_types_chart(e_stats), 6, 0)
        self.grid.addWidget(self._invitations_chart(i_stats), 6, 1)

        # ═══ قسم التفاصيل المكتوبة ═══
        details = self._build_details_section(p_stats, f_stats, e_stats, i_stats)
        self.grid.addWidget(details, 100, 0, 1, 2)
        self._apply_theme_styles()

    def _apply_theme_styles(self):
        """يوحّد كل أنماط الصفحة بألوان الثيم النشط."""
        try:
            from ui import theme_manager
            if theme_manager.current() == "light":
                return
            from ui.themes.core import theme_bridge
            from ui.cmd_theme import _ORIGINAL_SET_STYLE_SHEET
            if _ORIGINAL_SET_STYLE_SHEET is None:
                return
            for widget in self.findChildren(QWidget) + [self]:
                qss = widget.styleSheet()
                if qss:
                    _ORIGINAL_SET_STYLE_SHEET(
                        widget, theme_bridge.remap_style(qss))
        except Exception:
            pass

    # ========================================================
    #  قسم التفاصيل المكتوبة
    # ========================================================
    def _build_details_section(self, p_stats, f_stats, e_stats, i_stats):
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(12)

        header = QLabel("📋   تفاصيل الإحصاءات")
        header.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(15)}px;
            font-weight: bold;
            color: {COLORS['text']};
            padding: 6px 0;
        """)
        layout.addWidget(header)

        grid = QGridLayout()
        grid.setSpacing(12)

        m_edu = {"student": "طالب", "employee": "موظف",
                 "graduate": "خريج", "other": "أخرى",
                 "unknown": "غير محدد"}
        m_mar = {"single": "أعزب/عزباء", "married": "متزوج/متزوجة",
                 "divorced": "مطلق/مطلقة", "widowed": "أرمل/أرملة",
                 "unknown": "غير محدد"}
        m_etype = {
            "celebration": "احتفال", "social": "مناسبة اجتماعية",
            "public": "فعالية عامة", "family": "فعالية عائلية",
            "youth": "فعالية شبابية", "educational": "نشاط تعليمي",
            "initiative": "مبادرة", "donation": "حملة تبرع",
            "other": "أخرى",
        }

        ag = p_stats.get("by_age_group", {})

        cards = [
            ("👥  الأشخاص", [
                ("إجمالي الأشخاص", p_stats.get("total_persons", 0)),
                ("ذكور", p_stats.get("males", 0)),
                ("إناث", p_stats.get("females", 0)),
                ("أعضاء الفريق", p_stats.get("team_members", 0)),
            ], COLORS["primary"]),

            ("فئات العمر", [
                ("أطفال (<18)", ag.get("children", 0)),
                ("شباب (18-25)", ag.get("youth", 0)),
                ("بالغون (26-40)", ag.get("adults", 0)),
                ("متوسط (41-60)", ag.get("middle", 0)),
                ("كبار (>60)", ag.get("seniors", 0)),
                ("غير محدد", ag.get("unknown", 0)),
            ], COLORS["warning"]),

            ("🎓  الحالة التعليمية", [
                (m_edu.get(k, k), v)
                for k, v in p_stats.get("by_education", {}).items()
            ] or [("—", "—")], COLORS["purple"]),

            ("💍  الحالة الاجتماعية", [
                (m_mar.get(k, k), v)
                for k, v in p_stats.get("by_marital_status", {}).items()
            ] or [("—", "—")], COLORS["pink"]),

            ("💼  أعلى المهن", [
                (k, v) for k, v in p_stats.get("top_occupations", {}).items()
            ] or [("—", "—")], COLORS["success"]),

            ("📍  المناطق", [
                (k, v) for k, v in p_stats.get("by_region", {}).items()
            ] or [("—", "—")], COLORS["teal"]),

            ("🏠  العائلات", [
                ("إجمالي العائلات", f_stats.get("total_families", 0)),
                ("متوسط حجم العائلة", f_stats.get("average_family_size", 0)),
                ("أشخاص بلا عائلة", f_stats.get("persons_without_family", 0)),
                ("عائلات فارغة", f_stats.get("empty_families", 0)),
            ], COLORS["indigo"]),

            ("🎉  الفعاليات", [
                ("إجمالي الفعاليات", e_stats.get("total_events", 0)),
                ("قادمة", e_stats.get("upcoming", 0)),
                ("منتهية", e_stats.get("past", 0)),
                ("لها مسؤول", e_stats.get("with_responsible", 0)),
            ], COLORS["warning"]),

            ("🎊  أنواع الفعاليات", [
                (m_etype.get(k, k), v)
                for k, v in e_stats.get("by_type", {}).items()
            ] or [("—", "—")], COLORS["purple"]),

            ("📨  الدعوات", [
                ("إجمالي الدعوات", i_stats.get("total", 0)),
                ("تمت دعوتهم", i_stats.get("invited", 0)),
                ("استجابوا", i_stats.get("responded", 0)),
                ("حضروا", i_stats.get("attended", 0)),
                ("نسبة الاستجابة %", i_stats.get("response_rate", 0)),
                ("نسبة الحضور %", i_stats.get("attendance_rate", 0)),
            ], COLORS["primary"]),
        ]

        for i, (t, items, color) in enumerate(cards):
            grid.addWidget(DetailsCard(t, items, color), i // 2, i % 2)

        layout.addLayout(grid)
        return container

    def _make_canvas(self, width=6, height=4):
        fig = Figure(figsize=(width, height), dpi=90, tight_layout=True)
        fig.patch.set_facecolor(COLORS["card"])
        canvas = FigureCanvas(fig)
        canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._canvases.append(canvas)
        return fig, canvas

    # ---------------- 1) الجنس ----------------
    def _gender_chart(self, stats):
        card = ChartCard("⚖️  توزيع الجنس")
        fig, canvas = self._make_canvas(5, 4)
        ax = fig.add_subplot(111)

        males = stats["males"]
        females = stats["females"]
        others = stats["total_persons"] - males - females

        labels, values, colors = [], [], []
        if males:
            labels.append(ar("ذكور")); values.append(males); colors.append("#2563EB")
        if females:
            labels.append(ar("إناث")); values.append(females); colors.append("#EC4899")
        if others:
            labels.append(ar("غير محدد")); values.append(others); colors.append("#94A3B8")

        if not values:
            self._empty_chart(ax, "لا توجد بيانات")
        else:
            wedges, texts, autotexts = ax.pie(
                values, labels=labels, colors=colors,
                autopct="%1.1f%%", startangle=90,
                wedgeprops={"edgecolor": "white", "linewidth": 2},
                textprops={"fontsize": fs(11), "fontweight": "bold"},
            )
            for t in autotexts:
                t.set_color("white")
                t.set_fontsize(fs(11))
            ax.axis("equal")

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 2) فئات العمر ----------------
    def _age_chart(self, stats):
        card = ChartCard("فئات العمر")
        fig, canvas = self._make_canvas(6, 4)
        ax = fig.add_subplot(111)

        data = stats["by_age_group"]
        labels = [ar("أطفال"), ar("شباب"), ar("بالغون"),
                  ar("متوسط"), ar("كبار"), ar("غير محدد")]
        values = [
            data["children"], data["youth"], data["adults"],
            data["middle"], data["seniors"], data["unknown"],
        ]
        colors = ["#F59E0B", "#10B981", "#2563EB", "#8B5CF6", "#EF4444", "#94A3B8"]

        if not any(values):
            self._empty_chart(ax, "لا توجد بيانات")
        else:
            bars = ax.bar(labels, values, color=colors, edgecolor="white", linewidth=1.5)
            for bar, v in zip(bars, values):
                if v > 0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2,
                        bar.get_height() + max(values) * 0.02,
                        str(v), ha="center", fontsize=fs(10), fontweight="bold",
                        color=COLORS["text"],
                    )
            ax.set_ylabel(ar("العدد"))
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 3) التعليم ----------------
    def _education_chart(self, stats):
        card = ChartCard("🎓  الحالة التعليمية")
        fig, canvas = self._make_canvas(5, 4)
        ax = fig.add_subplot(111)

        edu_map = {"student": "طالب", "employee": "موظف",
                   "graduate": "خريج", "other": "أخرى",
                   "unknown": "غير محدد"}
        data = stats["by_education"]
        if not data:
            self._empty_chart(ax, "لا توجد بيانات")
        else:
            color_map = {
                "student": "#2563EB", "employee": "#10B981",
                "graduate": "#8B5CF6", "other": "#F59E0B",
                "unknown": "#94A3B8",
            }
            labels = [ar(edu_map.get(k, k)) for k in data.keys()]
            values = list(data.values())
            colors = [color_map.get(k, "#94A3B8") for k in data.keys()]

            wedges, texts, autotexts = ax.pie(
                values, labels=labels, colors=colors,
                autopct="%1.1f%%", startangle=90,
                wedgeprops={"edgecolor": "white", "linewidth": 2},
                textprops={"fontsize": fs(11), "fontweight": "bold"},
            )
            for t in autotexts:
                t.set_color("white")
                t.set_fontsize(fs(10))
            ax.axis("equal")

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 4) الحالة الاجتماعية ----------------
    def _marital_chart(self, stats):
        card = ChartCard("💍  الحالة الاجتماعية")
        fig, canvas = self._make_canvas(5, 4)
        ax = fig.add_subplot(111)

        marital_map = {"single": "أعزب", "married": "متزوج",
                       "divorced": "مطلق", "widowed": "أرمل",
                       "unknown": "غير محدد"}
        data = stats["by_marital_status"]
        if not data:
            self._empty_chart(ax, "لا توجد بيانات")
        else:
            color_map = {
                "single": "#2563EB", "married": "#10B981",
                "divorced": "#F59E0B", "widowed": "#EF4444",
                "unknown": "#94A3B8",
            }
            labels = [ar(marital_map.get(k, k)) for k in data.keys()]
            values = list(data.values())
            colors = [color_map.get(k, "#94A3B8") for k in data.keys()]

            wedges, texts, autotexts = ax.pie(
                values, labels=labels, colors=colors,
                autopct="%1.1f%%", startangle=90,
                wedgeprops={"edgecolor": "white", "linewidth": 2},
                textprops={"fontsize": fs(11), "fontweight": "bold"},
            )
            for t in autotexts:
                t.set_color("white")
                t.set_fontsize(fs(10))
            ax.axis("equal")

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 5) أعلى المهن ----------------
    def _occupations_chart(self, stats):
        card = ChartCard("💼  أعلى 10 مهن")
        fig, canvas = self._make_canvas(11, 4.5)
        ax = fig.add_subplot(111)

        data = stats["top_occupations"]
        if not data:
            self._empty_chart(ax, "لا توجد بيانات")
        else:
            items = list(data.items())[:10]
            labels = [ar(k) for k, _ in items]
            values = [v for _, v in items]

            bars = ax.barh(
                labels, values,
                color=[CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(values))],
                edgecolor="white", linewidth=1.5,
            )
            for bar, v in zip(bars, values):
                ax.text(
                    bar.get_width() + max(values) * 0.02,
                    bar.get_y() + bar.get_height() / 2,
                    str(v), va="center",
                    fontsize=fs(10), fontweight="bold",
                    color=COLORS["text"],
                )
            ax.set_xlabel(ar("العدد"))
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.invert_yaxis()

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 6) المناطق ----------------
    def _regions_chart(self, stats):
        card = ChartCard("📍  توزيع المناطق")
        fig, canvas = self._make_canvas(11, 4.5)
        ax = fig.add_subplot(111)

        data = stats["by_region"]
        if not data:
            self._empty_chart(ax, "لا توجد بيانات")
        else:
            items = list(data.items())[:12]
            labels = [ar(k) for k, _ in items]
            values = [v for _, v in items]

            bars = ax.bar(
                labels, values,
                color=[CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(values))],
                edgecolor="white", linewidth=1.5,
            )
            for bar, v in zip(bars, values):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + max(values) * 0.02,
                    str(v), ha="center",
                    fontsize=fs(10), fontweight="bold",
                    color=COLORS["text"],
                )
            ax.set_ylabel(ar("العدد"))
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            plt.setp(ax.get_xticklabels(), rotation=30, ha="right")

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 7) مؤشرات التفاعل ----------------
    def _engagement_chart(self, stats):
        card = ChartCard("📊  مؤشرات التفاعل المجتمعي")
        fig, canvas = self._make_canvas(11, 4.5)
        ax = fig.add_subplot(111)

        ev = stats.get("by_events_engagement", {})
        iv = stats.get("by_invitation_response", {})
        ac = stats.get("by_activities_participation", {})
        ic = stats.get("by_initiatives_contribution", {})

        categories = [ar("مرتفع/دائمًا/نشط"), ar("متوسط"), ar("منخفض/نادر/محدود")]
        ev_vals = [ev.get("high", 0), ev.get("medium", 0), ev.get("low", 0)]
        iv_vals = [iv.get("always", 0), iv.get("sometimes", 0), iv.get("rarely", 0)]
        ac_vals = [ac.get("active", 0), ac.get("medium", 0), ac.get("limited", 0)]
        ic_vals = [ic.get("yes", 0), ic.get("sometimes", 0), ic.get("no", 0)]

        try:
            import numpy as np
            x = np.arange(len(categories))
            width = 0.2

            if not any(ev_vals + iv_vals + ac_vals + ic_vals):
                self._empty_chart(ax, "لا توجد بيانات")
            else:
                ax.bar(x - 1.5 * width, ev_vals, width, label=ar("الفعاليات"), color="#2563EB")
                ax.bar(x - 0.5 * width, iv_vals, width, label=ar("الدعوات"), color="#10B981")
                ax.bar(x + 0.5 * width, ac_vals, width, label=ar("الأنشطة"), color="#F59E0B")
                ax.bar(x + 1.5 * width, ic_vals, width, label=ar("المبادرات"), color="#8B5CF6")

                ax.set_xticks(x)
                ax.set_xticklabels(categories)
                ax.set_ylabel(ar("العدد"))
                ax.legend(loc="upper right", prop={"size": fs(10)})
                ax.spines["top"].set_visible(False)
                ax.spines["right"].set_visible(False)
        except ImportError:
            self._empty_chart(ax, "numpy غير مثبتة")

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 8) أكبر العائلات ----------------
    def _families_chart(self, stats):
        card = ChartCard("🏆  أكبر 10 عائلات")
        fig, canvas = self._make_canvas(11, 4.5)
        ax = fig.add_subplot(111)

        data = stats["top_families_by_size"]
        if not data:
            self._empty_chart(ax, "لا توجد بيانات")
        else:
            items = list(data.items())[:10]
            labels = [ar(k) for k, _ in items]
            values = [v for _, v in items]

            bars = ax.barh(
                labels, values,
                color=[CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(values))],
                edgecolor="white", linewidth=1.5,
            )
            for bar, v in zip(bars, values):
                ax.text(
                    bar.get_width() + max(values) * 0.02,
                    bar.get_y() + bar.get_height() / 2,
                    str(v), va="center",
                    fontsize=fs(10), fontweight="bold",
                    color=COLORS["text"],
                )
            ax.set_xlabel(ar("عدد الأعضاء"))
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.invert_yaxis()

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 9) أنواع الفعاليات ----------------
    def _event_types_chart(self, stats):
        card = ChartCard("🎉  أنواع الفعاليات")
        fig, canvas = self._make_canvas(5, 4)
        ax = fig.add_subplot(111)

        type_map = {
            "celebration": "احتفال", "social": "مناسبة اجتماعية",
            "public": "فعالية عامة", "family": "فعالية عائلية",
            "youth": "فعالية شبابية", "educational": "نشاط تعليمي",
            "initiative": "مبادرة", "donation": "حملة تبرع",
            "other": "أخرى",
        }
        data = stats["by_type"]
        if not data:
            self._empty_chart(ax, "لا توجد فعاليات")
        else:
            labels = [ar(type_map.get(k, k)) for k in data.keys()]
            values = list(data.values())
            colors = CHART_COLORS[:len(values)]

            wedges, texts, autotexts = ax.pie(
                values, labels=labels, colors=colors,
                autopct="%1.0f", startangle=90,
                wedgeprops={"edgecolor": "white", "linewidth": 2},
                textprops={"fontsize": fs(10), "fontweight": "bold"},
            )
            for t in autotexts:
                t.set_color("white")
                t.set_fontsize(fs(9))
            ax.axis("equal")

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ---------------- 10) الدعوات ----------------
    def _invitations_chart(self, stats):
        card = ChartCard("📨  ملخص الدعوات")
        fig, canvas = self._make_canvas(5, 4)
        ax = fig.add_subplot(111)

        total = stats["total"]
        if total == 0:
            self._empty_chart(ax, "لا توجد دعوات")
        else:
            labels = [ar("لم يُدعَ"), ar("تمت الدعوة"), ar("استجاب"), ar("حضر")]
            invited = stats["invited"]
            responded = stats["responded"]
            attended = stats["attended"]
            not_invited = max(total - invited, 0)
            values = [not_invited, invited, responded, attended]
            colors = ["#94A3B8", "#2563EB", "#F59E0B", "#10B981"]

            bars = ax.barh(
                labels, values, color=colors,
                edgecolor="white", linewidth=1.5,
            )
            for bar, v in zip(bars, values):
                ax.text(
                    bar.get_width() + max(values) * 0.02,
                    bar.get_y() + bar.get_height() / 2,
                    str(v), va="center",
                    fontsize=fs(10), fontweight="bold",
                    color=COLORS["text"],
                )
            ax.set_xlabel(ar("العدد"))
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.invert_yaxis()

        canvas.draw()
        card.add_canvas(canvas)
        return card

    # ========================================================
    #  أدوات
    # ========================================================
    def _empty_chart(self, ax, message):
        ax.text(
            0.5, 0.5, ar(message),
            ha="center", va="center",
            fontsize=fs(13), color=COLORS["text_muted"],
            transform=ax.transAxes, fontweight="bold",
        )
        ax.set_xticks([])
        ax.set_yticks([])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.grid(False)

    # ========================================================
    #  حفظ الرسوم كصور PNG
    # ========================================================
    def save_all_charts(self):
        if not HAS_MATPLOTLIB or not self._canvases:
            return

        folder = QFileDialog.getExistingDirectory(self, "اختر مجلد الحفظ")
        if not folder:
            return

        saved = 0
        for i, canvas in enumerate(self._canvases):
            try:
                path = Path(folder) / f"chart_{i+1:02d}.png"
                canvas.figure.savefig(
                    path, dpi=150, bbox_inches="tight",
                    facecolor=COLORS["card"],
                )
                saved += 1
            except Exception:
                continue

        QMessageBox.information(
            self, "تم",
            f"تم حفظ {saved} رسمًا في:\n{folder}"
        )

    # ========================================================
    #  حفظ تقرير PDF
    # ========================================================
    def export_pdf(self):
        if not HAS_MATPLOTLIB or not self._canvases:
            QMessageBox.warning(self, "تنبيه", "لا توجد رسوم لتصديرها.")
            return

        if not self._last_stats:
            QMessageBox.warning(self, "تنبيه", "لم تُحدَّث البيانات بعد.")
            return

        default_name = f"charts_report_{datetime.now():%Y%m%d_%H%M}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ التقرير PDF", default_name, "PDF (*.pdf)"
        )
        if not path:
            return

        try:
            self._generate_pdf(path)
            QMessageBox.information(
                self, "تم",
                f"✅ تم حفظ التقرير بنجاح:\n{path}"
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ", f"تعذّر التصدير:\n{e}")

    def _generate_pdf(self, path):
        p_stats, f_stats, e_stats, i_stats = self._last_stats

        doc = QTextDocument()
        try:
            doc.setDefaultFont(QFont("Segoe UI", 10))
        except Exception:
            pass

        # ── صور الرسوم ──
        chart_titles = [
            "⚖️  توزيع الجنس",
            "فئات العمر",
            "🎓  الحالة التعليمية",
            "💍  الحالة الاجتماعية",
            "💼  أعلى 10 مهن",
            "📍  توزيع المناطق",
            "📊  مؤشرات التفاعل المجتمعي",
            "🏆  أكبر 10 عائلات",
            "🎉  أنواع الفعاليات",
            "📨  ملخص الدعوات",
        ]

        for i, canvas in enumerate(self._canvases):
            try:
                buf = BytesIO()
                canvas.figure.savefig(
                    buf, format="png", dpi=130,
                    bbox_inches="tight", facecolor="white",
                )
                buf.seek(0)
                img = QImage()
                img.loadFromData(buf.getvalue())
                if not img.isNull():
                    doc.addResource(
                        QTextDocument.ImageResource,
                        QUrl(f"chart_{i}"),
                        img,
                    )
            except Exception as e:
                print(f"[pdf chart {i}] {e}")

        # ── HTML ──
        m_edu = {"student": "طالب", "employee": "موظف",
                 "graduate": "خريج", "other": "أخرى",
                 "unknown": "غير محدد"}
        m_mar = {"single": "أعزب/عزباء", "married": "متزوج/متزوجة",
                 "divorced": "مطلق/مطلقة", "widowed": "أرمل/أرملة",
                 "unknown": "غير محدد"}
        m_etype = {
            "celebration": "احتفال", "social": "مناسبة اجتماعية",
            "public": "فعالية عامة", "family": "فعالية عائلية",
            "youth": "فعالية شبابية", "educational": "نشاط تعليمي",
            "initiative": "مبادرة", "donation": "حملة تبرع",
            "other": "أخرى",
        }
        ag = p_stats.get("by_age_group", {})

        details_per_chart = [
            [
                ("إجمالي الأشخاص", p_stats.get("total_persons", 0)),
                ("ذكور", p_stats.get("males", 0)),
                ("إناث", p_stats.get("females", 0)),
                ("غير محدد", max(0, p_stats.get("total_persons", 0)
                                    - p_stats.get("males", 0)
                                    - p_stats.get("females", 0))),
                ("أعضاء الفريق", p_stats.get("team_members", 0)),
            ],
            [
                ("أطفال (<18)", ag.get("children", 0)),
                ("شباب (18-25)", ag.get("youth", 0)),
                ("بالغون (26-40)", ag.get("adults", 0)),
                ("متوسط (41-60)", ag.get("middle", 0)),
                ("كبار (>60)", ag.get("seniors", 0)),
                ("غير محدد", ag.get("unknown", 0)),
            ],
            [(m_edu.get(k, k), v) for k, v in p_stats.get("by_education", {}).items()],
            [(m_mar.get(k, k), v) for k, v in p_stats.get("by_marital_status", {}).items()],
            [(k, v) for k, v in p_stats.get("top_occupations", {}).items()],
            [(k, v) for k, v in p_stats.get("by_region", {}).items()],
            [
                ("تفاعل عالٍ", p_stats.get("by_events_engagement", {}).get("high", 0)),
                ("تفاعل متوسط", p_stats.get("by_events_engagement", {}).get("medium", 0)),
                ("تفاعل منخفض", p_stats.get("by_events_engagement", {}).get("low", 0)),
                ("يستجيب دائمًا", p_stats.get("by_invitation_response", {}).get("always", 0)),
                ("يستجيب أحيانًا", p_stats.get("by_invitation_response", {}).get("sometimes", 0)),
                ("يستجيب نادرًا", p_stats.get("by_invitation_response", {}).get("rarely", 0)),
            ],
            [
                ("إجمالي العائلات", f_stats.get("total_families", 0)),
                ("متوسط حجم العائلة", f_stats.get("average_family_size", 0)),
                ("أشخاص بلا عائلة", f_stats.get("persons_without_family", 0)),
                ("عائلات فارغة", f_stats.get("empty_families", 0)),
            ] + [(k, v) for k, v in f_stats.get("top_families_by_size", {}).items()],
            [
                ("إجمالي الفعاليات", e_stats.get("total_events", 0)),
                ("قادمة", e_stats.get("upcoming", 0)),
                ("منتهية", e_stats.get("past", 0)),
                ("لها مسؤول", e_stats.get("with_responsible", 0)),
            ] + [(m_etype.get(k, k), v) for k, v in e_stats.get("by_type", {}).items()],
            [
                ("إجمالي الدعوات", i_stats.get("total", 0)),
                ("تمت دعوتهم", i_stats.get("invited", 0)),
                ("استجابوا", i_stats.get("responded", 0)),
                ("حضروا", i_stats.get("attended", 0)),
                ("نسبة الاستجابة %", i_stats.get("response_rate", 0)),
                ("نسبة الحضور %", i_stats.get("attendance_rate", 0)),
            ],
        ]

        html = ['<html dir="rtl"><head><style>',
                'body { font-family: "Segoe UI", Tahoma, Arial; direction: rtl; color: #0F172A; }',
                'h1 { color: #065F46; text-align: center; font-size: 20pt; margin: 0 0 6pt 0; }',
                'h2 { color: #1E2A3A; font-size: 14pt; margin: 14pt 0 6pt 0; '
                'border-bottom: 2px solid #10B981; padding-bottom: 3pt; }',
                '.sub { color: #64748B; font-size: 10pt; text-align: center; margin: 0 0 14pt 0; }',
                'table { border-collapse: collapse; margin: 6pt 0 12pt 0; width: 100%; }',
                'td { padding: 3pt 8pt; border-bottom: 1px solid #E2E8F0; font-size: 10pt; }',
                'td.k { font-weight: bold; color: #64748B; width: 60%; }',
                'td.v { color: #065F46; font-weight: bold; text-align: left; }',
                '</style></head><body>',
                '<h1>📈  تقرير الرسوم البيانية والإحصاءات</h1>',
                f'<p class="sub">تاريخ الإنشاء: {datetime.now():%Y-%m-%d %H:%M}</p>',
                ]

        for i in range(len(self._canvases)):
            title = chart_titles[i] if i < len(chart_titles) else f"رسم {i+1}"
            html.append(f"<h2>{title}</h2>")
            html.append(f'<img src="chart_{i}" width="700" />')

            det = details_per_chart[i] if i < len(details_per_chart) else []
            if det:
                html.append("<table>")
                for k, v in det:
                    html.append(
                        f'<tr><td class="k">{k}</td>'
                        f'<td class="v">{v}</td></tr>'
                    )
                html.append("</table>")

        html.append("</body></html>")
        doc.setHtml("".join(html))

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(path)
        printer.setPageSize(QPrinter.A4)
        printer.setOrientation(QPrinter.Portrait)
        try:
            printer.setPageMargins(15, 15, 15, 15, QPrinter.Millimeter)
        except Exception:
            pass

        doc.print_(printer)


# ============================================================
#  للتشغيل المباشر
# ============================================================
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")
    w = ChartsWindow()
    w.resize(1200, 800)
    w.show()
    sys.exit(app.exec_())