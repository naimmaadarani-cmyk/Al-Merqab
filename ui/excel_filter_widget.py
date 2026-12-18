# -*- coding: utf-8 -*-
"""
============================================================
  excel_filter_widget.py  (نسخة أخيرة + تصميم أخضر + موضع ذكي)
  ----------------------------------------------------------
  ✅ كل عنصر بارتفاع ثابت (28px) بدل expansion كامل.
  ✅ Checkbox أصغر وأكثر تناسقاً (14px).
  ✅ نافذة منبثقة بحجم معقول (لا تشغل الشاشة).
  ✅ 🎨 تصميم أخضر موحّد (أخضر داكن / أخضر فاتح / أبيض / رمادي فاتح).
  ✅ 🆕 موضع ذكي للنافذة المنبثقة — يبقى داخل حدود الشاشة دائماً
       (لا يخرج يميناً/يساراً/أسفل/أعلى).
============================================================
"""

from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QDialog, QFrame,
    QCheckBox, QSizePolicy, QGraphicsDropShadowEffect,
    QApplication,   # ⭐ جديد — لمعرفة حدود الشاشة
)


# ============================================================
#  🎨 الألوان (مطابقة للتصميم الأخضر الجديد)
# ============================================================
COLORS = {
    # أخضر داكن (لون القائمة الجانبية)
    "primary":         "#065F46",
    "primary_hover":   "#047857",
    "primary_pressed": "#064E3B",
    "primary_light":   "#a7c9b8",

    # أخضر مميز (Accent)
    "success":         "#10B981",
    "success_hover":   "#34D399",
    "success_pressed": "#059669",
    "success_light":   "#F0FDF4",

    # أحمر (أخطاء)
    "danger":          "#EF4444",
    "danger_hover":    "#F87171",
    "danger_pressed":  "#DC2626",

    # برتقالي (تحذير)
    "warning":         "#F59E0B",
    "warning_hover":   "#FBBF24",
    "warning_pressed": "#D97706",
    "warning_light":   "#FEF3C7",

    # رمادي فاتح (خلفيات)
    "bg":              "#F8FAFC",
    "card":            "#FFFFFF",
    "border":          "#D1FAE5",
    "text":            "#1E2A3A",
    "text_muted":      "#64748B",
    "text_light":      "#94A3B8",
    "slate_300":       "#CBD5E1",
    "slate_400":       "#94A3B8",
    "slate_500":       "#64748B",
}

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
def fs(s): return round(s * FONT_SCALE)


def _btn_qss(bg, h, p, padding="8px 16px", size=None, radius=8):
    sz = size or fs(11)
    return f"""
        QPushButton {{
            background-color: {bg}; color: white; border: none;
            border-radius: {radius}px; padding: {padding};
            font-family: "{FONT_FAMILY}"; font-size: {sz}px;
            font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {h}; }}
        QPushButton:pressed {{ background-color: {p}; }}
        QPushButton:disabled {{
            background-color: {COLORS['slate_300']};
            color: {COLORS['slate_500']};
        }}
    """


