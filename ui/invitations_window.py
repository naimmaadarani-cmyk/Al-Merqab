# -*- coding: utf-8 -*-
"""
============================================================
  invitations_window.py  (النسخة النهائية مع ضبط تلقائي)
  ----------------------------------------------------------
  إدارة دعوات فعالية:
      - ملء الشاشة + تصميم عصري.
      - بحث وفلاتر متقدمة.
      - قائمة يمين للإجراءات الجماعية.
      - شارات ملونة للحالات.
      - ⭐ تمييز المسؤولين.
      - ضبط تلقائي لعمود الاسم حسب طول الأسماء.
      - ESC / Backspace للرجوع.
  ----------------------------------------------------------
  ✅ إضافة 1: زر «📋 استيراد من فعالية» لنسخ مدعوي فعالية سابقة.
  ✅ إضافة 2: زر «👥 دعوة مجموعة» لدعوة كل أعضاء مجموعة.
============================================================
"""

import sys
import traceback

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QFrame, QComboBox,
    QCheckBox, QWidget, QTabWidget, QApplication, QMenu,
    QGraphicsDropShadowEffect,
    QInputDialog
)

from services.event_service import event_service
from services.invitation_service import invitation_service
from services.person_service import person_service


# ============================================================
#  الثيم
# ============================================================
COLORS = {
    "primary": "#4F46E5", "primary_hover": "#6366F1",
    "primary_pressed": "#4338CA", "primary_light": "#EEF2FF",

    "success": "#10B981", "success_hover": "#34D399",
    "success_pressed": "#059669", "success_light": "#D1FAE5",
    "success_dark": "#047857",

    "danger": "#EF4444", "danger_hover": "#F87171",
    "danger_pressed": "#DC2626", "danger_light": "#FEE2E2",
    "danger_dark": "#B91C1C",

    "warning": "#F59E0B", "warning_hover": "#FBBF24",
    "warning_pressed": "#D97706", "warning_light": "#FEF3C7",
    "warning_dark": "#B45309",

    "purple": "#8B5CF6", "purple_hover": "#A78BFA",
    "purple_pressed": "#7C3AED", "purple_light": "#EDE9FE",

    "star": "#F59E0B", "star_light": "#FEF3C7",

    "slate_50": "#F8FAFC",
    "slate_100": "#F1F5F9",
    "slate_200": "#E2E8F0",
    "slate_300": "#CBD5E1",
    "slate_400": "#94A3B8",
    "slate_500": "#64748B",
    "slate_700": "#334155",
    "slate_800": "#1E293B",
    "slate_900": "#0F172A",
}

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
def fs(s): return round(s * FONT_SCALE)


def btn_qss(bg, h, p, padding="10px 18px", size=None, radius=10):
    sz = size or fs(12)
    return f"""
        QPushButton {{
            background-color: {bg}; color: white; border: none;
            border-radius: {radius}px; padding: {padding};
            font-family: "{FONT_FAMILY}"; font-size: {sz}px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {h}; }}
        QPushButton:pressed {{ background-color: {p}; }}
        QPushButton:disabled {{ background-color: {COLORS['slate_300']}; color: {COLORS['slate_500']}; }}
    """


def input_qss():
    return f"""
        QLineEdit, QComboBox {{
            background: white;
            border: 1px solid {COLORS['slate_200']};
            border-radius: 10px;
            padding: 9px 14px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            color: {COLORS['slate_900']};
            min-height: 22px;
        }}
        QLineEdit:focus, QComboBox:focus {{
            border: 2px solid {COLORS['primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 26px; }}
        QComboBox QAbstractItemView {{
            background: white;
            border: 1px solid {COLORS['slate_200']};
            border-radius: 8px;
            selection-background-color: {COLORS['primary']};
            selection-color: white;
            padding: 4px;
        }}
        QComboBox QAbstractItemView::item {{
            padding: 8px 12px; min-height: 22px;
        }}
    """


def table_qss():
    return f"""
        QTableWidget {{
            background: white;
            border: 1px solid {COLORS['slate_200']};
            border-radius: 12px;
            gridline-color: {COLORS['slate_100']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            selection-background-color: {COLORS['primary_light']};
            selection-color: {COLORS['slate_900']};
            outline: none;
        }}
        QHeaderView::section {{
            background: {COLORS['slate_50']};
            color: {COLORS['slate_700']};
            padding: 12px 8px;
            border: none;
            border-bottom: 2px solid {COLORS['slate_200']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            font-weight: bold;
        }}
        QTableWidget::item {{
            padding: 8px;
            border-bottom: 1px solid {COLORS['slate_100']};
        }}
        QTableWidget::item:selected {{
            background: {COLORS['primary_light']};
            color: {COLORS['slate_900']};
        }}
        QTableWidget::item:hover {{
            background: {COLORS['slate_50']};
        }}
    """


# ============================================================
#  بطاقة
# ============================================================
def make_card(radius=14):
    card = QFrame()
    card.setStyleSheet(f"""
        QFrame {{
            background-color: white;
            border: 1px solid {COLORS['slate_200']};
            border-radius: {radius}px;
        }}
    """)
    shadow = QGraphicsDropShadowEffect(card)
    shadow.setBlurRadius(18)
    shadow.setXOffset(0)
    shadow.setYOffset(3)
    shadow.setColor(QColor(15, 23, 42, 25))
    card.setGraphicsEffect(shadow)
    return card


