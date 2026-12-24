# -*- coding: utf-8 -*-
from ui.daccord_theme import map_color
"""
============================================================
  main_window_excel_editor.py
  ----------------------------------------------------------
  محرر البيانات بنمط Excel:

      • PersonExcelEditorDialog — جدول ضخم قابل للتحرير المباشر
          - فلترة متقدمة لكل عمود (ExcelFilterButton)
          - بحث سريع
          - Pagination
          - أعمدة قابلة للإخفاء (HidableHeaderView)
          - Delegate لكل نوع بيانات
          - دعم الحقول المخصصة
          - فتح ملف الشخص بـ Enter على ID
          - حفظ آمن (commit pending edit + sync visible table)

  يعتمد على:
      • main_window_utils         (COLORS, FONT_FAMILY, fs, smart_text_align, LOGO_PATH)
      • main_window_styles        (scrollbar_qss)
      • main_window_delegates     (ComboDelegate, DynamicComboDelegate, CustomDynamicDelegate)
      • main_window_table_widgets (WrappingTableWidget, HidableHeaderView)
      • ui.pagination_widget      (PaginationBar)
      • ui.excel_filter_widget    (ExcelFilterButton, ExcelFilterPopup)
      • services (person, relationship, location, custom_field)
============================================================
"""

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPixmap
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidgetItem, QHeaderView, QLineEdit, QMessageBox,
    QWidget, QScrollArea, QCheckBox, QAbstractItemView,
    QApplication, QComboBox, QAbstractItemDelegate, QSizePolicy, QLayout,
)

from .main_window_utils import (
    COLORS, FONT_FAMILY, fs, smart_text_align, LOGO_PATH,
)
from .main_window_styles import scrollbar_qss
from .main_window_delegates import (
    ComboDelegate, DynamicComboDelegate, CustomDynamicDelegate,
)
from .main_window_table_widgets import (
    WrappingTableWidget, HidableHeaderView,
)

from services.person_service import person_service
from services.relationship_service import relationship_service

from ui.pagination_widget import PaginationBar
from ui.excel_filter_widget import ExcelFilterButton, ExcelFilterPopup


# ============================================================
#  خدمات اختيارية
# ============================================================
try:
    from services.location_service import location_service
    HAS_LOCATION = True
except ImportError:
    HAS_LOCATION = False
    location_service = None

try:
    from services.custom_field_service import custom_field_service
    HAS_CUSTOM_FIELDS = True
except ImportError as e:
    HAS_CUSTOM_FIELDS = False
    custom_field_service = None
    print(f"[excel_editor] ⚠️ custom_field_service غير متاح: {e}")


