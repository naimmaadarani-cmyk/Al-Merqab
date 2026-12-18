# -*- coding: utf-8 -*-
"""
============================================================
  relations_dialog.py  —  نافذة إدارة العلاقات المستقلة
  ----------------------------------------------------------
  تُفتح من نموذج «إضافة/تعديل شخص» عبر زر «🔗 إدارة العلاقات».

  الميزات:
      - بطاقة بحث سريع (اسم + نوع العلاقة + إضافة).
      - 3 أقسام منظّمة:
          ① الوالدان (الأب + الأم) — بطاقتان جنبًا إلى جنب.
          ② الزوج/الزوجة + الأبناء — بطاقتان جنبًا إلى جنب.
          ③ الإخوة والأخوات — بطاقة كاملة العرض.
      - دعم كامل للعلاقات المركّبة (أعمام، أخوال، أجداد، أحفاد...).
      - مزامنة ذكية لأسماء الأب/العائلة عند ربط الأخوة.
      - حذف فعلي للعلاقات عند إزالتها من القائمة.
      - زر «💾 حفظ العلاقات» — يطبّق كل التغييرات دفعة واحدة.

  🆕 تحديث المزامنة (2026):
      - مزامنة حقل «اسم الأم» (mother_name) و«اسم الأب» (father_name)
        في جدول الأشخاص تلقائيًا عند:
          * التعيين السريع للأب/الأم من بطاقة البحث السريع.
          * الحفظ من خلال زر «💾 حفظ العلاقات».
          * تفريغ الحقل عند إزالة العلاقة.
        الهدف: ظهور اسم الأب/الأم في «وضع ايكسل» مباشرة.
      - ⭐ المزامنة تُنفَّذ دائمًا عند الحفظ (حتى لو العلاقة موجودة مسبقًا)،
        لضمان ظهور البيانات القديمة في «وضع ايكسل» بعد إعادة حفظ العلاقات.
============================================================
"""

import sys
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QLabel,
    QComboBox, QPushButton, QMessageBox, QListWidget, QFrame,
    QScrollArea, QCompleter, QInputDialog,
)

from services.person_service import person_service
from services.relationship_service import relationship_service
from services.family_service import family_service


# ============================================================
#  الألوان والخطوط (مطابقة لـ person_form.py)
# ============================================================
COLORS = {
    "primary":          "#2563EB", "primary_hover":    "#3B82F6",
    "primary_pressed":  "#1D4ED8", "primary_light":    "#DBEAFE",
    "success":          "#10B981", "success_hover":    "#34D399",
    "success_pressed":  "#059669", "success_light":    "#D1FAE5",
    "danger":           "#EF4444", "danger_hover":     "#F87171",
    "danger_pressed":   "#DC2626", "danger_light":     "#FEE2E2",
    "warning":          "#F59E0B", "warning_hover":    "#FBBF24",
    "warning_pressed":  "#D97706", "warning_light":    "#FEF3C7",
    "purple":           "#8B5CF6", "purple_hover":     "#A78BFA",
    "purple_pressed":   "#7C3AED",
    "star":             "#F59E0B", "star_light":       "#FEF3C7",
    "pink":             "#EC4899", "pink_hover":       "#F472B6",
    "pink_pressed":     "#DB2777",
    "bg":               "#F4F6F9", "card":             "#FFFFFF",
    "sidebar":          "#1E2A3A", "border":           "#E2E8F0",
    "text":             "#1E2A3A", "text_muted":       "#64748B",
    "text_light":       "#94A3B8",
}

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5


def fs(size):
    return round(size * FONT_SCALE)