# ============================================================
#  النافذة
# ============================================================
class InvitationsWindow(QDialog):

    def __init__(self, parent=None, event_id=None):
        super().__init__(parent)

        try:
            self.event_id = event_id
            self.event = None
            if event_id:
                try:
                    self.event = event_service.get(event_id)
                except Exception:
                    self.event = None

            event_title = self.event["title"] if self.event else "—"
            self.setWindowTitle(f"إدارة الدعوات — {event_title}")
            self.setLayoutDirection(Qt.RightToLeft)
            self.setStyleSheet(f"background-color: {COLORS['slate_50']};")

            # حجم آمن
            try:
                screen = QApplication.primaryScreen()
                if screen:
                    rect = screen.availableGeometry()
                    self.resize(int(rect.width() * 0.95),
                                int(rect.height() * 0.92))
                else:
                    self.resize(1300, 800)
            except Exception:
                self.resize(1300, 800)
            self.setMinimumSize(1000, 650)

            self._invited_checkboxes = {}
            self._available_checkboxes = {}

            self._build_ui()
            self.refresh_all()

        except Exception as e:
            traceback.print_exc()
            try:
                QMessageBox.critical(
                    parent, "خطأ",
                    f"تعذّر فتح نافذة الدعوات:\n\n{type(e).__name__}: {e}"
                )
            except Exception:
                pass
            raise

    # ========================================================
    #  البناء
    # ========================================================
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())

        try:
            root.addWidget(self._build_filter_bar())
        except Exception as e:
            traceback.print_exc()
            print(f"[filter] {e}")

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: none;
                background-color: transparent;
                top: -1px;
            }}
            QTabBar::tab {{
                background-color: transparent;
                color: {COLORS['slate_500']};
                padding: 12px 28px;
                margin: 0 4px;
                border-radius: 10px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(13)}px;
                font-weight: bold;
                min-width: 180px;
            }}
            QTabBar::tab:selected {{
                background-color: {COLORS['primary']};
                color: white;
            }}
            QTabBar::tab:hover:!selected {{
                background-color: {COLORS['primary_light']};
                color: {COLORS['primary']};
            }}
        """)
        self.tabs.setDocumentMode(True)

        try:
            self.tabs.addTab(self._build_invited_tab(), "👥  المدعوون")
        except Exception as e:
            traceback.print_exc()
            print(f"[invited tab] {e}")

        try:
            self.tabs.addTab(self._build_add_tab(), "➕  إضافة مدعوين")
        except Exception as e:
            traceback.print_exc()
            print(f"[add tab] {e}")

        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(20, 15, 20, 10)
        wl.addWidget(self.tabs)
        root.addWidget(wrap, 1)

        root.addWidget(self._build_footer())

    # ========================================================
    #  الترويسة
    # ========================================================
    def _build_header(self):
        header = QFrame()
        header.setFixedHeight(110)
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['primary']},
                    stop:1 {COLORS['purple']}
                );
                border: none;
            }}
        """)

        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 0, 28, 0)
        hl.setSpacing(20)

        icon = QLabel("📨")
        icon.setStyleSheet("font-size: 40px; background: transparent;")
        hl.addWidget(icon)

        info = QVBoxLayout()
        info.setSpacing(4)

        event_title = self.event["title"] if self.event else "—"
        title = QLabel(event_title)
        title.setStyleSheet(f"""
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(20)}px;
            font-weight: bold;
            background: transparent;
        """)
        info.addWidget(title)

        event_date = (self.event.get("event_date") or "—") if self.event else "—"
        responsible_name = "—"
        try:
            rid = self.event.get("responsible_person_id") if self.event else None
            if rid:
                rp = person_service.get(rid)
                if rp:
                    is_team = person_service.is_team_member(rid)
                    responsible_name = (
                        f"⭐ {rp['full_name']}" if is_team
                        else rp['full_name']
                    )
        except Exception:
            pass

        sub = QLabel(
            f"📅  {event_date}     👤  المسؤول: {responsible_name}"
        )
        sub.setStyleSheet(f"""
            color: rgba(255,255,255,0.9);
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            background: transparent;
        """)
        info.addWidget(sub)

        hl.addLayout(info)
        hl.addStretch()

        back_btn = QPushButton("→  رجوع")
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setMinimumHeight(42)
        back_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba(255,255,255,0.15);
                color: white;
                border: 1px solid rgba(255,255,255,0.3);
                border-radius: 10px;
                padding: 10px 26px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(13)}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: rgba(255,255,255,0.25);
            }}
            QPushButton:pressed {{
                background-color: rgba(255,255,255,0.1);
            }}
        """)
        back_btn.clicked.connect(self.reject)
        back_btn.setToolTip("رجوع (ESC أو Backspace)")
        hl.addWidget(back_btn)

        return header

    # ========================================================
    #  شريط الفلاتر
    # ========================================================
    def _build_filter_bar(self):
        container = QFrame()
        container.setStyleSheet(f"""
            QFrame {{
                background: white;
                border-bottom: 1px solid {COLORS['slate_200']};
            }}
        """)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 14, 20, 14)
        layout.setSpacing(10)

        # ─── الصف 1 ───
        row1 = QHBoxLayout()
        row1.setSpacing(10)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("🔍  بحث بالاسم أو الهاتف"))
        self.search_input = QLineEdit()
        self.search_input.setStyleSheet(input_qss())
        self.search_input.setPlaceholderText("اكتب اسمًا أو رقم هاتف...")
        self.search_input.textChanged.connect(self._on_filters_changed)
        c.addWidget(self.search_input)
        row1.addLayout(c, 3)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("💼  المهنة"))
        self.occupation_combo = QComboBox()
        self.occupation_combo.setStyleSheet(input_qss())
        self.occupation_combo.addItem("— الكل —", None)
        try:
            occ_set = set()
            for p in person_service.list_all():
                occ = (p.get("occupation") or "").strip()
                if occ:
                    occ_set.add(occ)
            for occ in sorted(occ_set):
                self.occupation_combo.addItem(occ, occ)
        except Exception:
            pass
        self.occupation_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.occupation_combo)
        row1.addLayout(c, 2)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("🎓  الحالة التعليمية"))
        self.edu_combo = QComboBox()
        self.edu_combo.setStyleSheet(input_qss())
        self.edu_combo.addItem("— الكل —", None)
        self.edu_combo.addItem("طالب", "student")
        self.edu_combo.addItem("موظف", "employee")
        self.edu_combo.addItem("خريج", "graduate")
        self.edu_combo.addItem("أخرى", "other")
        self.edu_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.edu_combo)
        row1.addLayout(c, 1)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("💍  الحالة الاجتماعية"))
        self.marital_combo = QComboBox()
        self.marital_combo.setStyleSheet(input_qss())
        self.marital_combo.addItem("— الكل —", None)
        self.marital_combo.addItem("أعزب/عزباء", "single")
        self.marital_combo.addItem("متزوج/متزوجة", "married")
        self.marital_combo.addItem("مطلق/مطلقة", "divorced")
        self.marital_combo.addItem("أرمل/أرملة", "widowed")
        self.marital_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.marital_combo)
        row1.addLayout(c, 1)

        layout.addLayout(row1)

        # ─── الصف 2 ───
        row2 = QHBoxLayout()
        row2.setSpacing(10)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("⚥  الجنس"))
        self.gender_combo = QComboBox()
        self.gender_combo.setStyleSheet(input_qss())
        self.gender_combo.addItem("— الكل —", None)
        self.gender_combo.addItem("ذكر", "male")
        self.gender_combo.addItem("أنثى", "female")
        self.gender_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.gender_combo)
        row2.addLayout(c, 1)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("🎂  الفئة العمرية"))
        self.age_combo = QComboBox()
        self.age_combo.setStyleSheet(input_qss())
        self.age_combo.addItem("— الكل —", None)
        self.age_combo.addItem("أطفال (<18)", (0, 17))
        self.age_combo.addItem("شباب (18-25)", (18, 25))
        self.age_combo.addItem("بالغون (26-40)", (26, 40))
        self.age_combo.addItem("متوسط (41-60)", (41, 60))
        self.age_combo.addItem("كبار (>60)", (61, 200))
        self.age_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.age_combo)
        row2.addLayout(c, 1)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("🎉  التفاعل"))
        self.engagement_combo = QComboBox()
        self.engagement_combo.setStyleSheet(input_qss())
        self.engagement_combo.addItem("— الكل —", None)
        self.engagement_combo.addItem("مرتفع", "high")
        self.engagement_combo.addItem("متوسط", "medium")
        self.engagement_combo.addItem("منخفض", "low")
        self.engagement_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.engagement_combo)
        row2.addLayout(c, 1)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("✔️  الاستجابة"))
        self.response_combo = QComboBox()
        self.response_combo.setStyleSheet(input_qss())
        self.response_combo.addItem("— الكل —", None)
        self.response_combo.addItem("غالبًا يستجيب", "always")
        self.response_combo.addItem("أحيانًا", "sometimes")
        self.response_combo.addItem("نادرًا", "rarely")
        self.response_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.response_combo)
        row2.addLayout(c, 1)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl("🏃  المشاركة"))
        self.activities_combo = QComboBox()
        self.activities_combo.setStyleSheet(input_qss())
        self.activities_combo.addItem("— الكل —", None)
        self.activities_combo.addItem("نشط", "active")
        self.activities_combo.addItem("متوسط", "medium")
        self.activities_combo.addItem("محدود", "limited")
        self.activities_combo.currentIndexChanged.connect(self._on_filters_changed)
        c.addWidget(self.activities_combo)
        row2.addLayout(c, 1)

        c = QVBoxLayout(); c.setSpacing(4)
        c.addWidget(self._lbl(" "))
        clear_btn = QPushButton("🗑️  مسح")
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setStyleSheet(btn_qss(
            COLORS["slate_400"], COLORS["slate_500"], COLORS["slate_700"],
            padding="9px 20px", size=fs(11)
        ))
        clear_btn.clicked.connect(self._clear_filters)
        c.addWidget(clear_btn)
        row2.addLayout(c, 1)

        layout.addLayout(row2)
        return container

    def _lbl(self, text):
        lbl = QLabel(text)
        lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px;
            font-weight: bold;
            color: {COLORS['slate_500']};
            background: transparent;
        """)
        return lbl

    # ========================================================
    #  تبويب المدعوين
    # ========================================================
    def _build_invited_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        # شريط الإجراءات السريع
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        quick_actions = [
            ("✅  دُعي",        "invited",   COLORS["primary"],  COLORS["primary_hover"],  COLORS["primary_pressed"]),
            ("✔️  استجاب",      "responded", COLORS["warning"],  COLORS["warning_hover"],  COLORS["warning_pressed"]),
            ("🎉  حضر",         "attended",  COLORS["success"],  COLORS["success_hover"],  COLORS["success_pressed"]),
            ("❌  رفض/لم يحضر", "refused",   COLORS["danger"],   COLORS["danger_hover"],   COLORS["danger_pressed"]),
            ("🤔  غير معروف",   "unknown",   COLORS["slate_400"], COLORS["slate_500"],     COLORS["slate_700"]),
        ]
        for text, status, bg, hov, pre in quick_actions:
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(btn_qss(bg, hov, pre, padding="9px 16px"))
            b.clicked.connect(lambda _, s=status: self._bulk_set_status(s))
            toolbar.addWidget(b)

        toolbar.addStretch()

        hint = QLabel("💡  حدّد صفوفًا ثم اضغط الزر، أو انقر بزر الفأرة اليمين.")
        hint.setStyleSheet(f"""
            color: {COLORS['slate_500']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            font-style: italic;
        """)
        toolbar.addWidget(hint)

        layout.addLayout(toolbar)

        # الجدول
        self.invited_table = QTableWidget()
        self.invited_table.setColumnCount(7)
        self.invited_table.setHorizontalHeaderLabels([
            "☑️", "الاسم", "الهاتف", "الحالة", "ملاحظة", "أولوية", "آخر تعديل"
        ])
        self.invited_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.invited_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.invited_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.invited_table.verticalHeader().setVisible(False)
        self.invited_table.setStyleSheet(table_qss())
        self.invited_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.invited_table.customContextMenuRequested.connect(
            self._show_invited_context_menu
        )

        # ⭐ ضبط تلقائي للأعمدة
        h = self.invited_table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)   # ☑️
        h.setSectionResizeMode(1, QHeaderView.Interactive)        # الاسم
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)   # الهاتف
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)   # الحالة
        h.setSectionResizeMode(4, QHeaderView.Stretch)            # ملاحظة (تتوسع)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)   # أولوية
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)   # آخر تعديل

        self.invited_table.setColumnWidth(1, 220)

        layout.addWidget(self.invited_table, 1)

        return page

    # ========================================================
    #  تبويب إضافة
    # ========================================================
    def _build_add_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        tip_card = make_card(radius=12)
        tl = QHBoxLayout(tip_card)
        tl.setContentsMargins(18, 12, 18, 12)

        icon = QLabel("💡")
        icon.setStyleSheet("font-size: 22px; background: transparent;")
        tl.addWidget(icon)

        tip = QLabel(
            "استخدم الفلاتر أعلاه لتصفية الأشخاص، ثم حدّد من تريد دعوتهم واضغط «دعوة المحددين»."
        )
        tip.setWordWrap(True)
        tip.setStyleSheet(f"""
            color: {COLORS['primary']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            background: transparent;
        """)
        tl.addWidget(tip, 1)
        layout.addWidget(tip_card)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        select_all_btn = QPushButton("☑️  تحديد الكل")
        select_all_btn.setCursor(Qt.PointingHandCursor)
        select_all_btn.setStyleSheet(btn_qss(
            COLORS["slate_500"], COLORS["slate_700"], COLORS["slate_900"],
            padding="9px 16px"
        ))
        select_all_btn.clicked.connect(self._toggle_select_all_available)
        toolbar.addWidget(select_all_btn)

        unselect_btn = QPushButton("❌  إلغاء التحديد")
        unselect_btn.setCursor(Qt.PointingHandCursor)
        unselect_btn.setStyleSheet(btn_qss(
            COLORS["slate_400"], COLORS["slate_500"], COLORS["slate_700"],
            padding="9px 16px"
        ))
        unselect_btn.clicked.connect(self._unselect_all_available)
        toolbar.addWidget(unselect_btn)

        toolbar.addStretch()

        # ⭐ زر استيراد مدعوين من فعالية سابقة
        import_btn = QPushButton("📋  استيراد من فعالية")
        import_btn.setCursor(Qt.PointingHandCursor)
        import_btn.setMinimumHeight(44)
        import_btn.setStyleSheet(btn_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="12px 20px", size=fs(12)
        ))
        import_btn.setToolTip("نسخ كل المدعوين من فعالية أخرى إلى هذه الفعالية")
        import_btn.clicked.connect(self._import_from_event)
        toolbar.addWidget(import_btn)

        # ⭐ زر دعوة مجموعة كاملة
        group_btn = QPushButton("👥  دعوة مجموعة")
        group_btn.setCursor(Qt.PointingHandCursor)
        group_btn.setMinimumHeight(44)
        group_btn.setStyleSheet(btn_qss(
            COLORS["purple"], COLORS["purple_hover"],
            COLORS["purple_pressed"], padding="12px 20px", size=fs(12)
        ))
        group_btn.setToolTip("دعوة كل أعضاء مجموعة إلى هذه الفعالية")
        group_btn.clicked.connect(self._invite_group)
        toolbar.addWidget(group_btn)

        invite_btn = QPushButton("📨  دعوة المحددين")
        invite_btn.setCursor(Qt.PointingHandCursor)
        invite_btn.setMinimumHeight(44)
        invite_btn.setStyleSheet(btn_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="12px 28px", size=fs(13)
        ))
        invite_btn.clicked.connect(self._invite_selected)
        toolbar.addWidget(invite_btn)

        layout.addLayout(toolbar)

        self.available_table = QTableWidget()
        self.available_table.setColumnCount(7)
        self.available_table.setHorizontalHeaderLabels([
            "☑️", "الاسم", "الهاتف", "المهنة",
            "الحالة الاجتماعية", "التعليم", "العمر"
        ])
        self.available_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.available_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.available_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.available_table.verticalHeader().setVisible(False)
        self.available_table.setStyleSheet(table_qss())
        self.available_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.available_table.customContextMenuRequested.connect(
            self._show_available_context_menu
        )

        # ⭐ ضبط تلقائي للأعمدة
        h = self.available_table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)   # ☑️
        h.setSectionResizeMode(1, QHeaderView.Interactive)        # الاسم
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)   # الهاتف
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)   # المهنة
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)   # الحالة الاجتماعية
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)   # التعليم
        h.setSectionResizeMode(6, QHeaderView.Stretch)            # العمر (تتوسع)

        self.available_table.setColumnWidth(1, 220)

        layout.addWidget(self.available_table, 1)
        return page

    # ========================================================
    #  الشريط السفلي
    # ========================================================
    def _build_footer(self):
        footer = QFrame()
        footer.setFixedHeight(70)
        footer.setStyleSheet(f"""
            QFrame {{
                background: white;
                border-top: 1px solid {COLORS['slate_200']};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(25, 0, 25, 0)
        fl.setSpacing(20)

        self.chips_container = QWidget()
        self.chips_layout = QHBoxLayout(self.chips_container)
        self.chips_layout.setContentsMargins(0, 0, 0, 0)
        self.chips_layout.setSpacing(10)
        fl.addWidget(self.chips_container)

        fl.addStretch()

        close_btn = QPushButton("إغلاق")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setMinimumHeight(42)
        close_btn.setStyleSheet(btn_qss(
            COLORS["slate_500"], COLORS["slate_700"], COLORS["slate_900"],
            padding="10px 30px", size=fs(12)
        ))
        close_btn.clicked.connect(self.reject)
        fl.addWidget(close_btn)

        return footer

    # ========================================================
    #  التحديث
    # ========================================================
    def refresh_all(self):
        try:
            self._refresh_invited()
        except Exception as e:
            traceback.print_exc()
            print(f"[refresh_invited] {e}")

        try:
            self._refresh_available()
        except Exception as e:
            traceback.print_exc()
            print(f"[refresh_available] {e}")

        try:
            self._refresh_chips()
        except Exception as e:
            traceback.print_exc()
            print(f"[refresh_chips] {e}")

    def _refresh_invited(self):
        try:
            rows = invitation_service.get_by_event(self.event_id)
        except Exception as e:
            print(f"[_refresh_invited] {e}")
            rows = []

        self.invited_table.blockSignals(True)
        self.invited_table.clearContents()
        self.invited_table.setRowCount(0)
        self._invited_checkboxes = {}

        for inv in rows:
            r = self.invited_table.rowCount()
            self.invited_table.insertRow(r)

            # Checkbox
            chk = QCheckBox()
            chk_widget = QWidget()
            chk_l = QHBoxLayout(chk_widget)
            chk_l.setContentsMargins(0, 0, 0, 0)
            chk_l.setAlignment(Qt.AlignCenter)
            chk_l.addWidget(chk)
            self.invited_table.setCellWidget(r, 0, chk_widget)
            self._invited_checkboxes[r] = chk
            chk.setProperty("inv_id", inv["id"])

            # ⭐ الاسم (مع علامة المسؤول)
            try:
                person_obj = person_service.get(inv["person_id"])
                display_name = person_service.display_name(person_obj)
            except Exception:
                display_name = inv["person_name"]

            item_name = QTableWidgetItem(display_name)
            item_name.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            item_name.setData(Qt.UserRole, inv["id"])
            self.invited_table.setItem(r, 1, item_name)

            # الهاتف
            item_phone = QTableWidgetItem(inv["person_phone"] or "—")
            item_phone.setTextAlignment(Qt.AlignCenter)
            self.invited_table.setItem(r, 2, item_phone)

            # الحالة (Badge)
            status_key, status_text, bg, fg = self._get_status(inv)
            badge_container = QWidget()
            bl = QHBoxLayout(badge_container)
            bl.setContentsMargins(6, 4, 6, 4)
            bl.setAlignment(Qt.AlignCenter)
            badge = QLabel(status_text)
            badge.setAlignment(Qt.AlignCenter)
            badge.setStyleSheet(f"""
                QLabel {{
                    background-color: {bg};
                    color: {fg};
                    border-radius: 12px;
                    padding: 6px 16px;
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(11)}px;
                    font-weight: bold;
                }}
            """)
            bl.addWidget(badge)
            self.invited_table.setCellWidget(r, 3, badge_container)

            # ملاحظة
            item_note = QTableWidgetItem(inv.get("notes") or "—")
            item_note.setTextAlignment(Qt.AlignCenter)
            self.invited_table.setItem(r, 4, item_note)

            # الأولوية
            priority_map = {"normal": "عادية", "important": "مهمة", "high": "عالية"}
            priority = priority_map.get(inv.get("priority"),
                                        inv.get("priority") or "—")
            item_pri = QTableWidgetItem(priority)
            item_pri.setTextAlignment(Qt.AlignCenter)
            self.invited_table.setItem(r, 5, item_pri)

            # آخر تعديل
            last = inv.get("invite_date") or "—"
            if last and len(last) > 16:
                last = last[:16]
            item_last = QTableWidgetItem(last)
            item_last.setTextAlignment(Qt.AlignCenter)
            self.invited_table.setItem(r, 6, item_last)

        self.invited_table.blockSignals(False)

        # ⭐ ضبط تلقائي لعمود الاسم
        try:
            self.invited_table.resizeColumnToContents(1)
            w = self.invited_table.columnWidth(1)
            if w < 200:
                self.invited_table.setColumnWidth(1, 200)
            elif w > 400:
                self.invited_table.setColumnWidth(1, 400)
        except Exception:
            pass

    def _get_status(self, inv):
        """يعيد (key, text, bg, fg) للحالة."""
        if inv.get("attended"):
            return ("attended", "🎉  حضر",
                    COLORS["success_light"], COLORS["success_dark"])
        if inv.get("responded"):
            return ("responded", "✔️  استجاب",
                    COLORS["warning_light"], COLORS["warning_dark"])
        if inv.get("invited"):
            return ("invited", "✅  تمت الدعوة",
                    COLORS["primary_light"], COLORS["primary"])
        return ("none", "لم يُحدَّد",
                COLORS["slate_100"], COLORS["slate_500"])

    # ========================================================
    def _refresh_available(self):
        try:
            invited = invitation_service.get_by_event(self.event_id)
            invited_ids = {i["person_id"] for i in invited}
            all_persons = person_service.list_all()
            filtered = [
                p for p in all_persons
                if p["id"] not in invited_ids and self._passes_filters(p)
            ]

            self.available_table.blockSignals(True)
            self.available_table.clearContents()
            self.available_table.setRowCount(0)
            self._available_checkboxes = {}

            marital_map = {
                "single": "أعزب/عزباء", "married": "متزوج/متزوجة",
                "divorced": "مطلق/مطلقة", "widowed": "أرمل/أرملة",
            }
            edu_map = {
                "student": "طالب", "employee": "موظف",
                "graduate": "خريج", "other": "أخرى",
            }

            for p in filtered:
                r = self.available_table.rowCount()
                self.available_table.insertRow(r)

                chk = QCheckBox()
                chk_widget = QWidget()
                chk_l = QHBoxLayout(chk_widget)
                chk_l.setContentsMargins(0, 0, 0, 0)
                chk_l.setAlignment(Qt.AlignCenter)
                chk_l.addWidget(chk)
                self.available_table.setCellWidget(r, 0, chk_widget)
                self._available_checkboxes[r] = chk
                chk.setProperty("person_id", p["id"])

                try:
                    age = person_service.age_of(p["id"])
                except Exception:
                    age = None

                # ⭐ الاسم مع علامة
                display_name = person_service.display_name(p)

                values = [
                    display_name,
                    p.get("phone") or "—",
                    p.get("occupation") or "—",
                    marital_map.get(p.get("marital_status"), "—"),
                    edu_map.get(p.get("education_status"), "—"),
                    f"{age}" if age is not None else "—",
                ]
                for c, val in enumerate(values, start=1):
                    item = QTableWidgetItem(str(val))
                    item.setTextAlignment(
                        Qt.AlignRight | Qt.AlignVCenter if c == 1
                        else Qt.AlignCenter
                    )
                    if c == 1:
                        item.setData(Qt.UserRole, p["id"])
                    self.available_table.setItem(r, c, item)

            self.available_table.blockSignals(False)

            # ⭐ ضبط تلقائي لعمود الاسم
            try:
                self.available_table.resizeColumnToContents(1)
                w = self.available_table.columnWidth(1)
                if w < 200:
                    self.available_table.setColumnWidth(1, 200)
                elif w > 400:
                    self.available_table.setColumnWidth(1, 400)
            except Exception:
                pass

            try:
                self.tabs.setTabText(
                    1, f"➕  إضافة مدعوين  ({len(filtered)})"
                )
            except Exception:
                pass

        except Exception as e:
            traceback.print_exc()
            print(f"[_refresh_available] {e}")

    def _passes_filters(self, p):
        try:
            term = self.search_input.text().strip()
            if term:
                term_l = term.lower()
                name = (p.get("full_name") or "").lower()
                phone = (p.get("phone") or "").lower()
                alt = (p.get("alt_phone") or "").lower()
                if (term_l not in name and term_l not in phone
                        and term_l not in alt):
                    return False

            occ = self.occupation_combo.currentData()
            if occ and (p.get("occupation") or "").strip() != occ:
                return False

            edu = self.edu_combo.currentData()
            if edu and p.get("education_status") != edu:
                return False

            mar = self.marital_combo.currentData()
            if mar and p.get("marital_status") != mar:
                return False

            gen = self.gender_combo.currentData()
            if gen and p.get("gender") != gen:
                return False

            age_r = self.age_combo.currentData()
            if age_r:
                try:
                    age = person_service.age_of(p["id"])
                except Exception:
                    age = None
                if age is None:
                    return False
                if not (age_r[0] <= age <= age_r[1]):
                    return False

            eng = self.engagement_combo.currentData()
            if eng and p.get("events_engagement") != eng:
                return False

            resp = self.response_combo.currentData()
            if resp and p.get("invitation_response") != resp:
                return False

            act = self.activities_combo.currentData()
            if act and p.get("activities_participation") != act:
                return False

            return True
        except Exception:
            return True

    # ========================================================
    def _refresh_chips(self):
        while self.chips_layout.count():
            item = self.chips_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        try:
            stats = invitation_service.statistics(event_id=self.event_id)
        except Exception:
            stats = {"total": 0, "invited": 0, "responded": 0, "attended": 0}

        total = stats.get("total", 0)
        invited = stats.get("invited", 0)
        responded = stats.get("responded", 0)
        attended = stats.get("attended", 0)

        chips = [
            ("📊", "الإجمالي",   total,     COLORS["slate_700"],    COLORS["slate_100"]),
            ("✅", "دُعي",        invited,   COLORS["primary"],      COLORS["primary_light"]),
            ("✔️", "استجاب",     responded, COLORS["warning_dark"], COLORS["warning_light"]),
            ("🎉", "حضر",        attended,  COLORS["success_dark"], COLORS["success_light"]),
        ]

        for icon, label, value, fg, bg in chips:
            chip = QLabel(f"{icon}  {label}:  {value}")
            chip.setStyleSheet(f"""
                QLabel {{
                    background-color: {bg};
                    color: {fg};
                    border-radius: 10px;
                    padding: 8px 16px;
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(12)}px;
                    font-weight: bold;
                }}
            """)
            self.chips_layout.addWidget(chip)

    # ========================================================
    #  قائمة يمين — المدعوون
    # ========================================================
    def _show_invited_context_menu(self, pos):
        selected_ids = self._get_selected_invited_ids()
        if not selected_ids:
            item = self.invited_table.itemAt(pos)
            if item:
                self.invited_table.selectRow(item.row())
                selected_ids = self._get_selected_invited_ids()

        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: white;
                border: 1px solid {COLORS['slate_200']};
                border-radius: 10px;
                padding: 6px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px;
                color: {COLORS['slate_900']};
            }}
            QMenu::item {{
                padding: 10px 22px;
                border-radius: 6px;
                min-width: 220px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['primary_light']};
                color: {COLORS['primary']};
            }}
            QMenu::separator {{
                height: 1px;
                background: {COLORS['slate_200']};
                margin: 6px 12px;
            }}
        """)

        title_act = menu.addAction(f"📌  المحددون: {len(selected_ids)} شخص")
        title_act.setEnabled(False)
        menu.addSeparator()

        for icon, text, status in [
            ("✅", "تحديد كـ: تمت الدعوة",       "invited"),
            ("✔️", "تحديد كـ: استجاب",           "responded"),
            ("🎉", "تحديد كـ: حضر",              "attended"),
            ("❌", "تحديد كـ: رفض / لم يحضر",    "refused"),
            ("🤔", "تحديد كـ: غير معروف",         "unknown"),
        ]:
            act = menu.addAction(f"{icon}  {text}")
            act.triggered.connect(lambda _, s=status: self._bulk_set_status(s))

        menu.addSeparator()

        unmark_act = menu.addAction("🔄  إعادة تعيين الحالة")
        unmark_act.triggered.connect(self._bulk_reset_status)

        menu.addSeparator()

        del_act = menu.addAction("🗑️  حذف الدعوات المحددة")
        del_act.triggered.connect(self._bulk_delete)

        menu.exec_(self.invited_table.viewport().mapToGlobal(pos))

    # ========================================================
    #  قائمة يمين — المتاحون
    # ========================================================
    def _show_available_context_menu(self, pos):
        selected_ids = self._get_selected_available_ids()
        if not selected_ids:
            item = self.available_table.itemAt(pos)
            if item:
                self.available_table.selectRow(item.row())
                selected_ids = self._get_selected_available_ids()

        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: white;
                border: 1px solid {COLORS['slate_200']};
                border-radius: 10px;
                padding: 6px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px;
                color: {COLORS['slate_900']};
            }}
            QMenu::item {{
                padding: 10px 22px;
                border-radius: 6px;
                min-width: 220px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['primary_light']};
                color: {COLORS['primary']};
            }}
        """)

        title_act = menu.addAction(f"📌  المحددون: {len(selected_ids)} شخص")
        title_act.setEnabled(False)
        menu.addSeparator()

        invite_act = menu.addAction("📨  دعوة المحددين")
        invite_act.triggered.connect(self._invite_selected)

        menu.exec_(self.available_table.viewport().mapToGlobal(pos))

    # ========================================================
    #  تغيير حالة جماعي
    # ========================================================
    def _bulk_set_status(self, status_key):
        ids = self._get_selected_invited_ids()
        if not ids:
            QMessageBox.information(self, "تنبيه", "لم تختر أي شخص.")
            return

        updates = {
            "invited":   {"invited": 1, "responded": 0, "attended": 0},
            "responded": {"invited": 1, "responded": 1, "attended": 0},
            "attended":  {"invited": 1, "responded": 1, "attended": 1},
            "refused":   {"invited": 1, "responded": 1, "attended": 0},
            "unknown":   {"invited": 0, "responded": 0, "attended": 0},
        }
        data = updates.get(status_key)
        if not data:
            return

        for inv_id in ids:
            try:
                invitation_service.update(inv_id, data)
            except Exception:
                pass

        self.refresh_all()

    def _bulk_reset_status(self):
        ids = self._get_selected_invited_ids()
        if not ids:
            return
        for inv_id in ids:
            try:
                invitation_service.update(inv_id, {
                    "invited": 0, "responded": 0, "attended": 0
                })
            except Exception:
                pass
        self.refresh_all()

    def _bulk_delete(self):
        ids = self._get_selected_invited_ids()
        if not ids:
            QMessageBox.information(self, "تنبيه", "لم تختر أي شخص.")
            return

        reply = QMessageBox.question(
            self, "تأكيد الحذف",
            f"هل تريد حذف {len(ids)} دعوة؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        for inv_id in ids:
            try:
                invitation_service.delete(inv_id)
            except Exception:
                pass
        self.refresh_all()

    # ========================================================
    #  تحديد
    # ========================================================
    def _get_selected_invited_ids(self):
        ids = []
        for r, chk in self._invited_checkboxes.items():
            if chk and chk.isChecked():
                item = self.invited_table.item(r, 1)
                if item:
                    inv_id = item.data(Qt.UserRole)
                    if inv_id:
                        ids.append(inv_id)
        return ids

    def _get_selected_available_ids(self):
        ids = []
        for r, chk in self._available_checkboxes.items():
            if chk and chk.isChecked():
                item = self.available_table.item(r, 1)
                if item:
                    pid = item.data(Qt.UserRole)
                    if pid:
                        ids.append(pid)
        return ids

    def _toggle_select_all_available(self):
        chks = list(self._available_checkboxes.values())
        if not chks:
            return
        target = not chks[0].isChecked()
        for chk in chks:
            chk.setChecked(target)

    def _unselect_all_available(self):
        for chk in self._available_checkboxes.values():
            if chk:
                chk.setChecked(False)

    # ========================================================
    #  دعوة المحددين
    # ========================================================
    def _invite_selected(self):
        ids = self._get_selected_available_ids()
        if not ids:
            QMessageBox.information(self, "تنبيه", "لم تختر أي شخص.")
            return

        added, failed = 0, 0
        for pid in ids:
            try:
                invitation_service.create(self.event_id, pid, {
                    "invited": 1,
                })
                added += 1
            except Exception:
                failed += 1

        self.refresh_all()
        msg = f"✅  تمت دعوة {added} شخصًا."
        if failed:
            msg += f"\n⚠️  فشل {failed}."
        QMessageBox.information(self, "تم", msg)

    # ========================================================
    #  ⭐ استيراد مدعوين من فعالية سابقة
    # ========================================================
    def _import_from_event(self):
        """نسخ مدعوي فعالية أخرى إلى الفعالية الحالية."""
        try:
            events = event_service.list_all()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر قراءة الفعاليات:\n{e}")
            return

        others = [e for e in events if e["id"] != self.event_id]
        if not others:
            QMessageBox.information(
                self, "تنبيه",
                "لا توجد فعاليات أخرى للاستيراد منها."
            )
            return

        labels = [
            f"#{e['id']} — {e['title']}  ({e.get('event_date') or '—'})"
            for e in others
        ]
        item, ok = QInputDialog.getItem(
            self, "استيراد مدعوين",
            "اختر الفعالية المصدر:",
            labels, 0, False
        )
        if not ok or not item:
            return

        idx = labels.index(item)
        src = others[idx]

        # جلب دعوات الفعالية المصدر
        try:
            src_invites = invitation_service.get_by_event(src["id"])
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر قراءة الدعوات:\n{e}")
            return

        if not src_invites:
            QMessageBox.information(
                self, "تنبيه",
                f"لا توجد دعوات في «{src['title']}»."
            )
            return

        # المدعوون الحاليون في هذه الفعالية
        try:
            current_ids = {
                i["person_id"]
                for i in invitation_service.get_by_event(self.event_id)
            }
        except Exception:
            current_ids = set()

        # تأكيد
        reply = QMessageBox.question(
            self, "تأكيد الاستيراد",
            f"سيتم استيراد {len(src_invites)} مدعوًا من:\n"
            f"«{src['title']}»\n\n"
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return

        added, skipped, failed = 0, 0, 0
        for inv in src_invites:
            pid = inv["person_id"]
            if pid in current_ids:
                skipped += 1
                continue
            try:
                # نستورد فقط بيانات الدعوة (بدون حالة الحضور)
                invitation_service.create(self.event_id, pid, {
                    "invited": 1,
                    "priority": inv.get("priority", "normal"),
                    "suitability": inv.get("suitability"),
                })
                added += 1
            except Exception:
                failed += 1

        self.refresh_all()

        msg = f"✅  تمت إضافة {added} مدعوًا من «{src['title']}»."
        if skipped:
            msg += f"\n⏭️  تم تجاوز {skipped} (مدعوون مسبقًا)."
        if failed:
            msg += f"\n⚠️  فشل {failed}."
        QMessageBox.information(self, "تم", msg)

    # ========================================================
    #  ⭐ دعوة كل أعضاء مجموعة
    # ========================================================
    def _invite_group(self):
        """دعوة كل أعضاء مجموعة إلى هذه الفعالية."""
        try:
            from services.group_service import group_service
        except Exception as e:
            QMessageBox.critical(
                self, "خطأ",
                f"تعذّر تحميل خدمة المجموعات:\n{e}"
            )
            return

        try:
            groups = group_service.list_all()
        except Exception as e:
            QMessageBox.critical(self, "خطأ",
                                 f"تعذّر قراءة المجموعات:\n{e}")
            return

        if not groups:
            QMessageBox.information(
                self, "تنبيه",
                "لا توجد مجموعات بعد.\n\n"
                "أنشئ مجموعة من صفحة «🎯 المجموعات» "
                "في القائمة الجانبية."
            )
            return

        labels = [
            f"{g['name']}   ({g.get('members_count', 0)} عضو)   —   "
            f"المسؤول: {g.get('responsible_name') or '—'}"
            for g in groups
        ]
        item, ok = QInputDialog.getItem(
            self, "دعوة مجموعة",
            "اختر المجموعة:",
            labels, 0, False
        )
        if not ok or not item:
            return

        idx = labels.index(item)
        group = groups[idx]

        try:
            member_ids = group_service.get_member_ids(group["id"])
        except Exception:
            member_ids = []

        if not member_ids:
            QMessageBox.information(self, "تنبيه",
                                    "هذه المجموعة فارغة.")
            return

        resp = group.get("responsible_name") or "—"
        reply = QMessageBox.question(
            self, "تأكيد",
            f"دعوة {len(member_ids)} عضوًا من مجموعة "
            f"«{group['name']}» إلى هذه الفعالية؟\n\n"
            f"المسؤول عن المجموعة: {resp}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            current_ids = {
                i["person_id"]
                for i in invitation_service.get_by_event(self.event_id)
            }
        except Exception:
            current_ids = set()

        added, skipped, failed = 0, 0, 0
        for pid in member_ids:
            if pid in current_ids:
                skipped += 1
                continue
            try:
                invitation_service.create(self.event_id, pid, {"invited": 1})
                added += 1
            except Exception:
                failed += 1

        self.refresh_all()

        msg = f"✅  تمت دعوة {added} شخصًا من «{group['name']}»."
        if skipped:
            msg += f"\n⏭️  تم تجاوز {skipped} (مدعوون مسبقًا)."
        if failed:
            msg += f"\n⚠️  فشل {failed}."
        QMessageBox.information(self, "تم", msg)

    # ========================================================
    #  الفلاتر
    # ========================================================
    def _on_filters_changed(self):
        try:
            self._refresh_available()
        except Exception:
            pass

    def _clear_filters(self):
        try:
            self.search_input.clear()
            for c in (self.occupation_combo, self.edu_combo,
                      self.marital_combo, self.gender_combo,
                      self.age_combo, self.engagement_combo,
                      self.response_combo, self.activities_combo):
                c.setCurrentIndex(0)
        except Exception:
            pass

    # ========================================================
    #  اختصارات
    # ========================================================
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.reject()
            return
        if event.key() == Qt.Key_Backspace:
            focus = self.focusWidget()
            if not isinstance(focus, (QLineEdit, QComboBox)):
                self.reject()
                return
        super().keyPressEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        try:
            self.showMaximized()
        except Exception:
            pass


# ============================================================
#  للتشغيل المباشر (اختياري)
# ============================================================
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")

    # اختبار: نفترض وجود فعالية رقم 1
    w = InvitationsWindow(event_id=1)
    w.show()
    sys.exit(app.exec_())