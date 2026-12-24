# -*- coding: utf-8 -*-
"""
============================================================
  main_window_custom_fields.py
  ----------------------------------------------------------
  حوارات الحقول المخصصة المستخرجة من main_window.py:

      • CustomFieldFormDialog     — إضافة/تعديل عمود مخصص
      • CustomFieldsManagerDialog — إدارة كل الأعمدة (ملء الشاشة)

  ⚠️  لا يوجد منطق MainWindow هنا.

  يعتمد على:
      • main_window_utils    (COLORS, FONT_FAMILY, fs, LOGO_PATH)
      • main_window_styles   (button_qss, input_qss, table_qss, scrollbar_qss)
      • services.custom_field_service (اختياري — محمي بـ try/except)
============================================================
"""

from PyQt5.QtCore import Qt, QSize, QPoint, QRect
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QHeaderView, QLineEdit,
    QMessageBox, QComboBox, QScrollArea, QWidget,
    QAbstractItemView, QFormLayout, QLayout,
)

from .main_window_utils import COLORS, FONT_FAMILY, fs, LOGO_PATH
from .main_window_styles import (
    button_qss, input_qss, table_qss, scrollbar_qss,
)


# ============================================================
#  تخطيط انسيابي: عدة بطاقات في السطر ثم ينتقل للسطر التالي
# ============================================================
class FlowLayout(QLayout):
    def __init__(self, parent=None, hspacing=14, vspacing=14):
        super().__init__(parent)
        self._items = []
        self._hspacing = hspacing
        self._vspacing = vspacing

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        left, top, right, bottom = self.getContentsMargins()
        return size + QSize(left + right, top + bottom)

    def _do_layout(self, rect, test_only):
        left, top, right, bottom = self.getContentsMargins()
        parent = self.parent()
        rtl = parent is not None and parent.layoutDirection() == Qt.RightToLeft
        edge_start = rect.right() - right if rtl else rect.x() + left
        edge_end = rect.x() + left if rtl else rect.right() - right
        cursor = edge_start
        y = rect.y() + top
        line_height = 0
        for item in self._items:
            widget = item.widget()
            if widget is None:
                continue
            w = widget.sizeHint().width()
            h = widget.sizeHint().height()
            px = cursor - w if rtl else cursor
            overflow = (px < edge_end) if rtl else (px + w > edge_end)
            if overflow and line_height > 0:
                cursor = edge_start
                y += line_height + self._vspacing
                line_height = 0
                px = cursor - w if rtl else cursor
            if not test_only:
                item.setGeometry(QRect(QPoint(px, y), QSize(w, h)))
            cursor = (px - self._hspacing) if rtl \
                else (px + w + self._hspacing)
            line_height = max(line_height, h)
        return y + line_height - rect.y() + bottom


# ============================================================
#  استيراد خدمة الحقول المخصصة — قد تكون غير متوفرة
# ============================================================
try:
    from services.custom_field_service import (
        custom_field_service, BASE_COLUMN_CHOICES,
    )
    HAS_CUSTOM_FIELDS = True
except ImportError as e:
    HAS_CUSTOM_FIELDS = False
    custom_field_service = None
    BASE_COLUMN_CHOICES = []
    print(f"[custom_fields] ⚠️ custom_field_service غير متاح: {e}")