# ============================================================
#  🔍 نافذة الفلتر المنبثقة
# ============================================================
class ExcelFilterPopup(QDialog):
    """
    نافذة منبثقة بنمط Excel — تصميم أخضر.
    - حجم معقول (لا يشغل الشاشة).
    - كل عنصر بارتفاع ثابت (28px).
    - Checkbox صغير متناسق.
    """

    ITEM_HEIGHT = 28

    # ⭐ أبعاد ثابتة مُعلنة (تُستخدم في حساب الموضع من الخارج)
    WIDTH_MIN = 320
    WIDTH_MAX = 380
    HEIGHT_MIN = 360
    HEIGHT_MAX = 520

    def __init__(self, column_label, all_values, current_selected=None,
                 parent=None):
        super().__init__(parent)

        self._all_values = list(all_values)
        self._selected = (
            set(self._all_values) if current_selected is None
            else set(current_selected)
        )
        self._checkboxes = {}

        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(self.WIDTH_MIN)
        self.setMaximumWidth(self.WIDTH_MAX)
        self.setMinimumHeight(self.HEIGHT_MIN)
        self.setMaximumHeight(self.HEIGHT_MAX)

        # ─── الإطار الرئيسي بظل ───
        self._outer = QFrame(self)
        self._outer.setObjectName("filterOuter")
        self._outer.setStyleSheet(f"""
            #filterOuter {{
                background-color: {COLORS['card']};
                border: 2px solid {COLORS['primary']};
                border-radius: 12px;
            }}
        """)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(self._outer)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setXOffset(0)
        shadow.setYOffset(4)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._outer.setGraphicsEffect(shadow)

        self._build_ui(column_label)
        self._render_values()

    # --------------------------------------------------------
    def _build_ui(self, column_label):
        root = QVBoxLayout(self._outer)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ═══ الترويسة (أخضر داكن) ═══
        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['primary']},
                    stop:1 {COLORS['primary_hover']});
                border-top-left-radius: 10px;
                border-top-right-radius: 10px;
                border: none;
            }}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(12, 8, 12, 8)
        hl.setSpacing(8)

        icon = QLabel("🔍")
        icon.setStyleSheet("font-size: 15px; background: transparent; border: none;")
        hl.addWidget(icon)

        title = QLabel(f"فلتر: {column_label}")
        title.setStyleSheet(f"""
            color: white; background: transparent; border: none;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        """)
        hl.addWidget(title, 1)

        close_btn = QPushButton("✕")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setFixedSize(24, 24)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba(255,255,255,0.2);
                color: white; border: none;
                border-radius: 12px;
                font-size: {fs(10)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {COLORS['danger']}; }}
        """)
        close_btn.clicked.connect(self.reject)
        hl.addWidget(close_btn)

        root.addWidget(header)

        # ═══ الجسم ═══
        body = QWidget()
        body.setStyleSheet(f"background: {COLORS['card']}; border: none;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(12, 10, 12, 10)
        bl.setSpacing(8)

        # ─── البحث ───
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍  ابحث في القيم...")
        self.search_input.setMinimumHeight(32)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['success_light']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 6px 10px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(10)}px;
                color: {COLORS['text']};
            }}
            QLineEdit:focus {{
                border: 2px solid {COLORS['success']};
                background-color: #FFFFFF;
            }}
        """)
        self.search_input.textChanged.connect(self._render_values)
        bl.addWidget(self.search_input)

        # ─── أزرار سريعة ───
        quick_row = QHBoxLayout()
        quick_row.setSpacing(4)

        sel_all = QPushButton("✅ الكل")
        sel_all.setCursor(Qt.PointingHandCursor)
        sel_all.setMinimumHeight(28)
        sel_all.setStyleSheet(_btn_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="4px 10px", radius=6, size=fs(10)
        ))
        sel_all.clicked.connect(self._select_all)
        quick_row.addWidget(sel_all)

        unsel_all = QPushButton("❌ مسح")
        unsel_all.setCursor(Qt.PointingHandCursor)
        unsel_all.setMinimumHeight(28)
        unsel_all.setStyleSheet(_btn_qss(
            COLORS['slate_400'], COLORS['slate_300'], COLORS['slate_500'],
            padding="4px 10px", radius=6, size=fs(10)
        ))
        unsel_all.clicked.connect(self._unselect_all)
        quick_row.addWidget(unsel_all)

        invert = QPushButton("🔄 عكس")
        invert.setCursor(Qt.PointingHandCursor)
        invert.setMinimumHeight(28)
        invert.setStyleSheet(_btn_qss(
            COLORS['primary'], COLORS['primary_hover'],
            COLORS['primary_pressed'], padding="4px 10px", radius=6, size=fs(10)
        ))
        invert.clicked.connect(self._invert)
        quick_row.addWidget(invert)

        bl.addLayout(quick_row)

        # ─── العدّاد ───
        self.count_lbl = QLabel("")
        self.count_lbl.setMinimumHeight(28)
        self.count_lbl.setAlignment(Qt.AlignCenter)
        self._refresh_count_style()
        bl.addWidget(self.count_lbl)

        # ─── القائمة ───
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                background-color: white;
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 2px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(10)}px;
                color: {COLORS['text']};
                outline: none;
            }}
            QListWidget::item {{
                border-bottom: 1px solid #F0FDF4;
            }}
            QListWidget::item:hover {{
                background-color: {COLORS['success_light']};
            }}
        """)
        self.list_widget.setSelectionMode(QListWidget.NoSelection)
        self.list_widget.setUniformItemSizes(True)
        self.list_widget.setSpacing(0)
        bl.addWidget(self.list_widget, 1)

        # ─── أزرار سفلية ───
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(6)

        cancel = QPushButton("إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(34)
        cancel.setStyleSheet(_btn_qss(
            COLORS['slate_400'], COLORS['slate_300'], COLORS['slate_500'],
            padding="6px 16px", size=fs(11)
        ))
        cancel.clicked.connect(self.reject)
        bottom_row.addWidget(cancel)

        apply_btn = QPushButton("✅ تطبيق")
        apply_btn.setCursor(Qt.PointingHandCursor)
        apply_btn.setMinimumHeight(34)
        apply_btn.setStyleSheet(_btn_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="6px 18px", size=fs(11)
        ))
        apply_btn.clicked.connect(self.accept)
        bottom_row.addWidget(apply_btn, 1)

        bl.addLayout(bottom_row)

        root.addWidget(body, 1)

    # --------------------------------------------------------
    def _refresh_count_style(self):
        n_sel = len(self._selected)
        n_all = len(self._all_values)

        if n_all == 0:
            bg, fg = COLORS['border'], COLORS['text_muted']
        elif n_sel == n_all:
            bg, fg = COLORS["success_light"], COLORS["primary"]
        elif n_sel == 0:
            bg, fg = "#FEE2E2", COLORS["danger_pressed"]
        else:
            bg, fg = COLORS["primary_light"], COLORS["primary"]

        self.count_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px; font-weight: bold;
            color: {fg};
            background-color: {bg};
            border-radius: 6px;
            padding: 4px 10px;
        """)

    # --------------------------------------------------------
    def _render_values(self):
        """يرسم قائمة القيم — كل عنصر بارتفاع ثابت."""
        term = self.search_input.text().strip().lower()

        self.list_widget.clear()
        self._checkboxes = {}

        for val in self._all_values:
            disp = val if val != "" else "— (فارغ) —"
            if term and term not in str(disp).lower():
                continue

            item = QListWidgetItem(self.list_widget)
            item.setSizeHint(QSize(0, self.ITEM_HEIGHT))

            wrap = QWidget()
            wrap.setStyleSheet("background: transparent;")
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(6, 2, 6, 2)
            wl.setSpacing(0)

            chk = QCheckBox(str(disp))
            chk.setCursor(Qt.PointingHandCursor)
            chk.setStyleSheet(f"""
                QCheckBox {{
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(10)}px;
                    color: {COLORS['text']};
                    padding: 0;
                    spacing: 8px;
                    background: transparent;
                }}
                QCheckBox::indicator {{
                    width: 14px;
                    height: 14px;
                }}
                QCheckBox::indicator:unchecked {{
                    border: 1.5px solid {COLORS['border']};
                    background: white;
                    border-radius: 3px;
                }}
                QCheckBox::indicator:checked {{
                    border: 1.5px solid {COLORS['success']};
                    background: {COLORS['success']};
                    border-radius: 3px;
                }}
            """)
            chk.setChecked(val in self._selected)
            chk.stateChanged.connect(
                lambda _, v=val: self._on_checkbox_toggled(v)
            )
            wl.addWidget(chk)
            wl.addStretch()

            self.list_widget.setItemWidget(item, wrap)
            self._checkboxes[val] = chk

        self._update_count()

    def _on_checkbox_toggled(self, value):
        chk = self._checkboxes.get(value)
        if not chk:
            return
        if chk.isChecked():
            self._selected.add(value)
        else:
            self._selected.discard(value)
        self._update_count()

    def _update_count(self):
        n_sel = len(self._selected)
        n_all = len(self._all_values)

        if n_all == 0:
            self.count_lbl.setText("لا توجد قيم")
        elif n_sel == n_all:
            self.count_lbl.setText(f"✅  الكل محدد  ({n_all})")
        elif n_sel == 0:
            self.count_lbl.setText("⚠️  لا شيء محدد")
        else:
            self.count_lbl.setText(
                f"📊  {n_sel} من {n_all}  •  {n_all - n_sel} مخفي"
            )
        self._refresh_count_style()

    # --------------------------------------------------------
    def _select_all(self):
        for val in self._all_values:
            self._selected.add(val)
            if val in self._checkboxes:
                self._checkboxes[val].blockSignals(True)
                self._checkboxes[val].setChecked(True)
                self._checkboxes[val].blockSignals(False)
        self._update_count()

    def _unselect_all(self):
        self._selected.clear()
        for chk in self._checkboxes.values():
            chk.blockSignals(True)
            chk.setChecked(False)
            chk.blockSignals(False)
        self._update_count()

    def _invert(self):
        for val in list(self._all_values):
            if val in self._selected:
                self._selected.discard(val)
            else:
                self._selected.add(val)
            if val in self._checkboxes:
                chk = self._checkboxes[val]
                chk.blockSignals(True)
                chk.setChecked(val in self._selected)
                chk.blockSignals(False)
        self._update_count()

    # --------------------------------------------------------
    def selected_values(self):
        if len(self._selected) == len(self._all_values):
            return None
        return set(self._selected)