# ============================================================
#  PersonExcelEditorDialog
# ============================================================
class PersonExcelEditorDialog(QDialog):

    PAGE_SIZE = 50

    CLR_BG          = "#F8FAFC"
    CLR_CARD        = "#FFFFFF"
    CLR_ROW_ALT     = "#D1FAE5"
    CLR_HEADER      = "#065F46"
    CLR_HEADER_2    = "#047857"
    CLR_ACCENT      = "#10B981"
    CLR_ACCENT_SOFT = "#D1FAE5"
    CLR_BORDER      = "#D1FAE5"
    CLR_TEXT        = "#1E2A3A"
    CLR_TEXT_MUTED  = "#64748B"
    CLR_SELECT_BG   = "#A7F3D0"
    CLR_SELECT_FG   = "#065F46"

    BASE_COLUMNS = [
        ("id",                      "ID",                "readonly",          50),
        ("first_name",              "الاسم الأول",       "text",             130),
        ("father_name",             "اسم الأب",           "text",             130),
        ("family_name",             "اسم العائلة",        "text",             130),
        ("mother_name",             "اسم الأم",           "text",             130),
        ("registration_number",     "رقم السجل",          "text",             100),
        ("gender",                  "الجنس",              "combo_gender",      95),
        ("birth_date",              "الميلاد",            "text",             105),
        ("phone",                   "الهاتف",             "text",             120),
        ("alt_phone",               "هاتف بديل",          "text",             120),
        ("marital_status",          "الحالة الاجتماعية",  "combo_marital",    140),
        ("region",                  "المنطقة",            "combo_dynamic",    110),
        ("address",                 "العنوان",            "text",             180),
        ("occupation",              "المهنة",             "combo_dynamic",    120),
        ("workplace",               "مكان العمل",         "text",             140),
        ("work_field",              "مجال العمل",         "combo_dynamic",    120),
        ("education_status",        "الحالة التعليمية",   "combo_edu",        135),
        ("school_university",       "المدرسة/الجامعة",    "text",             160),
        ("education_major",         "الاختصاص",           "combo_dynamic",    130),
        ("education_stage",         "المرحلة الدراسية",   "combo_dynamic",    120),
        ("preferred_contact",       "وسيلة التواصل",      "combo_dynamic",    130),
        ("contact_ease",            "سهولة التواصل",      "combo_ease",       125),
        ("events_engagement",       "التفاعل",            "combo_engagement", 130),
        ("invitation_response",     "الاستجابة",          "combo_response",   130),
        ("activities_participation","المشاركة",           "combo_participation", 130),
        ("initiatives_contribution","المبادرات",          "combo_initiatives",   130),
        ("location_count",          "📍 المواقع",         "readonly_int",      95),
        ("group_name",              "👥 المجموعة",        "readonly_text",    150),
    ]

    CHOICES = {
        "combo_gender": [("-", None), ("ذكر", "male"), ("أنثى", "female")],
        "combo_marital": [
            ("-", None), ("أعزب/عزباء", "single"),
            ("متزوج/متزوجة", "married"), ("مطلق/مطلقة", "divorced"),
            ("أرمل/أرملة", "widowed"),
        ],
        "combo_edu": [
            ("-", None), ("طالب", "student"), ("موظف", "employee"),
            ("خريج", "graduate"), ("أخرى", "other"),
        ],
        "combo_ease": [
            ("-", None), ("سهلة", "easy"), ("متوسطة", "medium"), ("صعبة", "hard"),
        ],
        "combo_engagement": [
            ("-", None), ("مرتفع", "high"), ("متوسط", "medium"),
            ("منخفض", "low"), ("غير معروف", "unknown"),
        ],
        "combo_response": [
            ("-", None), ("غالبًا", "always"), ("أحيانًا", "sometimes"),
            ("نادرًا", "rarely"), ("غير معروف", "unknown"),
        ],
        "combo_participation": [
            ("-", None), ("نشط", "active"), ("متوسط", "medium"),
            ("محدود", "limited"), ("غير معروف", "unknown"),
        ],
        "combo_initiatives": [
            ("-", None), ("يشارك", "yes"), ("أحيانًا", "sometimes"),
            ("لا يشارك", "no"), ("غير معروف", "unknown"),
        ],
    }

    # --------------------------------------------------------
    def __init__(self, parent=None):
        super().__init__(parent)

        self._loading = False
        self._all_persons = []
        self._filtered_persons = []
        self._original_data = {}
        self._working_data = {}
        self._current_page = 0
        self._page_size = self.PAGE_SIZE

        self._column_filters = {}
        self._filter_buttons = {}

        self._quick_search_term = ""
        self._changes_cache = 0
        self._align_cache = {}

        self._dynamic_delegates = {}
        self._custom_delegates = {}
        self._loc_group_map = {}

        self._custom_fields = []
        self._cf_meta = {}
        self._cf_values_map = {}
        self._cf_original = {}
        self.COLUMNS = list(self.BASE_COLUMNS)

        self._load_custom_fields_definitions()
        self._build_columns_list()

        self._column_visibility = {i: True for i in range(len(self.COLUMNS))}

        self.setWindowTitle("تعديل البيانات  -  وضع ايكسل")
        self.setObjectName("ExcelEditorDialog")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {self.CLR_BG};")
        try:
            from PyQt5.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
            if screen is not None:
                # دائماً داخل الشاشة — لا جزء مخفي خارج الحدود
                g = screen.availableGeometry()
                self.setGeometry(g)
                self.setMaximumSize(g.width(), g.height())
            else:
                self.resize(1500, 850)
        except Exception:
            self.resize(1500, 850)

        self._build_ui()
        self._load_data()

        # إعادة الضبط بعد بناء المحتوى (التخطيط قد غيّر الحجم)
        try:
            if screen is not None:
                g = screen.availableGeometry()
                self.setGeometry(g.adjusted(0, 0, -4, -4))
        except Exception:
            pass

    # --------------------------------------------------------
    def resizeEvent(self, event):
        """يمنع أي توسّع يتجاوز حدود الشاشة حتى لو فرضه التخطيط."""
        super().resizeEvent(event)
        try:
            scr = QApplication.primaryScreen()
            if scr is None:
                return
            g = scr.availableGeometry()
            w, h = min(self.width(), g.width() - 4), min(self.height(), g.height() - 4)
            if (w, h) != (self.width(), self.height()):
                self.setGeometry(g.x(), g.y(), w, h)
        except Exception:
            pass

    def minimumSizeHint(self):
        """لا يتجاوز الحد الأدنى حجم الشاشة مهما بلغ عرض الجدول."""
        hint = super().minimumSizeHint()
        try:
            scr = QApplication.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                return QSize(min(hint.width(), g.width()),
                             min(hint.height(), g.height()))
        except Exception:
            pass
        return hint

    # --------------------------------------------------------
    def _load_custom_fields_definitions(self):
        if not HAS_CUSTOM_FIELDS:
            self._custom_fields = []
            return
        try:
            self._custom_fields = custom_field_service.list_definitions()
        except Exception as e:
            print(f"[cf load defs] {e}")
            self._custom_fields = []

    # --------------------------------------------------------
    def _build_columns_list(self):
        self._cf_meta = {}
        cf_by_pos = {}
        for cf in self._custom_fields:
            key = (cf.get("insert_after") or "").strip()
            cf_by_pos.setdefault(key, []).append(cf)
        for key in cf_by_pos:
            cf_by_pos[key].sort(
                key=lambda c: (c.get("sort_order", 0), c.get("id", 0))
            )
        base_keys = {c[0] for c in self.BASE_COLUMNS}
        new_columns = []
        for base_col in self.BASE_COLUMNS:
            base_key = base_col[0]
            new_columns.append(base_col)
            for cf in cf_by_pos.get(base_key, []):
                new_columns.append(self._cf_to_column(cf))
        for key, cfs in cf_by_pos.items():
            if key == "" or key not in base_keys:
                for cf in cfs:
                    new_columns.append(self._cf_to_column(cf))
        self.COLUMNS = new_columns

    # --------------------------------------------------------
    def _cf_to_column(self, cf):
        key = f"cf_{cf['id']}"
        label = cf.get("field_label") or "-"
        ftype = cf.get("field_type") or "text"
        kind = "custom_dynamic"
        width = 130
        self._cf_meta[key] = {"id": cf["id"], "type": ftype}
        return (key, label, kind, width)

    # --------------------------------------------------------
    def _on_table_enter(self, row, col):
        """Enter على عمود ID يفتح ملف الشخص."""
        if col != 0:
            return False
        item = self.table.item(row, 0)
        if not item:
            return False
        pid = item.data(Qt.UserRole)
        if not pid:
            return False
        try:
            parent = self.parent()
            if parent and hasattr(parent, "show_person_profile"):
                parent.show_person_profile(pid)
                return True
        except Exception as e:
            print(f"[open profile from excel] {e}")
        return False

    # --------------------------------------------------------
    def _table_qss(self):
        return f"""
            QTableWidget {{
                background: {self.CLR_CARD};
                border: 1px solid {self.CLR_BORDER};
                border-radius: 10px;
                gridline-color: {self.CLR_BORDER};
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {self.CLR_TEXT};
                selection-background-color: {self.CLR_SELECT_BG};
                selection-color: {self.CLR_SELECT_FG};
                alternate-background-color: {self.CLR_ROW_ALT};
                outline: none;
            }}
            QTableWidget::item {{
                padding: 6px 8px;
                border-bottom: 1px solid {self.CLR_BORDER};
            }}
            QTableWidget::item:selected {{
                background-color: {self.CLR_SELECT_BG};
                color: {self.CLR_SELECT_FG};
            }}
            QTableWidget::item:focus {{
                border: 2px solid {self.CLR_ACCENT};
            }}
        """

    # --------------------------------------------------------
    def _input_qss(self):
        return f"""
            QLineEdit, QComboBox {{
                background: {self.CLR_CARD};
                border: 1px solid {self.CLR_BORDER};
                border-radius: 6px;
                padding: 6px 10px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {self.CLR_TEXT};
            }}
            QLineEdit:focus, QComboBox:focus {{
                border: 2px solid {self.CLR_ACCENT};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: center right;
                width: 22px;
                border-left: 1px solid {self.CLR_BORDER};
                background: {self.CLR_ROW_ALT};
                border-top-right-radius: 6px;
                border-bottom-right-radius: 6px;
            }}
            QComboBox QAbstractItemView {{
                background: white;
                border: 1px solid {self.CLR_BORDER};
                selection-background-color: {self.CLR_ACCENT};
                selection-color: white;
                padding: 4px;
            }}
        """

    # --------------------------------------------------------
    def _btn_qss(self, bg, h, p, pad="8px 16px"):
        return f"""
            QPushButton {{
                background-color: {bg}; color: white; border: none;
                border-radius: 8px; padding: {pad};
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {h}; }}
            QPushButton:pressed {{ background-color: {p}; }}
            QPushButton:disabled {{
                background-color: #CBD5E1; color: #94A3B8;
            }}
        """

    # ========================================================
    #  البناء الأساسي
    # ========================================================
    def _build_ui(self):
        root = QVBoxLayout(self)
        # لا يفرض التخطيط حجماً أدنى كبيراً يتجاوز الشاشة
        root.setSizeConstraint(QLayout.SetNoConstraint)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self._build_info_bar(root)

        content = QWidget()
        content.setStyleSheet(f"background: {self.CLR_BG};")
        cl = QVBoxLayout(content)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(12)

        table_card = QFrame()
        table_card.setStyleSheet(f"""
            QFrame {{
                background: {self.CLR_CARD};
                border: 1px solid {self.CLR_BORDER};
                border-radius: 12px;
            }}
        """)
        tcl = QVBoxLayout(table_card)
        tcl.setContentsMargins(4, 4, 4, 4)
        tcl.setSpacing(0)
        tcl.addWidget(self._build_logo_band())

        self.table = WrappingTableWidget()
        self.table.setObjectName("ExcelTable")
        # الجدول لا يفرض عرضاً أدنى كبيراً — يبقى داخل حدود الشاشة
        self.table.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.table.setMinimumWidth(0)
        self.table.set_filter_row(0)
        self.table.setColumnCount(len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels([c[1] for c in self.COLUMNS])
        self.table.set_enter_handler(self._on_table_enter)

        self.table.setEditTriggers(
            QAbstractItemView.AnyKeyPressed
            | QAbstractItemView.DoubleClicked
            | QAbstractItemView.EditKeyPressed
            | QAbstractItemView.SelectedClicked
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet(self._table_qss() + scrollbar_qss())
        self.table.setLayoutDirection(Qt.RightToLeft)
        self.table.setWordWrap(False)
        self.table.setShowGrid(True)
        self.table.setCornerButtonEnabled(False)
        self.table.itemChanged.connect(self._on_item_changed_autofit)

        custom_header = HidableHeaderView(
            Qt.Horizontal, self.table,
            bg_color=self.CLR_HEADER,
            border_color=self.CLR_HEADER_2,
            text_color="#FFFFFF",
            font_size=fs(11),
        )
        custom_header.setDefaultAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.table.setHorizontalHeader(custom_header)
        custom_header.column_hide_requested.connect(self._on_column_hide_clicked)
        self.table.currentCellChanged.connect(
            lambda *_: custom_header.viewport().update()
        )

        h = custom_header
        for i, (key, label, kind, width) in enumerate(self.COLUMNS):
            if kind.startswith("readonly"):
                h.setSectionResizeMode(i, QHeaderView.ResizeToContents)
            else:
                h.setSectionResizeMode(i, QHeaderView.Interactive)
                self.table.setColumnWidth(i, width)

        for i, (key, label, kind, width) in enumerate(self.COLUMNS):
            if kind.startswith("combo_"):
                if kind == "combo_dynamic":
                    delegate = DynamicComboDelegate(key, self.table)
                    self._dynamic_delegates[key] = delegate
                    self.table.setItemDelegateForColumn(i, delegate)
                else:
                    choices = self.CHOICES.get(kind, [])
                    self.table.setItemDelegateForColumn(
                        i, ComboDelegate(choices, self.table)
                    )

        for i, (key, label, kind, width) in enumerate(self.COLUMNS):
            if kind == "custom_dynamic":
                cf_id = self._cf_meta[key]["id"]
                delegate = CustomDynamicDelegate(cf_id, self.table)
                self._custom_delegates[key] = delegate
                self.table.setItemDelegateForColumn(i, delegate)

        self.table.cellChanged.connect(self._on_cell_changed)
        tcl.addWidget(self.table)
        cl.addWidget(table_card, 1)

        self.pagination = PaginationBar(page_size=self._page_size)
        self.pagination.page_changed.connect(self._on_page_changed)
        self.pagination.page_size_changed.connect(self._on_page_size_changed)
        cl.addWidget(self.pagination)

        root.addWidget(content, 1)
        self._build_footer(root)

    # --------------------------------------------------------
    def _build_info_bar(self, parent):
        info_bar = QFrame()
        info_bar.setStyleSheet(f"""
            QFrame {{
                background: {self.CLR_CARD};
                border-bottom: 2px solid {self.CLR_ACCENT_SOFT};
            }}
        """)
        ibl = QHBoxLayout(info_bar)
        ibl.setContentsMargins(24, 10, 24, 10)
        ibl.setSpacing(12)

        self.stat_total = self._make_stat_chip(
            "📋", "الكل", "0", self.CLR_HEADER
        )
        self.stat_filtered = self._make_stat_chip(
            "👁️", "مرئي", "0", self.CLR_ACCENT
        )
        self.stat_changes = self._make_stat_chip(
            "⚠️", "تعديلات غير محفوظة", "0", "#D97706"
        )

        ibl.addWidget(self.stat_total)
        ibl.addWidget(self.stat_filtered)
        ibl.addWidget(self.stat_changes)
        ibl.addStretch()

        search_lbl = QLabel("🔍")
        search_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px;
            color: {self.CLR_HEADER};
            background: transparent;
        """)
        ibl.addWidget(search_lbl)

        self.quick_search_input = QLineEdit()
        self.quick_search_input.setPlaceholderText(
            "🔍  بحث سريع: الاسم / الأب / الأم / رقم السجل / الهاتف..."
        )
        self.quick_search_input.setMinimumWidth(360)
        self.quick_search_input.setMinimumHeight(34)
        self.quick_search_input.setStyleSheet(self._input_qss())
        self.quick_search_input.setClearButtonEnabled(True)
        self.quick_search_input.returnPressed.connect(
            self._on_quick_search_changed
        )
        ibl.addWidget(self.quick_search_input)

        parent.addWidget(info_bar)

    # --------------------------------------------------------
    def _on_quick_search_changed(self):
        """لا تُطبَّق الفلترة إلا عند الضغط على Enter."""
        self._quick_search_term = (
            self.quick_search_input.text() or ""
        ).strip()
        try:
            self._apply_all_filters()
        except Exception as e:
            print(f"[quick_search] {e}")

    # --------------------------------------------------------
    def _make_stat_chip(self, icon, label, value, color):
        chip = QLabel(f"{icon}  {label}:  {value}")
        chip.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            font-weight: bold;
            color: {color};
            background-color: {color}15;
            border: 1px solid {color}40;
            border-radius: 10px;
            padding: 6px 14px;
        """)
        return chip

    # --------------------------------------------------------
    def _build_logo_band(self):
        LOGO_PX = 95
        band = QFrame()
        band.setFixedHeight(LOGO_PX + 24)
        band.setStyleSheet(f"""
            QFrame {{
                background: {self.CLR_CARD};
                border: none;
                border-bottom: 2px solid {self.CLR_ACCENT_SOFT};
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
            }}
        """)
        lay = QHBoxLayout(band)
        lay.setContentsMargins(20, 10, 20, 10)
        lay.setSpacing(16)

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
                f"font-size: {fs(40)}px; color: {self.CLR_ACCENT}; "
                "background: transparent; border: none;"
            )
        lay.addWidget(logo)

        txt_col = QVBoxLayout()
        txt_col.setSpacing(4)
        t1 = QLabel("المِرقاب")
        t1.setStyleSheet(f"""
            color: {self.CLR_HEADER};
            background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(16)}px; font-weight: bold;
        """)
        txt_col.addWidget(t1)

        t2 = QLabel(
            f"✏️ اكتب مباشرة للتعديل  •  "
            f"⏎ اضغط Enter على ID لفتح ملف الشخص  •  "
            f"⬅️➡️ الأسهم للتنقل  •  "
            f"❌ انقر ✕ على رأس العمود لإخفائه  •  "
            f"📄 {self.PAGE_SIZE} صف/صفحة"
        )
        t2.setStyleSheet(f"""
            color: {self.CLR_TEXT_MUTED};
            background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        txt_col.addWidget(t2)
        lay.addLayout(txt_col)
        lay.addStretch()

        self.cols_btn = QPushButton("👁️  الأعمدة")
        self.cols_btn.setCursor(Qt.PointingHandCursor)
        self.cols_btn.setMinimumHeight(40)
        self.cols_btn.setToolTip("إظهار أو إخفاء الأعمدة مؤقتاً")
        self.cols_btn.setStyleSheet(self._btn_qss(
            self.CLR_ACCENT, "#34D399", "#059669", pad="8px 16px"
        ))
        self.cols_btn.clicked.connect(self._open_columns_dialog)
        lay.addWidget(self.cols_btn)

        self.clear_filters_btn = QPushButton("🧹  مسح الفلاتر")
        self.clear_filters_btn.setCursor(Qt.PointingHandCursor)
        self.clear_filters_btn.setMinimumHeight(40)
        self.clear_filters_btn.setStyleSheet(self._btn_qss(
            self.CLR_HEADER, self.CLR_HEADER_2, "#064E3B", pad="8px 16px"
        ))
        self.clear_filters_btn.clicked.connect(self._clear_all_filters)
        lay.addWidget(self.clear_filters_btn)

        self.refresh_btn = QPushButton("🔄  تحديث")
        self.refresh_btn.setCursor(Qt.PointingHandCursor)
        self.refresh_btn.setMinimumHeight(40)
        self.refresh_btn.setToolTip("يعيد بناء قوائم القيم الفريدة لكل عمود")
        self.refresh_btn.setStyleSheet(self._btn_qss(
            self.CLR_HEADER, self.CLR_HEADER_2, "#064E3B", pad="8px 16px"
        ))
        self.refresh_btn.clicked.connect(self._refresh_unique_values)
        lay.addWidget(self.refresh_btn)
        return band

    # --------------------------------------------------------
    def _build_footer(self, parent):
        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background: {self.CLR_CARD};
                border-top: 1px solid {self.CLR_BORDER};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(24, 14, 24, 14)
        fl.setSpacing(10)

        self.dirty_lbl = QLabel("")
        self.dirty_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
            color: #D97706;
            background-color: #FEF3C7;
            border-radius: 8px; padding: 8px 16px;
        """)
        fl.addWidget(self.dirty_lbl)
        fl.addStretch()

        close_btn = QPushButton("❌  إغلاق")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setMinimumHeight(44)
        close_btn.setStyleSheet(self._btn_qss(
            "#94A3B8", "#CBD5E1", "#64748B", pad="10px 28px"
        ))
        close_btn.clicked.connect(self.close)
        fl.addWidget(close_btn)

        save_btn = QPushButton("💾  حفظ التعديلات")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setMinimumHeight(44)
        save_btn.setStyleSheet(self._btn_qss(
            self.CLR_ACCENT, "#34D399", "#059669", pad="10px 30px"
        ))
        save_btn.clicked.connect(self._save)
        fl.addWidget(save_btn)
        parent.addWidget(footer)

        # منع Enter داخل حقول النص من تفعيل الزر الافتراضي (مثل زر الأعمدة)
        for btn in self.findChildren(QPushButton):
            btn.setAutoDefault(False)
            btn.setDefault(False)

    # ========================================================
    #  تحميل البيانات
    # ========================================================
    def _load_data(self):
        self._loading = True
        try:
            try:
                persons = person_service.list_all_with_team_marker()
            except Exception:
                persons = person_service.list_all()

            self._all_persons = persons

            for p in persons:
                try:
                    pid_iter = p.get("id")
                    if not (p.get("mother_name") or "").strip():
                        m = relationship_service.get_mother(pid_iter)
                        if m:
                            p["mother_name"] = m.get("full_name") or ""
                    if not (p.get("father_name") or "").strip():
                        f = relationship_service.get_father(pid_iter)
                        if f:
                            p["father_name"] = f.get("full_name") or ""
                except Exception as e:
                    print(f"[enrich parents] person #{p.get('id')}: {e}")

            self._original_data = {p["id"]: dict(p) for p in persons}
            self._working_data = {p["id"]: dict(p) for p in persons}
            self._filtered_persons = list(persons)
            self._current_page = 0
            try:
                if HAS_LOCATION and location_service is not None:
                    self._loc_group_map = (
                        location_service.get_location_group_map()
                    )
                else:
                    self._loc_group_map = {}
            except Exception:
                self._loc_group_map = {}

            if HAS_CUSTOM_FIELDS:
                try:
                    self._cf_original = (
                        custom_field_service.get_all_values_map()
                    )
                except Exception as e:
                    print(f"[cf load values] {e}")
                    self._cf_original = {}
            else:
                self._cf_original = {}
            self._cf_values_map = {
                pid: dict(vals) for pid, vals in self._cf_original.items()
            }

            self.table.blockSignals(True)
            self.table.setUpdatesEnabled(False)

            while self.table.rowCount() > 0:
                self.table.removeRow(0)
            self.table.insertRow(0)
            self.table.setRowHeight(0, 52)

            self._filter_buttons = {}
            for i, (key, label, kind, width) in enumerate(self.COLUMNS):
                btn = ExcelFilterButton(key, label, parent=self)
                if hasattr(btn, "btn"):
                    btn.btn.setAutoDefault(False)
                    btn.btn.setDefault(False)
                btn.filter_changed.connect(self._on_column_filter_changed)
                try:
                    btn.setFocusPolicy(Qt.NoFocus)
                    if hasattr(btn, "btn"):
                        btn.btn.setFocusPolicy(Qt.NoFocus)
                except Exception:
                    pass
                self.table.setCellWidget(0, i, btn)
                self._filter_buttons[key] = btn

            self.table.setUpdatesEnabled(True)
            self.table.blockSignals(False)

            self._refresh_unique_values()
            self.pagination.reset(len(self._filtered_persons))
            self._render_page()
            self._update_status()

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ", f"تعذّر تحميل البيانات:\n{e}")
        finally:
            self._loading = False

    # --------------------------------------------------------
    def _refresh_unique_values(self):
        for key, btn in self._filter_buttons.items():
            values = self._collect_unique_values(key)
            btn.set_all_values(values)
        for key, delegate in self._dynamic_delegates.items():
            try:
                delegate._refresh_values()
            except Exception as e:
                print(f"[refresh dynamic delegate] {key}: {e}")
        for key, delegate in self._custom_delegates.items():
            try:
                delegate._refresh_values()
            except Exception as e:
                print(f"[refresh custom delegate] {key}: {e}")

    # --------------------------------------------------------
    def _collect_unique_values(self, key):
        if key in self._cf_meta:
            cf_id = self._cf_meta[key]["id"]
            try:
                return custom_field_service.get_distinct_values(cf_id)
            except Exception:
                return []
        seen = set()
        result = []
        for pid, data in self._working_data.items():
            val = data.get(key)
            if val is None:
                val = ""
            sval = str(val).strip()
            if sval not in seen:
                seen.add(sval)
                result.append(sval)
        result = [v for v in result if v != ""]
        result.sort()
        if "" in seen:
            result.append("")
        return result

    # --------------------------------------------------------
    def _on_column_filter_changed(self, column_key, selected_set):
        self._column_filters[column_key] = selected_set
        self._apply_all_filters()

    # --------------------------------------------------------
    def _clear_all_filters(self):
        for btn in self._filter_buttons.values():
            btn.clear_filter()
        self._column_filters.clear()

        if hasattr(self, "quick_search_input"):
            self.quick_search_input.blockSignals(True)
            self.quick_search_input.clear()
            self.quick_search_input.blockSignals(False)
        self._quick_search_term = ""

        self._apply_all_filters()

    # --------------------------------------------------------
    def _apply_all_filters(self):
        active = {k: v for k, v in self._column_filters.items() if v is not None}
        term = (getattr(self, "_quick_search_term", "") or "").strip().lower()

        def quick_match(p):
            if not term:
                return True
            data = self._working_data.get(p["id"], p)
            haystacks = (
                data.get("full_name"),
                data.get("first_name"),
                data.get("father_name"),
                data.get("family_name"),
                data.get("mother_name"),
                data.get("registration_number"),
                data.get("phone"),
                data.get("alt_phone"),
            )
            for h in haystacks:
                if h and term in str(h).lower():
                    return True
            return False

        if not active and not term:
            self._filtered_persons = list(self._all_persons)
        else:
            result = []
            for p in self._all_persons:
                if not quick_match(p):
                    continue
                data = self._working_data.get(p["id"], p)
                ok = True
                for key, allowed in active.items():
                    if key in self._cf_meta:
                        cf_id = self._cf_meta[key]["id"]
                        v = self._cf_values_map.get(p["id"], {}).get(cf_id)
                        sval = "" if v is None else str(v).strip()
                        if sval not in allowed:
                            ok = False
                            break
                    else:
                        val = data.get(key)
                        if val is None:
                            val = ""
                        sval = str(val).strip()
                        if sval not in allowed:
                            ok = False
                            break
                if ok:
                    result.append(p)
            self._filtered_persons = result

        self._current_page = 0
        # منع إعادة الرسم المزدوج: reset يُصدر page_changed فيستدعي _render_page
        self.pagination.blockSignals(True)
        self.pagination.reset(len(self._filtered_persons))
        self.pagination.blockSignals(False)
        # أثناء البحث لا نعيد تكييف الأعمدة (أثقل عملية في الرسم)
        self._render_page(autofit=False)

    # --------------------------------------------------------
    def _render_page(self, autofit=True):
        self._loading = True
        try:
            self.table.setUpdatesEnabled(False)
            self.table.blockSignals(True)

            while self.table.rowCount() > 1:
                self.table.removeRow(1)

            start = self._current_page * self._page_size
            end = start + self._page_size
            page_persons = self._filtered_persons[start:end]

            for p in page_persons:
                r = self.table.rowCount()
                self.table.insertRow(r)
                self.table.setRowHeight(r, 42)
                data = self._working_data.get(p["id"], p)
                self._fill_row(r, p["id"], data)
        except Exception as e:
            import traceback
            traceback.print_exc()
        finally:
            self.table.blockSignals(False)
            self.table.setUpdatesEnabled(True)
            self._loading = False
            if autofit:
                self._autofit_columns()
            self._update_status(recompute=False)

    # --------------------------------------------------------
    def _autofit_columns(self):
        """كل عمود يتكيّف مع أطول نص موجود في خلاياه."""
        try:
            header = self.table.horizontalHeader()
            for col in range(self.table.columnCount()):
                if self.table.isColumnHidden(col):
                    continue
                header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
            self.table.resizeColumnsToContents()
        except Exception:
            pass

    def _on_item_changed_autofit(self, item):
        """إعادة ضبط العمود فور تعديل أي خلية."""
        if getattr(self, "_loading", False) or item is None:
            return
        try:
            col = item.column()
            self.table.horizontalHeader().setSectionResizeMode(
                col, QHeaderView.ResizeToContents)
            self.table.resizeColumnToContents(col)
        except Exception:
            pass

    # --------------------------------------------------------
    def _align(self, text):
        """تخزين محاذاة النص مؤقتاً لتسريع إعادة رسم الجدول عند البحث."""
        key = str(text)
        value = self._align_cache.get(key)
        if value is None:
            value = smart_text_align(text)
            self._align_cache[key] = value
        return value

    # --------------------------------------------------------
    def _fill_row(self, row, pid, data):
        for col, (key, label, kind, width) in enumerate(self.COLUMNS):
            if self.table.isColumnHidden(col):
                continue
            value = data.get(key)

            if kind == "readonly":
                txt = str(value if value is not None else "")
                item = QTableWidgetItem(txt)
                item.setTextAlignment(Qt.AlignCenter)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                item.setData(Qt.UserRole, pid)
                self.table.setItem(row, col, item)

            elif kind == "readonly_int":
                info = self._loc_group_map.get(pid, {})
                cnt = info.get("count", 0)
                txt = str(cnt) if cnt > 0 else "-"
                item = QTableWidgetItem(txt)
                item.setTextAlignment(Qt.AlignCenter)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                item.setData(Qt.UserRole, pid)
                if cnt > 0:
                    item.setForeground(QColor(map_color(COLORS["success"])))
                self.table.setItem(row, col, item)

            elif kind == "readonly_text":
                info = self._loc_group_map.get(pid, {})
                grp = info.get("group_name")
                txt = grp if grp else "-"
                item = QTableWidgetItem(txt)
                item.setTextAlignment(self._align(txt))
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                item.setData(Qt.UserRole, pid)
                if grp:
                    item.setForeground(QColor(map_color(COLORS["primary"])))
                self.table.setItem(row, col, item)

            elif kind == "text":
                text = "" if value is None else str(value)
                item = QTableWidgetItem(text)
                item.setTextAlignment(self._align(text))
                item.setData(Qt.UserRole, pid)
                self.table.setItem(row, col, item)

            elif kind == "combo_dynamic":
                text = "" if value is None else str(value)
                item = QTableWidgetItem(text)
                item.setTextAlignment(self._align(text))
                item.setData(Qt.UserRole, pid)
                item.setData(Qt.UserRole + 1, text)
                self.table.setItem(row, col, item)

            elif kind.startswith("combo_"):
                display = "-"
                for ar, code in self.CHOICES.get(kind, []):
                    if code == value:
                        display = ar
                        break
                item = QTableWidgetItem(display)
                item.setTextAlignment(Qt.AlignCenter)
                item.setData(Qt.UserRole, pid)
                item.setData(Qt.UserRole + 1, value)
                self.table.setItem(row, col, item)

            elif kind == "custom_dynamic":
                cf_id = self._cf_meta[key]["id"]
                v = self._cf_values_map.get(pid, {}).get(cf_id)
                txt = "" if v is None else str(v)
                item = QTableWidgetItem(txt)
                item.setTextAlignment(self._align(txt))
                item.setData(Qt.UserRole, pid)
                self.table.setItem(row, col, item)

    # --------------------------------------------------------
    def _on_cell_changed(self, row, col):
        if self._loading or row == 0:
            return
        key, label, kind, width = self.COLUMNS[col]
        if kind.startswith("readonly"):
            return
        item = self.table.item(row, col)
        if not item:
            return
        pid = item.data(Qt.UserRole)
        if pid is None:
            return

        if kind == "custom_dynamic":
            new_val = item.text().strip() or None
            cf_id = self._cf_meta[key]["id"]
            self._cf_values_map.setdefault(pid, {})[cf_id] = new_val
            self._update_status()
            return

        if kind == "combo_dynamic":
            new_val = item.text().strip() or None
        elif kind.startswith("combo_"):
            new_val = item.data(Qt.UserRole + 1)
        else:
            new_val = item.text().strip() or None

        if pid in self._working_data:
            self._working_data[pid][key] = new_val
            if key in ("first_name", "father_name", "family_name"):
                self._rebuild_full_name(pid)
        self._update_status()

    # --------------------------------------------------------
    def _rebuild_full_name(self, pid):
        data = self._working_data.get(pid, {})
        first = (data.get("first_name") or "").strip()
        father = (data.get("father_name") or "").strip()
        family = (data.get("family_name") or "").strip()
        parts = [p for p in (first, father, family) if p]
        data["full_name"] = " ".join(parts) if parts else None

    # --------------------------------------------------------
    def _on_column_hide_clicked(self, col_index):
        if col_index <= 0 or col_index >= len(self.COLUMNS):
            return
        visible = [i for i in range(len(self.COLUMNS))
                   if not self.table.isColumnHidden(i)]
        if len(visible) <= 1:
            QMessageBox.information(
                self, "تنبيه",
                "لا يمكن إخفاء كل الأعمدة - يجب أن يبقى عمود واحد على الأقل."
            )
            return
        self._column_visibility[col_index] = False
        self.table.setColumnHidden(col_index, True)
        key, label, _, _ = self.COLUMNS[col_index]
        self.dirty_lbl.setText(
            f"👁️  تم إخفاء العمود «{label}»  -  "
            f"يمكنك استعادته من زر «👁️ الأعمدة»"
        )
        self.dirty_lbl.setVisible(True)

    # --------------------------------------------------------
    def _open_columns_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("👁️  إظهار / إخفاء الأعمدة")
        dlg.setLayoutDirection(Qt.RightToLeft)
        dlg.setStyleSheet(f"background-color: {self.CLR_BG};")
        dlg.setMinimumSize(420, 560)

        root = QVBoxLayout(dlg)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        hdr = QLabel("👁️  اختر الأعمدة المراد عرضها")
        hdr.setStyleSheet(f"""
            background: {self.CLR_HEADER};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px;
            font-weight: bold;
            padding: 14px 20px;
        """)
        hdr.setAlignment(Qt.AlignCenter)
        root.addWidget(hdr)

        body = QWidget()
        body.setStyleSheet(f"background: {self.CLR_CARD};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(16, 14, 16, 14)
        bl.setSpacing(6)

        tools = QHBoxLayout()
        tools.setSpacing(6)

        sel_all = QPushButton("✅ إظهار الكل")
        sel_all.setCursor(Qt.PointingHandCursor)
        sel_all.setMinimumHeight(32)
        sel_all.setStyleSheet(self._btn_qss(
            self.CLR_ACCENT, "#34D399", "#059669", pad="6px 14px"
        ))
        tools.addWidget(sel_all)

        unsel_all = QPushButton("❌ إخفاء الكل")
        unsel_all.setCursor(Qt.PointingHandCursor)
        unsel_all.setMinimumHeight(32)
        unsel_all.setStyleSheet(self._btn_qss(
            "#94A3B8", "#CBD5E1", "#64748B", pad="6px 14px"
        ))
        tools.addWidget(unsel_all)
        tools.addStretch()
        bl.addLayout(tools)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"QScrollArea {{ border: 1px solid {self.CLR_BORDER};"
            f" border-radius: 8px; background: {self.CLR_CARD}; }}"
        )
        scroll_body = QWidget()
        scroll_body.setStyleSheet(f"background: {self.CLR_CARD};")
        sbl = QVBoxLayout(scroll_body)
        sbl.setContentsMargins(12, 10, 12, 10)
        sbl.setSpacing(4)

        checkboxes = {}
        for i, (key, label, kind, width) in enumerate(self.COLUMNS):
            cb = QCheckBox(label)
            cb.setChecked(self._column_visibility.get(i, True))
            cb.setStyleSheet(f"""
                QCheckBox {{
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(11)}px;
                    color: {self.CLR_TEXT};
                    padding: 6px 4px;
                    spacing: 8px;
                }}
                QCheckBox::indicator {{
                    width: 18px; height: 18px;
                }}
                QCheckBox::indicator:unchecked {{
                    border: 2px solid {self.CLR_BORDER};
                    background: white;
                    border-radius: 4px;
                }}
                QCheckBox::indicator:checked {{
                    border: 2px solid {self.CLR_ACCENT};
                    background: {self.CLR_ACCENT};
                    border-radius: 4px;
                }}
            """)
            if key == "id":
                cb.setEnabled(False)
                cb.setChecked(True)
            sbl.addWidget(cb)
            checkboxes[i] = cb

        sbl.addStretch()
        scroll.setWidget(scroll_body)
        bl.addWidget(scroll, 1)

        def _select_all_columns():
            for cb in checkboxes.values():
                cb.setChecked(True)

        def _unselect_all_columns():
            for i, cb in checkboxes.items():
                if self.COLUMNS[i][0] == "id":
                    continue
                cb.setChecked(False)

        sel_all.clicked.connect(_select_all_columns)
        unsel_all.clicked.connect(_unselect_all_columns)
        root.addWidget(body, 1)

        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background: {self.CLR_CARD};
                border-top: 1px solid {self.CLR_BORDER};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(16, 12, 16, 12)
        fl.addStretch()

        cancel = QPushButton("إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(38)
        cancel.setStyleSheet(self._btn_qss(
            "#94A3B8", "#CBD5E1", "#64748B", pad="8px 20px"
        ))
        cancel.clicked.connect(dlg.reject)
        fl.addWidget(cancel)

        apply_btn = QPushButton("✅ تطبيق")
        apply_btn.setCursor(Qt.PointingHandCursor)
        apply_btn.setMinimumHeight(38)
        apply_btn.setStyleSheet(self._btn_qss(
            self.CLR_ACCENT, "#34D399", "#059669", pad="8px 24px"
        ))

        def _apply():
            for i, cb in checkboxes.items():
                self._column_visibility[i] = cb.isChecked()
            self._apply_column_visibility()
            dlg.accept()

        apply_btn.clicked.connect(_apply)
        fl.addWidget(apply_btn)
        root.addWidget(footer)
        dlg.exec_()

    # --------------------------------------------------------
    def _apply_column_visibility(self):
        for i in range(len(self.COLUMNS)):
            visible = self._column_visibility.get(i, True)
            self.table.setColumnHidden(i, not visible)

    # --------------------------------------------------------
    def _on_page_changed(self, page_index):
        self._current_page = page_index
        self._render_page()

    # --------------------------------------------------------
    def _on_page_size_changed(self, size):
        self._page_size = size
        self.pagination.reset(len(self._filtered_persons))
        self._render_page()

    # --------------------------------------------------------
    def _update_status(self, recompute=True):
        total = len(self._all_persons)
        filtered = len(self._filtered_persons)
        if recompute or not hasattr(self, "_changes_cache"):
            self._changes_cache = self._count_changes()
        changes = self._changes_cache
        self.stat_total.setText(f"📋  الكل:  {total}")
        self.stat_filtered.setText(f"👁️  مرئي:  {filtered}")
        self.stat_changes.setText(f"⚠️  تعديلات غير محفوظة:  {changes}")
        if changes:
            self.dirty_lbl.setText(f"⚠️  لديك {changes} تعديل غير محفوظ")
            self.dirty_lbl.setVisible(True)
        else:
            self.dirty_lbl.setVisible(False)

    # --------------------------------------------------------
    def _count_changes(self):
        count = 0
        for pid, data in self._working_data.items():
            orig = self._original_data.get(pid, {})
            for key, val in data.items():
                if key == "_is_team":
                    continue
                if orig.get(key) != val:
                    count += 1
                    break
        all_pids = set(self._cf_values_map) | set(self._cf_original)
        for pid in all_pids:
            cur = self._cf_values_map.get(pid, {})
            orig = self._cf_original.get(pid, {})
            cur_clean = {k: v for k, v in cur.items() if v not in (None, "")}
            orig_clean = {k: v for k, v in orig.items() if v not in (None, "")}
            if cur_clean != orig_clean:
                count += 1
        return count

    # ========================================================
    #  دوال الحفظ — _commit_pending_edit + _save + closeEvent
    # ========================================================
    def _commit_pending_edit(self):
        try:
            fw = QApplication.focusWidget()
            if fw is not None and fw is not self.table:
                fw.clearFocus()
                QApplication.processEvents()

            if self.table.state() == QAbstractItemView.EditingState:
                idx = self.table.currentIndex()
                if idx.isValid():
                    try:
                        self.table.closePersistentEditor(idx)
                    except Exception:
                        pass

                    try:
                        editor = self.table.indexWidget(idx)
                        if editor is not None:
                            self.table.commitData(editor)
                            self.table.closeEditor(
                                editor,
                                QAbstractItemDelegate.NoHint
                            )
                    except Exception as e:
                        print(f"[commit explicit] {e}")

                try:
                    self.table.setCurrentIndex(
                        self.table.model().index(-1, -1)
                    )
                except Exception:
                    pass
                QApplication.processEvents()

            self.table.clearFocus()
            QApplication.processEvents()
        except Exception as e:
            print(f"[_commit_pending_edit] {e}")

    # --------------------------------------------------------
    def _force_read_open_editor(self):
        try:
            idx = self.table.currentIndex()
            if not idx.isValid():
                return
            if self.table.state() != QAbstractItemView.EditingState:
                return
            editor = self.table.focusWidget()
            if editor is None:
                return
            row, col = idx.row(), idx.column()
            if row < 1 or col < 0 or col >= len(self.COLUMNS):
                return
            key, label, kind, width = self.COLUMNS[col]

            new_val = None
            if isinstance(editor, QComboBox):
                new_val = editor.currentText().strip() or None
            elif isinstance(editor, QLineEdit):
                new_val = editor.text().strip() or None

            if new_val is None:
                return

            pid_item = self.table.item(row, col)
            if not pid_item:
                return
            pid = pid_item.data(Qt.UserRole)
            if pid is None:
                return

            if kind == "custom_dynamic":
                cf_id = self._cf_meta[key]["id"]
                self._cf_values_map.setdefault(pid, {})[cf_id] = new_val
            elif kind in ("text", "combo_dynamic"):
                if pid in self._working_data:
                    self._working_data[pid][key] = new_val
            elif kind.startswith("combo_"):
                if isinstance(editor, QComboBox):
                    code = editor.currentData()
                    if pid in self._working_data:
                        self._working_data[pid][key] = code
        except Exception as e:
            print(f"[_force_read_open_editor] {e}")

    # --------------------------------------------------------
    def _sync_visible_table_to_maps(self):
        name_fields = ("first_name", "father_name", "family_name")
        names_changed = set()

        for row in range(1, self.table.rowCount()):
            for col in range(self.table.columnCount()):
                if self.table.isColumnHidden(col):
                    continue
                item = self.table.item(row, col)
                if not item:
                    continue
                pid = item.data(Qt.UserRole)
                if pid is None:
                    continue
                try:
                    key, label, kind, width = self.COLUMNS[col]
                except Exception:
                    continue
                if kind.startswith("readonly"):
                    continue
                try:
                    if kind == "custom_dynamic":
                        new_val = item.text().strip() or None
                        cf_id = self._cf_meta[key]["id"]
                        self._cf_values_map.setdefault(pid, {})[cf_id] = new_val
                    elif kind == "combo_dynamic":
                        new_val = item.text().strip() or None
                        if pid in self._working_data:
                            self._working_data[pid][key] = new_val
                    elif kind.startswith("combo_"):
                        new_val = item.data(Qt.UserRole + 1)
                        if pid in self._working_data:
                            self._working_data[pid][key] = new_val
                    else:
                        new_val = item.text().strip() or None
                        if pid in self._working_data:
                            self._working_data[pid][key] = new_val
                            if key in name_fields:
                                names_changed.add(pid)
                except Exception as e:
                    print(f"[sync cell {row},{col}] {e}")

        for pid in names_changed:
            try:
                self._rebuild_full_name(pid)
            except Exception as e:
                print(f"[sync rebuild name {pid}] {e}")

    # --------------------------------------------------------
    def _save(self):
        self._commit_pending_edit()
        self._force_read_open_editor()
        self._sync_visible_table_to_maps()

        updates = {}
        for pid, data in self._working_data.items():
            orig = self._original_data.get(pid, {})
            diff = {}
            for key, val in data.items():
                if key == "_is_team":
                    continue
                if orig.get(key) != val:
                    diff[key] = val
            if any(k in diff for k in
                   ("first_name", "father_name", "family_name")):
                self._rebuild_full_name(pid)
                new_full = self._working_data[pid].get("full_name")
                if orig.get("full_name") != new_full:
                    diff["full_name"] = new_full
            if diff:
                updates[pid] = diff

        cf_updates = []
        if HAS_CUSTOM_FIELDS:
            all_pids = set(self._cf_values_map) | set(self._cf_original)
            for pid in all_pids:
                cur_vals = self._cf_values_map.get(pid, {}) or {}
                orig_vals = self._cf_original.get(pid, {}) or {}
                for fid, val in cur_vals.items():
                    if orig_vals.get(fid) != val:
                        cf_updates.append((pid, fid, val))
                for fid in orig_vals:
                    if fid not in cur_vals:
                        cf_updates.append((pid, fid, None))

        if not updates and not cf_updates:
            QMessageBox.information(self, "تنبيه", "لا توجد تعديلات للحفظ.")
            return True

        total_changes = len(updates) + len({u[0] for u in cf_updates})

        reply = QMessageBox.question(
            self, "تأكيد الحفظ",
            f"سيتم حفظ تعديلات على {total_changes} شخص.\n\n"
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return False

        ok, fail = 0, 0
        errors = []

        for pid, data in updates.items():
            try:
                person_service.update(pid, data)
                if pid in self._original_data:
                    self._original_data[pid].update(data)
                ok += 1
            except Exception as e:
                errors.append(f"ID {pid}: {e}")
                fail += 1

        cf_saved = 0
        cf_errors = []
        if HAS_CUSTOM_FIELDS and cf_updates:
            for pid, fid, val in cf_updates:
                try:
                    custom_field_service.set_value(pid, fid, val)
                    cf_saved += 1
                except Exception as e:
                    cf_errors.append(f"شخص #{pid} / حقل #{fid}: {e}")
                    print(f"[cf save {pid}/{fid}] {e}")
            try:
                self._cf_original = (
                    custom_field_service.get_all_values_map()
                )
                self._cf_values_map = {
                    pid: dict(vals)
                    for pid, vals in self._cf_original.items()
                }
            except Exception as e:
                print(f"[cf reload after save] {e}")

        self._update_status()
        try:
            self._refresh_unique_values()
        except Exception:
            pass

        msg = f"✅  تم حفظ تعديلات {ok} شخص."
        if cf_saved:
            msg += f"\n🧩  تم حفظ {cf_saved} قيمة عمود مخصص."
        if cf_errors:
            msg += f"\n⚠️  فشل {len(cf_errors)} قيمة عمود مخصص."
            msg += "\n\nأول الأخطاء:\n" + "\n".join(cf_errors[:3])
        if fail:
            msg += f"\n⚠️  فشل {fail}."
            if errors:
                msg += "\n\nأول الأخطاء:\n" + "\n".join(errors[:3])
        QMessageBox.information(self, "تم", msg)
        return True

    # --------------------------------------------------------
    def closeEvent(self, event):
        self._commit_pending_edit()
        self._force_read_open_editor()
        self._sync_visible_table_to_maps()

        changes = self._count_changes()
        if changes > 0:
            reply = QMessageBox.question(
                self, "تعديلات غير محفوظة",
                f"لديك تعديلات على {changes} شخصًا لم تُحفظ.\n\n"
                "هل تريد حفظها قبل الإغلاق؟",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
                QMessageBox.Save,
            )
            if reply == QMessageBox.Save:
                if not self._save():
                    event.ignore()
                    return
            elif reply == QMessageBox.Cancel:
                event.ignore()
                return
        event.accept()


# ============================================================
#  ما يُصدَّر
# ============================================================
__all__ = [
    "PersonExcelEditorDialog",
]