# -*- coding: utf-8 -*-
"""
============================================================
  person_form.py  (نسخة البطاقات الحديثة — ID-Card UI)
  ----------------------------------------------------------
  التغييرات الشكلية:
      - 🆕 تصميم بطاقتين متجاورتين بدل التبويبات.
      - 🆕 دائرة هوية (Avatar) تتلوّن حسب الجنس وتتحدث مع الاسم.
      - 🆕 ظلال ناعمة + تأثير Hover على البطاقات.
      - 🆕 صفوف حقول موحّدة (أيقونة + تسمية + حقل).
  الوظائف السابقة محفوظة كما هي:
      - تخزين الأسماء المركّبة + رقم السجل.
      - التاريخ الذكي + القوائم الديناميكية + شارة المسؤول.
      - زر «إدارة العلاقات» في الشريط السفلي.
============================================================
"""

import sys
import re
from datetime import date as _date

from PyQt5.QtCore import (
    Qt, QDate, QLocale, QPropertyAnimation, QEasingCurve, QRectF,
)
from PyQt5.QtGui import (
    QColor, QFont, QPainter, QPainterPath, QPixmap, QBrush,
    QLinearGradient, QPen,
)
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QLabel, QLineEdit,
    QComboBox, QTextEdit, QPushButton, QMessageBox, QFrame,
    QScrollArea, QCompleter, QCalendarWidget,
    QGraphicsDropShadowEffect,
)

from services.person_service import person_service
from services.family_service import family_service

try:
    from ui.relations_dialog import RelationsDialog
    HAS_RELATIONS_DIALOG = True
except ImportError as e:
    HAS_RELATIONS_DIALOG = False
    RelationsDialog = None
    print(f"[person_form] ⚠️ RelationsDialog غير متاح: {e}")


# ============================================================
#  الألوان والخطوط
# ============================================================
# استيراد الألوان من الملف المركزي
try:
    from ui.main_window_utils import COLORS
except ImportError:
    from main_window_utils import COLORS


FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
LABEL_WIDTH = 120  # عرض التسمية داخل البطاقة


def fs(size):
    return round(size * FONT_SCALE)


DYNAMIC_COMBO_FIELDS = {
    "region":            "المنطقة",
    "occupation":        "المهنة",
    "work_field":        "مجال العمل",
    "education_major":   "الاختصاص",
    "education_stage":   "المرحلة الدراسية",
    "preferred_contact": "وسيلة التواصل",
}


# ============================================================
#  أنماط QSS
# ============================================================
def button_qss(bg, hover, pressed, padding="12px 22px", size=None):
    sz = size or fs(13)
    return f"""
        QPushButton {{
            background-color: {bg}; color: white;
            border: none; border-radius: 8px;
            padding: {padding};
            font-family: "{FONT_FAMILY}";
            font-size: {sz}px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {pressed}; }}
    """


def input_qss():
    return f"""
        QLineEdit, QComboBox, QTextEdit {{
            background-color: white;
            border: 1px solid {COLORS['border']};
            border-radius: 8px;
            padding: 6px 10px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            color: {COLORS['text']};
            min-height: 24px;
        }}
        QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{
            border: 2px solid {COLORS['primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 24px; }}
        QComboBox QAbstractItemView {{
            background-color: white;
            border: 1px solid {COLORS['border']};
            border-radius: 6px; padding: 4px;
            font-size: {fs(12)}px;
            selection-background-color: {COLORS['primary']};
            selection-color: white;
        }}
        QComboBox QAbstractItemView::item {{
            padding: 6px 10px; min-height: 22px;
        }}
    """


def completer_qss():
    return f"""
        QListView {{
            background-color: white;
            border: 1px solid {COLORS['border']};
            border-radius: 6px; padding: 4px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; color: {COLORS['text']};
            outline: none;
        }}
        QListView::item {{ padding: 6px 10px; border-radius: 4px; min-height: 22px; }}
        QListView::item:selected {{ background-color: {COLORS['primary']}; color: white; }}
        QListView::item:hover {{ background-color: {COLORS['primary_light']}; color: {COLORS['primary']}; }}
    """


# ============================================================
#  محلّل التاريخ الذكي
# ============================================================
def _validate_date(y, m, d):
    try:
        _date(y, m, d)
        return (y, m, d)
    except Exception:
        return None


def _normalize_year(y, m, d):
    if y < 100:
        current_yy = _date.today().year % 100
        y = 2000 + y if y <= current_yy + 10 else 1900 + y
    return _validate_date(y, m, d)