# ============================================================
#  🔘 زر الفلتر (أعلى كل عمود)
# ============================================================
class ExcelFilterButton(QWidget):
    """
    زر فلتر صغير يوضع في صف الفلتر (row 0).
    حالاته:
      • لا توجد قيم → معطّل + رمادي
      • بلا فلتر   → أخضر باهت + 🔍
      • مفعّل      → أخضر داكن + 🔍 N/M
    """

    filter_changed = pyqtSignal(str, object)

    def __init__(self, column_key, column_label, parent=None):
        super().__init__(parent)
        self.column_key = column_key
        self.column_label = column_label

        self._all_values = []
        self._selected = None

        self.setStyleSheet("background: transparent;")
        self.setMinimumHeight(34)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)

        self.btn = QPushButton("🔍")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setMinimumHeight(28)
        self.btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.btn.clicked.connect(self._open_popup)
        layout.addWidget(self.btn)

        self._apply_style()

    # --------------------------------------------------------
    def _apply_style(self):
        n_all = len(self._all_values)

        if n_all == 0:
            self.btn.setText("—")
            self.btn.setEnabled(False)
            self.btn.setToolTip("لا توجد قيم للفلترة")
            self.btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: #F1F5F9;
                    color: {COLORS['text_light']};
                    border: 1px solid {COLORS['border']};
                    border-radius: 6px;
                    padding: 3px 6px;
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(9)}px; font-weight: bold;
                }}
            """)
            return

        self.btn.setEnabled(True)

        if self._selected is None:
            self.btn.setText("🔍")
            self.btn.setToolTip(
                f"فلتر العمود (لا يوجد فلتر — كل {n_all} قيمة)"
            )
            self.btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['success_light']};
                    color: {COLORS['primary']};
                    border: 1px solid {COLORS['border']};
                    border-radius: 6px;
                    padding: 3px 6px;
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(9)}px; font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: {COLORS['success']};
                    color: white;
                    border-color: {COLORS['success']};
                }}
            """)
        else:
            n = len(self._selected)
            self.btn.setText(f"🔍 {n}/{n_all}")
            self.btn.setToolTip(f"فلتر مفعّل: {n} من {n_all}")
            self.btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS['primary']};
                    color: white;
                    border: 1px solid {COLORS['primary_pressed']};
                    border-radius: 6px;
                    padding: 3px 6px;
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(9)}px; font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: {COLORS['primary_hover']};
                }}
            """)

    # --------------------------------------------------------
    def set_all_values(self, values):
        self._all_values = list(values)
        if self._selected is not None:
            valid = self._selected & set(self._all_values)
            if not valid or valid == set(self._all_values):
                self._selected = None
            else:
                self._selected = valid
        self._apply_style()

    def current_filter(self):
        return self._selected

    def clear_filter(self):
        self._selected = None
        self._apply_style()

    # --------------------------------------------------------
    #  ⭐ الموضع الذكي — يبقى داخل حدود الشاشة دائماً
    # --------------------------------------------------------
    def _compute_popup_position(self):
        """
        يحسب موضع النافذة المنبثقة بحيث تبقى داخل الشاشة.
        يُعيد (x, y).
        """
        popup_w = ExcelFilterPopup.WIDTH_MAX
        popup_h = ExcelFilterPopup.HEIGHT_MAX

        # إحداثيات الزر على الشاشة
        btn_tl = self.mapToGlobal(self.rect().topLeft())
        btn_br = self.mapToGlobal(self.rect().bottomRight())

        # حدود الشاشة المتاحة (بعد شريط المهام)
        try:
            screen = QApplication.desktop().availableGeometry(self)
            s_left = screen.left()
            s_top = screen.top()
            s_right = screen.right()
            s_bottom = screen.bottom()
        except Exception:
            # احتياط: استخدام الشاشة الافتراضية
            screen = QApplication.primaryScreen().availableGeometry()
            s_left = screen.left()
            s_top = screen.top()
            s_right = screen.right()
            s_bottom = screen.bottom()

        # ─── الموضع الأفقي ───
        x = btn_tl.x()
        # تجاوز الحافة اليمنى → أزح لليسار
        if x + popup_w > s_right:
            x = s_right - popup_w - 4
        # تجاوز الحافة اليسرى → ثبّت على اليسار
        if x < s_left:
            x = s_left + 4

        # ─── الموضع العمودي ───
        y = btn_br.y() + 4
        # تجاوز أسفل الشاشة → افتح فوق الزر
        if y + popup_h > s_bottom:
            y = btn_tl.y() - popup_h - 4
            # تجاوز أعلى الشاشة → ثبّت في الأعلى
            if y < s_top:
                y = s_top + 4

        return x, y

    def _open_popup(self):
        if not self._all_values:
            return

        popup = ExcelFilterPopup(
            self.column_label,
            self._all_values,
            current_selected=self._selected,
            parent=self,
        )

        # ⭐ استخدام الموضع الذكي
        try:
            x, y = self._compute_popup_position()
            popup.move(x, y)
        except Exception:
            # احتياط: الموضع القديم
            pos = self.mapToGlobal(self.rect().bottomLeft())
            popup.move(pos.x(), pos.y() + 4)

        if popup.exec_() == QDialog.Accepted:
            new_val = popup.selected_values()
            if new_val != self._selected:
                self._selected = new_val
                self._apply_style()
                self.filter_changed.emit(self.column_key, self._selected)