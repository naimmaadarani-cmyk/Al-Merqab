# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/dialog_builder.py — v17 + باركود تكيّفي بالعرض
------------------------------------------------------------
  ✅ 3 بطاقات (أمامية + خلفية + ذكية)
  ✅ أزرار شفافة (Glassmorphism) + RTL كامل
  ✅ حفظ الملاحظات يُطلق رفعاً سحابياً تلقائياً
  ✅ يعتمد بالكامل على قاموس COLORS المركزي
  ✅ الباركود PDF417 صغير في رأس البطاقة الأولى
     (تحت الاسم، بجانب الصورة الشخصية)
  ✅ إصلاح الحروف العربية في الباركود:
     - ensure_ascii=True → يحوّل العربية إلى \\uXXXX
  ✅ 🆕 تكييف ذكي للباركود:
     - العرض: بين 200 و 400 بكسل (حد أدنى وأقصى)
     - الطول: يتبع النسبة الطبيعية تلقائياً (لا قيد ثابت)
============================================================
"""

from PyQt5.QtCore import Qt, QPoint, QTime, QTimer
from PyQt5.QtGui import QPainter, QPixmap, QColor, QTextOption
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QBoxLayout, QWidget, QScrollArea,
    QFrame, QLabel, QPushButton, QFileDialog, QMessageBox,
    QGraphicsDropShadowEffect, QPlainTextEdit, QApplication,
)
from PyQt5.QtPrintSupport import QPrinter
from pathlib import Path
from io import BytesIO

from ui.main_window_utils import COLORS

print("[PROFILE-DIALOG] v17 width-adaptive barcode version loaded ✅")


WALLPAPER = Path(__file__).resolve().parent.parent / "_pics" / "wall_1.jpeg"


from .profile_theme import build_profile_qss
from .data_loader import load_profile_data
from .header_builder import build_header
from .stats_builder import build_stats_row
from .footer_builder import build_footer
from .family_tree_builder import build_family_tree_section
from . import detail_sections as detail
from . import sections_builder as sb


# ═══════════════════════════════════════════════════════════
#  دالة مساعدة لتحديد اللون المناسب للثيم
# ═══════════════════════════════════════════════════════════
def _get_accent_colors(dark=False):
    try:
        from .. import theme_manager
        current = theme_manager.current()
    except Exception:
        current = "dark" if dark else "light"

    if current == "light":
        return "#047857", "#D1FAE5"
    elif current == "corporate":
        return "#3B82F6", "rgba(59, 130, 246, 0.15)"
    else:
        return "#10B981", "rgba(16, 185, 129, 0.15)"


# ═══════════════════════════════════════════════════════════
#  حوار يرسم صورة الخلفية خلف كل شيء
# ═══════════════════════════════════════════════════════════
class _ProfileDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._wallpaper_pix = None
        if WALLPAPER.exists():
            pix = QPixmap(str(WALLPAPER))
            if not pix.isNull():
                self._wallpaper_pix = pix

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._wallpaper_pix is not None:
            painter = QPainter(self)
            scaled = self._wallpaper_pix.scaled(
                self.size(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            x = max(0, (self.width() - scaled.width()) // 2)
            y = max(0, (self.height() - scaled.height()) // 2)
            painter.drawPixmap(x, y, scaled)
            painter.end()


# ═══════════════════════════════════════════════════════════
#  شريط العنوان
# ═══════════════════════════════════════════════════════════
class _ProfileTitleBar(QFrame):
    def __init__(self, dialog, person=None, parent=None):
        super().__init__(parent)
        self._dialog = dialog
        self._press_pos = None
        self.setObjectName("TitleBar")
        self.setFixedHeight(60)

        hl = QHBoxLayout(self)
        hl.setContentsMargins(15, 0, 15, 0)
        hl.setSpacing(10)

        logo = QLabel()
        logo.setObjectName("ProfileTitleBarLogo")
        logo.setFixedSize(40, 40)
        logo.setAlignment(Qt.AlignCenter)
        loaded = False
        try:
            from ui.main_window_utils import LOGO_PATH
            if LOGO_PATH.exists():
                pix = QPixmap(str(LOGO_PATH))
                if not pix.isNull():
                    logo.setPixmap(pix.scaled(
                        38, 38, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    loaded = True
        except Exception:
            pass
        if not loaded:
            logo.setText("🌳")
            logo.setStyleSheet(
                "font-size: 24px; background: transparent; border: none;")
        hl.addWidget(logo)

        full_name = (person or {}).get("full_name") or "ملف شخصي"
        title = QLabel(f"بطاقة: {full_name}")
        title.setObjectName("BarTitle")
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hl.addWidget(title)
        hl.addStretch()

        info_parts = []
        if person:
            if person.get("registration_number"):
                info_parts.append(
                    f"رقم السجل: {person['registration_number']}")
            if person.get("region"):
                info_parts.append(str(person["region"]))
        if info_parts:
            info = QLabel("  •  ".join(info_parts))
            info.setObjectName("ProfileTitleBarInfo")
            info.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            hl.addWidget(info)
            sep = QLabel("│")
            sep.setObjectName("ProfileTitleBarSep")
            hl.addWidget(sep)

        self.clock_label = QLabel("--:--")
        self.clock_label.setObjectName("ProfileTitleBarClock")
        self.clock_label.setAlignment(Qt.AlignCenter)
        hl.addWidget(self.clock_label)
        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self._tick_clock)
        self._clock_timer.start(1000)
        self._tick_clock()
        hl.addSpacing(10)

        def ctrl_btn(text, slot, tooltip, name):
            b = QPushButton(text)
            b.setObjectName(name)
            b.setFixedSize(44, 38)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tooltip)
            b.clicked.connect(slot)
            return b

        hl.addWidget(ctrl_btn(
            "−", dialog.showMinimized, "تصغير", "WindowCtrl"))
        self.max_btn = ctrl_btn(
            "□", self._toggle_maximize, "تكبير / استعادة", "WindowCtrl")
        hl.addWidget(self.max_btn)
        hl.addWidget(ctrl_btn(
            "×", dialog.close, "إغلاق", "WindowClose"))

    def _tick_clock(self):
        try:
            self.clock_label.setText(QTime.currentTime().toString("hh:mm AP"))
        except Exception:
            pass

    def _toggle_maximize(self):
        if self._dialog.isMaximized():
            self._dialog.showNormal()
            self.max_btn.setText("□")
        else:
            self._dialog.showMaximized()
            self.max_btn.setText("❐")

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press_pos = (event.globalPos()
                               - self._dialog.frameGeometry().topLeft())
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._press_pos is not None and event.buttons() & Qt.LeftButton:
            if self._dialog.isMaximized():
                self._dialog.showNormal()
                self.max_btn.setText("□")
                self._press_pos = QPoint(self._dialog.width() // 2,
                                         event.pos().y())
            self._dialog.move(event.globalPos() - self._press_pos)
            event.accept()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._press_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._toggle_maximize()
            event.accept()
        super().mouseDoubleClickEvent(event)


# ═══════════════════════════════════════════════════════════
#  دوال مساعدة لبناء الصفوف و RTL
# ═══════════════════════════════════════════════════════════
def _apply_rtl_to_plain_text_edit(text_edit):
    """تطبيق RTL على QPlainTextEdit بشكل صحيح (QTextOption)."""
    opt = QTextOption()
    opt.setAlignment(Qt.AlignRight | Qt.AlignAbsolute)
    try:
        opt.setTextDirection(Qt.RightToLeft)
    except Exception:
        pass
    try:
        text_edit.document().setDefaultTextOption(opt)
    except Exception as e:
        print(f"[apply_rtl_to_plain_text_edit] {e}")
    text_edit.setLayoutDirection(Qt.RightToLeft)


def _section_title(icon, text, dark=False):
    color, bg = _get_accent_colors(dark)
    lbl = QLabel(f"  {icon}   {text}")
    lbl.setStyleSheet(f"""
        color: {color};
        background-color: {bg};
        font-size: 13px;
        font-weight: 800;
        padding: 6px 15px;
        border-radius: 8px;
    """)
    return lbl


def _add_row(layout, label, value, dark=False, force=False):
    if not force and (value is None or value == "" or value == "-"):
        return

    display = str(value) if value not in (None, "") else "-"

    row = QWidget()
    row.setStyleSheet("background: transparent;")
    h = QHBoxLayout(row)
    h.setContentsMargins(4, 2, 4, 2)
    h.setSpacing(8)

    l = QLabel(f"{label}:")
    l.setStyleSheet(
        f"color: {COLORS['text_muted']}; font-size: 16px; font-weight: 600; "
        f"background: transparent;")
    l.setFixedWidth(130)
    l.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    h.addWidget(l)

    v = QLabel(display)
    v.setStyleSheet(
        f"color: {COLORS['text']}; font-size: 15px; font-weight: 600; "
        f"background: transparent;")
    v.setWordWrap(True)
    v.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    v.setTextInteractionFlags(Qt.TextSelectableByMouse)
    h.addWidget(v, 1)

    layout.addWidget(row)


def _add_divider(layout, dark=False):
    line = QFrame()
    line.setStyleSheet(f"background: {COLORS['border']}; border: none;")
    line.setFixedHeight(1)
    layout.addWidget(line)


# ═══════════════════════════════════════════════════════════
#  باركود PDF417 — تجهيز البيانات (ASCII آمن للعربية)
# ═══════════════════════════════════════════════════════════
def _prepare_barcode_data(person, data):
    """
    يجهّز النص الذي سيُوضع داخل الباركود.

    الحل النهائي لمشكلة الحروف العربية:

    السبب الجذري:
        مكتبة pdf417gen تحوّل النص إلى بايتات UTF-8، لكنها لا تضيف
        ECI (Extended Channel Interpretation) إلى الباركود. عند المسح،
        يفترض القارئ الترميز الافتراضي ISO-8859-1 (Latin-1)، فيعرض
        البايتات العربية كرموز غريبة (مثل "Ø£Ø­Ù…Ø¯" بدلاً من "أحمد").

    الحل:
        استخدام ensure_ascii=True في json.dumps — يحوّل كل حرف عربي
        إلى تسلسل ASCII بصيغة \\uXXXX (مثل \\u0623\\u062d\\u0645\\u062f).
        هذا النص يحتوي فقط أحرف ASCII، فيقرأه أي ماسح بشكل صحيح.

    يُعيد: (text, mode) حيث mode = "compact" | "minimal"
    """
    import json

    compact = {
        "id": person.get("id"),
        "name": person.get("full_name"),
        "first": person.get("first_name"),
        "father": person.get("father_name"),
        "family": person.get("family_name"),
        "mother": person.get("mother_name"),
        "reg": person.get("registration_number"),
        "gender": person.get("gender"),
        "birth": person.get("birth_date"),
        "marital": person.get("marital_status"),
        "phone": person.get("phone"),
        "alt": person.get("alt_phone"),
        "region": person.get("region"),
        "address": person.get("address"),
        "edu_status": person.get("education_status"),
        "school": person.get("school_university"),
        "major": person.get("education_major"),
        "stage": person.get("education_stage"),
        "occupation": person.get("occupation"),
        "workplace": person.get("workplace"),
        "work_field": person.get("work_field"),
        "notes": person.get("notes"),
    }
    compact = {k: v for k, v in compact.items() if v not in (None, "")}

    compact_json = json.dumps(
        compact, ensure_ascii=True, separators=(",", ":")
    )
    if len(compact_json.encode("utf-8")) <= 1500:
        return compact_json, "compact"

    minimal = {
        "id": person.get("id"),
        "name": person.get("full_name"),
        "reg": person.get("registration_number"),
        "phone": person.get("phone"),
    }
    minimal = {k: v for k, v in minimal.items() if v not in (None, "")}
    return json.dumps(
        minimal, ensure_ascii=True, separators=(",", ":")
    ), "minimal"


# ═══════════════════════════════════════════════════════════
#  باركود PDF417 — النسخة الصغيرة للرأس
# ═══════════════════════════════════════════════════════════
def _build_pdf417_barcode_small(text: str):
    """
    نسخة صغيرة الحجم من الباركود للعرض في رأس البطاقة.
    تُعيد QPixmap أو None إذا فشلت.
    """
    try:
        import pdf417gen
    except ImportError:
        print("[PDF417 small] ❌ مكتبة pdf417gen غير مثبتة")
        print("         شغّل: pip install pdf417gen pillow")
        return None

    try:
        data_bytes = len(text.encode("utf-8"))

        if data_bytes <= 200:
            columns, security_level = 8, 1
        elif data_bytes <= 500:
            columns, security_level = 10, 2
        else:
            columns, security_level = 12, 2

        codes = pdf417gen.encode(
            text,
            columns=columns,
            security_level=security_level,
        )
        image = pdf417gen.render_image(
            codes,
            scale=2,
            ratio=2,
            padding=4,
        )

        buf = BytesIO()
        image.save(buf, format="PNG")
        pix = QPixmap()
        pix.loadFromData(buf.getvalue())

        if pix.isNull():
            print("[PDF417 small] ❌ فشل تحويل الصورة إلى QPixmap")
            return None
        return pix

    except Exception as e:
        print(f"[PDF417 small] ❌ خطأ في توليد الباركود: {e}")
        return None


def _make_small_barcode_label(person, data):
    """
    يبني QLabel صغيراً يحتوي باركود PDF417 جاهزاً للإدراج في الرأس.

    🆕 تكييف تلقائي بالعرض فقط:
        - العرض:
            • الحد الأقصى: 400 بكسل (لا يتجاوزه — يحمي تصميم البطاقة)
            • الحد الأدنى: 200 بكسل (لا يقل — يضمن الرؤية والمسح)
            • بينهما: يُستخدم الحجم الطبيعي كما هو (أفضل جودة)
        - الطول: يتبع النسبة الطبيعية تلقائياً (لا قيد ثابت)

    يُعيد None إذا فشل توليد الباركود.
    """
    try:
        bc_text, bc_mode = _prepare_barcode_data(person, data)
        bc_pix = _build_pdf417_barcode_small(bc_text)
        if bc_pix is None:
            return None

        # ═══════════════════════════════════════════════════════
        #  🆕 نطاق العرض — يمكنك تعديل القيم بحرية
        # ═══════════════════════════════════════════════════════
        MAX_W = 400   # عرض أقصى (لا يتجاوز)
        MIN_W = 200   # عرض أدنى (لا يقل)
        # الطول: يتبع النسبة الطبيعية (KeepAspectRatio)
        # ═══════════════════════════════════════════════════════

        w, h = bc_pix.width(), bc_pix.height()

        if w > MAX_W:
            # ── عريض جداً → تصغير العرض إلى 400، الطول يتبع النسبة ──
            scaled = bc_pix.scaled(
                MAX_W, 99999,  # ارتفاع كبير جداً → KeepAspectRatio يحدده تلقائياً
                Qt.KeepAspectRatio, Qt.SmoothTransformation,
            )
            size_mode = "down"

        elif w < MIN_W:
            # ── نحيف جداً → تكبير العرض إلى 200، الطول يتبع النسبة ──
            scaled = bc_pix.scaled(
                MIN_W, 99999,
                Qt.KeepAspectRatio, Qt.FastTransformation,
            )
            size_mode = "up"

        else:
            # ── العرض ضمن النطاق → الحجم الطبيعي (أفضل جودة) ──
            scaled = bc_pix
            size_mode = "natural"

        lbl = QLabel()
        lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        lbl.setPixmap(scaled)
        lbl.setStyleSheet("""
            QLabel {
                background: white;
                border: 1px solid #E5E7EB;
                border-radius: 6px;
                padding: 4px;
            }
        """)
        lbl.setFixedHeight(scaled.height() + 8)
        lbl.setToolTip(
            "امسح هذا الباركود لقراءة بيانات الشخص.\n"
            "يتضمن: الاسم، رقم السجل، الهاتف، التعليم، المهنة، وغيرها.\n\n"
            "ملاحظة: النص المُخزَّن بصيغة JSON بترميز ASCII آمن "
            "(الحروف العربية تُعرض كـ \\uXXXX) لضمان قراءتها على أي ماسح."
        )

        # 🆕 سجل تشخيصي
        print(
            f"[barcode] mode={bc_mode} | "
            f"natural={w}x{h} → final={scaled.width()}x{scaled.height()} "
            f"({size_mode}; width range: {MIN_W}–{MAX_W})"
        )

        return lbl

    except Exception as e:
        print(f"[make_small_barcode_label] ❌ {e}")
        return None


# ═══════════════════════════════════════════════════════════
#  (محفوظ للاستخدام المستقبلي) باركود PDF417 — النسخة الكبيرة
# ═══════════════════════════════════════════════════════════
def _build_pdf417_barcode(text: str):
    """
    نسخة كبيرة الحجم (احتياطية للاستخدام في التصدير أو الطباعة الكاملة).
    غير مستخدمة حالياً في الواجهة.
    """
    try:
        import pdf417gen
    except ImportError:
        print("[PDF417] ❌ مكتبة pdf417gen غير مثبتة")
        return None

    try:
        data_bytes = len(text.encode("utf-8"))

        if data_bytes <= 200:
            columns = 6
            security_level = 2
        elif data_bytes <= 500:
            columns = 8
            security_level = 3
        elif data_bytes <= 800:
            columns = 10
            security_level = 3
        else:
            columns = 12
            security_level = 2

        codes = pdf417gen.encode(
            text,
            columns=columns,
            security_level=security_level,
        )
        image = pdf417gen.render_image(
            codes,
            scale=3,
            ratio=3,
            padding=10,
        )

        buf = BytesIO()
        image.save(buf, format="PNG")
        pix = QPixmap()
        pix.loadFromData(buf.getvalue())

        if pix.isNull():
            return None
        return pix

    except Exception as e:
        print(f"[PDF417] ❌ خطأ في توليد الباركود: {e}")
        return None


# ═══════════════════════════════════════════════════════════
#  جسم البطاقة الأمامية (بدون الباركود — انتقل للرأس)
# ═══════════════════════════════════════════════════════════
def _build_front_body(person, data, dark=False):
    body = QWidget()
    body.setObjectName("ProfileContent")
    body.setStyleSheet("background: transparent;")

    v = QVBoxLayout(body)
    v.setContentsMargins(18, 14, 18, 16)
    v.setSpacing(6)

    v.addWidget(_section_title("👤", "المعلومات الشخصية", dark))
    v.addSpacing(4)

    _add_row(v, "الاسم الأول", person.get("first_name"), dark)
    _add_row(v, "اسم الأب", person.get("father_name"), dark)
    _add_row(v, "اسم العائلة", person.get("family_name"), dark)
    _add_row(v, "اسم الأم", person.get("mother_name"), dark)
    _add_row(v, "رقم السجل", person.get("registration_number"), dark, force=True)
    _add_row(v, "الجنس",
             {"male": "ذكر", "female": "أنثى"}.get(person.get("gender")),
             dark, force=True)
    _add_row(v, "تاريخ الميلاد", person.get("birth_date"), dark, force=True)
    _add_row(v, "العمر",
             f"{data.get('age')} سنة" if data.get('age') is not None else None,
             dark, force=True)
    gender = person.get("gender")
    marital = person.get("marital_status")
    marital_label = {
        "single": "عزباء" if gender == "female" else "أعزب",
        "married": "متزوجة" if gender == "female" else "متزوج",
        "divorced": "مطلقة" if gender == "female" else "مطلق",
        "widowed": "أرملة" if gender == "female" else "أرمل",
    }.get(marital)
    _add_row(v, "الحالة الاجتماعية", marital_label, dark)

    try:
        from services.relationship_service import relationship_service
        spouse_rows = relationship_service.get_spouses(person["id"])
    except Exception:
        spouse_rows = []
    spouse_name = (spouse_rows[0].get("full_name")
                   if spouse_rows else None)
    if spouse_name:
        spouse_title = "اسم الزوجة" if gender == "male" else "اسم الزوج"
        _add_row(v, spouse_title, spouse_name, dark, force=True)
    else:
        fallback = "عزباء" if gender == "female" else "أعزب"
        _add_row(v, "الزوج/الزوجة", fallback, dark)

    _add_divider(v, dark)

    v.addWidget(_section_title("📞", "معلومات التواصل", dark))
    v.addSpacing(4)

    _add_row(v, "الهاتف", person.get("phone"), dark, force=True)
    _add_row(v, "هاتف بديل", person.get("alt_phone"), dark)
    _add_row(v, "وسيلة مفضلة", person.get("preferred_contact"), dark)
    _add_row(v, "سهولة التواصل", {
        "easy": "سهلة", "medium": "متوسطة", "hard": "صعبة",
    }.get(person.get("contact_ease")), dark)
    _add_row(v, "آخر تواصل", person.get("last_contact"), dark)
    _add_row(v, "المنطقة", person.get("region"), dark)
    _add_row(v, "العنوان", person.get("address"), dark)

    v.addStretch()
    return body


# ═══════════════════════════════════════════════════════════
#  جسم البطاقة الخلفية
# ═══════════════════════════════════════════════════════════
def _build_back_body(person, data, dark=False):
    body = QWidget()
    body.setObjectName("ProfileContent")
    body.setStyleSheet("background: transparent;")

    v = QVBoxLayout(body)
    v.setContentsMargins(18, 14, 18, 16)
    v.setSpacing(6)

    stats = build_stats_row(data)
    if stats is not None:
        v.addWidget(stats)
        v.addSpacing(4)

    v.addWidget(_section_title("🎓", "التعليم", dark))
    v.addSpacing(4)
    _add_row(v, "الحالة التعليمية", {
        "student": "طالب", "employee": "موظف",
        "graduate": "خريج", "other": "أخرى",
    }.get(person.get("education_status")), dark)
    _add_row(v, "المدرسة/الجامعة", person.get("school_university"), dark)
    _add_row(v, "الاختصاص", person.get("education_major"), dark)
    _add_row(v, "المرحلة", person.get("education_stage"), dark)

    _add_divider(v, dark)

    v.addWidget(_section_title("💼", "المهنة", dark))
    v.addSpacing(4)
    _add_row(v, "المهنة الحالية", person.get("occupation"), dark, force=True)
    _add_row(v, "مكان العمل", person.get("workplace"), dark)
    _add_row(v, "مجال العمل", person.get("work_field"), dark)

    _add_divider(v, dark)

    v.addWidget(_section_title("👨‍👩‍👧", "روابط العائلة", dark))
    v.addSpacing(4)
    father = (data.get("father") or {})
    mother = (data.get("mother") or {})
    _add_row(v, "الأب",
             father.get("full_name") or person.get("father_name"), dark)
    _add_row(v, "الأم",
             mother.get("full_name") or person.get("mother_name"), dark)
    _add_row(v, "الإخوة", len(data.get("siblings") or []) or None, dark)
    _add_row(v, "الأبناء", len(data.get("children") or []) or None, dark)
    _add_row(v, "الأزواج", len(data.get("spouses") or []) or None, dark)
    families = data.get("families") or []
    if families:
        _add_row(v, "العائلات",
                 "، ".join(f["name"] for f in families), dark)

    _add_divider(v, dark)

    v.addWidget(_section_title("📊", "التفاعل المجتمعي", dark))
    v.addSpacing(4)
    _add_row(v, "التفاعل", {
        "high": "مرتفع", "medium": "متوسط",
        "low": "منخفض", "unknown": "غير معروف",
    }.get(person.get("events_engagement")), dark)
    _add_row(v, "الاستجابة", {
        "always": "دائماً", "sometimes": "أحياناً",
        "rarely": "نادراً", "unknown": "غير معروف",
    }.get(person.get("invitation_response")), dark)
    _add_row(v, "الأنشطة", {
        "active": "نشطة", "medium": "متوسطة",
        "limited": "محدودة", "unknown": "غير معروف",
    }.get(person.get("activities_participation")), dark)
    _add_row(v, "المبادرات", {
        "yes": "نعم", "sometimes": "أحياناً",
        "no": "لا", "unknown": "غير معروف",
    }.get(person.get("initiatives_contribution")), dark)

    v.addStretch()
    return body


# ═══════════════════════════════════════════════════════════
#  بناء نص كامل للنسخ
# ═══════════════════════════════════════════════════════════
def _build_copy_text(person, data):
    lines = []
    sep = "=" * 50
    lines.append(sep)
    lines.append(f"بطاقة: {person.get('full_name') or '—'}")
    lines.append(sep)
    lines.append("")

    def add(label, value):
        if value is not None and value != "":
            lines.append(f"{label}: {value}")

    def section(name):
        lines.append("")
        lines.append(f"── {name} ──")

    section("📋 المعلومات الشخصية")
    add("معرّف", f"#{person.get('id', '-')}")
    add("الاسم الكامل", person.get("full_name"))
    add("الاسم الأول", person.get("first_name"))
    add("اسم الأب", person.get("father_name"))
    add("اسم العائلة", person.get("family_name"))
    add("اسم الأم", person.get("mother_name"))
    add("رقم السجل", person.get("registration_number"))
    add("الجنس", {"male": "ذكر", "female": "أنثى"}.get(person.get("gender")))
    add("تاريخ الميلاد", person.get("birth_date"))
    if data.get("age") is not None:
        add("العمر", f"{data['age']} سنة")
    add("الحالة الاجتماعية", {
        "single": "أعزب/عزباء",
        "married": "متزوج/متزوجة",
        "divorced": "مطلق/مطلقة",
        "widowed": "أرمل/أرملة",
    }.get(person.get("marital_status")))

    section("📞 التواصل")
    add("الهاتف", person.get("phone"))
    add("هاتف بديل", person.get("alt_phone"))
    add("وسيلة مفضلة", person.get("preferred_contact"))
    add("سهولة التواصل", {
        "easy": "سهلة", "medium": "متوسطة", "hard": "صعبة",
    }.get(person.get("contact_ease")))
    add("آخر تواصل", person.get("last_contact"))
    add("المنطقة", person.get("region"))
    add("العنوان", person.get("address"))

    section("🎓 التعليم والمهنة")
    add("الحالة التعليمية", {
        "student": "طالب", "employee": "موظف",
        "graduate": "خريج", "other": "أخرى",
    }.get(person.get("education_status")))
    add("المدرسة/الجامعة", person.get("school_university"))
    add("الاختصاص", person.get("education_major"))
    add("المرحلة", person.get("education_stage"))
    add("المهنة", person.get("occupation"))
    add("مكان العمل", person.get("workplace"))
    add("مجال العمل", person.get("work_field"))

    section("👨‍👩‍👧 العائلة")
    father = (data.get("father") or {})
    mother = (data.get("mother") or {})
    add("الأب", father.get("full_name") or person.get("father_name"))
    add("الأم", mother.get("full_name") or person.get("mother_name"))
    add("عدد الإخوة", len(data.get("siblings") or []))
    add("عدد الأبناء", len(data.get("children") or []))
    add("عدد الأزواج", len(data.get("spouses") or []))
    families = data.get("families") or []
    if families:
        add("العائلات", "، ".join(f["name"] for f in families))

    section("📊 التفاعل المجتمعي")
    add("مستوى التفاعل", {
        "high": "مرتفع", "medium": "متوسط",
        "low": "منخفض", "unknown": "غير معروف",
    }.get(person.get("events_engagement")))
    add("الاستجابة للدعوات", {
        "always": "دائماً", "sometimes": "أحياناً",
        "rarely": "نادراً", "unknown": "غير معروف",
    }.get(person.get("invitation_response")))
    add("المشاركة", {
        "active": "نشطة", "medium": "متوسطة",
        "limited": "محدودة", "unknown": "غير معروف",
    }.get(person.get("activities_participation")))
    add("المبادرات", {
        "yes": "نعم", "sometimes": "أحياناً",
        "no": "لا", "unknown": "غير معروف",
    }.get(person.get("initiatives_contribution")))

    section("🎖️ العضوية والنشاط")
    add("عضو فريق", "نعم" if data.get("is_team") else "لا")
    add("مسؤول عام", "نعم" if data.get("is_global") else "لا")
    add("عدد الأدوار", len(data.get("roles") or []))
    add("فعاليات مسؤول عنها", len(data.get("team_events") or []))
    add("مناصب الفريق", len(data.get("team_assignments") or []))
    add("مواقع مسجلة", len(data.get("locations") or []))
    add("دعوات", len(data.get("invitations") or []))
    add("المجموعة", data.get("group_name"))

    if person.get("notes"):
        section("📝 ملاحظات")
        lines.append(person.get("notes"))

    lines.append("")
    lines.append(sep)
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════
#  رأس البطاقة الثالثة (بنفس الأخضر) + RTL
# ═══════════════════════════════════════════════════════════
def _build_smart_header():
    header = QFrame()
    header.setObjectName("ProfileHeader")
    header.setFixedHeight(64)
    header.setLayoutDirection(Qt.RightToLeft)

    hl = QHBoxLayout(header)
    hl.setContentsMargins(24, 10, 24, 10)
    hl.setSpacing(10)

    logo = QLabel("📋")
    logo.setStyleSheet("font-size: 22px; background: transparent;")
    hl.addWidget(logo)

    title = QLabel("البطاقة الذكية  —  نسخ وحفظ")
    title.setStyleSheet(
        "color: white; font-size: 15px; font-weight: 700; "
        "background: transparent;")
    title.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    hl.addWidget(title)
    hl.addStretch()

    return header


# ═══════════════════════════════════════════════════════════
#  البطاقة الثالثة — نسخ + حفظ تلقائي للسحابة
# ═══════════════════════════════════════════════════════════
def _build_smart_card(person, data, dialog, dark=False):
    """
    البطاقة الثالثة: نسخ + معاينة + ملاحظات + حفظ مع رفع سحابي تلقائي.
    """
    header = _build_smart_header()

    body = QWidget()
    body.setObjectName("ProfileContent")
    body.setStyleSheet("background: transparent;")
    body.setLayoutDirection(Qt.RightToLeft)

    v = QVBoxLayout(body)
    v.setContentsMargins(18, 14, 18, 16)
    v.setSpacing(10)
    v.setDirection(QBoxLayout.TopToBottom)

    color, bg = _get_accent_colors(dark)
    btn_bg = bg
    btn_hover = color
    btn_press = color
    btn_border = color
    btn_color = color

    soft_btn_qss = f"""
        QPushButton {{
            background-color: {btn_bg};
            color: {btn_color};
            border: 1px solid {btn_border};
            border-radius: 10px;
            padding: 10px 16px;
            font-family: "Segoe UI";
            font-size: 15px;
            font-weight: 700;
            text-align: right;
            padding-right: 20px;
        }}
        QPushButton:hover {{
            background-color: {btn_hover};
            color: white;
        }}
        QPushButton:pressed {{
            background-color: {btn_press};
        }}
        QPushButton:disabled {{
            color: {btn_color};
            background-color: {btn_bg};
        }}
    """

    copy_btn = QPushButton("📋  نسخ كل البيانات")
    copy_btn.setCursor(Qt.PointingHandCursor)
    copy_btn.setMinimumHeight(42)
    copy_btn.setLayoutDirection(Qt.RightToLeft)
    copy_btn.setStyleSheet(soft_btn_qss)
    copy_btn.setToolTip(
        "ينسخ كل بيانات الشخص للحافظة — جاهزة للصق في أي محرر نصوص."
    )

    def _copy():
        try:
            text = _build_copy_text(person, data)
            QApplication.clipboard().setText(text)
            copy_btn.setText("✅  تم النسخ بنجاح")
            QTimer.singleShot(
                1800,
                lambda: copy_btn.setText("📋  نسخ كل البيانات")
            )
        except Exception as e:
            QMessageBox.warning(
                dialog, "خطأ", f"تعذّر النسخ:\n{e}"
            )

    copy_btn.clicked.connect(_copy)
    v.addWidget(copy_btn)

    preview_lbl = QLabel("👁️  معاينة البيانات:")
    preview_lbl.setStyleSheet(f"""
        color: {COLORS['text_muted']};
        font-family: "Segoe UI";
        font-size: 13px;
        font-weight: 700;
        background: transparent;
    """)
    preview_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    preview_lbl.setLayoutDirection(Qt.RightToLeft)
    v.addWidget(preview_lbl)

    preview = QPlainTextEdit()
    preview.setReadOnly(True)
    preview.setPlainText(_build_copy_text(person, data))
    preview.setMaximumHeight(170)
    preview.setStyleSheet(f"""
        QPlainTextEdit {{
            background: {COLORS['bg']};
            border: 1px dashed {COLORS['border']};
            border-radius: 6px;
            padding: 6px;
            font-family: Consolas, "Courier New", monospace;
            font-size: 16px;
            color: {COLORS['text_muted']};
        }}
    """)
    _apply_rtl_to_plain_text_edit(preview)
    v.addWidget(preview)

    notes_title = _section_title("📝", "ملاحظاتك الشخصية", dark)
    notes_title.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    notes_title.setLayoutDirection(Qt.RightToLeft)
    notes_title.setToolTip(
        "هذه الملاحظات تُحفظ محلياً وتُرفع للسحابة (السيرفر) تلقائياً."
    )
    v.addWidget(notes_title)

    notes_edit = QPlainTextEdit()
    notes_edit.setPlainText(person.get("notes") or "")
    notes_edit.setPlaceholderText(
        "اكتب ملاحظاتك هنا... ستُحفظ محلياً وتُرفع للسحابة تلقائياً."
    )
    notes_edit.setMinimumHeight(120)
    notes_edit.setMaximumHeight(160)
    notes_edit.setStyleSheet(f"""
        QPlainTextEdit {{
            background: {COLORS['card']};
            border: 2px solid {COLORS['border']};
            border-radius: 8px;
            padding: 8px;
            font-family: "Segoe UI";
            font-size: 16px;
            color: {COLORS['text']};
        }}
        QPlainTextEdit:focus {{
            border: 2px solid {color};
        }}
    """)
    _apply_rtl_to_plain_text_edit(notes_edit)
    v.addWidget(notes_edit)

    status_lbl = QLabel("")
    status_lbl.setStyleSheet(f"""
        color: {COLORS['success']};
        font-family: "Segoe UI";
        font-size: 13px;
        font-weight: 700;
        background: transparent;
        padding: 2px 6px;
    """)
    status_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    status_lbl.setLayoutDirection(Qt.RightToLeft)
    status_lbl.setVisible(False)
    status_lbl.setWordWrap(True)
    v.addWidget(status_lbl)

    save_btn = QPushButton("💾  حفظ الملاحظات")
    save_btn.setCursor(Qt.PointingHandCursor)
    save_btn.setMinimumHeight(42)
    save_btn.setLayoutDirection(Qt.RightToLeft)
    save_btn.setStyleSheet(soft_btn_qss)
    save_btn.setToolTip(
        "يحفظ الملاحظات محلياً ثم يرفعها إلى السيرفر تلقائياً."
    )

    def _save_notes():
        try:
            from services.person_service import person_service

            new_notes = notes_edit.toPlainText()

            save_btn.setText("💾  جارٍ الحفظ المحلي...")
            save_btn.setEnabled(False)
            QApplication.processEvents()

            try:
                person_service.update(
                    person["id"], {"notes": new_notes}
                )
                person["notes"] = new_notes
                try:
                    data["person"]["notes"] = new_notes
                except Exception:
                    pass
            except Exception as e:
                import traceback
                traceback.print_exc()
                save_btn.setEnabled(True)
                save_btn.setText("💾  حفظ الملاحظات")
                QMessageBox.critical(
                    dialog, "خطأ في الحفظ المحلي",
                    f"تعذّر الحفظ:\n{e}"
                )
                return

            save_btn.setText("⏫  جارٍ الرفع إلى السيرفر...")
            status_lbl.setText(
                "💾  حُفظ محلياً — جارٍ الرفع إلى السيرفر..."
            )
            status_lbl.setStyleSheet(f"""
                color: {color};
                font-family: "Segoe UI";
                font-size: 13px;
                font-weight: 700;
                background: transparent;
                padding: 2px 6px;
            """)
            status_lbl.setVisible(True)
            QApplication.processEvents()

            sync_ok = False
            sync_error = ""
            sync_duration = 0

            try:
                from database.db_manager import commit_sync
                result = commit_sync()
                sync_ok = bool(result.get("ok"))
                sync_error = str(result.get("error") or "")
                sync_duration = int(result.get("duration_ms") or 0)
            except Exception as e:
                import traceback
                traceback.print_exc()
                sync_error = str(e)
                sync_ok = False

            now_str = QTime.currentTime().toString("hh:mm:ss")

            if sync_ok:
                save_btn.setText("✅  حُفظ ورُفع للسحابة")
                status_lbl.setText(
                    f"✅  محلي + سيرفر — {now_str}"
                    + (f" • {sync_duration}ms" if sync_duration else "")
                )
                status_lbl.setStyleSheet(f"""
                    color: {COLORS['success']};
                    font-family: "Segoe UI";
                    font-size: 13px;
                    font-weight: 700;
                    background: transparent;
                    padding: 2px 6px;
                """)
            else:
                save_btn.setText("⚠️  حُفظ محلياً فقط")
                short_err = (sync_error or "خطأ شبكة")[:60]
                status_lbl.setText(
                    f"⚠️  في local_family.db — فشل الرفع: {short_err}"
                )
                status_lbl.setStyleSheet(f"""
                    color: {COLORS['warning']};
                    font-family: "Segoe UI";
                    font-size: 13px;
                    font-weight: 700;
                    background: transparent;
                    padding: 2px 6px;
                """)

            QTimer.singleShot(
                2500,
                lambda: save_btn.setText("💾  حفظ الملاحظات")
            )
            QTimer.singleShot(
                2500,
                lambda: save_btn.setEnabled(True)
            )
            QTimer.singleShot(
                8000,
                lambda: status_lbl.setVisible(False)
            )

        except Exception as e:
            import traceback
            traceback.print_exc()
            save_btn.setEnabled(True)
            save_btn.setText("💾  حفظ الملاحظات")
            QMessageBox.critical(
                dialog, "خطأ غير متوقّع",
                f"حدث خطأ أثناء الحفظ:\n{e}"
            )

    save_btn.clicked.connect(_save_notes)
    v.addWidget(save_btn)

    clear_btn = QPushButton("🗑️  مسح الملاحظات")
    clear_btn.setCursor(Qt.PointingHandCursor)
    clear_btn.setMinimumHeight(38)
    clear_btn.setLayoutDirection(Qt.RightToLeft)
    clear_btn.setStyleSheet(f"""
        QPushButton {{
            background-color: transparent;
            color: {COLORS['danger']};
            border: 1px solid {COLORS['danger']};
            border-radius: 10px;
            padding: 8px 16px;
            font-family: "Segoe UI";
            font-size: 16px;
            font-weight: 700;
            text-align: right;
            padding-right: 20px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['border']};
            border-color: {COLORS['danger']};
        }}
        QPushButton:pressed {{
            background-color: {COLORS['border']};
        }}
    """)
    clear_btn.setToolTip("يمسح الملاحظات من قاعدة البيانات نهائياً.")

    def _clear_notes():
        reply = QMessageBox.question(
            dialog, "تأكيد المسح",
            "هل تريد مسح كل الملاحظات لهذا الشخص؟\n"
            "لا يمكن التراجع عن هذه العملية.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            from services.person_service import person_service
            person_service.update(person["id"], {"notes": ""})
            person["notes"] = ""
            try:
                data["person"]["notes"] = ""
            except Exception:
                pass
            notes_edit.clear()

            now_str = QTime.currentTime().toString("hh:mm:ss")
            status_lbl.setText(f"✅  تم مسح الملاحظات — {now_str}")
            status_lbl.setStyleSheet(f"""
                color: {COLORS['success']};
                font-family: "Segoe UI";
                font-size: 13px;
                font-weight: 700;
                background: transparent;
                padding: 2px 6px;
            """)
            status_lbl.setVisible(True)
            QTimer.singleShot(
                5000,
                lambda: status_lbl.setVisible(False)
            )
        except Exception as e:
            QMessageBox.warning(
                dialog, "خطأ", f"تعذّر المسح:\n{e}"
            )

    clear_btn.clicked.connect(_clear_notes)
    v.addWidget(clear_btn)

    v.addStretch()
    return _make_id_card(header, body, dark=dark)


# ═══════════════════════════════════════════════════════════
#  صانع بطاقة واحدة (شبه شفافة)
# ═══════════════════════════════════════════════════════════
def _make_id_card(header_widget, body_widget, dark=False):
    card = QFrame()
    card.setObjectName("ProfileCard")

    color, _ = _get_accent_colors(dark)

    try:
        from .. import theme_manager
        current = theme_manager.current()
    except Exception:
        current = "dark" if dark else "light"

    if current == "corporate":
        card_bg = "rgba(21, 43, 74, 0.88)"
    elif current == "dark":
        card_bg = "rgba(22, 22, 22, 0.85)"
    else:
        card_bg = "rgba(255, 255, 255, 0.88)"

    card.setStyleSheet(f"""
        QFrame#ProfileCard {{
            background: {card_bg};
            border: 2px solid {color};
            border-radius: 20px;
            min-width: 380px;
            max-width: 620px;
        }}
    """)

    shadow = QGraphicsDropShadowEffect(card)
    shadow.setBlurRadius(45)
    shadow.setColor(QColor(0, 0, 0, 90))
    shadow.setOffset(0, 10)
    card.setGraphicsEffect(shadow)

    v = QVBoxLayout(card)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(0)

    v.addWidget(header_widget)
    v.addWidget(body_widget, 1)

    return card


def _build_back_header(dark=False):
    header = QFrame()
    header.setObjectName("ProfileHeader")
    header.setFixedHeight(64)

    hl = QHBoxLayout(header)
    hl.setContentsMargins(24, 10, 24, 10)
    hl.setSpacing(10)

    logo = QLabel("🏛️")
    logo.setStyleSheet("font-size: 22px; background: transparent;")
    hl.addWidget(logo)

    title = QLabel("الوجه الخلفي  —  السيرة والمهنة")
    title.setStyleSheet(
        "color: white; font-size: 15px; font-weight: 700; "
        "background: transparent;")
    hl.addWidget(title)
    hl.addStretch()

    return header


# ═══════════════════════════════════════════════════════════
#  PDF
# ═══════════════════════════════════════════════════════════
def _print_to_pdf(dialog, pid):
    path, _ = QFileDialog.getSaveFileName(
        dialog, "حفظ البطاقة كـ PDF",
        str(Path.home() / f"id_card_{pid}.pdf"),
        "ملفات PDF (*.pdf)")
    if not path:
        return
    try:
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(path)
        source = getattr(dialog, "_profile_content", None) or dialog
        pixmap = source.grab()
        page = printer.pageRect(QPrinter.DevicePixel)
        painter = QPainter(printer)
        scale = min(page.width() / pixmap.width(),
                    page.height() / pixmap.height())
        painter.scale(scale, scale)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
    except Exception as e:
        QMessageBox.warning(dialog, "تعذّر الطباعة", str(e))


def _apply_text_alignment(widget):
    left_names = (
        "ProfileFieldLabel", "ProfileFieldValue",
        "ProfileSideTitle", "ProfileSectionTitle",
    )
    center_names = ("ProfileTreeName", "ProfileTreeMeta")
    for name in left_names:
        for lbl in widget.findChildren(QLabel, name):
            lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    for name in center_names:
        for lbl in widget.findChildren(QLabel, name):
            lbl.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)


# ═══════════════════════════════════════════════════════════
#  حاوية التفاصيل الموسعة — معتمة تماماً
# ═══════════════════════════════════════════════════════════
def _build_details_frame(data, parent, dialog, pid, dark=False):
    details = QFrame()
    details.setObjectName("ProfileDetailsFrame")

    details_bg = COLORS['bg']
    details_border = COLORS['border']
    section_bg = COLORS['card']
    section_border = COLORS['border']
    header_bg = COLORS['bg']

    details.setStyleSheet(f"""
        QFrame#ProfileDetailsFrame {{
            background-color: {details_bg};
            border: 2px solid {details_border};
            border-radius: 16px;
        }}
        QFrame#ProfileDetailsFrame QFrame#ProfileSection {{
            background-color: {section_bg};
            border: 1px solid {section_border};
            border-radius: 12px;
        }}
        QFrame#ProfileDetailsFrame QFrame#ProfileSectionHeader {{
            background-color: {header_bg};
            border: none;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;
            border-bottom: 1px solid {section_border};
        }}
        QFrame#ProfileDetailsFrame QFrame#ProfileTreeCard {{
            border-radius: 10px;
        }}
        QFrame#ProfileDetailsFrame QFrame#ProfileField {{
            background-color: {section_bg};
            border: 1px solid {section_border};
            border-radius: 6px;
        }}
        QFrame#ProfileDetailsFrame QFrame#ProfileTimelineItem {{
            background-color: {section_bg};
            border: 1px solid {section_border};
            border-radius: 6px;
        }}
    """)

    lay = QVBoxLayout(details)
    lay.setContentsMargins(20, 18, 20, 20)
    lay.setSpacing(16)

    title = QLabel(
        "  📋   التفاصيل الموسعة  —  شجرة العائلة والمعلومات الإضافية"
    )
    color, bg = _get_accent_colors(dark)
    title.setStyleSheet(f"""
        color: {color};
        background-color: {bg};
        font-size: 16px;
        font-weight: 800;
        padding: 10px 16px;
        border-radius: 10px;
    """)
    lay.addWidget(title)

    try:
        tree = build_family_tree_section(parent, data, dialog)
        if tree is not None:
            lay.addWidget(tree)
    except Exception as e:
        print(f"[details frame family tree] {e}")

    try:
        lay.addWidget(detail.build_record_section(parent, data))
    except Exception as e:
        print(f"[details frame record] {e}")

    try:
        widget = detail.build_timeline_section(parent, data)
        if widget is not None:
            lay.addWidget(widget)
    except Exception as e:
        print(f"[details frame timeline] {e}")

    try:
        lay.addWidget(detail.build_locations_detail_section(parent, data))
    except Exception as e:
        print(f"[details frame locations detail] {e}")

    try:
        lay.addWidget(detail.build_groups_section(parent, data))
    except Exception as e:
        print(f"[details frame groups] {e}")

    if data["team_assignments"]:
        try:
            lay.addWidget(sb.build_team_section(parent, data))
        except Exception as e:
            print(f"[details frame team] {e}")

    try:
        lay.addWidget(sb.build_locations_section(parent, data))
    except Exception as e:
        print(f"[details frame locations] {e}")

    if hasattr(parent, "_build_profile_custom_fields_section"):
        try:
            cf = parent._build_profile_custom_fields_section(pid)
            if cf is not None:
                lay.addWidget(cf)
        except Exception as e:
            print(f"[details frame custom fields] {e}")

    if data["families"]:
        try:
            lay.addWidget(sb.build_families_section(parent, data))
        except Exception as e:
            print(f"[details frame families] {e}")

    if data["roles"]:
        try:
            lay.addWidget(sb.build_roles_section(parent, data))
        except Exception as e:
            print(f"[details frame roles] {e}")

    if data["team_events"] and hasattr(parent, "_team_events_section"):
        try:
            lay.addWidget(parent._team_events_section(data["team_events"]))
        except Exception as e:
            print(f"[details frame team events] {e}")

    if data["invitations"] and hasattr(parent, "_invitations_section"):
        try:
            lay.addWidget(parent._invitations_section(data["invitations"]))
        except Exception as e:
            print(f"[details frame invitations] {e}")

    if data["notes"]:
        try:
            lay.addWidget(sb.build_notes_section(parent, data))
        except Exception as e:
            print(f"[details frame notes] {e}")

    return details


# ═══════════════════════════════════════════════════════════
#  الدالة الرئيسية
# ═══════════════════════════════════════════════════════════
def build_profile_dialog(parent, pid):
    """3 بطاقات + حاوية تفاصيل معتمة."""
    print(f"[PROFILE-DIALOG] Opening for pid={pid}")
    data = load_profile_data(parent, pid)
    if data is None:
        return
    person = data["person"]

    from .. import theme_manager
    dark = theme_manager.current() == "dark"

    dlg = _ProfileDialog(parent)
    dlg.setObjectName("ProfileDialog")
    dlg.setWindowTitle(f"بطاقة: {person['full_name']}")
    dlg.setLayoutDirection(Qt.LeftToRight)
    dlg.setStyleSheet(build_profile_qss(dark))
    dlg.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
    dlg.setMinimumSize(1200, 720)
    dlg.resize(1400, 900)

    root = QVBoxLayout(dlg)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)

    root.addWidget(_ProfileTitleBar(dlg, person))

    tools = QHBoxLayout()
    tools.setContentsMargins(24, 10, 24, 8)
    tools.setSpacing(10)

    pdf_btn = QPushButton("🖨️  حفظ كـ PDF")
    pdf_btn.setObjectName("ProfileToolButton")
    pdf_btn.setCursor(Qt.PointingHandCursor)
    pdf_btn.setMinimumHeight(36)
    pdf_btn.clicked.connect(lambda: _print_to_pdf(dlg, pid))
    tools.addWidget(pdf_btn)
    tools.addStretch()
    root.addLayout(tools)

    scroll = QScrollArea()
    scroll.setObjectName("ProfileScroll")
    scroll.setWidgetResizable(True)
    scroll.setStyleSheet(
        "QScrollArea { border: none; background: transparent; }")

    content = QWidget()
    content.setStyleSheet("background: transparent;")
    dlg._profile_content = content
    cv = QVBoxLayout(content)
    cv.setContentsMargins(24, 16, 24, 30)
    cv.setSpacing(22)

    cards_row = QHBoxLayout()
    cards_row.setSpacing(20)
    cards_row.setContentsMargins(0, 0, 0, 0)

    # البطاقة الأمامية: باركود صغير في الرأس
    small_barcode = _make_small_barcode_label(person, data)
    front_card = _make_id_card(
        build_header(dlg, data, barcode_widget=small_barcode),
        _build_front_body(person, data, dark),
        dark=dark,
    )
    cards_row.addWidget(front_card, 1)

    back_card = _make_id_card(
        _build_back_header(dark),
        _build_back_body(person, data, dark),
        dark=dark,
    )
    cards_row.addWidget(back_card, 1)

    smart_card = _build_smart_card(person, data, dlg, dark=dark)
    cards_row.addWidget(smart_card, 1)

    cv.addLayout(cards_row)

    details = _build_details_frame(data, parent, dlg, pid, dark)
    cv.addWidget(details)

    cv.addStretch()
    _apply_text_alignment(content)

    scroll.setWidget(content)
    root.addWidget(scroll, 1)
    root.addWidget(build_footer(parent, dlg, data))

    try:
        dlg.setGeometry(QApplication.primaryScreen().availableGeometry())
        dlg.showMaximized()
    except Exception:
        pass

    dlg.exec_()


__all__ = ["build_profile_dialog"]