def parse_date_flexible(text):
    if not text:
        return None
    text = str(text).strip()
    if not text:
        return None
    m = re.match(r'^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})$', text)
    if m:
        return _validate_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r'^(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{2,4})$', text)
    if m:
        return _normalize_year(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    digits = re.sub(r'\D', '', text)
    if digits == text:
        if len(digits) == 7:
            return _normalize_year(int(digits[3:]), int(digits[1:3]), int(digits[0]))
        if len(digits) == 8:
            return _normalize_year(int(digits[4:]), int(digits[2:4]), int(digits[0:2]))
    return None


# ============================================================
#  حقل التاريخ الذكي (بدون تغيير)
# ============================================================
class DateInput(QWidget):
    def __init__(self, parent=None, placeholder="مثال: 13-3-93 أو 13/03/1993"):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.edit = QLineEdit()
        self.edit.setStyleSheet(input_qss())
        self.edit.setPlaceholderText(placeholder)
        self.edit.setMinimumHeight(38)
        self.edit.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.edit, 1)

        self.btn = QPushButton("📅")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setFixedSize(40, 38)
        self.btn.setStyleSheet(button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="6px 8px"
        ))
        self.btn.setToolTip("اختر التاريخ من التقويم")
        self.btn.clicked.connect(self._open_calendar)
        layout.addWidget(self.btn)

        self.hint = QLabel("")
        self.hint.setVisible(False)

        self._cal = QCalendarWidget(self)
        self._cal.setWindowFlags(Qt.Popup)
        self._cal.setGridVisible(True)
        self._cal.setFirstDayOfWeek(Qt.Saturday)
        self._cal.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        try:
            self._cal.setLocale(QLocale(QLocale.Arabic, QLocale.Lebanon))
        except Exception:
            try:
                self._cal.setLocale(QLocale(QLocale.Arabic))
            except Exception:
                pass
        self._cal.setStyleSheet(f"""
            QCalendarWidget {{ background-color: white;
                border: 2px solid {COLORS['primary']}; border-radius: 10px; }}
            QCalendarWidget QAbstractItemView {{
                background-color: white; color: {COLORS['text']};
                selection-background-color: {COLORS['primary']};
                selection-color: white; outline: none;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; }}
            QCalendarWidget QWidget#qt_calendar_navigationbar {{
                background-color: {COLORS['primary']}; color: white;
                border-top-left-radius: 8px; border-top-right-radius: 8px; }}
            QCalendarWidget QToolButton {{
                background-color: transparent; color: white;
                font-weight: bold; font-size: {fs(12)}px;
                padding: 6px 10px; border: none; border-radius: 4px; }}
            QCalendarWidget QToolButton:hover {{ background-color: {COLORS['primary_hover']}; }}
        """)
        self._cal.clicked.connect(self._on_calendar_click)

    def _on_text_changed(self, text):
        text = text.strip()
        if not text:
            self.hint.setVisible(False)
            return
        parsed = parse_date_flexible(text)
        if parsed:
            y, m, d = parsed
            self.hint.setText(f"✅  {y:04d}-{m:02d}-{d:02d}")
            self.hint.setStyleSheet(f"""
                color: {COLORS['success_pressed']};
                background-color: {COLORS['success_light']};
                border-radius: 4px; padding: 1px 6px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                font-weight: bold;
            """)
        else:
            self.hint.setText("⚠️  صيغة غير صحيحة")
            self.hint.setStyleSheet(f"""
                color: {COLORS['warning_pressed']};
                background-color: {COLORS['warning_light']};
                border-radius: 4px; padding: 1px 6px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                font-weight: bold;
            """)
        self.hint.setVisible(True)

    def _open_calendar(self):
        pos = self.btn.mapToGlobal(self.btn.rect().bottomLeft())
        self._cal.move(pos)
        qd = self.get_qdate()
        if qd and qd.isValid():
            self._cal.setSelectedDate(qd)
            self._cal.setCurrentPage(qd.year(), qd.month())
        else:
            today = QDate.currentDate()
            self._cal.setSelectedDate(today)
            self._cal.setCurrentPage(today.year(), today.month())
        self._cal.show()

    def _on_calendar_click(self, qdate):
        self.edit.setText(qdate.toString("yyyy-MM-dd"))
        self._cal.hide()

    def get_qdate(self):
        parsed = parse_date_flexible(self.edit.text().strip())
        if parsed:
            y, m, d = parsed
            return QDate(y, m, d)
        return None

    def get_normalized(self):
        parsed = parse_date_flexible(self.edit.text().strip())
        if not parsed:
            return None
        y, m, d = parsed
        return f"{y:04d}-{m:02d}-{d:02d}"

    def get_text(self):
        return self.edit.text().strip()

    def setText(self, text):
        self.edit.setText("" if text is None else str(text))

    def setFocus(self):
        self.edit.setFocus()

    def clear(self):
        self.edit.clear()


# ============================================================
#  🆕 AvatarWidget — دائرة الهوية البصرية
# ============================================================
class AvatarWidget(QWidget):
    """دائرة أنيقة تعرض الأحرف الأولى، وتتلون حسب الجنس."""

    def __init__(self, size=110, parent=None):
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self._initials = "؟"
        self._gender = None
        self.setAttribute(Qt.WA_TranslucentBackground)

    def set_initials(self, text):
        text = (text or "").strip()
        if not text:
            self._initials = "؟"
        else:
            parts = text.split()
            if len(parts) >= 2:
                self._initials = parts[0][0] + parts[-1][0]
            else:
                self._initials = text[:2]
        self.update()

    def set_gender(self, gender):
        self._gender = gender
        self.update()

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        size = self._size
        m = 3
        outer = QRectF(m, m, size - m * 2, size - m * 2)

        grad = QLinearGradient(0, 0, size, size)
        if self._gender == "female":
            grad.setColorAt(0, QColor("#F472B6"))
            grad.setColorAt(1, QColor("#BE185D"))
        elif self._gender == "male":
            grad.setColorAt(0, QColor("#60A5FA"))
            grad.setColorAt(1, QColor("#1E40AF"))
        else:
            grad.setColorAt(0, QColor("#94A3B8"))
            grad.setColorAt(1, QColor("#334155"))

        # حلقة خارجية بيضاء
        painter.setBrush(QBrush(QColor("white")))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(outer)

        # الدائرة الداخلية المتدرجة
        inner = outer.adjusted(5, 5, -5, -5)
        painter.setBrush(QBrush(grad))
        painter.drawEllipse(inner)

        # الأحرف الأولى
        font = QFont(FONT_FAMILY, int(inner.width() / 3.2))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(QColor("white")))
        painter.drawText(inner, Qt.AlignCenter, self._initials)