# ============================================================
#  CustomFieldFormDialog — إضافة/تعديل عمود مخصص
# ============================================================
class CustomFieldFormDialog(QDialog):
    """نموذج إضافة أو تعديل عمود مخصص."""

    def __init__(self, parent=None, field_id=None):
        super().__init__(parent)
        self.field_id = field_id
        self.is_edit = field_id is not None
        self._code_rows = []

        self.setWindowTitle("✏️  تعديل عمود مخصص" if self.is_edit
                            else "➕  عمود مخصص جديد")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")
        self.setMinimumSize(720, 640)
        self.resize(780, 700)

        self._build_ui()
        if self.is_edit:
            self._load()

    # --------------------------------------------------------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ─── Header ───
        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['primary']},
                    stop:1 {COLORS['purple']});
            }}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(22, 18, 22, 18)
        hl.setSpacing(12)

        icon = QLabel("✏️" if self.is_edit else "➕")
        icon.setStyleSheet(
            f"font-size: {fs(22)}px; background: transparent; color: white;"
        )
        hl.addWidget(icon)

        title = QLabel("تعديل عمود مخصص" if self.is_edit
                       else "إضافة عمود مخصص جديد")
        title.setStyleSheet(f"""
            color: white; background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(16)}px; font-weight: bold;
        """)
        hl.addWidget(title)
        hl.addStretch()
        root.addWidget(header)

        # ─── Body ───
        body = QWidget()
        body.setStyleSheet(f"background: {COLORS['bg']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(24, 20, 24, 20)
        bl.setSpacing(16)

        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(Qt.AlignRight)

        # التسمية
        self.label_input = QLineEdit()
        self.label_input.setStyleSheet(input_qss())
        self.label_input.setMinimumHeight(44)
        self.label_input.setPlaceholderText("مثال: تصنيف استثنائي")
        form.addRow("التسمية *:", self.label_input)

        # المفتاح (يُستخدم في السحابة وملف الإكسل)
        self.key_input = QLineEdit()
        self.key_input.setStyleSheet(input_qss())
        self.key_input.setMinimumHeight(44)
        self.key_input.setPlaceholderText(
            "مثال: guarantee_no — اتركه فارغاً لتوليد cf_N")
        form.addRow("المفتاح (للسحابة):", self.key_input)

        # النوع
        self.type_combo = QComboBox()
        self.type_combo.setStyleSheet(input_qss())
        self.type_combo.setMinimumHeight(44)
        self.type_combo.addItem("📝  نص", "text")
        self.type_combo.addItem("🔢  أرقام", "number")
        self.type_combo.addItem("📅  تاريخ", "date")
        self.type_combo.addItem("🔐  ترميز (رمز + معنى)", "code")
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        form.addRow("نوع البيانات *:", self.type_combo)

        # الموضع
        self.insert_after_combo = QComboBox()
        self.insert_after_combo.setStyleSheet(input_qss())
        self.insert_after_combo.setMinimumHeight(44)
        for key, label in BASE_COLUMN_CHOICES:
            self.insert_after_combo.addItem(label, key)
        form.addRow("الموضع:", self.insert_after_combo)

        bl.addLayout(form)

        # قسم الرموز (يظهر فقط عند نوع "code")
        self._code_section = self._build_code_section()
        self._code_section.setVisible(False)
        bl.addWidget(self._code_section, 1)
        bl.addStretch()
        root.addWidget(body, 1)

        # ─── Footer ───
        footer = QFrame()
        footer.setStyleSheet(
            f"background: white; border-top: 1px solid {COLORS['border']};"
        )
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(16, 12, 16, 12)
        fl.addStretch()

        cancel = QPushButton("إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(44)
        cancel.setStyleSheet(button_qss(
            "#94A3B8", "#CBD5E1", "#64748B", padding="10px 28px"
        ))
        cancel.clicked.connect(self.reject)
        fl.addWidget(cancel)

        save = QPushButton("💾  حفظ")
        save.setCursor(Qt.PointingHandCursor)
        save.setMinimumHeight(44)
        save.setStyleSheet(button_qss(
            COLORS['success'], COLORS['success_hover'],
            COLORS['success_pressed'], padding="10px 32px"
        ))
        save.clicked.connect(self._save)
        fl.addWidget(save)

        root.addWidget(footer)

    # --------------------------------------------------------
    def _build_code_section(self):
        """قسم جدول الرموز — يظهر فقط لنوع "code"."""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        head_row = QHBoxLayout()
        head_lbl = QLabel("🔐  جدول الرموز والمعاني")
        head_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
            color: {COLORS['primary']};
        """)
        head_row.addWidget(head_lbl)
        head_row.addStretch()

        add_code_btn = QPushButton("➕  إضافة رمز")
        add_code_btn.setCursor(Qt.PointingHandCursor)
        add_code_btn.setMinimumHeight(36)
        add_code_btn.setStyleSheet(button_qss(
            COLORS['success'], COLORS['success_hover'],
            COLORS['success_pressed'], padding="6px 16px"
        ))
        add_code_btn.clicked.connect(self._add_code_row)
        head_row.addWidget(add_code_btn)
        lay.addLayout(head_row)

        self._code_table = QTableWidget()
        self._code_table.setColumnCount(3)
        self._code_table.setHorizontalHeaderLabels(
            ["الرمز (Code)", "المعنى", "حذف"]
        )
        self._code_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._code_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._code_table.verticalHeader().setVisible(False)
        self._code_table.setStyleSheet(table_qss() + scrollbar_qss())
        h = self._code_table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.Interactive)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self._code_table.setColumnWidth(0, 160)
        self._code_table.setMinimumHeight(220)
        lay.addWidget(self._code_table, 1)

        tip = QLabel(
            "💡  مثال: الرمز «A1» ← المعنى «منطقة الشمال».\n"
            "يُخزَّن الرمز في ملف الشخص، ويظهر المعنى عند الفتح."
        )
        tip.setWordWrap(True)
        tip.setStyleSheet(f"""
            background: {COLORS['primary_light']};
            color: {COLORS['primary_pressed']};
            border-radius: 8px; padding: 10px 14px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        lay.addWidget(tip)

        return card

    # --------------------------------------------------------
    def _add_code_row(self, code="", meaning=""):
        """يضيف صفاً جديداً لجدول الرموز."""
        r = self._code_table.rowCount()
        self._code_table.insertRow(r)

        code_input = QLineEdit(code)
        code_input.setStyleSheet(input_qss())
        code_input.setPlaceholderText("A1")
        code_input.setMinimumHeight(36)
        self._code_table.setCellWidget(r, 0, code_input)

        meaning_input = QLineEdit(meaning)
        meaning_input.setStyleSheet(input_qss())
        meaning_input.setPlaceholderText("منطقة الشمال")
        meaning_input.setMinimumHeight(36)
        self._code_table.setCellWidget(r, 1, meaning_input)

        del_btn = QPushButton("🗑️")
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.setFixedSize(36, 32)
        del_btn.setStyleSheet(button_qss(
            COLORS['danger'], COLORS['danger_hover'],
            COLORS['danger_pressed'], padding="2px", radius=6
        ))

        def _remove():
            for i in range(self._code_table.rowCount()):
                if self._code_table.cellWidget(i, 0) is code_input:
                    self._code_table.removeRow(i)
                    break
            self._code_rows = [
                row for row in self._code_rows
                if row["code_input"] is not code_input
            ]

        del_btn.clicked.connect(_remove)

        wrap = QWidget()
        wl = QHBoxLayout(wrap)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setAlignment(Qt.AlignCenter)
        wl.addWidget(del_btn)
        self._code_table.setCellWidget(r, 2, wrap)

        self._code_rows.append({
            "code_input": code_input,
            "meaning_input": meaning_input,
        })

    # --------------------------------------------------------
    def _on_type_changed(self):
        """يُظهر/يخفي قسم الرموز حسب النوع المختار."""
        is_code = (self.type_combo.currentData() == "code")
        self._code_section.setVisible(is_code)
        if is_code and self._code_table.rowCount() == 0:
            self._add_code_row()

    # --------------------------------------------------------
    def _load(self):
        """تحميل بيانات عمود مخصص موجود (وضع التعديل)."""
        if not HAS_CUSTOM_FIELDS:
            return
        d = custom_field_service.get_definition(self.field_id)
        if not d:
            return
        self.label_input.setText(d.get("field_label") or "")
        self.key_input.setText(d.get("field_key") or "")
        idx = self.type_combo.findData(d.get("field_type") or "text")
        if idx >= 0:
            self.type_combo.setCurrentIndex(idx)
        idx = self.insert_after_combo.findData(d.get("insert_after") or "")
        if idx >= 0:
            self.insert_after_combo.setCurrentIndex(idx)
        if d.get("field_type") == "code":
            for item in (d.get("options_list") or []):
                if isinstance(item, dict):
                    self._add_code_row(
                        item.get("code", ""), item.get("meaning", "")
                    )

    # --------------------------------------------------------
    def _save(self):
        """حفظ (إنشاء أو تحديث) العمود المخصص."""
        if not HAS_CUSTOM_FIELDS:
            QMessageBox.critical(self, "خطأ",
                                 "خدمة حقول إضافية غير متوفرة.")
            return

        label = self.label_input.text().strip()
        key = self.key_input.text().strip()
        ftype = self.type_combo.currentData()
        insert_after = self.insert_after_combo.currentData() or ""

        if not label:
            QMessageBox.warning(self, "تنبيه", "التسمية مطلوبة")
            self.label_input.setFocus()
            return

        # تجميع الرموز (إن كان النوع "code")
        options = None
        if ftype == "code":
            options = []
            seen = set()
            for row in self._code_rows:
                code = row["code_input"].text().strip()
                meaning = row["meaning_input"].text().strip()
                if not code or code in seen:
                    continue
                seen.add(code)
                options.append({"code": code, "meaning": meaning})
            if not options:
                QMessageBox.warning(
                    self, "تنبيه",
                    "نوع الترميز يتطلب إدخال رمز واحد على الأقل."
                )
                return

        try:
            if self.is_edit:
                custom_field_service.update_definition(self.field_id, {
                    "field_label": label,
                    "field_key": key,
                    "field_type": ftype,
                    "options": options,
                    "insert_after": insert_after,
                })
            else:
                custom_field_service.create_definition(
                    field_label=label,
                    field_key=key,
                    field_type=ftype,
                    insert_after=insert_after,
                    options=options,
                )
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
            return

        QMessageBox.information(self, "تم", "✅ تم الحفظ.")
        self.accept()


# ============================================================
#  CustomFieldsManagerDialog — إدارة الأعمدة (ملء الشاشة)
# ============================================================
class CustomFieldsManagerDialog(QDialog):
    """نافذة إدارة حقول إضافية (ملء الشاشة)."""

    CARD_COLORS = [
        {"header": "#2563EB", "bg": "#EFF6FF", "border": "#EFF6FF"},
        {"header": "#10B981", "bg": "#ECFDF5", "border": "#ECFDF5"},
        {"header": "#F59E0B", "bg": "#FFFBEB", "border": "#FFFBEB"},
        {"header": "#8B5CF6", "bg": "#F5F3FF", "border": "#F5F3FF"},
        {"header": "#EC4899", "bg": "#FDF2F8", "border": "#FDF2F8"},
        {"header": "#14B8A6", "bg": "#F0FDFA", "border": "#F0FDFA"},
    ]

    LOCKED_COLOR = {
        "header": "#065F46",
        "bg":     "#D1FAE5",
        "border": "#D1FAE5",
        "text":   "#064E3B",
    }

    TYPE_LABELS = {
        "text":   "📝 نص",
        "number": "🔢 أرقام",
        "date":   "📅 تاريخ",
        "code":   "🔐 ترميز",
        "combo":  "📋 قائمة",
    }

    TYPE_ICONS = {
        "text":   "📝",
        "number": "🔢",
        "date":   "📅",
        "code":   "🔐",
        "combo":  "📋",
    }

    # --------------------------------------------------------
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setWindowTitle("🧩  إدارة حقول إضافية")
        self.setStyleSheet(f"background-color: {COLORS['bg']};")
        self.setMinimumSize(900, 700)
        try:
            self.setWindowState(Qt.WindowMaximized)
        except Exception:
            pass

        self._custom_fields = []
        self._build_ui()
        self._reload()

        try:
            self.showMaximized()
        except Exception:
            pass

    # --------------------------------------------------------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_logo_band())

        # ─── شريط الأدوات ───
        tb = QHBoxLayout()
        tb.setContentsMargins(16, 12, 16, 8)
        tb.setSpacing(8)

        add_btn = QPushButton("➕  إضافة عمود جديد")
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.setMinimumHeight(42)
        add_btn.setStyleSheet(button_qss(
            COLORS['success'], COLORS['success_hover'],
            COLORS['success_pressed'], padding="10px 22px"
        ))
        add_btn.clicked.connect(self._add_field)
        tb.addWidget(add_btn)

        refresh_btn = QPushButton("🔄  تحديث")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setMinimumHeight(42)
        refresh_btn.setStyleSheet(button_qss(
            COLORS['warning'], COLORS['warning_hover'],
            COLORS['warning_pressed'], padding="10px 22px"
        ))
        refresh_btn.clicked.connect(self._reload)
        tb.addWidget(refresh_btn)

        tb.addStretch()

        self.counter_lbl = QLabel("")
        self.counter_lbl.setStyleSheet(f"""
            background-color: {COLORS['primary_light']};
            color: {COLORS['primary_pressed']};
            border-radius: 8px;
            padding: 8px 18px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        """)
        tb.addWidget(self.counter_lbl)
        root.addLayout(tb)

        # ─── شريط المعلومات ───
        info_wrap = QWidget()
        info_wrap.setStyleSheet("background: transparent;")
        info_lay = QHBoxLayout(info_wrap)
        info_lay.setContentsMargins(16, 0, 16, 0)
        info_lay.setSpacing(0)

        info = QLabel(
            "💡  الأعمدة الخضراء 🔒 هي أعمدة أساسية لا يمكن حذفها.   "
            "الأعمدة الملوّنة 🧩 هي حقول إضافية التي أضفتها، "
            "ويمكنك تعديلها أو حذفها من الأزرار على يمين كل بطاقة."
        )
        info.setWordWrap(True)
        info.setMinimumHeight(56)
        info.setStyleSheet(f"""
            background-color: {COLORS['warning_light']};
            color: {COLORS['warning_pressed']};
            border-radius: 8px;
            padding: 12px 16px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        info_lay.addWidget(info, 1)
        root.addWidget(info_wrap)

        # ─── منطقة البطاقات ───
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
        )

        self.container = QWidget()
        self.container.setStyleSheet(f"background: {COLORS['bg']};")
        self.cards_layout = FlowLayout(self.container)
        self.cards_layout.setContentsMargins(16, 16, 16, 16)
        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll, 1)

        # ─── Footer ───
        footer = QFrame()
        footer.setStyleSheet(
            f"background: white; border-top: 1px solid {COLORS['border']};"
        )
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(16, 10, 16, 10)
        fl.addStretch()

        close_btn = QPushButton("إغلاق  (ESC)")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setMinimumHeight(42)
        close_btn.setStyleSheet(button_qss(
            "#94A3B8", "#CBD5E1", "#64748B", padding="10px 32px"
        ))
        close_btn.clicked.connect(self.accept)
        fl.addWidget(close_btn)
        root.addWidget(footer)

    # --------------------------------------------------------
    def _build_logo_band(self):
        """شريط أعلى النافذة: شعار + عنوان."""
        LOGO_PX = 70
        BAND_HEIGHT = LOGO_PX + 24

        band = QFrame()
        band.setFixedHeight(BAND_HEIGHT)
        band.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['card']},
                    stop:1 {COLORS['primary_light']});
                border: none;
                border-bottom: 2px solid {COLORS['primary_light']};
            }}
        """)
        lay = QHBoxLayout(band)
        lay.setContentsMargins(24, 12, 24, 12)
        lay.setSpacing(16)

        # الشعار
        logo = QLabel()
        logo.setFixedSize(LOGO_PX, LOGO_PX)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("background: transparent; border: none;")
        pix_loaded = False
        try:
            if LOGO_PATH.exists():
                pix = QPixmap(str(LOGO_PATH))
                if not pix.isNull():
                    pix = pix.scaled(
                        LOGO_PX - 4, LOGO_PX - 4,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                    logo.setPixmap(pix)
                    pix_loaded = True
        except Exception:
            pix_loaded = False
        if not pix_loaded:
            logo.setText("🌳")
            logo.setStyleSheet(
                f"font-size: {fs(40)}px; color: {COLORS['primary']}; "
                "background: transparent; border: none;"
            )
        lay.addWidget(logo)

        # النص
        txt_col = QVBoxLayout()
        txt_col.setSpacing(4)
        txt_col.setContentsMargins(0, 0, 0, 0)

        t1 = QLabel("المِرقاب")
        t1.setStyleSheet(f"""
            color: {COLORS['sidebar']};
            background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(17)}px; font-weight: bold;
        """)
        txt_col.addWidget(t1)

        t2 = QLabel("🧩  إدارة حقول إضافية  -  نظام إدارة العائلات")
        t2.setStyleSheet(f"""
            color: {COLORS['text_muted']};
            background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        t2.setWordWrap(True)
        txt_col.addWidget(t2)

        lay.addLayout(txt_col, 1)
        return band

    # --------------------------------------------------------
    def _reload(self):
        """يعيد بناء قائمة البطاقات من قاعدة البيانات."""
        # مسح البطاقات القديمة
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        # قراءة الحقول المخصصة
        if not HAS_CUSTOM_FIELDS:
            self._custom_fields = []
        else:
            try:
                self._custom_fields = custom_field_service.list_definitions()
            except Exception as e:
                QMessageBox.warning(self, "خطأ", str(e))
                self._custom_fields = []

        display_items = self._build_display_list()

        # بناء البطاقات
        color_idx = 0
        for kind, key, label, cf in display_items:
            if kind == "base":
                card = self._make_base_card(key, label)
            else:
                color = self.CARD_COLORS[
                    color_idx % len(self.CARD_COLORS)
                ]
                color_idx += 1
                card = self._make_custom_card(cf, color)
            self.cards_layout.addWidget(card)

        self.counter_lbl.setText(
            f"🧩  حقول إضافية: {len(self._custom_fields)}"
        )

    # --------------------------------------------------------
    def _build_display_list(self):
        """
        يبني قائمة مرتبة من (kind, key, label, cf) للعرض.
        الترتيب: أعمدة أساسية + مخصصة بعدها بحسب insert_after.
        """
        base = [(k, lbl) for k, lbl in BASE_COLUMN_CHOICES if k]
        base_keys = {k for k, _ in base}

        # تجميع الحقول المخصصة حسب insert_after
        cf_by_pos = {}
        for cf in self._custom_fields:
            key = (cf.get("insert_after") or "").strip()
            cf_by_pos.setdefault(key, []).append(cf)
        for k in cf_by_pos:
            cf_by_pos[k].sort(
                key=lambda c: (c.get("sort_order", 0), c.get("id", 0))
            )

        result = []
        for k, lbl in base:
            result.append(("base", k, lbl, None))
            for cf in cf_by_pos.get(k, []):
                result.append((
                    "custom", f"cf_{cf['id']}",
                    cf.get("field_label") or "-", cf
                ))

        # الحقول المخصصة التي لم تجد مكاناً لها (في النهاية)
        for k, cfs in cf_by_pos.items():
            if k == "" or k not in base_keys:
                for cf in cfs:
                    result.append((
                        "custom", f"cf_{cf['id']}",
                        cf.get("field_label") or "-", cf
                    ))

        return result

    # --------------------------------------------------------
    def _make_base_card(self, key, label):
        """بطاقة عمود أساسي (مقفل — لا يمكن تعديله)."""
        c = self.LOCKED_COLOR
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {c['bg']};
                border: none;
                border-radius: 12px;
            }}
        """)
        card.setMinimumHeight(96)
        lay = QHBoxLayout(card)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(14)

        lock = QLabel("🔒")
        lock.setFixedSize(48, 48)
        lock.setAlignment(Qt.AlignCenter)
        lock.setStyleSheet(f"""
            background-color: {c['header']};
            color: white;
            border-radius: 24px;
            font-size: {fs(20)}px;
        """)
        lay.addWidget(lock)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        info_col.setContentsMargins(0, 0, 0, 0)

        name = QLabel(label)
        name.setWordWrap(True)
        name.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px; font-weight: bold;
            color: {c['text']};
            background: transparent;
        """)
        info_col.addWidget(name)

        note = QLabel(f"عمود أساسي  •  المفتاح: {key}")
        note.setWordWrap(True)
        note.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px;
            color: {c['text']};
            background: transparent;
        """)
        info_col.addWidget(note)

        lay.addLayout(info_col, 1)

        badge = QLabel("أساسي")
        badge.setAlignment(Qt.AlignCenter)
        badge.setFixedHeight(30)
        badge.setStyleSheet(f"""
            background-color: {c['header']};
            color: white;
            border-radius: 15px;
            padding: 0 16px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px; font-weight: bold;
        """)
        lay.addWidget(badge)
        return card

    # --------------------------------------------------------
    def _make_custom_card(self, cf, color):
        """بطاقة عمود مخصص (قابلة للتعديل والحذف)."""
        field_id = cf["id"]
        label = cf.get("field_label") or "-"
        ftype = cf.get("field_type") or "text"
        type_label = self.TYPE_LABELS.get(ftype, ftype)
        type_icon = self.TYPE_ICONS.get(ftype, "🧩")

        pos_key = (cf.get("insert_after") or "").strip()
        pos_label = "في النهاية"
        if pos_key:
            for k, lbl in BASE_COLUMN_CHOICES:
                if k == pos_key:
                    pos_label = lbl
                    break

        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {color['bg']};
                border: none;
                border-radius: 12px;
            }}
        """)
        card.setMinimumHeight(110)
        lay = QHBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(14)

        icon = QLabel(type_icon)
        icon.setFixedSize(48, 48)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"""
            background-color: {color['header']};
            color: white;
            border-radius: 24px;
            font-size: {fs(20)}px;
        """)
        lay.addWidget(icon)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)
        info_col.setContentsMargins(0, 0, 0, 0)

        name = QLabel(label)
        name.setWordWrap(True)
        name.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px; font-weight: bold;
            color: {COLORS['text']};
            background: transparent;
        """)
        info_col.addWidget(name)

        key_lbl = QLabel(f"🔑 المفتاح: {cf.get('field_key') or f'cf_{field_id}'}")
        key_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px; font-weight: bold;
            color: {COLORS['text']};
            background: transparent;
        """)
        info_col.addWidget(key_lbl)

        meta = QLabel(f"{type_label}   •   📍 {pos_label}")
        meta.setWordWrap(True)
        meta.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px;
            color: {color['header']};
            background: transparent;
        """)
        info_col.addWidget(meta)

        if ftype == "code":
            opts = cf.get("options_list") or []
            codes_lbl = QLabel(f"🔐 {len(opts)} رمز/معنى")
            codes_lbl.setWordWrap(True)
            codes_lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}";
                font-size: {fs(10)}px;
                color: {COLORS['text_muted']};
                background: transparent;
            """)
            info_col.addWidget(codes_lbl)

        lay.addLayout(info_col, 1)

        edit_btn = QPushButton("✏️  تعديل")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setMinimumHeight(40)
        edit_btn.setStyleSheet(button_qss(
            color['header'], color['header'], color['header'],
            padding="8px 18px"
        ))
        edit_btn.clicked.connect(
            lambda _, fid=field_id: self._edit_field(fid)
        )
        lay.addWidget(edit_btn)

        del_btn = QPushButton("🗑️  حذف")
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.setMinimumHeight(40)
        del_btn.setStyleSheet(button_qss(
            COLORS['danger'], COLORS['danger_hover'],
            COLORS['danger_pressed'], padding="8px 18px"
        ))
        del_btn.clicked.connect(
            lambda _, fid=field_id: self._delete_field(fid)
        )
        lay.addWidget(del_btn)
        return card

    # --------------------------------------------------------
    def _add_field(self):
        """فتح حوار "إضافة عمود" وإعادة البناء عند الحفظ."""
        dlg = CustomFieldFormDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            self._reload()

    # --------------------------------------------------------
    def _edit_field(self, field_id):
        """فتح حوار "تعديل عمود" وإعادة البناء عند الحفظ."""
        dlg = CustomFieldFormDialog(self, field_id=field_id)
        if dlg.exec_() == QDialog.Accepted:
            self._reload()

    # --------------------------------------------------------
    def _delete_field(self, field_id):
        """حذف عمود مخصص بعد التأكيد."""
        label = ""
        for cf in self._custom_fields:
            if cf["id"] == field_id:
                label = cf.get("field_label") or ""
                break
        reply = QMessageBox.question(
            self, "تأكيد الحذف",
            f"سيتم حذف العمود المخصص «{label}»\n"
            "وكل القيم المرتبطة به من جميع الأشخاص.\n\n"
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            custom_field_service.delete_definition(field_id)
            self._reload()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))

    # --------------------------------------------------------
    def keyPressEvent(self, event):
        """ESC يغلق النافذة."""
        if event.key() == Qt.Key_Escape:
            self.accept()
            return
        super().keyPressEvent(event)


# ============================================================
#  ما يُصدَّر
# ============================================================
__all__ = [
    "CustomFieldFormDialog",
    "CustomFieldsManagerDialog",
    "HAS_CUSTOM_FIELDS",
]