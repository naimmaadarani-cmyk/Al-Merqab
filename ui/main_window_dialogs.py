# -*- coding: utf-8 -*-
"""
============================================================
  main_window_dialogs.py
  ----------------------------------------------------------
  🆕 التعديلات الأخيرة (دعم الثيم الداكن والفاتح تلقائياً):
      • فحص الثيم الحالي (theme_manager) لتطبيق الألوان المناسبة.
      • في الثيم الداكن: تحويل الواجهة للأسود والأخضر بالكامل.
      • في الثيم الفاتح: الاحتفاظ بالألوان البيضاء والزرقاء.
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QLineEdit, QMessageBox, QCheckBox, QComboBox,
    QScrollArea, QWidget, QAbstractItemView, QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QColor

from .main_window_utils import COLORS, FONT_FAMILY, fs
try:
    from .main_window_utils import apply_local_style
except ImportError:
    def apply_local_style(widget, css):
        widget.setStyleSheet(css)

from .main_window_styles import (
    button_qss, input_qss, table_qss, scrollbar_qss,
)
from .main_window_widgets import Card

from services.person_service import person_service


# ============================================================
#  BatchEditDialog — تعديل جماعي للأشخاص
# ============================================================
class BatchEditDialog(QDialog):
    """تعديل بيانات عدة أشخاص دفعة واحدة."""

    def __init__(self, parent=None, preselected_ids=None):
        super().__init__(parent)
        self.preselected_ids = set(preselected_ids or [])
        self._checkboxes = {}
        self._field_widgets = {}
        self._persons = []

        # 🆕 فحص الثيم الحالي لتطبيق الألوان المناسبة
        try:
            from ui import theme_manager
            is_dark = theme_manager.current() == "dark"
        except Exception:
            is_dark = False

        if is_dark:
            # ألوان الثيم الداكن (أسود وأخضر)
            self.C_GREEN = "#064E3B"       # أخضر غامق للترويسات
            self.C_BLUE = "#10B981"        # أخضر مضيء (بديل للأزرق)
            self.C_BLUE_HOVER = "#34D399"
            self.C_WHITE = "#0A0A0A"       # خلفية البطاقات
            self.C_GRAY_BG = "#000000"     # خلفية النافذة السوداء
            self.C_GRAY_CARD = "#111827"   # خلفية الصفوف
            self.C_TEXT_DARK = "#E2E8F0"   # نص أبيض مائل للرمادي
            self.C_TEXT_LIGHT = "#94A3B8"  # نص رمادي
            self.C_BTN_GRAY = "#374151"
        else:
            # ألوان الثيم الفاتح (أزرق وأبيض)
            self.C_GREEN = "#065F46"
            self.C_BLUE = "#10B981"
            self.C_BLUE_HOVER = "#1D4ED8"
            self.C_WHITE = "#FFFFFF"
            self.C_GRAY_BG = "#F1F5F9"
            self.C_GRAY_CARD = "#F8FAFC"
            self.C_TEXT_DARK = "#1E293B"
            self.C_TEXT_LIGHT = "#64748B"
            self.C_BTN_GRAY = "#64748B"

        self.setWindowTitle("تعديل جماعي للأشخاص")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumSize(1050, 720)
        self.resize(1150, 800)
        try:
            self.showMaximized()
        except Exception:
            pass

        self._build_ui()
        self._load_persons()

        self.setStyleSheet(self.styleSheet())

    # --------------------------------------------------------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ─── Header ───
        header = QFrame()
        header.setObjectName("BatchEditHeader")
        header.setAttribute(Qt.WA_StyledBackground, True)
        apply_local_style(header, f"""
            #BatchEditHeader {{
                background-color: {self.C_GREEN};
                border: none;
            }}
            #BatchEditHeader QLabel {{
                background: transparent; border: none;
            }}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 22, 28, 22)
        hl.setSpacing(18)

        icon = QLabel("📝")
        icon.setStyleSheet("font-size: 34px; background: transparent; border: none;")
        hl.addWidget(icon)

        col = QVBoxLayout()
        col.setSpacing(3)
        
        t = QLabel("تعديل جماعي للأشخاص")
        t.setStyleSheet(f"""
            color: #FFFFFF; 
            font-family: "{FONT_FAMILY}";
            font-size: {fs(18)}px; font-weight: bold;
        """)
        col.addWidget(t)

        st = QLabel("حدد الأشخاص من القائمة، ثم اختر الحقول التي تريد تعديلها.")
        st.setStyleSheet(f"""
            color: #D1D5DB; 
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        col.addWidget(st)
        hl.addLayout(col, 1)

        root.addWidget(header)

        # ─── Content ───
        content = QWidget()
        content.setStyleSheet(f"background: {self.C_GRAY_BG};")
        cl = QHBoxLayout(content)
        cl.setContentsMargins(20, 20, 20, 20)
        cl.setSpacing(16)

        def add_shadow(widget):
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(15)
            shadow.setColor(QColor(0, 0, 0, 40 if self.C_GRAY_BG == "#000000" else 15))
            shadow.setOffset(0, 4)
            widget.setGraphicsEffect(shadow)

        # ═══ 1) بطاقة الأشخاص (اليمين) ═══
        persons_card = Card()
        add_shadow(persons_card)
        apply_local_style(persons_card, f"""
            Card {{
                background-color: {self.C_WHITE};
                border: none;
                border-radius: 12px;
            }}
        """)
        pl = QVBoxLayout(persons_card)
        pl.setContentsMargins(16, 16, 16, 16)
        pl.setSpacing(12)

        # شريط البحث + أزرار
        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍  بحث بالاسم أو الهاتف...")
        apply_local_style(self.search_input, f"""
            QLineEdit {{
                background-color: {self.C_GRAY_BG};
                border: 1px solid {self.C_GRAY_CARD}; border-radius: 8px;
                padding: 10px 14px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                color: {self.C_TEXT_DARK};
            }}
            QLineEdit:focus {{
                background-color: {self.C_WHITE};
                border: 2px solid {self.C_BLUE};
            }}
        """)
        self.search_input.textChanged.connect(self._apply_filter)
        search_row.addWidget(self.search_input, 1)

        select_all_btn = QPushButton("☑️ الكل")
        select_all_btn.setCursor(Qt.PointingHandCursor)
        apply_local_style(select_all_btn, f"""
            QPushButton {{
                background-color: {self.C_BLUE};
                color: #FFFFFF; border: none; border-radius: 8px; padding: 8px 16px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {self.C_BLUE_HOVER}; }}
        """)
        select_all_btn.clicked.connect(self._select_all_visible)
        search_row.addWidget(select_all_btn)

        clear_btn = QPushButton("❌ مسح")
        clear_btn.setCursor(Qt.PointingHandCursor)
        apply_local_style(clear_btn, f"""
            QPushButton {{
                background-color: {self.C_BTN_GRAY};
                color: #FFFFFF; border: none; border-radius: 8px; padding: 8px 16px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: #475569; }}
        """)
        clear_btn.clicked.connect(self._unselect_all)
        search_row.addWidget(clear_btn)
        pl.addLayout(search_row)

        # عدّاد الأشخاص
        self.persons_status = QLabel("")
        self.persons_status.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            color: {self.C_TEXT_LIGHT}; padding: 2px 4px; 
            background: transparent; border: none;
        """)
        pl.addWidget(self.persons_status)

        # جدول الأشخاص
        self.persons_table = QTableWidget()
        self.persons_table.setColumnCount(5)
        self.persons_table.setHorizontalHeaderLabels(
            ["☑️", "الاسم", "رقم السجل", "الهاتف", "المنطقة"]
        )
        self.persons_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.persons_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.persons_table.verticalHeader().setVisible(False)
        
        apply_local_style(self.persons_table, f"""
            QTableWidget {{
                background: {self.C_WHITE}; border: none; border-radius: 8px;
                gridline-color: transparent;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                selection-background-color: {self.C_BLUE}; selection-color: #FFFFFF;
                color: {self.C_TEXT_DARK};
            }}
            QHeaderView::section {{
                background: {self.C_BLUE}; color: #FFFFFF;
                border: none; padding: 10px; font-weight: bold;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
            }}
            QTableWidget::item {{ padding: 8px; border-bottom: 1px solid {self.C_GRAY_BG}; }}
            QTableWidget::item:hover {{ background: {self.C_GRAY_CARD}; color: {self.C_TEXT_DARK}; }}
        """)
        
        ph = self.persons_table.horizontalHeader()
        ph.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        ph.setSectionResizeMode(1, QHeaderView.Interactive)
        ph.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        ph.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        ph.setSectionResizeMode(4, QHeaderView.Stretch)
        self.persons_table.setColumnWidth(1, 200)
        self.persons_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.persons_table.setCursor(Qt.PointingHandCursor)
        self.persons_table.cellClicked.connect(self._on_person_row_clicked)

        pl.addWidget(self.persons_table, 1)
        cl.addWidget(persons_card, 3)

        # ═══ 2) بطاقة الحقول (اليسار) ═══
        fields_card = Card()
        add_shadow(fields_card)
        apply_local_style(fields_card, f"""
            Card {{
                background-color: {self.C_WHITE};
                border: none;
                border-radius: 12px;
            }}
        """)
        fl = QVBoxLayout(fields_card)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(0)

        # ترويسة الحقول
        fh = QLabel("📝  الحقول التي ستُعدَّل")
        fh.setAttribute(Qt.WA_StyledBackground, True)
        apply_local_style(fh, f"""
            QLabel {{
                background-color: {self.C_GREEN};
                color: #FFFFFF;
                font-family: "{FONT_FAMILY}"; font-size: {fs(14)}px; font-weight: bold;
                padding: 16px 20px;
                border-top-left-radius: 12px; border-top-right-radius: 12px;
                border: none;
            }}
        """)
        fl.addWidget(fh)

        fields_scroll = QScrollArea()
        fields_scroll.setWidgetResizable(True)
        fields_scroll.setStyleSheet(f"QScrollArea {{ border: none; background: {self.C_WHITE}; }}")
        fields_body = QWidget()
        fields_body.setStyleSheet(f"background: {self.C_WHITE};")
        fb = QVBoxLayout(fields_body)
        fb.setContentsMargins(18, 18, 18, 18)
        fb.setSpacing(10)

        self._build_fields(fb)

        fb.addStretch()
        fields_scroll.setWidget(fields_body)
        fl.addWidget(fields_scroll, 1)
        cl.addWidget(fields_card, 4)

        root.addWidget(content, 1)

        # ─── Footer ───
        footer = QFrame()
        footer.setAttribute(Qt.WA_StyledBackground, True)
        apply_local_style(footer, f"""
            QFrame {{
                background: {self.C_WHITE};
                border-top: 1px solid {self.C_GRAY_BG};
            }}
        """)
        fol = QHBoxLayout(footer)
        fol.setContentsMargins(24, 16, 24, 16)
        fol.setSpacing(12)

        self.selection_lbl = QLabel("")
        self.selection_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px; font-weight: bold;
            color: {self.C_BLUE};
            background-color: {self.C_GRAY_BG};
            border-radius: 8px; padding: 8px 16px; border: none;
        """)
        fol.addWidget(self.selection_lbl)
        fol.addStretch()

        cancel_btn = QPushButton("❌  إلغاء")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setMinimumHeight(44)
        apply_local_style(cancel_btn, f"""
            QPushButton {{
                background-color: {self.C_BTN_GRAY};
                color: #FFFFFF; border: none; border-radius: 8px; padding: 12px 28px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: #475569; }}
        """)
        cancel_btn.clicked.connect(self.reject)
        fol.addWidget(cancel_btn)

        apply_btn = QPushButton("💾  تطبيق على المحددين")
        apply_btn.setCursor(Qt.PointingHandCursor)
        apply_btn.setMinimumHeight(44)
        apply_local_style(apply_btn, f"""
            QPushButton {{
                background-color: {self.C_BLUE};
                color: #FFFFFF; border: none; border-radius: 8px; padding: 12px 32px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {self.C_BLUE_HOVER}; }}
        """)
        apply_btn.clicked.connect(self._apply)
        fol.addWidget(apply_btn)

        root.addWidget(footer)

    # --------------------------------------------------------
    def _build_fields(self, parent_layout):
        defs = [
            ("رقم السجل", "registration_number", "text", None),
            ("اسم الأم", "mother_name", "text", None),
            ("الجنس", "gender", "combo", [("ذكر", "male"), ("أنثى", "female")]),
            ("الحالة الاجتماعية", "marital_status", "combo", [
                ("أعزب/عزباء", "single"), ("متزوج/متزوجة", "married"),
                ("مطلق/مطلقة", "divorced"), ("أرمل/أرملة", "widowed"),
            ]),
            ("المنطقة", "region", "text", None),
            ("العنوان", "address", "text", None),
            ("المهنة", "occupation", "text", None),
            ("مكان العمل", "workplace", "text", None),
            ("مجال العمل", "work_field", "text", None),
            ("الحالة التعليمية", "education_status", "combo", [
                ("طالب", "student"), ("موظف", "employee"),
                ("خريج", "graduate"), ("أخرى", "other"),
            ]),
            ("المدرسة/الجامعة", "school_university", "text", None),
            ("الاختصاص", "education_major", "text", None),
            ("المرحلة الدراسية", "education_stage", "text", None),
            ("وسيلة التواصل المفضلة", "preferred_contact", "text", None),
            ("سهولة التواصل", "contact_ease", "combo", [
                ("سهلة", "easy"), ("متوسطة", "medium"), ("صعبة", "hard"),
            ]),
            ("التفاعل مع الفعاليات", "events_engagement", "combo", [
                ("مرتفع", "high"), ("متوسط", "medium"),
                ("منخفض", "low"), ("غير معروف", "unknown"),
            ]),
            ("الاستجابة للدعوات", "invitation_response", "combo", [
                ("غالبًا", "always"), ("أحيانًا", "sometimes"),
                ("نادرًا", "rarely"), ("غير معروف", "unknown"),
            ]),
            ("المشاركة في الأنشطة", "activities_participation", "combo", [
                ("نشط", "active"), ("متوسط", "medium"),
                ("محدود", "limited"), ("غير معروف", "unknown"),
            ]),
            ("المساهمة في المبادرات", "initiatives_contribution", "combo", [
                ("يشارك", "yes"), ("أحيانًا", "sometimes"),
                ("لا يشارك", "no"), ("غير معروف", "unknown"),
            ]),
        ]

        chk_style = f"""
            QCheckBox {{ background: transparent; border: none; }}
            QCheckBox::indicator {{
                width: 20px; height: 20px;
                border: 2px solid {self.C_TEXT_LIGHT};
                border-radius: 4px;
                background: {self.C_WHITE};
            }}
            QCheckBox::indicator:checked {{
                background: {self.C_BLUE};
                border: 2px solid {self.C_BLUE};
                image: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIzIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwb2x5bGluZSBwb2ludHM9IjIwIDYgOSAxNyA0IDEyIj48L3BvbHlsaW5lPjwvc3ZnPg==);
            }}
        """

        for label, key, kind, choices in defs:
            row = QFrame()
            apply_local_style(row, f"""
                QFrame {{
                    background-color: {self.C_GRAY_CARD};
                    border: 1px solid {self.C_GRAY_BG}; 
                    border-radius: 8px;
                }}
            """)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 8, 12, 8)
            rl.setSpacing(12)

            chk = QCheckBox()
            chk.setStyleSheet(chk_style)
            rl.addWidget(chk)

            lbl = QLabel(label)
            lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
                color: {self.C_TEXT_DARK};
                background: transparent; border: none;
                min-width: 140px;
            """)
            rl.addWidget(lbl)

            input_style = f"""
                QLineEdit, QComboBox {{
                    background-color: {self.C_WHITE};
                    border: 1px solid {self.C_TEXT_LIGHT}; border-radius: 6px;
                    padding: 8px 12px;
                    font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                    color: {self.C_TEXT_DARK};
                }}
                QLineEdit:focus, QComboBox:focus {{
                    border: 2px solid {self.C_BLUE};
                }}
                QComboBox::drop-down {{ border: none; width: 24px; }}
                QComboBox QAbstractItemView {{
                    background: {self.C_WHITE}; border: 1px solid {self.C_TEXT_LIGHT};
                    selection-background-color: {self.C_BLUE}; selection-color: white;
                }}
            """

            if kind == "text":
                widget = QLineEdit()
                widget.setStyleSheet(input_style)
                widget.setMinimumHeight(36)
                widget.setEnabled(False)
                chk.toggled.connect(widget.setEnabled)
            else:
                widget = QComboBox()
                widget.setStyleSheet(input_style)
                widget.setMinimumHeight(36)
                for ar, code in choices:
                    widget.addItem(ar, code)
                widget.setEnabled(False)
                chk.toggled.connect(widget.setEnabled)

            rl.addWidget(widget, 1)
            parent_layout.addWidget(row)

            self._field_widgets[key] = (chk, widget)

    # --------------------------------------------------------
    def _load_persons(self):
        try:
            self._persons = person_service.list_all_with_team_marker()
        except Exception as e:
            print(f"[BatchEdit] {e}")
            self._persons = []
        self._checkboxes = {}
        self._render_persons(self._persons)

    # --------------------------------------------------------
    def _render_persons(self, persons):
        self.persons_table.blockSignals(True)
        self.persons_table.clearContents()
        self.persons_table.setRowCount(0)
        self._checkboxes = {}

        chk_style = f"""
            QCheckBox {{ background: transparent; border: none; }}
            QCheckBox::indicator {{
                width: 18px; height: 18px;
                border: 2px solid {self.C_TEXT_LIGHT}; border-radius: 4px; 
                background: {self.C_WHITE};
            }}
            QCheckBox::indicator:checked {{
                background: {self.C_BLUE}; border: 2px solid {self.C_BLUE};
                image: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIzIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwb2x5bGluZSBwb2ludHM9IjIwIDYgOSAxNyA0IDEyIj48L3BvbHlsaW5lPjwvc3ZnPg==);
            }}
        """

        for p in persons:
            r = self.persons_table.rowCount()
            self.persons_table.insertRow(r)

            chk = QCheckBox()
            chk.setStyleSheet(chk_style)
            if p["id"] in self.preselected_ids:
                chk.setChecked(True)
            chk.stateChanged.connect(self._update_selection_label)

            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setAlignment(Qt.AlignCenter)
            wl.addWidget(chk)
            self.persons_table.setCellWidget(r, 0, wrap)
            self._checkboxes[r] = (chk, p["id"])

            try:
                is_team = p.get("_is_team", False)
                name_disp = f"⭐ {p['full_name']}" if is_team else p["full_name"]
            except Exception:
                name_disp = p.get("full_name") or "-"

            values = [
                name_disp,
                p.get("registration_number") or "-",
                p.get("phone") or "-",
                p.get("region") or "-",
            ]
            for c, val in enumerate(values, start=1):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(
                    Qt.AlignRight | Qt.AlignVCenter if c == 1
                    else Qt.AlignCenter
                )
                item.setData(Qt.UserRole, p["id"])
                self.persons_table.setItem(r, c, item)

        self.persons_table.blockSignals(False)
        self.persons_status.setText(f"👥  عدد الأشخاص: {len(persons)}")
        self._update_selection_label()

    # --------------------------------------------------------
    def _apply_filter(self):
        term = self.search_input.text().strip().lower()
        currently_checked = {
            pid for chk, pid in self._checkboxes.values() if chk.isChecked()
        }
        self.preselected_ids = currently_checked

        if not term:
            self._render_persons(self._persons)
            return

        filtered = []
        for p in self._persons:
            name = (p.get("full_name") or "").lower()
            phone = (p.get("phone") or "").lower()
            alt = (p.get("alt_phone") or "").lower()
            reg = (p.get("registration_number") or "").lower()
            if term in name or term in phone or term in alt or term in reg:
                filtered.append(p)
        self._render_persons(filtered)

    # --------------------------------------------------------
    def _select_all_visible(self):
        for chk, _ in self._checkboxes.values():
            chk.setChecked(True)
        self._update_selection_label()

    # --------------------------------------------------------
    def _unselect_all(self):
        for chk, _ in self._checkboxes.values():
            chk.setChecked(False)
        self._update_selection_label()

    # --------------------------------------------------------
    def _selected_ids(self):
        return [pid for chk, pid in self._checkboxes.values() if chk.isChecked()]

    # --------------------------------------------------------
    def _update_selection_label(self):
        n = len(self._selected_ids())
        self.selection_lbl.setText(f"☑️  المحددون: {n}")

    # --------------------------------------------------------
    def _on_person_row_clicked(self, row, col):
        if col == 0:
            return
        if row not in self._checkboxes:
            return
        chk, _ = self._checkboxes[row]
        chk.setChecked(not chk.isChecked())

    # --------------------------------------------------------
    def _apply(self):
        selected = self._selected_ids()
        if not selected:
            QMessageBox.warning(self, "تنبيه", "لم تختر أي شخص.")
            return

        data = {}
        for key, (chk, widget) in self._field_widgets.items():
            if not chk.isChecked():
                continue
            if isinstance(widget, QLineEdit):
                v = widget.text().strip()
                data[key] = v or None
            elif isinstance(widget, QComboBox):
                data[key] = widget.currentData()

        if not data:
            QMessageBox.warning(
                self, "تنبيه",
                "لم تُفعّل أي حقل للتعديل.\n"
                "فعّل الحقول التي تريد تطبيقها على المحددين."
            )
            return

        reply = QMessageBox.question(
            self, "تأكيد",
            f"سيتم تعديل {len(data)} حقلًا على {len(selected)} شخصًا.\n\n"
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        ok, fail = 0, 0
        errors = []
        for pid in selected:
            try:
                person_service.update(pid, dict(data))
                ok += 1
            except Exception as e:
                print(f"[BatchEdit] fail {pid}: {e}")
                errors.append(str(e))
                fail += 1

        msg = f"✅  تم تعديل {ok} شخصًا."
        if fail:
            msg += f"\n⚠️  فشل {fail}."
            if errors:
                msg += "\n\nأول الأخطاء:\n" + "\n".join(errors[:3])
        QMessageBox.information(self, "تم", msg)
        self.accept()


# ============================================================
#  ما يُصدَّر
# ============================================================
__all__ = [
    "BatchEditDialog",
]