# ============================================================
#  🆕 PersonCard — بطاقة هوية بظل وتدرّج
# ============================================================
class PersonCard(QFrame):
    """بطاقة بيضاء بزوايا دائرية، رأس متدرّج، وظل يتفاعل مع Hover."""

    def __init__(self, icon, title, subtitle="",
                 accent=COLORS["primary"], parent=None):
        super().__init__(parent)
        self._accent = accent
        self._build(icon, title, subtitle)
        self._install_shadow()
        self._install_hover()

    @staticmethod
    def _lighten(hex_color, amount=30):
        return QColor(hex_color).lighter(100 + amount).name()

    def _build(self, icon, title, subtitle):
        self.setObjectName("PersonCard")
        self.setStyleSheet(f"""
            QFrame#PersonCard {{
                background-color: white;
                border-radius: 18px;
                border: 1px solid {COLORS['border']};
            }}
        """)
        main = QVBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        # ── رأس البطاقة (تدرّج) ──
        header = QFrame()
        header.setFixedHeight(60)
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {self._accent},
                    stop:1 {self._lighten(self._accent)});
                border-top-left-radius: 18px;
                border-top-right-radius: 18px;
            }}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 8, 18, 8)
        hl.setSpacing(10)

        icon_lbl = QLabel(icon)
        icon_lbl.setStyleSheet("font-size: 24px; background: transparent;")
        hl.addWidget(icon_lbl)

        txt_col = QVBoxLayout()
        txt_col.setSpacing(0)
        t1 = QLabel(title)
        t1.setStyleSheet(f"""
            color: white; background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
        """)
        txt_col.addWidget(t1)
        if subtitle:
            t2 = QLabel(subtitle)
            t2.setStyleSheet("""
                color: rgba(255,255,255,0.85); background: transparent;
                font-size: 11px;
            """)
            txt_col.addWidget(t2)
        hl.addLayout(txt_col)
        hl.addStretch()
        main.addWidget(header)

        # ── منطقة المحتوى ──
        self._content = QWidget()
        self._content.setStyleSheet("background: transparent;")
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(18, 16, 18, 18)
        self._content_layout.setSpacing(10)
        main.addWidget(self._content, 1)

    def content_layout(self):
        return self._content_layout

    def _install_shadow(self):
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 35))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)
        self._shadow = shadow

    def _install_hover(self):
        self._hover_anim = QPropertyAnimation(self._shadow, b"blurRadius", self)
        self._hover_anim.setDuration(200)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)

    def enterEvent(self, e):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._shadow.blurRadius())
        self._hover_anim.setEndValue(35)
        self._hover_anim.start()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._shadow.blurRadius())
        self._hover_anim.setEndValue(20)
        self._hover_anim.start()
        super().leaveEvent(e)


# ============================================================
#  قوائم القيم
# ============================================================
GENDERS = [("— غير محدد —", None), ("ذكر", "male"), ("أنثى", "female")]
MARITAL_STATUS = [
    ("— غير محدد —", None), ("أعزب/عزباء", "single"),
    ("متزوج/متزوجة", "married"), ("مطلق/مطلقة", "divorced"),
    ("أرمل/أرملة", "widowed"),
]
EDUCATION_STATUS = [
    ("— غير محدد —", None), ("طالب", "student"),
    ("موظف", "employee"), ("خريج", "graduate"), ("أخرى", "other"),
]
CONTACT_EASE = [
    ("— غير محدد —", None), ("سهلة", "easy"),
    ("متوسطة", "medium"), ("صعبة", "hard"),
]
EVENTS_ENGAGEMENT = [
    ("غير معروف", "unknown"), ("مرتفع", "high"),
    ("متوسط", "medium"), ("منخفض", "low"),
]
INVITATION_RESPONSE = [
    ("غير معروف", "unknown"), ("غالبًا يستجيب", "always"),
    ("أحيانًا يستجيب", "sometimes"), ("نادرًا يستجيب", "rarely"),
]
ACTIVITIES_PARTICIPATION = [
    ("غير معروف", "unknown"), ("نشط", "active"),
    ("متوسط", "medium"), ("محدود", "limited"),
]
INITIATIVES_CONTRIBUTION = [
    ("غير معروف", "unknown"), ("يشارك", "yes"),
    ("يشارك أحيانًا", "sometimes"), ("لا يشارك", "no"),
]