# ============================================================
#  أنماط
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
        QPushButton:disabled {{ background-color: #CBD5E1; color: #94A3B8; }}
    """


def input_qss():
    return f"""
        QLineEdit, QComboBox {{
            background-color: white;
            border: 1px solid {COLORS['border']};
            border-radius: 8px;
            padding: 10px 14px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px;
            color: {COLORS['text']};
            min-height: 24px;
        }}
        QLineEdit:focus, QComboBox:focus {{
            border: 2px solid {COLORS['primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 28px; }}
        QComboBox QAbstractItemView {{
            background-color: white;
            border: 1px solid {COLORS['border']};
            border-radius: 6px; padding: 4px;
            font-size: {fs(13)}px;
            selection-background-color: {COLORS['primary']};
            selection-color: white;
        }}
        QComboBox QAbstractItemView::item {{
            padding: 8px 12px; min-height: 24px;
        }}
    """


def completer_qss():
    return f"""
        QListView {{
            background-color: white;
            border: 1px solid {COLORS['border']};
            border-radius: 6px; padding: 4px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; color: {COLORS['text']};
            outline: none;
        }}
        QListView::item {{
            padding: 8px 12px; border-radius: 4px; min-height: 24px;
        }}
        QListView::item:selected {{
            background-color: {COLORS['primary']}; color: white;
        }}
        QListView::item:hover {{
            background-color: {COLORS['primary_light']};
            color: {COLORS['primary']};
        }}
    """


def section_label_qss():
    """نمط موحّد لعناوين الأقسام."""
    return f"""
        QLabel {{
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px;
            font-weight: bold;
            color: {COLORS['text']};
            padding: 10px 4px 8px 4px;
            background: transparent;
            border-bottom: 2px solid {COLORS['primary_light']};
        }}
    """


# ============================================================
#  أنواع العلاقات (منقول من person_form.py)
# ============================================================
RELATION_TYPES = [
    ("—— علاقات مباشرة ——", None),
    ("أب", "father"), ("أم", "mother"),
    ("ابن", "son"), ("ابنة", "daughter"),
    ("زوج", "husband"), ("زوجة", "wife"),
    ("أخ", "brother"), ("أخت", "sister"),
    ("—— علاقات مركّبة ——", None),
    ("جد", "grandfather"), ("جدة", "grandmother"),
    ("حفيد", "grandson"), ("حفيدة", "granddaughter"),
    ("عم", "paternal_uncle"), ("عمة", "paternal_aunt"),
    ("خال", "maternal_uncle"), ("خالة", "maternal_aunt"),
    ("ابن عم", "paternal_cousin_m"), ("ابنة عم", "paternal_cousin_f"),
    ("ابن خال", "maternal_cousin_m"), ("ابنة خال", "maternal_cousin_f"),
]


# ============================================================
#  بطاقة علاقة — منقولة من person_form.py
# ============================================================
class RelationCard(QFrame):
    def __init__(self, icon, title, add_label="إضافة", color=None,
                 multi=True, parent=None):
        super().__init__(parent)
        self.multi = multi
        self._selected = []
        self.color = color or COLORS["primary"]
        self.on_add_callback = None
        self.on_change = None

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # ── رأس البطاقة ──
        header = QHBoxLayout()
        header.setSpacing(10)
        icon_lbl = QLabel(icon)
        icon_lbl.setStyleSheet(
            f"font-size: {fs(22)}px; background: transparent; border: none;"
        )
        header.addWidget(icon_lbl)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
            color: {COLORS['text']};
            background: transparent; border: none;
        """)
        header.addWidget(title_lbl)
        header.addStretch()

        self.count_lbl = QLabel("0")
        self.count_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
            color: white; background-color: {self.color};
            border-radius: 11px; padding: 3px 12px;
            min-width: 22px;
        """)
        self.count_lbl.setAlignment(Qt.AlignCenter)
        header.addWidget(self.count_lbl)
        layout.addLayout(header)

        # ── صف الإضافة ──
        add_row = QHBoxLayout()
        add_row.setSpacing(8)
        self.combo = QComboBox()
        self.combo.setStyleSheet(input_qss())
        self.combo.setMinimumHeight(40)
        add_row.addWidget(self.combo, 1)

        self.add_btn = QPushButton(f"➕  {add_label}")
        self.add_btn.setCursor(Qt.PointingHandCursor)
        self.add_btn.setMinimumHeight(40)
        self.add_btn.setMinimumWidth(110)
        self.add_btn.setStyleSheet(button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="9px 16px", size=fs(11)
        ))
        self.add_btn.clicked.connect(self._on_add)
        add_row.addWidget(self.add_btn)
        layout.addLayout(add_row)

        # ── قائمة العناصر ──
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLORS['bg']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px;
                padding: 4px; outline: none;
            }}
            QListWidget::item {{
                padding: 8px 10px;
                border-bottom: 1px solid {COLORS['border']};
                color: {COLORS['text']};
            }}
            QListWidget::item:selected {{
                background-color: {self.color}; color: white;
                border-radius: 4px;
            }}
            QListWidget::item:hover:!selected {{
                background-color: {self.color}22;
                border-radius: 4px;
            }}
        """)
        self.list_widget.setMinimumHeight(90)
        self.list_widget.setMaximumHeight(150)
        layout.addWidget(self.list_widget)

        # ── زر الإزالة ──
        bottom_row = QHBoxLayout()
        bottom_row.addStretch()
        self.remove_btn = QPushButton("➖ إزالة المحدد")
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        self.remove_btn.setMinimumHeight(32)
        self.remove_btn.setStyleSheet(button_qss(
            COLORS["danger"], COLORS["danger_hover"],
            COLORS["danger_pressed"], padding="6px 16px", size=fs(10)
        ))
        self.remove_btn.clicked.connect(self._on_remove)
        bottom_row.addWidget(self.remove_btn)
        layout.addLayout(bottom_row)

    def set_choices(self, choices):
        combo = self.combo
        combo.blockSignals(True)
        combo.setUpdatesEnabled(False)
        try:
            current = combo.currentData()
            combo.clear()
            combo.addItem("— اختر —", None)
            for label, pid in choices:
                combo.addItem(label, pid)
            if current is not None:
                idx = combo.findData(current)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
        finally:
            combo.setUpdatesEnabled(True)
            combo.blockSignals(False)

    def get_selected(self):
        return list(self._selected)

    def set_selected(self, items):
        self._selected = list(items)
        self._refresh_list()

    def add_selected(self, item):
        if item[0] in [x[0] for x in self._selected]:
            return False
        self._selected.append(item)
        self._refresh_list()
        return True

    def _refresh_list(self):
        self.list_widget.clear()
        for _, label in self._selected:
            self.list_widget.addItem(f"•  {label}")
        self.count_lbl.setText(str(len(self._selected)))

    def _on_add(self):
        pid = self.combo.currentData()
        if not pid:
            return
        if pid in [x[0] for x in self._selected]:
            QMessageBox.information(self, "تنبيه", "هذا الشخص مضاف مسبقًا.")
            return
        label = self.combo.currentText()
        if not self.multi:
            self._selected = [(pid, label)]
        else:
            self._selected.append((pid, label))
        self._refresh_list()
        self.combo.setCurrentIndex(0)
        if callable(self.on_add_callback):
            try:
                self.on_add_callback(pid)
            except Exception as e:
                import traceback
                traceback.print_exc()
                QMessageBox.warning(self, "تنبيه",
                                    f"حدث خطأ أثناء الإضافة:\n{e}")
        if callable(self.on_change):
            try:
                self.on_change()
            except Exception as e:
                print(f"[on_change] {e}")

    def _on_remove(self):
        row = self.list_widget.currentRow()
        if row < 0:
            QMessageBox.information(self, "تنبيه", "اختر عنصرًا من القائمة أولًا.")
            return
        self.list_widget.takeItem(row)
        self._selected.pop(row)
        self._refresh_list()
        if callable(self.on_change):
            try:
                self.on_change()
            except Exception as e:
                print(f"[on_change] {e}")


# ============================================================
#  نافذة العلاقات
# ============================================================
class RelationsDialog(QDialog):

    def __init__(self, parent=None, person_id=None):
        super().__init__(parent)

        if not person_id:
            raise ValueError("person_id مطلوب لفتح نافذة العلاقات")

        self.person_id = person_id
        self._cards = {}
        self._quick_persons_map = {}
        self._initializing = True

        # بيانات الشخص
        person = person_service.get(person_id)
        self._person_name = (person.get("full_name") if person else "—") or "—"

        self.setWindowTitle(f"🔗  إدارة العلاقات  —  {self._person_name}")
        self.setMinimumSize(1100, 850)
        self.resize(1280, 920)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")

        self._build_ui()
        self._reload_relationships()

        self._initializing = False

    # ========================================================
    #  البناء العام
    # ========================================================
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── الترويسة ──
        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['purple_pressed']},
                    stop:0.6 #6D3FD1,
                    stop:1 {COLORS['purple']});
            }}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(32, 22, 32, 22)
        hl.setSpacing(16)

        # أيقونة داخل دائرة
        icon_wrap = QFrame()
        icon_wrap.setFixedSize(52, 52)
        icon_wrap.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(255,255,255,0.15);
                border-radius: 26px;
                border: 1px solid rgba(255,255,255,0.25);
            }}
        """)
        iw = QHBoxLayout(icon_wrap)
        iw.setContentsMargins(0, 0, 0, 0)
        ic = QLabel("🔗")
        ic.setAlignment(Qt.AlignCenter)
        ic.setStyleSheet(f"""
            color: white;
            font-size: {fs(20)}px;
            background: transparent;
        """)
        iw.addWidget(ic)
        hl.addWidget(icon_wrap)

        # النصوص
        txt_col = QVBoxLayout()
        txt_col.setSpacing(3)

        title = QLabel("إدارة العلاقات")
        title.setStyleSheet(f"""
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(19)}px;
            font-weight: bold;
            background: transparent;
        """)
        txt_col.addWidget(title)

        sub = QLabel(f"👤  {self._person_name}")
        sub.setStyleSheet(f"""
            color: rgba(255,255,255,0.85);
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            background: transparent;
        """)
        txt_col.addWidget(sub)

        hl.addLayout(txt_col)
        hl.addStretch()

        # زر إغلاق الترويسة
        close_top = QPushButton("✕")
        close_top.setFixedSize(38, 38)
        close_top.setCursor(Qt.PointingHandCursor)
        close_top.setToolTip("إغلاق بدون حفظ")
        close_top.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255,255,255,0.15);
                color: white;
                border: 1px solid rgba(255,255,255,0.3);
                border-radius: 19px;
                font-size: {fs(13)}px; font-weight: bold;
            }}
            QPushButton:hover {{
                background: {COLORS['danger']};
                border-color: {COLORS['danger']};
            }}
        """)
        close_top.clicked.connect(self.reject)
        hl.addWidget(close_top, alignment=Qt.AlignVCenter)

        root.addWidget(header)

        # ── المحتوى ──
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
        )

        page = QWidget()
        page.setStyleSheet(f"background: {COLORS['bg']};")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # ═══════════════════════════════════════════
        #  ① بطاقة البحث السريع
        # ═══════════════════════════════════════════
        quick_frame = QFrame()
        quick_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['card']};
                border: 2px solid {COLORS['primary']};
                border-radius: 14px;
            }}
        """)
        qf = QVBoxLayout(quick_frame)
        qf.setContentsMargins(22, 20, 22, 20)
        qf.setSpacing(14)

        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        ti = QLabel("⚡")
        ti.setStyleSheet(
            f"font-size: {fs(24)}px; background: transparent; border: none;"
        )
        title_row.addWidget(ti)

        tl = QLabel("إضافة قريب بالبحث السريع")
        tl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(15)}px; font-weight: bold;
            color: {COLORS['primary']};
            background: transparent; border: none;
        """)
        title_row.addWidget(tl)
        title_row.addStretch()
        qf.addLayout(title_row)

        hint = QLabel("ابحث عن شخص بالاسم، اختر نوع العلاقة، ثم اضغط «إضافة».")
        hint.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; color: {COLORS['text_muted']};
            background: transparent; border: none;
        """)
        hint.setWordWrap(True)
        qf.addWidget(hint)

        input_row = QHBoxLayout()
        input_row.setSpacing(14)

        # عمود الاسم
        col1 = QVBoxLayout(); col1.setSpacing(6)
        l1 = QLabel("🔍  اسم القريب")
        l1.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
            color: {COLORS['text_muted']};
            background: transparent;
        """)
        col1.addWidget(l1)

        self.quick_person_combo = QComboBox()
        self.quick_person_combo.setEditable(True)
        self.quick_person_combo.setStyleSheet(input_qss())
        self.quick_person_combo.setMinimumHeight(46)
        self.quick_person_combo.setInsertPolicy(QComboBox.NoInsert)
        col1.addWidget(self.quick_person_combo)
        input_row.addLayout(col1, 3)

        # عمود العلاقة
        col2 = QVBoxLayout(); col2.setSpacing(6)
        l2 = QLabel("🔗  نوع العلاقة")
        l2.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
            color: {COLORS['text_muted']};
            background: transparent;
        """)
        col2.addWidget(l2)

        self.quick_relation_combo = QComboBox()
        self.quick_relation_combo.setStyleSheet(input_qss())
        self.quick_relation_combo.setMinimumHeight(46)
        for label, code in RELATION_TYPES:
            self.quick_relation_combo.addItem(label, code)
            if code is None:
                self.quick_relation_combo.model().item(
                    self.quick_relation_combo.count() - 1
                ).setEnabled(False)
        col2.addWidget(self.quick_relation_combo)
        input_row.addLayout(col2, 2)

        # عمود الزر
        col3 = QVBoxLayout(); col3.setSpacing(6)
        l3 = QLabel(" ")
        l3.setStyleSheet(f"font-size: {fs(12)}px; background: transparent;")
        col3.addWidget(l3)

        add_quick_btn = QPushButton("➕  إضافة")
        add_quick_btn.setCursor(Qt.PointingHandCursor)
        add_quick_btn.setMinimumHeight(46)
        add_quick_btn.setMinimumWidth(150)
        add_quick_btn.setStyleSheet(button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="12px 32px"
        ))
        add_quick_btn.clicked.connect(self._on_quick_add)
        col3.addWidget(add_quick_btn)
        input_row.addLayout(col3)

        qf.addLayout(input_row)
        layout.addWidget(quick_frame)

        # ═══════════════════════════════════════════
        #  ② قسم الوالدان
        # ═══════════════════════════════════════════
        layout.addWidget(self._section_label("👨‍👩  الوالدان"))

        parents_row = QHBoxLayout()
        parents_row.setSpacing(14)

        self._cards["father"] = RelationCard(
            "👨", "الأب",
            add_label="تعيين",
            color=COLORS["primary"], multi=False
        )
        parents_row.addWidget(self._cards["father"], 1)

        self._cards["mother"] = RelationCard(
            "👩", "الأم",
            add_label="تعيين",
            color=COLORS["pink"], multi=False
        )
        parents_row.addWidget(self._cards["mother"], 1)

        layout.addLayout(parents_row)

        # ═══════════════════════════════════════════
        #  ③ قسم الزوج/الزوجة والأبناء
        # ═══════════════════════════════════════════
        layout.addWidget(self._section_label("💍  الزوج/الزوجة والأبناء"))

        family_row = QHBoxLayout()
        family_row.setSpacing(14)

        self._cards["spouse"] = RelationCard(
            "💍", "الزوج / الزوجة",
            add_label="إضافة",
            color=COLORS["purple"]
        )
        family_row.addWidget(self._cards["spouse"], 1)

        self._cards["children"] = RelationCard(
            "👶", "الأبناء والبنات",
            add_label="إضافة",
            color=COLORS["success"]
        )
        family_row.addWidget(self._cards["children"], 1)

        layout.addLayout(family_row)

        # ═══════════════════════════════════════════
        #  ④ قسم الإخوة والأخوات
        # ═══════════════════════════════════════════
        layout.addWidget(self._section_label("👫  الإخوة والأخوات"))

        self._cards["siblings"] = RelationCard(
            "👫", "الإخوة والأخوات",
            add_label="إضافة",
            color=COLORS["warning"]
        )
        layout.addWidget(self._cards["siblings"])

        layout.addStretch()
        scroll.setWidget(page)
        root.addWidget(scroll, 1)

        # ── الشريط السفلي ──
        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['card']};
                border-top: 1px solid {COLORS['border']};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(28, 16, 28, 16)
        fl.setSpacing(12)
        fl.addStretch()

        close_btn = QPushButton("❌  إغلاق")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setMinimumHeight(48)
        close_btn.setMinimumWidth(150)
        close_btn.setStyleSheet(button_qss(
            "#94A3B8", "#CBD5E1", "#64748B", padding="12px 36px"
        ))
        close_btn.clicked.connect(self.reject)
        fl.addWidget(close_btn)

        save_btn = QPushButton("💾  حفظ العلاقات")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setMinimumHeight(48)
        save_btn.setMinimumWidth(200)
        save_btn.setStyleSheet(button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="12px 40px"
        ))
        save_btn.clicked.connect(self._save_all)
        fl.addWidget(save_btn)

        root.addWidget(footer)

        # تعيين on_add_callback للإخوة
        self._cards["siblings"].on_add_callback = self._on_sibling_added

        # ⚡ تحميل واحد فقط لكل الأشخاص
        persons_data = person_service.list_all_with_team_marker()
        self._refresh_persons_choices(persons_data)
        self._refresh_quick_person_combo(persons_data)

    def _section_label(self, text):
        lbl = QLabel(text)
        lbl.setStyleSheet(section_label_qss())
        return lbl

    # ========================================================
    #  تعبئة القوائم
    # ========================================================
    def _refresh_persons_choices(self, persons=None):
        if persons is None:
            persons = person_service.list_all_with_team_marker()
        choices = []
        for p in persons:
            if p["id"] != self.person_id:
                label = person_service.display_name_with_id(p)
                choices.append((label, p["id"]))
        for card in self._cards.values():
            card.set_choices(choices)

    def _refresh_quick_person_combo(self, persons=None):
        if persons is None:
            persons = person_service.list_all_with_team_marker()

        combo = self.quick_person_combo
        combo.blockSignals(True)
        combo.setUpdatesEnabled(False)
        try:
            self._quick_persons_map = {}
            labels = []
            for p in persons:
                if p["id"] != self.person_id:
                    label = person_service.display_name_with_id(p)
                    self._quick_persons_map[label] = p["id"]
                    labels.append(label)

            combo.clear()
            combo.addItem("", None)
            for label in labels:
                combo.addItem(label, self._quick_persons_map[label])
        finally:
            combo.setUpdatesEnabled(True)
            combo.blockSignals(False)

        completer = QCompleter(labels, self)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        completer.setCompletionMode(QCompleter.PopupCompletion)
        completer.setMaxVisibleItems(15)
        completer.popup().setStyleSheet(completer_qss())
        combo.setCompleter(completer)

    # ========================================================
    #  🆕 مزامنة حقول الأب/الأم النصية (mother_name / father_name)
    # ========================================================
    def _sync_parent_name_field(self, pid, parent_id, field_name):
        """
        🆕 يُزامن حقل نصي (mother_name أو father_name) في جدول الأشخاص
        مع العلاقة المُعيَّنة، بحيث تظهر في «وضع ايكسل».

        field_name ∈ {"father_name", "mother_name"}
        """
        try:
            parent = person_service.get(parent_id)
            if not parent:
                print(f"[_sync_parent_name_field] parent #{parent_id} غير موجود")
                return
            parent_full_name = (parent.get("full_name") or "").strip()
            if not parent_full_name:
                print(f"[_sync_parent_name_field] parent #{parent_id} بلا اسم")
                return
            person_service.update(pid, {field_name: parent_full_name})
            print(f"[sync] {field_name} لشخص #{pid} ← «{parent_full_name}»")
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"[_sync_parent_name_field] {e}")

    def _clear_parent_name_field(self, pid, field_name):
        """
        🆕 يُفرّغ الحقل النصي عند حذف العلاقة.
        """
        try:
            person_service.update(pid, {field_name: None})
            print(f"[sync] تم تفريغ {field_name} لشخص #{pid}")
        except Exception as e:
            print(f"[_clear_parent_name_field] {e}")

    # ========================================================
    #  الإضافة السريعة
    # ========================================================
    def _on_quick_add(self):
        other_id = self.quick_person_combo.currentData()
        if not other_id:
            text = self.quick_person_combo.currentText().strip()
            if text in self._quick_persons_map:
                other_id = self._quick_persons_map[text]
            else:
                QMessageBox.warning(self, "تنبيه", "الرجاء اختيار شخص من القائمة.")
                return

        rel_type = self.quick_relation_combo.currentData()
        if not rel_type:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار نوع العلاقة.")
            return

        try:
            self._apply_relationship(self.person_id, other_id, rel_type)
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ", f"فشل حفظ العلاقة:\n{e}")
            return

        try:
            self._reload_relationships()
            persons_data = person_service.list_all_with_team_marker()
            self._refresh_quick_person_combo(persons_data)
            self._refresh_persons_choices(persons_data)
        except Exception as e:
            print(f"[refresh] {e}")

        other = person_service.get(other_id)
        rel_ar = dict(RELATION_TYPES).get(rel_type, rel_type)
        QMessageBox.information(
            self, "تم",
            f"✅ تم ربط «{other['full_name']}» كـ «{rel_ar}»."
        )

    # ========================================================
    #  توجيه العلاقة
    # ========================================================
    def _apply_relationship(self, pid, other_id, rel_type):
        rs = relationship_service

        if rel_type == "father":
            rs.add_parent(other_id, pid)
            # 🆕 مزامنة حقل اسم الأب النصي
            self._sync_parent_name_field(pid, other_id, "father_name")

        elif rel_type == "mother":
            rs.add_parent(other_id, pid)
            # 🆕 مزامنة حقل اسم الأم النصي
            self._sync_parent_name_field(pid, other_id, "mother_name")

        elif rel_type == "son":
            rs.add_parent(pid, other_id)
        elif rel_type == "daughter":
            rs.add_parent(pid, other_id)
        elif rel_type == "husband":
            rs.add_spouse(pid, other_id)
        elif rel_type == "wife":
            rs.add_spouse(pid, other_id)
        elif rel_type in ("brother", "sister"):
            self._apply_sibling_smart(pid, other_id)
        elif rel_type in ("grandfather", "grandmother"):
            self._apply_grandparent(pid, other_id)
        elif rel_type in ("grandson", "granddaughter"):
            self._apply_grandchild(pid, other_id)
        elif rel_type in ("paternal_uncle", "paternal_aunt"):
            self._apply_paternal_uncle(pid, other_id)
        elif rel_type in ("maternal_uncle", "maternal_aunt"):
            self._apply_maternal_uncle(pid, other_id)
        elif rel_type in ("paternal_cousin_m", "paternal_cousin_f"):
            self._apply_paternal_cousin(pid, other_id)
        elif rel_type in ("maternal_cousin_m", "maternal_cousin_f"):
            self._apply_maternal_cousin(pid, other_id)
        else:
            raise ValueError(f"نوع علاقة غير معروف: {rel_type}")

    # ========================================================
    #  أدوات الاسم
    # ========================================================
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

    def _update_person_name(self, pid, new_father=None, new_family=None):
        try:
            p = person_service.get(pid)
            if not p:
                return
            first, cf, cfa = self._extract_name_parts(p)
            ff = new_father if new_father is not None else cf
            ffa = new_family if new_family is not None else cfa
            new_full = self._build_full_name(first, ff, ffa)
            person_service.update(pid, {
                "full_name": new_full,
                "first_name": first or None,
                "father_name": ff or None,
                "family_name": ffa or None,
            })
        except Exception as e:
            print(f"[_update_person_name] {e}")

    # ========================================================
    #  الأخوة الذكية
    # ========================================================
    def _on_sibling_added(self, sibling_id):
        if self._initializing:
            return
        try:
            self._apply_sibling_smart(self.person_id, sibling_id)
            self._reload_relationships()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "تنبيه",
                                f"حدث خطأ أثناء ربط الأخ:\n{e}")

    def _apply_sibling_smart(self, pid, other_id):
        try:
            rs = relationship_service
            me = person_service.get(pid)
            other = person_service.get(other_id)
            if not me or not other:
                return

            me_name = me["full_name"]
            other_name = other["full_name"]

            my_first, my_ft, my_famt = self._extract_name_parts(me)
            ot_first, ot_ft, ot_famt = self._extract_name_parts(other)

            my_fr = rs.get_father(pid)
            ot_fr = rs.get_father(other_id)

            my_father = my_ft or (my_fr["full_name"] if my_fr else "")
            ot_father = ot_ft or (ot_fr["full_name"] if ot_fr else "")

            my_fam = my_famt
            ot_fam = ot_famt
            if not my_fam:
                try:
                    fm = family_service.families_of(pid)
                    if fm:
                        my_fam = fm[0]["name"]
                except Exception:
                    pass
            if not ot_fam:
                try:
                    fm = family_service.families_of(other_id)
                    if fm:
                        ot_fam = fm[0]["name"]
                except Exception:
                    pass

            f_for_me = None
            f_for_other = None

            if my_father and not ot_father:
                if QMessageBox.question(
                    self, "مزامنة اسم الأب",
                    f"اسم أب «{me_name}»: «{my_father}».\n\n"
                    f"اسم «{other_name}» لا يحتوي على اسم أب.\n\n"
                    f"إضافة «{my_father}» كاسم أب لـ «{other_name}»؟\n\n"
                    f"⚠️ كنص فقط — لا سجل جديد.",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                ) == QMessageBox.Yes:
                    f_for_other = my_father
            elif ot_father and not my_father:
                if QMessageBox.question(
                    self, "مزامنة اسم الأب",
                    f"اسم أب «{other_name}»: «{ot_father}».\n\n"
                    f"إضافة «{ot_father}» كاسم أب لـ «{me_name}»؟\n\n"
                    f"⚠️ كنص فقط.",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                ) == QMessageBox.Yes:
                    f_for_me = ot_father
            elif not my_father and not ot_father:
                if QMessageBox.question(
                    self, "اسم الأب المشترك",
                    f"لا يوجد اسم أب مسجّل.\n\n"
                    f"إدخال اسم أب مشترك لـ «{me_name}» و«{other_name}»؟\n\n"
                    f"⚠️ كنص فقط.",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                ) == QMessageBox.Yes:
                    fn, ok = QInputDialog.getText(
                        self, "اسم الأب المشترك",
                        "أدخل اسم الأب المشترك:"
                    )
                    fn = (fn or "").strip()
                    if ok and fn:
                        f_for_me = fn
                        f_for_other = fn

            fam_for_me = None
            fam_for_other = None

            if my_fam and not ot_fam:
                if QMessageBox.question(
                    self, "مزامنة اسم العائلة",
                    f"اسم عائلة «{me_name}»: «{my_fam}».\n\n"
                    f"إضافة «{my_fam}» كاسم عائلة لـ «{other_name}»؟",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                ) == QMessageBox.Yes:
                    fam_for_other = my_fam
            elif ot_fam and not my_fam:
                if QMessageBox.question(
                    self, "مزامنة اسم العائلة",
                    f"اسم عائلة «{other_name}»: «{ot_fam}».\n\n"
                    f"إضافة «{ot_fam}» كاسم عائلة لـ «{me_name}»؟",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                ) == QMessageBox.Yes:
                    fam_for_me = ot_fam

            if f_for_other or fam_for_other:
                self._update_person_name(
                    other_id,
                    new_father=f_for_other,
                    new_family=fam_for_other,
                )

            if f_for_me or fam_for_me:
                self._update_person_name(
                    pid,
                    new_father=f_for_me,
                    new_family=fam_for_me,
                )

            rs.add_sibling(pid, other_id)

            my_fr = rs.get_father(pid)
            ot_fr = rs.get_father(other_id)
            if my_fr and not ot_fr:
                if QMessageBox.question(
                    self, "ربط بالأب المسجّل",
                    f"«{my_fr['full_name']}» مسجّل كوالد لـ «{me_name}».\n\n"
                    f"ربط «{other_name}» به؟",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                ) == QMessageBox.Yes:
                    rs.add_parent(my_fr["id"], other_id)
            elif ot_fr and not my_fr:
                if QMessageBox.question(
                    self, "ربط بالأب المسجّل",
                    f"«{ot_fr['full_name']}» مسجّل كوالد لـ «{other_name}».\n\n"
                    f"ربط «{me_name}» به؟",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                ) == QMessageBox.Yes:
                    rs.add_parent(ot_fr["id"], pid)
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "تنبيه",
                                f"حدث خطأ أثناء ربط الأخوة:\n{e}")

    # ========================================================
    #  العلاقات المركّبة
    # ========================================================
    def _apply_grandparent(self, pid, other_id):
        rs = relationship_service
        parents = rs.get_parents(pid)
        if not parents:
            raise ValueError("حدد الأب/الأم أولاً.")
        if len(parents) == 1:
            target = parents[0]
        else:
            names = [p["full_name"] for p in parents]
            c, ok = QInputDialog.getItem(self, "اختر الوالد", "والد من؟",
                                         names, 0, False)
            if not ok:
                raise ValueError("إلغاء.")
            target = parents[names.index(c)]
        rs.add_parent(other_id, target["id"])

    def _apply_grandchild(self, pid, other_id):
        rs = relationship_service
        children = rs.get_children(pid)
        if not children:
            raise ValueError("لا أبناء.")
        if len(children) == 1:
            target = children[0]
        else:
            names = [c["full_name"] for c in children]
            c, ok = QInputDialog.getItem(self, "اختر الابن", "ابن من؟",
                                         names, 0, False)
            if not ok:
                raise ValueError("إلغاء.")
            target = children[names.index(c)]
        rs.add_parent(target["id"], other_id)

    def _apply_paternal_uncle(self, pid, other_id):
        rs = relationship_service
        father = rs.get_father(pid)
        if not father:
            raise ValueError("حدد الأب أولاً.")
        rs.add_sibling(father["id"], other_id)

    def _apply_maternal_uncle(self, pid, other_id):
        rs = relationship_service
        mother = rs.get_mother(pid)
        if not mother:
            raise ValueError("حدد الأم أولاً.")
        rs.add_sibling(mother["id"], other_id)

    def _apply_paternal_cousin(self, pid, other_id):
        rs = relationship_service
        uncles = rs.get_paternal_uncles(pid)
        if not uncles:
            raise ValueError("لا أعمام مسجّلون.")
        if len(uncles) == 1:
            target = uncles[0]
        else:
            names = [u["full_name"] for u in uncles]
            c, ok = QInputDialog.getItem(self, "اختر العم", "ابن مَن؟",
                                         names, 0, False)
            if not ok:
                raise ValueError("إلغاء.")
            target = uncles[names.index(c)]
        rs.add_parent(target["id"], other_id)

    def _apply_maternal_cousin(self, pid, other_id):
        rs = relationship_service
        uncles = rs.get_maternal_uncles(pid)
        if not uncles:
            raise ValueError("لا أخوال مسجّلون.")
        if len(uncles) == 1:
            target = uncles[0]
        else:
            names = [u["full_name"] for u in uncles]
            c, ok = QInputDialog.getItem(self, "اختر الخال", "ابن مَن؟",
                                         names, 0, False)
            if not ok:
                raise ValueError("إلغاء.")
            target = uncles[names.index(c)]
        rs.add_parent(target["id"], other_id)

    # ========================================================
    #  إعادة تحميل العلاقات
    # ========================================================
    def _reload_relationships(self):
        try:
            rs = relationship_service
            pid = self.person_id

            def label_for(person):
                return person_service.display_name_with_id(person)

            f = rs.get_father(pid)
            self._cards["father"].set_selected(
                [(f["id"], label_for(f))] if f else []
            )
            m = rs.get_mother(pid)
            self._cards["mother"].set_selected(
                [(m["id"], label_for(m))] if m else []
            )
            self._cards["spouse"].set_selected([
                (s["id"], label_for(s)) for s in rs.get_spouses(pid)
            ])
            self._cards["children"].set_selected([
                (c["id"], label_for(c)) for c in rs.get_children(pid)
            ])
            self._cards["siblings"].set_selected([
                (s["id"], label_for(s)) for s in rs.get_siblings(pid)
            ])
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"[_reload_relationships] {e}")

    # ========================================================
    #  حفظ كل العلاقات
    # ========================================================
    def _save_all(self):
        pid = self.person_id
        errors = []

        for step_name, step_fn in [
            ("حفظ الأب/الأم",    lambda: self._save_parents(pid)),
            ("حفظ الزوج/الزوجة", lambda: self._save_spouses(pid)),
            ("حفظ الأبناء",      lambda: self._save_children(pid)),
            ("حفظ الأخوة",       lambda: self._save_siblings(pid)),
        ]:
            try:
                step_fn()
            except Exception as e:
                import traceback
                traceback.print_exc()
                errors.append(f"{step_name}: {e}")

        if errors:
            QMessageBox.warning(
                self, "تنبيه",
                "حدثت أخطاء أثناء الحفظ:\n\n" + "\n".join(errors[:3])
            )
        else:
            QMessageBox.information(
                self, "تم", "✅ تم حفظ كل العلاقات بنجاح."
            )

        # إعادة تحميل الواجهة
        try:
            self._reload_relationships()
            persons_data = person_service.list_all_with_team_marker()
            self._refresh_quick_person_combo(persons_data)
            self._refresh_persons_choices(persons_data)
        except Exception as e:
            print(f"[_save_all reload] {e}")

    # ========================================================
    #  دوال الحفظ مع الحذف الفعلي
    # ========================================================
    def _save_parents(self, pid):
        """
        ⭐ المزامنة تُنفَّذ دائمًا عند الحفظ (حتى لو العلاقة موجودة مسبقًا)،
        لضمان ظهور البيانات القديمة في «وضع ايكسل» بعد إعادة حفظ العلاقات.
        """
        rs = relationship_service

        # ─── الأب ───
        items = self._cards["father"].get_selected()
        current = rs.get_father(pid)

        if items:
            f_id = items[0][0]
            if not current or current["id"] != f_id:
                if self._confirm("والد", f_id, pid):
                    rs.add_parent(f_id, pid)
            # 🆕 مزامنة حقل اسم الأب دائماً (حتى لو العلاقة موجودة مسبقًا)
            self._sync_parent_name_field(pid, f_id, "father_name")
        else:
            if current:
                rs.remove_relation(current["id"], pid, "parent")
                # 🆕 تفريغ حقل اسم الأب عند الحذف
                self._clear_parent_name_field(pid, "father_name")

        # ─── الأم ───
        items = self._cards["mother"].get_selected()
        current = rs.get_mother(pid)

        if items:
            m_id = items[0][0]
            if not current or current["id"] != m_id:
                if self._confirm("والدة", m_id, pid):
                    rs.add_parent(m_id, pid)
            # 🆕 مزامنة حقل اسم الأم دائماً (حتى لو العلاقة موجودة مسبقًا)
            self._sync_parent_name_field(pid, m_id, "mother_name")
        else:
            if current:
                rs.remove_relation(current["id"], pid, "parent")
                # 🆕 تفريغ حقل اسم الأم عند الحذف
                self._clear_parent_name_field(pid, "mother_name")

    def _save_spouses(self, pid):
        rs = relationship_service
        items = self._cards["spouse"].get_selected()
        new_ids = {sp_id for sp_id, _ in items}
        existing = rs.get_spouses(pid)
        existing_ids = {s["id"] for s in existing}

        for sp_id, _ in items:
            if sp_id not in existing_ids:
                if self._confirm("زوج/زوجة", pid, sp_id):
                    rs.add_spouse(pid, sp_id)

        for sp in existing:
            if sp["id"] not in new_ids:
                rs.remove_relation(pid, sp["id"], "spouse")

    def _save_children(self, pid):
        rs = relationship_service
        items = self._cards["children"].get_selected()
        new_ids = {ch_id for ch_id, _ in items}
        existing = rs.get_children(pid)
        existing_ids = {c["id"] for c in existing}

        for ch_id, _ in items:
            if ch_id not in existing_ids:
                if self._confirm("والد/والدة", pid, ch_id):
                    rs.add_parent(pid, ch_id)

        for ch in existing:
            if ch["id"] not in new_ids:
                rs.remove_relation(pid, ch["id"], "parent")

    def _save_siblings(self, pid):
        try:
            rs = relationship_service
            items = self._cards["siblings"].get_selected()
            new_ids = {sib_id for sib_id, _ in items}
            existing = rs.get_siblings(pid)
            existing_ids = {s["id"] for s in existing}
        except Exception as e:
            QMessageBox.warning(self, "تنبيه",
                                f"تعذّر قراءة الأخوة الحاليين:\n{e}")
            return

        for sib_id, sib_label in items:
            if sib_id in existing_ids:
                continue
            try:
                self._apply_sibling_smart(pid, sib_id)
            except Exception as e:
                import traceback
                traceback.print_exc()
                QMessageBox.warning(
                    self, "تنبيه",
                    f"لم نتمكن من ربط «{sib_label}» كأخ:\n{e}"
                )

        for sib in existing:
            if sib["id"] not in new_ids:
                try:
                    rs.remove_relation(pid, sib["id"], "sibling")
                except Exception as e:
                    print(f"[remove sibling] {e}")

    def _confirm(self, label, a_id, b_id):
        a = person_service.get(a_id)
        b = person_service.get(b_id)
        if not a or not b:
            return False
        reply = QMessageBox.question(
            self, "تأكيد العلاقة",
            f"هل تريد تأكيد العلاقة التالية؟\n\n"
            f"«{b['full_name']}» هو {label} «{a['full_name']}»؟",
            QMessageBox.Yes | QMessageBox.No
        )
        return reply == QMessageBox.Yes


# ============================================================
#  للتشغيل المباشر
# ============================================================
if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")

    # اختبار: افتح النافذة لأول شخص في القاعدة
    persons = person_service.list_all()
    if not persons:
        print("لا يوجد أشخاص في قاعدة البيانات للاختبار.")
        sys.exit(0)

    pid = persons[0]["id"]
    dlg = RelationsDialog(person_id=pid)
    dlg.show()
    sys.exit(app.exec_())