# ============================================================
#  النموذج الرئيسي
# ============================================================
class PersonForm(QDialog):

    def __init__(self, parent=None, person_id=None):
        super().__init__(parent)
        self.person_id = person_id
        self.is_edit = person_id is not None

        self.setWindowTitle("✏️  تعديل بيانات شخص" if self.is_edit
                            else "➕  إضافة شخص جديد")
        self.setMinimumSize(1100, 750)
        self.resize(1280, 850)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")

        self.widgets = {}
        self._families_map = {}
        self._families_by_id = {}

        self._dynamic_values_cache = {}
        self._load_dynamic_values_cache()

        self._build_ui()
        self._refresh_family_completer()

        if self.is_edit:
            self._load_person()

    # ── تحميل القيم الديناميكية (بدون تغيير) ──
    def _load_dynamic_values_cache(self):
        try:
            bulk = person_service.get_distinct_values_bulk(
                list(DYNAMIC_COMBO_FIELDS.keys())
            )
            for key in DYNAMIC_COMBO_FIELDS:
                self._dynamic_values_cache[key] = list(
                    bulk.get(key, []) or []
                )
        except Exception as e:
            print(f"[dynamic values bulk] {e}")
            for key in DYNAMIC_COMBO_FIELDS:
                try:
                    vals = person_service.get_distinct_values(key)
                    self._dynamic_values_cache[key] = list(vals or [])
                except Exception as e2:
                    print(f"[dynamic values fallback] {key}: {e2}")
                    self._dynamic_values_cache[key] = []

    # ========================================================
    #  🆕 بناء الواجهة — بطاقتان بدل التبويبات
    # ========================================================
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── الترويسة (بتدرّج) ──
        root.addWidget(self._build_header())

        # ── منطقة البطاقات (قابلة للتمرير) ──
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
        )
        scroll_content = QWidget()
        scroll_content.setStyleSheet(f"background: {COLORS['bg']};")
        scroll_layout = QHBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(20, 20, 20, 20)
        scroll_layout.setSpacing(18)

        self._personal_card = PersonCard(
            "🪪", "الهوية الشخصية", "البيانات الأساسية",
            COLORS["primary"],
        )
        self._build_personal_card(self._personal_card.content_layout())
        scroll_layout.addWidget(self._personal_card, 1)

        self._pro_card = PersonCard(
            "💼", "المسار والتفاعل", "التعليم، المهنة، التواصل",
            COLORS["purple"],
        )
        self._build_pro_card(self._pro_card.content_layout())
        scroll_layout.addWidget(self._pro_card, 1)

        scroll.setWidget(scroll_content)
        root.addWidget(scroll, 1)

        # ── الشريط السفلي ──
        root.addWidget(self._build_footer())

    def _build_header(self):
        header_frame = QFrame()
        header_frame.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['sidebar']},
                    stop:0.6 #2D3E56,
                    stop:1 {COLORS['primary_pressed']});
            }}
        """)
        hl = QHBoxLayout(header_frame)
        hl.setContentsMargins(28, 16, 28, 16)
        hl.setSpacing(14)

        icon_wrap = QFrame()
        icon_wrap.setFixedSize(46, 46)
        icon_wrap.setStyleSheet("""
            QFrame {
                background-color: rgba(255,255,255,0.15);
                border-radius: 23px;
                border: 1px solid rgba(255,255,255,0.25);
            }
        """)
        iw = QHBoxLayout(icon_wrap)
        iw.setContentsMargins(0, 0, 0, 0)
        self.header_icon = QLabel("✏️" if self.is_edit else "➕")
        self.header_icon.setAlignment(Qt.AlignCenter)
        self.header_icon.setStyleSheet(f"""
            color: white; background: transparent; font-size: {fs(18)}px;
        """)
        iw.addWidget(self.header_icon)
        hl.addWidget(icon_wrap)

        txt_col = QVBoxLayout()
        txt_col.setSpacing(2)
        self.header = QLabel("تعديل بيانات شخص" if self.is_edit
                             else "إضافة شخص جديد")
        self.header.setStyleSheet(f"""
            color: white; background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(17)}px; font-weight: bold;
        """)
        txt_col.addWidget(self.header)

        self.header_sub = QLabel(
            "أدخل البيانات ثم اضغط حفظ" if not self.is_edit
            else "عدّل البيانات ثم اضغط حفظ"
        )
        self.header_sub.setStyleSheet("""
            color: rgba(255,255,255,0.75); background: transparent;
            font-size: 11px;
        """)
        txt_col.addWidget(self.header_sub)
        hl.addLayout(txt_col)
        hl.addStretch()

        self.header_star = QLabel("⭐  عضو فريق")
        self.header_star.setStyleSheet(f"""
            color: {COLORS['star']};
            background: {COLORS['star_light']};
            border-radius: 10px; padding: 6px 14px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
        """)
        self.header_star.setVisible(False)
        hl.addWidget(self.header_star, alignment=Qt.AlignVCenter)

        return header_frame

    def _build_footer(self):
        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['card']};
                border-top: 1px solid {COLORS['border']};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(24, 14, 24, 14)
        fl.setSpacing(12)
        fl.addStretch()

        self.relations_btn = QPushButton("🔗  إدارة العلاقات")
        self.relations_btn.setCursor(Qt.PointingHandCursor)
        self.relations_btn.setMinimumHeight(46)
        self.relations_btn.setMinimumWidth(190)
        self.relations_btn.setStyleSheet(button_qss(
            COLORS["purple"], COLORS["purple_hover"],
            COLORS["purple_pressed"], padding="10px 28px",
        ))
        self.relations_btn.clicked.connect(self._open_relations_dialog)
        fl.addWidget(self.relations_btn)

        cancel_btn = QPushButton("❌  إلغاء")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setMinimumHeight(46)
        cancel_btn.setMinimumWidth(140)
        cancel_btn.setStyleSheet(button_qss(
            "#94A3B8", "#CBD5E1", "#64748B", padding="10px 30px",
        ))
        cancel_btn.clicked.connect(self.reject)
        fl.addWidget(cancel_btn)

        save_btn = QPushButton("💾  حفظ البيانات")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setMinimumHeight(46)
        save_btn.setMinimumWidth(180)
        save_btn.setStyleSheet(button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="10px 34px",
        ))
        save_btn.clicked.connect(self.save)
        fl.addWidget(save_btn)

        return footer

    # ========================================================
    #  🆕 محتوى البطاقة الشخصية
    # ========================================================
    def _build_personal_card(self, layout):
        # ── Avatar + الاسم ──
        avatar_row = QHBoxLayout()
        avatar_row.setSpacing(16)

        self._avatar = AvatarWidget(100)
        avatar_row.addWidget(self._avatar)

        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        self.name_preview = QLabel("—")
        self.name_preview.setStyleSheet(f"""
            color: {COLORS['text']}; background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(17)}px; font-weight: bold;
        """)
        name_col.addWidget(self.name_preview)
        name_sub = QLabel("الاسم الكامل")
        name_sub.setStyleSheet(f"""
            color: {COLORS['text_muted']}; background: transparent;
            font-size: {fs(10)}px;
        """)
        name_col.addWidget(name_sub)
        name_col.addStretch()
        avatar_row.addLayout(name_col, 1)
        layout.addLayout(avatar_row)

        layout.addWidget(self._divider())

        # ── حقول الاسم ──
        self.first_name_input = self._simple_input(
            "مثال: محمد   أو   عبد الله")
        self.first_name_input.textChanged.connect(self._on_name_changed)
        layout.addWidget(self._field_row(
            "👤", "الاسم الأول", self.first_name_input, required=True))

        self.father_name_input = self._simple_input("مثال: أحمد")
        self.father_name_input.textChanged.connect(self._on_name_changed)
        layout.addWidget(self._field_row(
            "👨", "اسم الأب", self.father_name_input))

        self.family_name_input = self._simple_input("اسم العائلة...")
        self.family_name_input.textChanged.connect(self._on_family_name_changed)
        layout.addWidget(self._field_row(
            "🏠", "اسم العائلة", self.family_name_input))

        self.family_hint = QLabel("")
        self.family_hint.setWordWrap(True)
        self.family_hint.setVisible(False)
        layout.addWidget(self.family_hint)

        layout.addWidget(self._divider())

        # ── رقم السجل + التاريخ + الجنس + الحالة ──
        self.registration_input = self._simple_input("مثال: 123")
        layout.addWidget(self._field_row(
            "📋", "رقم السجل", self.registration_input))

        self._add_card_field(layout, "🎂", "تاريخ الميلاد",
                             "birth_date", "date")
        self._add_card_field(layout, "⚧", "الجنس",
                             "gender", "combo", choices=GENDERS)
        self._add_card_field(layout, "💑", "الحالة الاجتماعية",
                             "marital_status", "combo",
                             choices=MARITAL_STATUS)

        layout.addWidget(self._divider())

        # ── التواصل ──
        self._add_card_field(layout, "📱", "رقم الهاتف",
                             "phone", placeholder="03123456")
        self._add_card_field(layout, "☎️", "هاتف بديل", "alt_phone")
        self._add_card_field(layout, "📍", "العنوان", "address")
        self._add_card_field(layout, "🗺️", "المنطقة",
                             "region", "combo_dynamic",
                             placeholder="اكتب أو اختر...")

        layout.addStretch()

        # ربط تغيير الجنس بتلوين الـ Avatar
        g_widget = self.widgets.get("gender")
        if isinstance(g_widget, QComboBox):
            g_widget.currentIndexChanged.connect(self._update_avatar_gender)

    # ========================================================
    #  🆕 محتوى بطاقة المسار والتفاعل
    # ========================================================
    def _build_pro_card(self, layout):
        # ── قسم التعليم ──
        layout.addWidget(self._section_label("🎓", "التعليم والمهنة"))

        self._add_card_field(layout, "📚", "الحالة التعليمية",
                             "education_status", "combo",
                             choices=EDUCATION_STATUS)
        self._add_card_field(layout, "🏫", "المدرسة/الجامعة",
                             "school_university",
                             placeholder="الجامعة اللبنانية")
        self._add_card_field(layout, "🎯", "الاختصاص",
                             "education_major", "combo_dynamic",
                             placeholder="هندسة معلوماتية")
        self._add_card_field(layout, "📖", "المرحلة الدراسية",
                             "education_stage", "combo_dynamic",
                             placeholder="السنة الثالثة")

        layout.addWidget(self._divider())

        self._add_card_field(layout, "💼", "المهنة الحالية",
                             "occupation", "combo_dynamic",
                             placeholder="مهندس برمجيات")
        self._add_card_field(layout, "🏢", "مكان العمل", "workplace")
        self._add_card_field(layout, "🔧", "مجال العمل",
                             "work_field", "combo_dynamic",
                             placeholder="تقنية المعلومات")

        layout.addWidget(self._divider())

        # ── قسم التواصل والتفاعل ──
        layout.addWidget(self._section_label("📞", "التواصل والتفاعل"))

        self._add_card_field(layout, "💬", "وسيلة التواصل المفضلة",
                             "preferred_contact", "combo_dynamic",
                             placeholder="واتساب، هاتف...")
        self._add_card_field(layout, "☎️", "سهولة التواصل",
                             "contact_ease", "combo",
                             choices=CONTACT_EASE)
        self._add_card_field(layout, "📅", "آخر تواصل",
                             "last_contact", "date")

        self._add_card_field(layout, "🎉", "التفاعل مع الفعاليات",
                             "events_engagement", "combo",
                             choices=EVENTS_ENGAGEMENT, default="unknown")
        self._add_card_field(layout, "✉️", "الاستجابة للدعوات",
                             "invitation_response", "combo",
                             choices=INVITATION_RESPONSE, default="unknown")
        self._add_card_field(layout, "🏃", "المشاركة في الأنشطة",
                             "activities_participation", "combo",
                             choices=ACTIVITIES_PARTICIPATION,
                             default="unknown")
        self._add_card_field(layout, "🤝", "المساهمة في المبادرات",
                             "initiatives_contribution", "combo",
                             choices=INITIATIVES_CONTRIBUTION,
                             default="unknown")

        layout.addWidget(self._divider())

        self._add_card_field(layout, "📝", "ملاحظات عامة",
                             "notes", "text_area", height=70,
                             placeholder="أي ملاحظات مفيدة...")

        layout.addStretch()

    # ========================================================
    #  🆕 أدوات بناء عناصر البطاقة
    # ========================================================
    def _divider(self):
        d = QFrame()
        d.setFixedHeight(1)
        d.setStyleSheet(f"background: {COLORS['border']}; border: none;")
        return d

    def _section_label(self, icon, title):
        lbl = QLabel(f"  {icon}   {title}")
        lbl.setStyleSheet(f"""
            color: {COLORS['primary_pressed']};
            background-color: {COLORS['primary_light']};
            border-radius: 8px; padding: 7px 12px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        """)
        return lbl

    def _simple_input(self, placeholder):
        w = QLineEdit()
        w.setStyleSheet(input_qss())
        w.setPlaceholderText(placeholder)
        w.setMinimumHeight(36)
        return w

    def _field_row(self, icon, label, widget, required=False):
        """صف موحّد: أيقونة + تسمية + ويدجت."""
        container = QFrame()
        container.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['bg']};
                border-radius: 10px;
                border: 1px solid {COLORS['border']};
            }}
        """)
        row = QHBoxLayout(container)
        row.setContentsMargins(12, 6, 12, 6)
        row.setSpacing(8)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedWidth(24)
        icon_lbl.setStyleSheet(
            f"font-size: {fs(14)}px; background: transparent; border: none;"
        )
        row.addWidget(icon_lbl)

        lbl = QLabel()
        if required:
            lbl.setText(
                f"{label}  "
                f"<span style='color:{COLORS['danger']}'>*</span>"
            )
            lbl.setTextFormat(Qt.RichText)
        else:
            lbl.setText(label)
        lbl.setFixedWidth(LABEL_WIDTH)
        lbl.setStyleSheet(f"""
            color: {COLORS['text_muted']};
            background: transparent; border: none;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
        """)
        row.addWidget(lbl)
        row.addWidget(widget, 1)
        return container

    def _add_card_field(self, layout, icon, label, key,
                        kind="text", choices=None, default=None,
                        required=False, placeholder="", height=70):
        widget = self._create_widget_for(
            kind, key, choices, default, placeholder, height)
        layout.addWidget(
            self._field_row(icon, label, widget, required=required))
        if kind == "date" and hasattr(widget, "hint"):
            wrap = QWidget()
            hl = QHBoxLayout(wrap)
            hl.setContentsMargins(48, 0, 12, 0)
            hl.addWidget(widget.hint)
            hl.addStretch()
            layout.addWidget(wrap)
        return widget

    def _create_widget_for(self, kind, key, choices, default,
                           placeholder, height=70):
        widget = None
        if kind == "text":
            widget = QLineEdit()
            widget.setStyleSheet(input_qss())
            widget.setPlaceholderText(placeholder)
            widget.setMinimumHeight(36)
            self.widgets[key] = widget
        elif kind == "combo":
            widget = QComboBox()
            widget.setStyleSheet(input_qss())
            widget.setMinimumHeight(36)
            for ar, code in (choices or []):
                widget.addItem(ar, code)
            if default is not None:
                idx = widget.findData(default)
                if idx >= 0:
                    widget.setCurrentIndex(idx)
            self.widgets[key] = widget
        elif kind == "combo_dynamic":
            widget = QComboBox()
            widget.setEditable(True)
            widget.setStyleSheet(input_qss())
            widget.setMinimumHeight(36)
            widget.setInsertPolicy(QComboBox.NoInsert)
            if placeholder:
                widget.lineEdit().setPlaceholderText(placeholder)
            if key in DYNAMIC_COMBO_FIELDS:
                widget.setToolTip(
                    f"اكتب «{DYNAMIC_COMBO_FIELDS[key]}» "
                    "أو اختر من القيم السابقة."
                )
            for v in self._dynamic_values_cache.get(key, []):
                widget.addItem(v)
            comp = QCompleter(
                [widget.itemText(i) for i in range(widget.count())], self)
            comp.setCaseSensitivity(Qt.CaseInsensitive)
            comp.setFilterMode(Qt.MatchContains)
            comp.setCompletionMode(QCompleter.PopupCompletion)
            comp.setMaxVisibleItems(15)
            comp.popup().setStyleSheet(completer_qss())
            widget.setCompleter(comp)
            self.widgets[key] = widget
        elif kind == "date":
            widget = DateInput()
            self.widgets[key] = widget
        elif kind == "text_area":
            widget = QTextEdit()
            widget.setStyleSheet(input_qss())
            widget.setMinimumHeight(height)
            widget.setPlaceholderText(placeholder)
            self.widgets[key] = widget
        return widget

    # ========================================================
    #  🆕 تحديثات تفاعلية (Avatar + معاينة)
    # ========================================================
    def _on_name_changed(self):
        self._update_name_preview()
        if hasattr(self, "_avatar"):
            first = self.first_name_input.text().strip()
            family = self.family_name_input.text().strip()
            self._avatar.set_initials(
                " ".join([p for p in [first, family] if p])
            )

    def _update_avatar_gender(self):
        if not hasattr(self, "_avatar"):
            return
        g = self.widgets.get("gender")
        if isinstance(g, QComboBox):
            self._avatar.set_gender(g.currentData())

    def _update_name_preview(self):
        first = self.first_name_input.text().strip()
        father = self.father_name_input.text().strip()
        family = self.family_name_input.text().strip()
        parts = [p for p in [first, father, family] if p]
        self.name_preview.setText(" ".join(parts) if parts else "—")

    # ========================================================
    #  نافذة العلاقات
    # ========================================================
    def _open_relations_dialog(self):
        if not HAS_RELATIONS_DIALOG:
            QMessageBox.warning(
                self, "ميزة غير متاحة",
                "لم يتم العثور على ملف ui/relations_dialog.py"
            )
            return
        if self.person_id is None:
            reply = QMessageBox.question(
                self, "الشخص غير محفوظ",
                "لا يمكن إدارة العلاقات قبل حفظ الشخص.\n\n"
                "هل تريد حفظ البيانات الآن؟",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
            )
            if reply != QMessageBox.Yes:
                return
            if not self._save_basic_data():
                return
        try:
            dlg = RelationsDialog(self, person_id=self.person_id)
            dlg.exec_()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                                 f"تعذّر فتح نافذة العلاقات:\n{e}")

    def _save_basic_data(self) -> bool:
        first = self.first_name_input.text().strip()
        father_name = self.father_name_input.text().strip()
        family_name = self.family_name_input.text().strip()
        if not first:
            QMessageBox.warning(self, "تنبيه", "الاسم الأول مطلوب")
            self.first_name_input.setFocus()
            return False
        birth_input = self.widgets.get("birth_date")
        if isinstance(birth_input, DateInput):
            txt = birth_input.get_text()
            if txt and not birth_input.get_normalized():
                QMessageBox.warning(
                    self, "تنبيه",
                    "صيغة تاريخ الميلاد غير صحيحة.\n"
                    "أمثلة: 13-3-93 أو 13/03/1993"
                )
                return False
        full_name = self._build_full_name(first, father_name, family_name)
        data = {
            "full_name": full_name,
            "first_name": first or None,
            "father_name": father_name or None,
            "family_name": family_name or None,
            "registration_number": self.registration_input.text().strip() or None,
        }
        for key, widget in self.widgets.items():
            data[key] = self._widget_value(widget)
        try:
            if self.is_edit:
                person_service.update(self.person_id, data)
                pid = self.person_id
            else:
                pid = person_service.create(data)
                self.person_id = pid
                self.is_edit = True
                self.header.setText("تعديل بيانات شخص")
                self.header_icon.setText("✏️")
                self.header_sub.setText("عدّل البيانات ثم اضغط حفظ")
                self.setWindowTitle("✏️  تعديل بيانات شخص")
        except ValueError as e:
            QMessageBox.warning(self, "تنبيه", str(e))
            return False
        except Exception as e:
            QMessageBox.critical(self, "خطأ في الحفظ", str(e))
            return False
        self._reload_dynamic_combos_after_save(data)
        try:
            self._save_family(pid, family_name)
        except Exception as e:
            print(f"[_save_basic_data] family error: {e}")
        return True

    # ========================================================
    #  أدوات موحّدة
    # ========================================================
    @staticmethod
    def _widget_value(widget):
        if isinstance(widget, QLineEdit):
            v = widget.text().strip()
            return v or None
        if isinstance(widget, QTextEdit):
            v = widget.toPlainText().strip()
            return v or None
        if isinstance(widget, DateInput):
            return widget.get_normalized()
        if isinstance(widget, QComboBox):
            if widget.isEditable():
                v = widget.currentText().strip()
                return v or None
            return widget.currentData()
        return None

    @staticmethod
    def _set_widget_value(widget, value):
        if value is None:
            return
        if isinstance(widget, QLineEdit):
            widget.setText(str(value))
        elif isinstance(widget, QTextEdit):
            widget.setPlainText(str(value))
        elif isinstance(widget, DateInput):
            widget.setText(str(value))
        elif isinstance(widget, QComboBox):
            if widget.isEditable():
                widget.setCurrentText(str(value))
            else:
                idx = widget.findData(value)
                if idx >= 0:
                    widget.setCurrentIndex(idx)

    def _refresh_family_completer(self):
        try:
            families = family_service.list_all()
        except Exception:
            families = []
        self._families_map = {f["name"]: f["id"] for f in families}
        self._families_by_id = {f["id"]: f["name"] for f in families}
        names = sorted(self._families_map.keys())
        comp = QCompleter(names, self)
        comp.setCaseSensitivity(Qt.CaseInsensitive)
        comp.setFilterMode(Qt.MatchContains)
        comp.setCompletionMode(QCompleter.PopupCompletion)
        comp.setMaxVisibleItems(12)
        comp.popup().setStyleSheet(completer_qss())
        self.family_name_input.setCompleter(comp)

    def _on_family_name_changed(self, text):
        text = text.strip()
        self._update_name_preview()
        # تحديث الأحرف الأولى للـ Avatar
        if hasattr(self, "_avatar"):
            first = self.first_name_input.text().strip()
            self._avatar.set_initials(
                " ".join([p for p in [first, text] if p])
            )
        if not text:
            self.family_hint.setVisible(False)
            return
        if text in self._families_map:
            self.family_hint.setText(f"✅  عائلة موجودة: «{text}»")
            self.family_hint.setStyleSheet(f"""
                background-color: {COLORS['success_light']};
                color: {COLORS['success_pressed']};
                border-radius: 6px; padding: 6px 10px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                font-weight: bold;
            """)
        else:
            similar = [n for n in self._families_map.keys()
                       if text in n or n in text][:5]
            if similar:
                self.family_hint.setText(
                    f"💡  عائلات مشابهة: «{'»، «'.join(similar)}»")
                self.family_hint.setStyleSheet(f"""
                    background-color: {COLORS['primary_light']};
                    color: {COLORS['primary_pressed']};
                    border-radius: 6px; padding: 6px 10px;
                    font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                """)
            else:
                self.family_hint.setText(
                    f"⚠️  عائلة جديدة: «{text}» — ستُنشأ عند الحفظ.")
                self.family_hint.setStyleSheet(f"""
                    background-color: {COLORS['warning_light']};
                    color: {COLORS['warning_pressed']};
                    border-radius: 6px; padding: 6px 10px;
                    font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                """)
        self.family_hint.setVisible(True)

    def _reload_dynamic_combos_after_save(self, data):
        try:
            for key in DYNAMIC_COMBO_FIELDS:
                v = data.get(key)
                if not v:
                    continue
                widget = self.widgets.get(key)
                if not isinstance(widget, QComboBox) or not widget.isEditable():
                    continue
                if widget.findText(v) < 0:
                    widget.insertItem(0, v)
                    comp = widget.completer()
                    if comp:
                        model = comp.model()
                        if hasattr(model, "setStringList"):
                            model.setStringList(
                                [widget.itemText(i)
                                 for i in range(widget.count())])
        except Exception as e:
            print(f"[_reload_dynamic_combos_after_save] {e}")

    def _build_full_name(self, first, father, family):
        parts = [p for p in [first, father, family] if p and p.strip()]
        return " ".join(parts)

    def _extract_name_parts(self, person):
        first = (person.get("first_name") or "").strip()
        father = (person.get("father_name") or "").strip()
        family = (person.get("family_name") or "").strip()
        if first or family:
            return first, father, family
        full_name = (person.get("full_name") or "").strip()
        if not full_name:
            return "", "", ""
        parts = full_name.split()
        known = set()
        try:
            for f in family_service.list_all():
                known.add(f["name"])
        except Exception:
            pass
        if len(parts) == 1:
            return parts[0], "", ""
        if len(parts) == 2:
            if parts[-1] in known:
                return parts[0], "", parts[1]
            return parts[0], parts[1], ""
        if parts[-1] in known:
            rem = parts[:-1]
            if len(rem) == 1:
                return rem[0], "", parts[-1]
            return rem[0], " ".join(rem[1:]), parts[-1]
        return parts[0], parts[1], " ".join(parts[2:])

    def _load_person(self):
        p = person_service.get(self.person_id)
        if not p:
            QMessageBox.critical(self, "خطأ", "لم يتم العثور على الشخص")
            self.reject()
            return

        if person_service.is_team_member(self.person_id):
            self.header_star.setVisible(True)

        first = (p.get("first_name") or "").strip()
        father = (p.get("father_name") or "").strip()
        family = (p.get("family_name") or "").strip()
        if not first and not family:
            first, father, family = self._extract_name_parts(p)
        if not family and self.person_id:
            try:
                fams = family_service.families_of(self.person_id)
                if fams:
                    family = fams[0]["name"]
            except Exception:
                pass

        self.first_name_input.setText(first)
        self.father_name_input.setText(father)
        self.family_name_input.setText(family)
        self.registration_input.setText(p.get("registration_number") or "")

        for key, widget in self.widgets.items():
            value = p.get(key)
            if value is None:
                continue
            self._set_widget_value(widget, value)

        self._update_name_preview()
        self._on_name_changed()
        self._update_avatar_gender()

    def save(self):
        first = self.first_name_input.text().strip()
        father_name = self.father_name_input.text().strip()
        family_name = self.family_name_input.text().strip()

        if not first:
            QMessageBox.warning(self, "تنبيه", "الاسم الأول مطلوب")
            self.first_name_input.setFocus()
            return

        birth_input = self.widgets.get("birth_date")
        if isinstance(birth_input, DateInput):
            txt = birth_input.get_text()
            if txt and not birth_input.get_normalized():
                QMessageBox.warning(
                    self, "تنبيه",
                    "صيغة تاريخ الميلاد غير صحيحة.\n"
                    "أمثلة: 13-3-93 أو 13/03/1993"
                )
                return

        full_name = self._build_full_name(first, father_name, family_name)
        data = {
            "full_name": full_name,
            "first_name": first or None,
            "father_name": father_name or None,
            "family_name": family_name or None,
            "registration_number":
                self.registration_input.text().strip() or None,
        }
        for key, widget in self.widgets.items():
            data[key] = self._widget_value(widget)

        try:
            if self.is_edit:
                person_service.update(self.person_id, data)
                pid = self.person_id
            else:
                pid = person_service.create(data)
                self.person_id = pid
                self.is_edit = True
        except ValueError as e:
            QMessageBox.warning(self, "تنبيه", str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, "خطأ في الحفظ", str(e))
            return

        self._reload_dynamic_combos_after_save(data)
        try:
            self._save_family(pid, family_name)
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "تنبيه", f"خطأ في العائلة:\n{e}")

        QMessageBox.information(self, "تم", "✅ تم حفظ البيانات بنجاح")
        self.accept()

    def _save_family(self, pid, family_name):
        family_name = (family_name or "").strip()
        if not family_name:
            return
        if family_name in self._families_map:
            self._attach_to_family(pid, self._families_map[family_name])
            return
        try:
            new_id = family_service.create(family_name)
            self._attach_to_family(pid, new_id)
            self._families_map[family_name] = new_id
        except ValueError:
            fam = family_service.get_by_name(family_name)
            if fam:
                self._attach_to_family(pid, fam["id"])

    def _attach_to_family(self, pid, fam_id, role=None):
        if role is None:
            role = "member"
        existing = {f["id"] for f in family_service.families_of(pid)}
        if fam_id in existing:
            return
        family_service.add_member(fam_id, pid, role)


# ============================================================
#  للتشغيل المباشر
# ============================================================
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")
    form = PersonForm()
    form.show()
    sys.exit(app.exec_())