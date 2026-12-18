"""
============================================================
  team_window.py  —  صفحة «الفريق العامل» والهيكل التنظيمي
  ----------------------------------------------------------
  تتضمّن:
    * TeamWindow                : النافذة الرئيسية للصفحة
    * StructureForm             : حوار إنشاء/تعديل هيكل
    * PositionForm              : حوار إنشاء/تعديل منصب
    * PositionsManagerDialog    : إدارة مناصب هيكل معيّن
    * PersonPickerForTeam       : اختيار شخص أو عدة أشخاص
    * AssignmentForm            : تعيين شخص/أشخاص لمنصب

  🆕 التحديثات:
    * اختيار عدة أشخاص دفعة واحدة لنفس المنصب.
    * نافذة اختيار أشخاص مستقلة تمامًا (لا تعتمد على groups_window).
    * بحث فوري (اسم / رقم سجل / هاتف / هاتف بديل).
    * ✅ النقر على اسم الشخص في وضع التعدد يفعّل/يلغي التشيك فورًا.

  الالتزام بأنماط المشروع:
    * RTL كامل، FONT_FAMILY = "Segoe UI"، FONT_SCALE = 1.5
    * button_qss / input_qss / table_qss / scrollbar_qss
    * Singleton service: team_service
============================================================
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QTextEdit, QSpinBox, QCheckBox,
    QDialog, QDialogButtonBox, QFormLayout, QMessageBox,
    QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QStackedWidget, QFrame,
    QColorDialog, QDateEdit, QListWidget, QListWidgetItem,
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor, QFont, QBrush

from services.team_service import team_service
from services.person_service import person_service
from database.db_manager import db


# ============================================================
# ثوابت النمط
# ============================================================
FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5

COLORS = {
    "primary":   "#2563EB",
    "primary_h": "#1D4ED8",
    "primary_p": "#1E40AF",
    "success":   "#16A34A",
    "success_h": "#15803D",
    "success_p": "#166534",
    "danger":    "#DC2626",
    "danger_h":  "#B91C1C",
    "danger_p":  "#991B1B",
    "warning":   "#D97706",
    "warning_h": "#B45309",
    "warning_p": "#92400E",
    "gray":      "#64748B",
    "gray_h":    "#475569",
    "gray_p":    "#334155",
    "purple":    "#7C3AED",
    "purple_h":  "#6D28D9",
    "purple_p":  "#5B21B6",
    "teal":      "#0D9488",
    "teal_h":    "#0F766E",
    "teal_p":    "#115E59",
    "bg":        "#F1F5F9",
    "card":      "#FFFFFF",
    "border":    "#E2E8F0",
    "text":      "#1E293B",
    "text_mut":  "#64748B",
}


def button_qss(bg="#2563EB", hover="#1D4ED8",
               pressed="#1E40AF", text_color="#FFFFFF"):
    return f"""
        QPushButton {{
            background-color: {bg};
            color: {text_color};
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            font-family: '{FONT_FAMILY}';
            font-size: {int(10 * FONT_SCALE)}px;
            font-weight: 600;
        }}
        QPushButton:hover   {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {pressed}; }}
        QPushButton:disabled {{
            background-color: #CBD5E1;
            color: #94A3B8;
        }}
    """


def input_qss():
    return f"""
        QLineEdit, QTextEdit, QComboBox, QSpinBox, QDateEdit {{
            background-color: #FFFFFF;
            border: 1px solid {COLORS['border']};
            border-radius: 8px;
            padding: 6px 10px;
            font-family: '{FONT_FAMILY}';
            font-size: {int(10 * FONT_SCALE)}px;
            color: {COLORS['text']};
            min-height: 22px;
        }}
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus,
        QSpinBox:focus, QDateEdit:focus {{
            border: 2px solid {COLORS['primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 24px; }}
        QComboBox QAbstractItemView {{
            background-color: #FFFFFF;
            selection-background-color: {COLORS['primary']};
            selection-color: #FFFFFF;
            font-family: '{FONT_FAMILY}';
            font-size: {int(10 * FONT_SCALE)}px;
        }}
    """


def table_qss():
    return f"""
        QTableWidget {{
            background-color: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            gridline-color: {COLORS['border']};
            font-family: '{FONT_FAMILY}';
            font-size: {int(10 * FONT_SCALE)}px;
            color: {COLORS['text']};
            selection-background-color: #DBEAFE;
            selection-color: {COLORS['text']};
        }}
        QHeaderView::section {{
            background-color: {COLORS['bg']};
            color: {COLORS['text']};
            padding: 8px 6px;
            border: none;
            border-bottom: 1px solid {COLORS['border']};
            font-family: '{FONT_FAMILY}';
            font-size: {int(10 * FONT_SCALE)}px;
            font-weight: 700;
        }}
        QTableWidget::item {{ padding: 6px; }}
    """


def tree_qss():
    return f"""
        QTreeWidget {{
            background-color: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            font-family: '{FONT_FAMILY}';
            font-size: {int(10 * FONT_SCALE)}px;
            color: {COLORS['text']};
            outline: none;
        }}
        QTreeWidget::item {{
            padding: 8px 6px;
            border-bottom: 1px solid #F1F5F9;
        }}
        QTreeWidget::item:selected {{
            background-color: #DBEAFE;
            color: {COLORS['text']};
        }}
        QTreeWidget::item:hover {{
            background-color: #EFF6FF;
        }}
        QHeaderView::section {{
            background-color: {COLORS['bg']};
            padding: 8px;
            border: none;
            font-weight: 700;
        }}
    """


def scrollbar_qss():
    return """
        QScrollBar:vertical {
            background: transparent; width: 10px; margin: 2px;
        }
        QScrollBar::handle:vertical {
            background: #CBD5E1; border-radius: 5px; min-height: 30px;
        }
        QScrollBar::handle:vertical:hover { background: #94A3B8; }
        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal {
            background: transparent; height: 10px; margin: 2px;
        }
        QScrollBar::handle:horizontal {
            background: #CBD5E1; border-radius: 5px; min-width: 30px;
        }
        QScrollBar::handle:horizontal:hover { background: #94A3B8; }
        QScrollBar::add-line:horizontal,
        QScrollBar::sub-line:horizontal { width: 0; }
    """


def label_qss(bold=False, size=10, color=None):
    weight = 700 if bold else 500
    color = color or COLORS["text"]
    return f"""
        font-family: '{FONT_FAMILY}';
        font-size: {int(size * FONT_SCALE)}px;
        font-weight: {weight};
        color: {color};
    """


# ============================================================
# حوار: نموذج الهيكل التنظيمي
# ============================================================
class StructureForm(QDialog):
    """إنشاء أو تعديل هيكل تنظيمي."""

    def __init__(self, parent=None, structure=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.structure = structure
        self.result_data = None

        title = "✏️ تعديل هيكل" if structure else "➕ هيكل جديد"
        self.setWindowTitle(title)
        self.setMinimumWidth(480)
        self.setStyleSheet(f"background-color: {COLORS['card']};")

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        header = QLabel(title)
        header.setStyleSheet(label_qss(bold=True, size=13,
                                       color=COLORS["primary"]))
        header.setAlignment(Qt.AlignCenter)
        root.addWidget(header)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.ed_name = QLineEdit()
        self.ed_name.setPlaceholderText("مثال: الإدارة 2025")
        self.ed_name.setStyleSheet(input_qss())
        form.addRow(self._lbl("اسم الهيكل *"), self.ed_name)

        self.ed_desc = QTextEdit()
        self.ed_desc.setPlaceholderText("وصف اختياري...")
        self.ed_desc.setStyleSheet(input_qss())
        self.ed_desc.setFixedHeight(70)
        form.addRow(self._lbl("الوصف"), self.ed_desc)

        self.chk_active = QCheckBox("نشط")
        self.chk_active.setChecked(True)
        self.chk_active.setLayoutDirection(Qt.RightToLeft)
        self.chk_active.setStyleSheet(label_qss())
        form.addRow("", self.chk_active)

        root.addLayout(form)

        if structure:
            self.ed_name.setText(structure.get("name") or "")
            self.ed_desc.setText(structure.get("description") or "")
            self.chk_active.setChecked(bool(structure.get("is_active", 1)))

        btns = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        btns.button(QDialogButtonBox.Save).setText("💾  حفظ")
        btns.button(QDialogButtonBox.Cancel).setText("✖  إلغاء")
        btns.button(QDialogButtonBox.Save).setStyleSheet(
            button_qss(COLORS["success"], COLORS["success_h"], COLORS["success_p"])
        )
        btns.button(QDialogButtonBox.Cancel).setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        btns.accepted.connect(self._on_save)
        btns.rejected.connect(self.reject)
        root.addWidget(btns)

    def _lbl(self, text):
        l = QLabel(text)
        l.setStyleSheet(label_qss(bold=True))
        return l

    def _on_save(self):
        name = self.ed_name.text().strip()
        if not name:
            QMessageBox.warning(self, "تنبيه", "اسم الهيكل مطلوب.")
            return
        self.result_data = {
            "name": name,
            "description": self.ed_desc.toPlainText().strip() or None,
            "is_active": 1 if self.chk_active.isChecked() else 0,
        }
        self.accept()


# ============================================================
# حوار: نموذج المنصب
# ============================================================
class PositionForm(QDialog):
    """إنشاء أو تعديل منصب داخل هيكل."""

    def __init__(self, parent=None, position=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.position = position
        self.result_data = None
        self.selected_color = None

        title = "✏️ تعديل منصب" if position else "➕ منصب جديد"
        self.setWindowTitle(title)
        self.setMinimumWidth(500)
        self.setStyleSheet(f"background-color: {COLORS['card']};")

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        header = QLabel(title)
        header.setStyleSheet(label_qss(bold=True, size=13,
                                       color=COLORS["primary"]))
        header.setAlignment(Qt.AlignCenter)
        root.addWidget(header)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        self.ed_title = QLineEdit()
        self.ed_title.setPlaceholderText("مثال: رئيس، نائب، منسق...")
        self.ed_title.setStyleSheet(input_qss())
        form.addRow(self._lbl("اسم المنصب *"), self.ed_title)

        self.sp_level = QSpinBox()
        self.sp_level.setRange(1, 100)
        self.sp_level.setValue(1)
        self.sp_level.setStyleSheet(input_qss())
        self.sp_level.setToolTip("1 = القمة، ويزيد نزولاً")
        form.addRow(self._lbl("المستوى *"), self.sp_level)

        self.sp_order = QSpinBox()
        self.sp_order.setRange(0, 9999)
        self.sp_order.setValue(0)
        self.sp_order.setStyleSheet(input_qss())
        self.sp_order.setToolTip("ترتيب العرض بين مناصب نفس المستوى")
        form.addRow(self._lbl("ترتيب العرض"), self.sp_order)

        self.ed_icon = QLineEdit()
        self.ed_icon.setPlaceholderText("👔، 👑، ⭐ ...")
        self.ed_icon.setStyleSheet(input_qss())
        self.ed_icon.setMaxLength(4)
        form.addRow(self._lbl("الأيقونة (إيموجي)"), self.ed_icon)

        color_row = QHBoxLayout()
        self.btn_color = QPushButton("🎨  اختر لونًا")
        self.btn_color.setStyleSheet(
            button_qss(COLORS["teal"], COLORS["teal_h"], COLORS["teal_p"])
        )
        self.btn_color.clicked.connect(self._pick_color)
        self.lbl_color_preview = QLabel("—")
        self.lbl_color_preview.setFixedSize(60, 28)
        self.lbl_color_preview.setStyleSheet(
            f"background-color: #E2E8F0; border-radius: 6px;"
            f"border: 1px solid {COLORS['border']};"
        )
        self.btn_clear_color = QPushButton("✖")
        self.btn_clear_color.setFixedWidth(36)
        self.btn_clear_color.setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        self.btn_clear_color.clicked.connect(self._clear_color)
        color_row.addWidget(self.btn_color)
        color_row.addWidget(self.lbl_color_preview)
        color_row.addWidget(self.btn_clear_color)
        color_row.addStretch()
        form.addRow(self._lbl("اللون"), self._wrap(color_row))

        self.chk_active = QCheckBox("نشط")
        self.chk_active.setChecked(True)
        self.chk_active.setLayoutDirection(Qt.RightToLeft)
        self.chk_active.setStyleSheet(label_qss())
        form.addRow("", self.chk_active)

        root.addLayout(form)

        if position:
            self.ed_title.setText(position.get("title") or "")
            self.sp_level.setValue(int(position.get("level") or 1))
            self.sp_order.setValue(int(position.get("sort_order") or 0))
            self.ed_icon.setText(position.get("icon") or "")
            c = position.get("color")
            if c:
                self.selected_color = c
                self._update_color_preview(c)
            self.chk_active.setChecked(bool(position.get("is_active", 1)))

        btns = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        btns.button(QDialogButtonBox.Save).setText("💾  حفظ")
        btns.button(QDialogButtonBox.Cancel).setText("✖  إلغاء")
        btns.button(QDialogButtonBox.Save).setStyleSheet(
            button_qss(COLORS["success"], COLORS["success_h"], COLORS["success_p"])
        )
        btns.button(QDialogButtonBox.Cancel).setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        btns.accepted.connect(self._on_save)
        btns.rejected.connect(self.reject)
        root.addWidget(btns)

    def _lbl(self, text):
        l = QLabel(text)
        l.setStyleSheet(label_qss(bold=True))
        return l

    def _wrap(self, layout):
        w = QWidget()
        w.setLayout(layout)
        layout.setContentsMargins(0, 0, 0, 0)
        return w

    def _pick_color(self):
        c = QColorDialog.getColor(
            QColor(self.selected_color or "#2563EB"), self,
            "اختر لون المنصب"
        )
        if c.isValid():
            self.selected_color = c.name()
            self._update_color_preview(self.selected_color)

    def _clear_color(self):
        self.selected_color = None
        self.lbl_color_preview.setStyleSheet(
            f"background-color: #E2E8F0; border-radius: 6px;"
            f"border: 1px solid {COLORS['border']};"
        )
        self.lbl_color_preview.setText("—")

    def _update_color_preview(self, color):
        self.lbl_color_preview.setStyleSheet(
            f"background-color: {color}; border-radius: 6px;"
            f"border: 1px solid {COLORS['border']};"
        )
        self.lbl_color_preview.setText("")

    def _on_save(self):
        title = self.ed_title.text().strip()
        if not title:
            QMessageBox.warning(self, "تنبيه", "اسم المنصب مطلوب.")
            return
        self.result_data = {
            "title": title,
            "level": int(self.sp_level.value()),
            "sort_order": int(self.sp_order.value()),
            "icon": self.ed_icon.text().strip() or None,
            "color": self.selected_color,
            "is_active": 1 if self.chk_active.isChecked() else 0,
        }
        self.accept()


# ============================================================
# حوار: إدارة المناصب
# ============================================================
class PositionsManagerDialog(QDialog):
    """إدارة مناصب هيكل معيّن (إضافة/تعديل/حذف/ترتيب)."""

    def __init__(self, parent=None, structure_id=None, structure_name=""):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.structure_id = structure_id

        self.setWindowTitle(f"🏛️  إدارة مناصب: {structure_name}")
        self.resize(780, 560)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        toolbar = QFrame()
        toolbar.setStyleSheet(
            f"background-color: {COLORS['card']}; border-radius: 10px;"
            f"border: 1px solid {COLORS['border']};"
        )
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(10, 10, 10, 10)
        tb.setSpacing(8)

        self.btn_add = QPushButton("➕  منصب جديد")
        self.btn_add.setStyleSheet(
            button_qss(COLORS["success"], COLORS["success_h"], COLORS["success_p"])
        )
        self.btn_add.clicked.connect(self._add_position)

        self.btn_edit = QPushButton("✏️  تعديل")
        self.btn_edit.setStyleSheet(
            button_qss(COLORS["primary"], COLORS["primary_h"], COLORS["primary_p"])
        )
        self.btn_edit.clicked.connect(self._edit_position)

        self.btn_del = QPushButton("🗑️  حذف")
        self.btn_del.setStyleSheet(
            button_qss(COLORS["danger"], COLORS["danger_h"], COLORS["danger_p"])
        )
        self.btn_del.clicked.connect(self._delete_position)

        self.btn_up = QPushButton("⬆️  أعلى")
        self.btn_up.setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        self.btn_up.clicked.connect(lambda: self._move(-1))

        self.btn_down = QPushButton("⬇️  أسفل")
        self.btn_down.setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        self.btn_down.clicked.connect(lambda: self._move(1))

        tb.addWidget(self.btn_add)
        tb.addWidget(self.btn_edit)
        tb.addWidget(self.btn_del)
        tb.addStretch()
        tb.addWidget(self.btn_up)
        tb.addWidget(self.btn_down)
        root.addWidget(toolbar)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["#", "الأيقونة", "الاسم", "المستوى", "الحالة"]
        )
        self.table.setStyleSheet(table_qss())
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.Stretch
        )
        self.table.doubleClicked.connect(self._edit_position)
        root.addWidget(self.table, 1)

        btns = QDialogButtonBox(QDialogButtonBox.Close)
        btns.button(QDialogButtonBox.Close).setText("✔  إغلاق")
        btns.button(QDialogButtonBox.Close).setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        btns.rejected.connect(self.accept)
        root.addWidget(btns)

        self._load()

    def _load(self):
        rows = team_service.list_positions(self.structure_id)
        self.table.setRowCount(len(rows))
        for i, p in enumerate(rows):
            icon = p.get("icon") or ""
            self.table.setItem(i, 0, self._cell(str(i + 1), center=True))
            self.table.setItem(i, 1, self._cell(icon, center=True))
            self.table.setItem(i, 2, self._cell(p.get("title") or ""))

            lvl_item = self._cell(f"مستوى {p.get('level')}", center=True)
            color = p.get("color")
            if color:
                lvl_item.setForeground(QBrush(QColor(color)))
                f = lvl_item.font()
                f.setBold(True)
                lvl_item.setFont(f)
            self.table.setItem(i, 3, lvl_item)

            active = bool(p.get("is_active", 1))
            status = "✅ نشط" if active else "⛔ معطّل"
            st_item = self._cell(status, center=True)
            st_item.setForeground(
                QBrush(QColor(COLORS["success"] if active else COLORS["gray"]))
            )
            self.table.setItem(i, 4, st_item)

            self.table.item(i, 0).setData(Qt.UserRole, p["id"])

    def _cell(self, text, center=False):
        it = QTableWidgetItem(str(text))
        if center:
            it.setTextAlignment(Qt.AlignCenter)
        return it

    def _selected_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        it = self.table.item(row, 0)
        return it.data(Qt.UserRole) if it else None

    def _add_position(self):
        dlg = PositionForm(self)
        if dlg.exec_() == QDialog.Accepted and dlg.result_data:
            data = dlg.result_data
            new_id = team_service.create_position(
                structure_id=self.structure_id,
                title=data["title"],
                level=data["level"],
                sort_order=data["sort_order"],
                color=data["color"],
                icon=data["icon"],
            )
            if not new_id:
                QMessageBox.warning(
                    self, "تنبيه",
                    "تعذّر إنشاء المنصب (قد يكون الاسم مكررًا)."
                )
                return
            if not data["is_active"]:
                team_service.update_position(new_id, {"is_active": 0})
            self._load()

    def _edit_position(self):
        pid = self._selected_id()
        if not pid:
            QMessageBox.information(self, "تنبيه", "اختر منصبًا أولاً.")
            return
        pos = db.fetch_one("SELECT * FROM positions WHERE id = ?", (pid,))
        if not pos:
            return
        dlg = PositionForm(self, position=pos)
        if dlg.exec_() == QDialog.Accepted and dlg.result_data:
            ok = team_service.update_position(pid, dlg.result_data)
            if ok:
                self._load()
            else:
                QMessageBox.warning(
                    self, "تنبيه",
                    "تعذّر التحديث (قد يكون الاسم مكررًا)."
                )

    def _delete_position(self):
        pid = self._selected_id()
        if not pid:
            QMessageBox.information(self, "تنبيه", "اختر منصبًا أولاً.")
            return

        cnt = db.fetch_value(
            "SELECT COUNT(*) FROM team_assignments WHERE position_id = ?",
            (pid,),
        ) or 0
        msg = "هل تريد حذف هذا المنصب؟"
        if cnt:
            msg += f"\n\n⚠️ سيتم حذف {cnt} تعيين/تعيينات مرتبطة به."

        if QMessageBox.question(
            self, "تأكيد الحذف", msg,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        ) != QMessageBox.Yes:
            return

        if team_service.delete_position(pid):
            self._load()

    def _move(self, direction):
        pid = self._selected_id()
        if not pid:
            return
        rows = team_service.list_positions(self.structure_id)
        ids = [r["id"] for r in rows]
        try:
            idx = ids.index(pid)
        except ValueError:
            return
        new_idx = idx + direction
        if new_idx < 0 or new_idx >= len(ids):
            return
        ids[idx], ids[new_idx] = ids[new_idx], ids[idx]
        team_service.reorder_positions(self.structure_id, ids)
        self._load()
        for r in range(self.table.rowCount()):
            it = self.table.item(r, 0)
            if it and it.data(Qt.UserRole) == pid:
                self.table.selectRow(r)
                break


# ============================================================
# 🆕 حوار اختيار الأشخاص (مستقل تمامًا + يدعم التعدد)
# ============================================================
class PersonPickerForTeam(QDialog):
    """
    حوار اختيار شخص واحد أو عدة أشخاص.

    - يدعم البحث الفوري (اسم / رقم سجل / هاتف / هاتف بديل).
    - في وضع single: نقرة مزدوجة = اختيار فوري.
    - في وضع multi: checkboxes + تحديد الكل + مسح.
    - ✅ في وضع multi: النقر على أي خلية في الصف يفعّل/يلغي التشيك.
    """

    def __init__(self, parent=None, multi=False, preselected_ids=None):
        super().__init__(parent)
        self.multi = bool(multi)
        self.preselected_ids = set(preselected_ids or [])

        self._all_persons = []
        self.selected_persons = []  # list of dicts

        title = ("👥  اختر أشخاصًا (يمكن اختيار عدة أشخاص)"
                 if self.multi else "👤  اختر شخصًا")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setWindowTitle(title)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")
        self.setMinimumSize(680, 620)
        self.resize(760, 700)

        self._build_ui(title)
        self._load_persons()

    # --------------------------------------------------------
    def _build_ui(self, title):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QLabel(title)
        header.setStyleSheet(f"""
            background-color: {COLORS['purple']};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {int(15 * FONT_SCALE)}px;
            font-weight: bold;
            padding: 16px 22px;
        """)
        header.setAlignment(Qt.AlignCenter)
        root.addWidget(header)

        body = QWidget()
        body.setStyleSheet(f"background: {COLORS['card']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(18, 16, 18, 16)
        bl.setSpacing(10)

        # ── البحث ──
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "🔍  ابحث بالاسم / رقم السجل / الهاتف / الهاتف البديل..."
        )
        self.search_input.setStyleSheet(input_qss())
        self.search_input.setMinimumHeight(46)
        self.search_input.textChanged.connect(self._apply_filter)
        bl.addWidget(self.search_input)

        # ── شريط الأدوات (في وضع multi فقط) ──
        if self.multi:
            tools = QHBoxLayout()
            tools.setSpacing(6)

            self.sel_all_btn = QPushButton("☑️  تحديد الكل")
            self.sel_all_btn.setCursor(Qt.PointingHandCursor)
            self.sel_all_btn.setStyleSheet(
                button_qss(COLORS["primary"], COLORS["primary_h"],
                           COLORS["primary_p"])
            )
            self.sel_all_btn.clicked.connect(self._select_all_visible)
            tools.addWidget(self.sel_all_btn)

            self.unsel_all_btn = QPushButton("❌  مسح التحديد")
            self.unsel_all_btn.setCursor(Qt.PointingHandCursor)
            self.unsel_all_btn.setStyleSheet(
                button_qss(COLORS["gray"], COLORS["gray_h"],
                           COLORS["gray_p"])
            )
            self.unsel_all_btn.clicked.connect(self._clear_all)
            tools.addWidget(self.unsel_all_btn)

            tools.addStretch()
            self.count_lbl = QLabel("☑️  المحددون: 0")
            self.count_lbl.setStyleSheet(
                label_qss(bold=True, size=11, color=COLORS["primary"])
            )
            tools.addWidget(self.count_lbl)

            bl.addLayout(tools)

        # ── شريط الحالة ──
        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet(
            label_qss(size=10, color=COLORS["text_mut"])
        )
        bl.addWidget(self.status_lbl)

        # ── الجدول ──
        if self.multi:
            self.table = QTableWidget()
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels(
                ["☑️", "#", "الاسم الكامل", "رقم السجل", "الهاتف"]
            )
            h = self.table.horizontalHeader()
            h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
            h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
            h.setSectionResizeMode(2, QHeaderView.Stretch)
            h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
            h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
            # 🆕 مؤشر يد للنقر
            self.table.setCursor(Qt.PointingHandCursor)
        else:
            self.table = QTableWidget()
            self.table.setColumnCount(4)
            self.table.setHorizontalHeaderLabels(
                ["#", "الاسم الكامل", "رقم السجل", "الهاتف"]
            )
            h = self.table.horizontalHeader()
            h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
            h.setSectionResizeMode(1, QHeaderView.Stretch)
            h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
            h.setSectionResizeMode(3, QHeaderView.ResizeToContents)

        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet(table_qss() + scrollbar_qss())

        # 🆕 ربط الأحداث:
        #   - في وضع multi: النقر على أي خلية يفعّل/يلغي التشيك
        #   - في وضع single: النقر المزدوج يقبل الاختيار
        if self.multi:
            self.table.cellClicked.connect(self._on_cell_clicked)
        else:
            self.table.doubleClicked.connect(
                lambda *_: self._accept_selection()
            )

        bl.addWidget(self.table, 1)

        root.addWidget(body, 1)

        # ── التذييل ──
        footer = QFrame()
        footer.setStyleSheet(
            f"QFrame {{ background: white;"
            f" border-top: 1px solid {COLORS['border']}; }}"
        )
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(18, 12, 18, 12)
        fl.addStretch()

        cancel_btn = QPushButton("❌  إلغاء")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setMinimumHeight(44)
        cancel_btn.setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        cancel_btn.clicked.connect(self.reject)
        fl.addWidget(cancel_btn)

        select_btn = QPushButton("✅  اختيار")
        select_btn.setCursor(Qt.PointingHandCursor)
        select_btn.setMinimumHeight(44)
        select_btn.setStyleSheet(
            button_qss(COLORS["success"], COLORS["success_h"],
                       COLORS["success_p"])
        )
        select_btn.clicked.connect(self._accept_selection)
        fl.addWidget(select_btn)

        root.addWidget(footer)

    # --------------------------------------------------------
    def _load_persons(self):
        try:
            self._all_persons = person_service.list_all() or []
        except Exception as e:
            print(f"[PersonPickerForTeam] فشل تحميل الأشخاص: {e}")
            self._all_persons = []
        self._render(self._all_persons)

    def _apply_filter(self):
        term = self.search_input.text().strip().lower()
        if not term:
            self._render(self._all_persons)
            return
        filtered = []
        for p in self._all_persons:
            name = (p.get("full_name") or "").lower()
            reg = (p.get("registration_number") or "").lower()
            phone = (p.get("phone") or "").lower()
            alt = (p.get("alt_phone") or "").lower()
            if term in name or term in reg or term in phone or term in alt:
                filtered.append(p)
        self._render(filtered)

    def _render(self, persons):
        self.table.blockSignals(True)
        self.table.setUpdatesEnabled(False)
        try:
            self.table.clearContents()
            self.table.setRowCount(0)
            for i, p in enumerate(persons, 1):
                r = self.table.rowCount()
                self.table.insertRow(r)

                if self.multi:
                    # عمود checkbox
                    chk_item = QTableWidgetItem()
                    chk_item.setFlags(
                        Qt.ItemIsUserCheckable | Qt.ItemIsEnabled
                    )
                    is_pre = p["id"] in self.preselected_ids
                    chk_item.setCheckState(
                        Qt.Checked if is_pre else Qt.Unchecked
                    )
                    chk_item.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, 0, chk_item)

                    # رقم الصف
                    num_item = QTableWidgetItem(str(i))
                    num_item.setTextAlignment(Qt.AlignCenter)
                    num_item.setData(Qt.UserRole, p["id"])
                    self.table.setItem(r, 1, num_item)

                    # الاسم
                    name_item = QTableWidgetItem(p.get("full_name") or "-")
                    name_item.setTextAlignment(
                        Qt.AlignRight | Qt.AlignVCenter
                    )
                    name_item.setData(Qt.UserRole, p["id"])
                    self.table.setItem(r, 2, name_item)

                    # رقم السجل
                    reg_item = QTableWidgetItem(
                        p.get("registration_number") or "-"
                    )
                    reg_item.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, 3, reg_item)

                    # الهاتف
                    ph_item = QTableWidgetItem(p.get("phone") or "-")
                    ph_item.setTextAlignment(Qt.AlignCenter)
                    self.table.setItem(r, 4, ph_item)

                else:
                    values = [
                        str(i),
                        p.get("full_name") or "-",
                        p.get("registration_number") or "-",
                        p.get("phone") or "-",
                    ]
                    for c, val in enumerate(values):
                        item = QTableWidgetItem(str(val))
                        item.setTextAlignment(
                            Qt.AlignRight | Qt.AlignVCenter if c == 1
                            else Qt.AlignCenter
                        )
                        if c == 0:
                            item.setData(Qt.UserRole, p["id"])
                        self.table.setItem(r, c, item)

            self.status_lbl.setText(f"👥  عدد الأشخاص: {len(persons)}")
            if self.multi:
                self._update_count_label()
        finally:
            self.table.blockSignals(False)
            self.table.setUpdatesEnabled(True)

    # --------------------------------------------------------
    # 🆕 النقر على أي خلية في الصف → قلب التشيك
    # --------------------------------------------------------
    def _on_cell_clicked(self, row, col):
        if not self.multi:
            return
        # النقر على عمود الـ checkbox يعمل تلقائيًا في Qt — نتجنّب القلب المزدوج
        if col == 0:
            self._update_count_label()
            return
        chk = self.table.item(row, 0)
        if not chk:
            return
        if chk.checkState() == Qt.Checked:
            chk.setCheckState(Qt.Unchecked)
        else:
            chk.setCheckState(Qt.Checked)
        self._update_count_label()

    def _update_count_label(self):
        n = self._count_checked()
        self.count_lbl.setText(f"☑️  المحددون: {n}")

    def _count_checked(self):
        n = 0
        for r in range(self.table.rowCount()):
            it = self.table.item(r, 0)
            if it and it.checkState() == Qt.Checked:
                n += 1
        return n

    def _select_all_visible(self):
        for r in range(self.table.rowCount()):
            it = self.table.item(r, 0)
            if it:
                it.setCheckState(Qt.Checked)
        self._update_count_label()

    def _clear_all(self):
        for r in range(self.table.rowCount()):
            it = self.table.item(r, 0)
            if it:
                it.setCheckState(Qt.Unchecked)
        self._update_count_label()

    def _accept_selection(self):
        if self.multi:
            ids = []
            for r in range(self.table.rowCount()):
                chk = self.table.item(r, 0)
                if chk and chk.checkState() == Qt.Checked:
                    id_item = self.table.item(r, 1) or self.table.item(r, 2)
                    if id_item:
                        pid = id_item.data(Qt.UserRole)
                        if pid:
                            ids.append(pid)

            if not ids:
                QMessageBox.information(
                    self, "تنبيه",
                    "اختر شخصًا واحدًا على الأقل."
                )
                return

            self.selected_persons = [
                {
                    "id": p["id"],
                    "full_name": p.get("full_name") or "—",
                }
                for p in self._all_persons if p["id"] in ids
            ]
            self.accept()

        else:
            row = self.table.currentRow()
            if row < 0:
                QMessageBox.information(
                    self, "تنبيه", "اختر شخصًا من القائمة."
                )
                return
            item = self.table.item(row, 0)
            if not item:
                return
            pid = item.data(Qt.UserRole)
            if not pid:
                return
            for x in self._all_persons:
                if x["id"] == pid:
                    self.selected_persons = [{
                        "id": x["id"],
                        "full_name": x.get("full_name") or "—",
                    }]
                    break
            if self.selected_persons:
                self.accept()


# ============================================================
# حوار: نموذج التعيين (يدعم تعدد الأشخاص)
# ============================================================
class AssignmentForm(QDialog):
    """
    تعيين شخص أو أكثر في منصب داخل هيكل.
    - في وضع التعديل (assignment != None): شخص واحد فقط.
    - في وضع الإضافة: يمكن اختيار عدة أشخاص دفعة واحدة.
    """

    def __init__(self, parent=None, structure_id=None, assignment=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.structure_id = structure_id
        self.assignment = assignment
        self.is_edit = assignment is not None
        self.multi = not self.is_edit  # تعدد فقط في وضع الإضافة

        self.selected_persons = []  # list of dicts
        self.result_data = None

        title = "✏️ تعديل تعيين" if self.is_edit else "➕ تعيين شخص/أشخاص"
        self.setWindowTitle(title)
        self.setMinimumWidth(600)
        self.setStyleSheet(f"background-color: {COLORS['card']};")

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        header = QLabel(title)
        header.setStyleSheet(label_qss(bold=True, size=13,
                                       color=COLORS["primary"]))
        header.setAlignment(Qt.AlignCenter)
        root.addWidget(header)

        if self.multi:
            hint = QLabel(
                "💡  يمكنك اختيار أكثر من شخص، وسيتم تعيينهم جميعًا "
                "في نفس المنصب بنفس المسؤول المباشر.\n"
                "انقر على أي اسم لتفعيل/إلغاء تحديده."
            )
            hint.setWordWrap(True)
            hint.setStyleSheet(f"""
                background-color: #EFF6FF;
                color: {COLORS['primary_p']};
                border: 1px solid #BFDBFE;
                border-radius: 8px;
                padding: 10px 14px;
                font-family: '{FONT_FAMILY}';
                font-size: {int(10 * FONT_SCALE)}px;
            """)
            root.addWidget(hint)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        # ── الشخص/الأشخاص ──
        person_row = QHBoxLayout()
        person_row.setSpacing(6)

        self.lbl_person = QLabel("— لم يُحدَّد —")
        self.lbl_person.setStyleSheet(
            f"background-color: {COLORS['bg']};"
            f"border: 1px solid {COLORS['border']};"
            f"border-radius: 8px; padding: 6px 10px;"
            + label_qss()
        )
        self.lbl_person.setMinimumHeight(32)
        person_row.addWidget(self.lbl_person, 1)

        self.btn_pick_person = QPushButton(
            "👤  اختر شخصًا" if self.is_edit else "👥  اختر أشخاصًا"
        )
        self.btn_pick_person.setStyleSheet(
            button_qss(COLORS["purple"], COLORS["purple_h"], COLORS["purple_p"])
        )
        self.btn_pick_person.clicked.connect(self._pick_person)
        person_row.addWidget(self.btn_pick_person)

        self.btn_clear_persons = QPushButton("✖")
        self.btn_clear_persons.setFixedWidth(40)
        self.btn_clear_persons.setToolTip("مسح كل المحددين")
        self.btn_clear_persons.setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        self.btn_clear_persons.clicked.connect(self._clear_persons)
        self.btn_clear_persons.setVisible(False)
        person_row.addWidget(self.btn_clear_persons)

        form.addRow(self._lbl("الشخص/الأشخاص *"), self._wrap(person_row))

        # ── قائمة المحددين (في وضع التعدد) ──
        self.selected_list = QListWidget()
        self.selected_list.setMaximumHeight(110)
        self.selected_list.setStyleSheet(f"""
            QListWidget {{
                background-color: #F8FAFC;
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                font-family: '{FONT_FAMILY}';
                font-size: {int(10 * FONT_SCALE)}px;
                color: {COLORS['text']};
                padding: 4px;
            }}
            QListWidget::item {{ padding: 4px 8px; }}
            QListWidget::item:selected {{
                background-color: #DBEAFE;
                color: {COLORS['text']};
            }}
        """)
        self.selected_list.setVisible(False)
        form.addRow(self._lbl("المحددون"), self.selected_list)

        # ── المنصب ──
        self.cmb_position = QComboBox()
        self.cmb_position.setStyleSheet(input_qss())
        positions = team_service.list_positions(
            self.structure_id, only_active=True
        )
        for p in positions:
            icon = p.get("icon") or ""
            self.cmb_position.addItem(
                f"{icon} {p['title']}  (مستوى {p['level']})", p["id"]
            )
        form.addRow(self._lbl("المنصب *"), self.cmb_position)

        # ── المسؤول المباشر ──
        self.cmb_manager = QComboBox()
        self.cmb_manager.setStyleSheet(input_qss())
        self.cmb_manager.addItem("— لا يوجد (قمة الهرم) —", None)
        self._load_manager_options()
        form.addRow(self._lbl("المسؤول المباشر"), self.cmb_manager)

        # ── تواريخ ──
        self.dt_start = QDateEdit()
        self.dt_start.setCalendarPopup(True)
        self.dt_start.setDisplayFormat("yyyy-MM-dd")
        self.dt_start.setDate(QDate.currentDate())
        self.dt_start.setStyleSheet(input_qss())
        form.addRow(self._lbl("تاريخ التعيين"), self.dt_start)

        self.chk_open_end = QCheckBox("مستمر (بدون تاريخ انتهاء)")
        self.chk_open_end.setChecked(True)
        self.chk_open_end.setLayoutDirection(Qt.RightToLeft)
        self.chk_open_end.setStyleSheet(label_qss())
        self.chk_open_end.toggled.connect(self._on_open_end_toggle)
        form.addRow("", self.chk_open_end)

        self.dt_end = QDateEdit()
        self.dt_end.setCalendarPopup(True)
        self.dt_end.setDisplayFormat("yyyy-MM-dd")
        self.dt_end.setDate(QDate.currentDate())
        self.dt_end.setStyleSheet(input_qss())
        self.dt_end.setEnabled(False)
        form.addRow(self._lbl("تاريخ الانتهاء"), self.dt_end)

        # ── ملاحظات ──
        self.ed_notes = QTextEdit()
        self.ed_notes.setFixedHeight(60)
        self.ed_notes.setStyleSheet(input_qss())
        form.addRow(self._lbl("ملاحظات"), self.ed_notes)

        self.chk_active = QCheckBox("نشط")
        self.chk_active.setChecked(True)
        self.chk_active.setLayoutDirection(Qt.RightToLeft)
        self.chk_active.setStyleSheet(label_qss())
        form.addRow("", self.chk_active)

        root.addLayout(form)

        if self.is_edit:
            self._load_assignment(assignment)

        btns = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        btns.button(QDialogButtonBox.Save).setText("💾  حفظ")
        btns.button(QDialogButtonBox.Cancel).setText("✖  إلغاء")
        btns.button(QDialogButtonBox.Save).setStyleSheet(
            button_qss(COLORS["success"], COLORS["success_h"], COLORS["success_p"])
        )
        btns.button(QDialogButtonBox.Cancel).setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        btns.accepted.connect(self._on_save)
        btns.rejected.connect(self.reject)
        root.addWidget(btns)

    # --------------------------------------------------------
    def _lbl(self, text):
        l = QLabel(text)
        l.setStyleSheet(label_qss(bold=True))
        return l

    def _wrap(self, layout):
        w = QWidget()
        w.setLayout(layout)
        layout.setContentsMargins(0, 0, 0, 0)
        return w

    def _on_open_end_toggle(self, checked):
        self.dt_end.setEnabled(not checked)

    # --------------------------------------------------------
    def _load_manager_options(self):
        rows = team_service.list_assignments(
            self.structure_id, only_active=True
        )
        current_id = self.assignment["id"] if self.assignment else None
        excluded = set()
        if current_id is not None:
            excluded.add(current_id)
            children = team_service.get_children(current_id)
            for ch in children:
                excluded.add(ch["id"])

        for r in rows:
            if r["id"] in excluded:
                continue
            label = (
                f"{r.get('person_name', '')}  —  "
                f"{r.get('position_title', '')}"
            )
            self.cmb_manager.addItem(label, r["id"])

    # --------------------------------------------------------
    def _pick_person(self):
        if self.is_edit:
            dlg = PersonPickerForTeam(self, multi=False)
            if dlg.exec_() != QDialog.Accepted:
                return
            if not dlg.selected_persons:
                return
            self.selected_persons = dlg.selected_persons
            self.lbl_person.setText(self.selected_persons[0]["full_name"])
            self.btn_clear_persons.setVisible(False)
            self.selected_list.setVisible(False)

        else:
            pre_ids = [p["id"] for p in self.selected_persons]
            dlg = PersonPickerForTeam(
                self, multi=True, preselected_ids=pre_ids
            )
            if dlg.exec_() != QDialog.Accepted:
                return
            if not dlg.selected_persons:
                return
            self.selected_persons = dlg.selected_persons
            self._refresh_selected_ui()

    def _refresh_selected_ui(self):
        n = len(self.selected_persons)
        if n == 0:
            self.lbl_person.setText("— لم يُحدَّد —")
            self.btn_clear_persons.setVisible(False)
            self.selected_list.setVisible(False)
            self.selected_list.clear()
            return

        if n == 1:
            self.lbl_person.setText(self.selected_persons[0]["full_name"])
        else:
            self.lbl_person.setText(f"👥  {n} أشخاص محددون")

        self.btn_clear_persons.setVisible(self.multi and n > 0)

        self.selected_list.clear()
        for p in self.selected_persons:
            item = QListWidgetItem(f"👤  {p['full_name']}")
            item.setData(Qt.UserRole, p["id"])
            self.selected_list.addItem(item)
        self.selected_list.setVisible(self.multi and n > 0)

    def _clear_persons(self):
        self.selected_persons = []
        self._refresh_selected_ui()

    # --------------------------------------------------------
    def _load_assignment(self, a):
        if a.get("person_id"):
            self.selected_persons = [{
                "id": a["person_id"],
                "full_name": a.get("person_name", "—"),
            }]
            self.lbl_person.setText(self.selected_persons[0]["full_name"])

        if a.get("position_id"):
            idx = self.cmb_position.findData(a["position_id"])
            if idx >= 0:
                self.cmb_position.setCurrentIndex(idx)

        if a.get("reports_to_id"):
            idx = self.cmb_manager.findData(a["reports_to_id"])
            if idx >= 0:
                self.cmb_manager.setCurrentIndex(idx)

        if a.get("start_date"):
            try:
                self.dt_start.setDate(
                    QDate.fromString(a["start_date"], "yyyy-MM-dd")
                )
            except Exception:
                pass
        if a.get("end_date"):
            self.chk_open_end.setChecked(False)
            self.dt_end.setEnabled(True)
            try:
                self.dt_end.setDate(
                    QDate.fromString(a["end_date"], "yyyy-MM-dd")
                )
            except Exception:
                pass
        else:
            self.chk_open_end.setChecked(True)
            self.dt_end.setEnabled(False)

        self.ed_notes.setText(a.get("notes") or "")
        self.chk_active.setChecked(bool(a.get("is_active", 1)))

    # --------------------------------------------------------
    def _on_save(self):
        if not self.selected_persons:
            QMessageBox.warning(self, "تنبيه",
                                "الرجاء اختيار شخص واحد على الأقل.")
            return
        if self.cmb_position.currentData() is None:
            QMessageBox.warning(self, "تنبيه", "لا يوجد منصب متاح.")
            return

        self.result_data = {
            "person_ids": [p["id"] for p in self.selected_persons],
            "person_id": self.selected_persons[0]["id"],  # للتوافق
            "position_id": self.cmb_position.currentData(),
            "reports_to_id": self.cmb_manager.currentData(),
            "start_date": self.dt_start.date().toString("yyyy-MM-dd"),
            "end_date": None if self.chk_open_end.isChecked()
                        else self.dt_end.date().toString("yyyy-MM-dd"),
            "notes": self.ed_notes.toPlainText().strip() or None,
            "is_active": 1 if self.chk_active.isChecked() else 0,
        }
        self.accept()


# ============================================================
# النافذة الرئيسية: الفريق العامل
# ============================================================
class TeamWindow(QWidget):
    """صفحة الفريق العامل والهيكل التنظيمي."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.current_structure_id = None
        self.view_mode = "tree"

        self._build_ui()
        self.refresh()

    # ========================================================
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        title = QLabel("👔  الفريق العامل والهيكل التنظيمي")
        title.setStyleSheet(
            label_qss(bold=True, size=15, color=COLORS["primary"])
        )
        root.addWidget(title)

        toolbar = QFrame()
        toolbar.setStyleSheet(
            f"background-color: {COLORS['card']}; border-radius: 10px;"
            f"border: 1px solid {COLORS['border']};"
        )
        tb = QHBoxLayout(toolbar)
        tb.setContentsMargins(12, 12, 12, 12)
        tb.setSpacing(8)

        lbl_struct = QLabel("الهيكل:")
        lbl_struct.setStyleSheet(label_qss(bold=True))
        tb.addWidget(lbl_struct)

        self.cmb_structure = QComboBox()
        self.cmb_structure.setStyleSheet(input_qss())
        self.cmb_structure.setMinimumWidth(220)
        self.cmb_structure.currentIndexChanged.connect(self._on_structure_changed)
        tb.addWidget(self.cmb_structure)

        tb.addSpacing(8)

        self.btn_new_struct = QPushButton("➕  هيكل جديد")
        self.btn_new_struct.setStyleSheet(
            button_qss(COLORS["success"], COLORS["success_h"], COLORS["success_p"])
        )
        self.btn_new_struct.clicked.connect(self._new_structure)
        tb.addWidget(self.btn_new_struct)

        self.btn_edit_struct = QPushButton("✏️  تعديل")
        self.btn_edit_struct.setStyleSheet(
            button_qss(COLORS["primary"], COLORS["primary_h"], COLORS["primary_p"])
        )
        self.btn_edit_struct.clicked.connect(self._edit_structure)
        tb.addWidget(self.btn_edit_struct)

        self.btn_del_struct = QPushButton("🗑️  حذف")
        self.btn_del_struct.setStyleSheet(
            button_qss(COLORS["danger"], COLORS["danger_h"], COLORS["danger_p"])
        )
        self.btn_del_struct.clicked.connect(self._delete_structure)
        tb.addWidget(self.btn_del_struct)

        tb.addSpacing(8)

        self.btn_positions = QPushButton("👔  إدارة المناصب")
        self.btn_positions.setStyleSheet(
            button_qss(COLORS["purple"], COLORS["purple_h"], COLORS["purple_p"])
        )
        self.btn_positions.clicked.connect(self._manage_positions)
        tb.addWidget(self.btn_positions)

        tb.addStretch()

        self.btn_toggle = QPushButton("👁️  جدول")
        self.btn_toggle.setStyleSheet(
            button_qss(COLORS["teal"], COLORS["teal_h"], COLORS["teal_p"])
        )
        self.btn_toggle.clicked.connect(self._toggle_view)
        tb.addWidget(self.btn_toggle)

        self.btn_refresh = QPushButton("🔄  تحديث")
        self.btn_refresh.setStyleSheet(
            button_qss(COLORS["gray"], COLORS["gray_h"], COLORS["gray_p"])
        )
        self.btn_refresh.clicked.connect(self.refresh)
        tb.addWidget(self.btn_refresh)

        root.addWidget(toolbar)

        actions = QFrame()
        actions.setStyleSheet(
            f"background-color: {COLORS['card']}; border-radius: 10px;"
            f"border: 1px solid {COLORS['border']};"
        )
        ab = QHBoxLayout(actions)
        ab.setContentsMargins(12, 10, 12, 10)
        ab.setSpacing(8)

        self.btn_assign = QPushButton("➕  تعيين شخص/أشخاص")
        self.btn_assign.setStyleSheet(
            button_qss(COLORS["success"], COLORS["success_h"], COLORS["success_p"])
        )
        self.btn_assign.clicked.connect(self._add_assignment)
        ab.addWidget(self.btn_assign)

        self.btn_edit_assign = QPushButton("✏️  تعديل التعيين")
        self.btn_edit_assign.setStyleSheet(
            button_qss(COLORS["primary"], COLORS["primary_h"], COLORS["primary_p"])
        )
        self.btn_edit_assign.clicked.connect(self._edit_assignment)
        ab.addWidget(self.btn_edit_assign)

        self.btn_end_assign = QPushButton("⏹️  إنهاء التعيين")
        self.btn_end_assign.setStyleSheet(
            button_qss(COLORS["warning"], COLORS["warning_h"], COLORS["warning_p"])
        )
        self.btn_end_assign.clicked.connect(self._end_assignment)
        ab.addWidget(self.btn_end_assign)

        self.btn_del_assign = QPushButton("🗑️  حذف التعيين")
        self.btn_del_assign.setStyleSheet(
            button_qss(COLORS["danger"], COLORS["danger_h"], COLORS["danger_p"])
        )
        self.btn_del_assign.clicked.connect(self._delete_assignment)
        ab.addWidget(self.btn_del_assign)

        ab.addStretch()

        self.lbl_stats = QLabel("")
        self.lbl_stats.setStyleSheet(label_qss(size=9, color=COLORS["text_mut"]))
        ab.addWidget(self.lbl_stats)

        root.addWidget(actions)

        self.stack = QStackedWidget()

        self.tree = QTreeWidget()
        self.tree.setColumnCount(1)
        self.tree.setHeaderLabels(["الهيكل الهرمي"])
        self.tree.setStyleSheet(tree_qss() + scrollbar_qss())
        self.tree.setAnimated(True)
        self.tree.setIndentation(24)
        self.tree.setUniformRowHeights(False)
        self.tree.header().setSectionResizeMode(QHeaderView.Stretch)
        self.tree.itemSelectionChanged.connect(self._on_tree_selection)
        self.tree.itemDoubleClicked.connect(lambda *_: self._edit_assignment())
        self.stack.addWidget(self.tree)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            "الاسم", "المنصب", "المستوى",
            "المسؤول المباشر", "تاريخ التعيين", "الحالة"
        ])
        self.table.setStyleSheet(table_qss() + scrollbar_qss())
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch
        )
        self.table.doubleClicked.connect(lambda *_: self._edit_assignment())
        self.stack.addWidget(self.table)

        root.addWidget(self.stack, 1)

        self.lbl_empty = QLabel(
            "لا يوجد هيكل تنظيمي بعد.\nاضغط على «➕ هيكل جديد» للبدء."
        )
        self.lbl_empty.setAlignment(Qt.AlignCenter)
        self.lbl_empty.setStyleSheet(
            label_qss(size=12, color=COLORS["text_mut"])
        )
        root.addWidget(self.lbl_empty)
        self.lbl_empty.hide()

    # ========================================================
    def refresh(self):
        self._reload_structures()
        if self.current_structure_id is None:
            self._show_empty_state(True)
            return
        self._show_empty_state(False)
        self._load_current_view()
        self._update_stats()

    def _reload_structures(self):
        prev_id = self.current_structure_id
        self.cmb_structure.blockSignals(True)
        self.cmb_structure.clear()

        structures = team_service.list_structures()
        if not structures:
            self.cmb_structure.addItem("— لا توجد هياكل —", None)
            self.current_structure_id = None
        else:
            for s in structures:
                label = s["name"]
                if not s.get("is_active", 1):
                    label += "  (معطّل)"
                self.cmb_structure.addItem(label, s["id"])
            idx = self.cmb_structure.findData(prev_id)
            if idx < 0:
                idx = 0
            self.cmb_structure.setCurrentIndex(idx)
            self.current_structure_id = self.cmb_structure.itemData(idx)

        self.cmb_structure.blockSignals(False)
        has_struct = self.current_structure_id is not None
        for btn in (self.btn_edit_struct, self.btn_del_struct,
                    self.btn_positions, self.btn_assign, self.btn_toggle,
                    self.btn_edit_assign, self.btn_end_assign,
                    self.btn_del_assign, self.btn_refresh):
            btn.setEnabled(has_struct)

    def _show_empty_state(self, show):
        self.stack.setVisible(not show)
        self.lbl_empty.setVisible(show)
        for btn in (self.btn_assign, self.btn_positions, self.btn_toggle,
                    self.btn_edit_assign, self.btn_end_assign,
                    self.btn_del_assign):
            btn.setEnabled(not show)

    def _on_structure_changed(self, _idx):
        self.current_structure_id = self.cmb_structure.currentData()
        if self.current_structure_id is not None:
            self._show_empty_state(False)
            self._load_current_view()
            self._update_stats()

    def _load_current_view(self):
        if self.view_mode == "tree":
            self._populate_tree()
            self.stack.setCurrentIndex(0)
        else:
            self._populate_table()
            self.stack.setCurrentIndex(1)

    def _toggle_view(self):
        self.view_mode = "table" if self.view_mode == "tree" else "tree"
        self.btn_toggle.setText(
            "🌳  شجرة" if self.view_mode == "table" else "👁️  جدول"
        )
        self._load_current_view()

    def _update_stats(self):
        if self.current_structure_id is None:
            self.lbl_stats.setText("")
            return
        s = team_service.statistics(self.current_structure_id)
        self.lbl_stats.setText(
            f"👥 {s.get('people_count', 0)} شخص   |   "
            f"👔 {s.get('positions_count', 0)} منصب   |   "
            f"📌 {s.get('active_assignments', 0)} نشط / "
            f"{s.get('assignments_count', 0)} إجمالي"
        )

    # ========================================================
    def _populate_tree(self):
        self.tree.clear()
        if not self.current_structure_id:
            return

        data = team_service.get_tree(self.current_structure_id)
        if not data:
            it = QTreeWidgetItem(["لا توجد تعيينات في هذا الهيكل بعد."])
            it.setForeground(0, QBrush(QColor(COLORS["text_mut"])))
            self.tree.addTopLevelItem(it)
            return

        def add_node(parent_item, node):
            icon = node.get("position_icon") or "•"
            person = node.get("person_name") or "—"
            pos = node.get("position_title") or "—"
            lvl = node.get("position_level")
            status = "" if node.get("is_active", 1) else "  ⛔ معطّل"
            text = f"{icon}  {person}  —  {pos}  (مستوى {lvl}){status}"

            item = QTreeWidgetItem([text])
            item.setData(0, Qt.UserRole, node.get("id"))

            color = node.get("position_color")
            if color:
                try:
                    item.setForeground(0, QBrush(QColor(color)))
                except Exception:
                    pass

            f = item.font(0)
            f.setPointSizeF(11 * FONT_SCALE)
            f.setBold(int(lvl or 1) <= 2)
            item.setFont(0, f)

            if node.get("is_active", 1) == 0:
                item.setForeground(0, QBrush(QColor(COLORS["text_mut"])))

            if parent_item is None:
                self.tree.addTopLevelItem(item)
            else:
                parent_item.addChild(item)

            for ch in node.get("children", []):
                add_node(item, ch)

        for root in data:
            add_node(None, root)

        self.tree.expandAll()

    def _populate_table(self):
        rows = team_service.list_assignments(
            self.current_structure_id, only_active=False
        )
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.table.setItem(i, 0, self._cell(r.get("person_name") or "—"))
            icon = r.get("position_icon") or ""
            pos_item = self._cell(f"{icon} {r.get('position_title') or '—'}")
            c = r.get("position_color")
            if c:
                pos_item.setForeground(QBrush(QColor(c)))
            self.table.setItem(i, 1, pos_item)
            self.table.setItem(
                i, 2, self._cell(str(r.get("position_level") or "—"),
                                 center=True)
            )
            self.table.setItem(i, 3,
                               self._cell(r.get("manager_name") or "—"))
            self.table.setItem(
                i, 4,
                self._cell(r.get("start_date") or "—", center=True)
            )
            active = bool(r.get("is_active", 1))
            st_item = self._cell("✅ نشط" if active else "⛔ منتهي",
                                 center=True)
            st_item.setForeground(
                QBrush(QColor(COLORS["success"] if active else COLORS["gray"]))
            )
            self.table.setItem(i, 5, st_item)

            self.table.item(i, 0).setData(Qt.UserRole, r["id"])

    def _cell(self, text, center=False):
        it = QTableWidgetItem(str(text))
        if center:
            it.setTextAlignment(Qt.AlignCenter)
        return it

    # ========================================================
    def _selected_assignment_id(self):
        if self.view_mode == "tree":
            item = self.tree.currentItem()
            if not item:
                return None
            return item.data(0, Qt.UserRole)
        else:
            row = self.table.currentRow()
            if row < 0:
                return None
            it = self.table.item(row, 0)
            return it.data(Qt.UserRole) if it else None

    def _on_tree_selection(self):
        pass

    # ========================================================
    def _new_structure(self):
        dlg = StructureForm(self)
        if dlg.exec_() == QDialog.Accepted and dlg.result_data:
            data = dlg.result_data
            sid = team_service.create_structure(
                name=data["name"], description=data["description"]
            )
            if not sid:
                QMessageBox.warning(
                    self, "تنبيه",
                    "تعذّر إنشاء الهيكل (قد يكون الاسم مكررًا)."
                )
                return
            if not data["is_active"]:
                team_service.update_structure(sid, {"is_active": 0})
            self.current_structure_id = sid
            self.refresh()

    def _edit_structure(self):
        if self.current_structure_id is None:
            return
        s = team_service.get_structure(self.current_structure_id)
        if not s:
            return
        dlg = StructureForm(self, structure=s)
        if dlg.exec_() == QDialog.Accepted and dlg.result_data:
            ok = team_service.update_structure(
                self.current_structure_id, dlg.result_data
            )
            if ok:
                self.refresh()
            else:
                QMessageBox.warning(
                    self, "تنبيه",
                    "تعذّر التحديث (قد يكون الاسم مكررًا)."
                )

    def _delete_structure(self):
        if self.current_structure_id is None:
            return
        s = team_service.get_structure(self.current_structure_id)
        if not s:
            return
        stats = team_service.statistics(self.current_structure_id)
        msg = (
            f"هل تريد حذف الهيكل «{s['name']}»؟\n\n"
            f"⚠️ سيتم حذف:\n"
            f"   • {stats.get('positions_count', 0)} منصب\n"
            f"   • {stats.get('assignments_count', 0)} تعيين"
        )
        if QMessageBox.question(
            self, "تأكيد الحذف", msg,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        ) != QMessageBox.Yes:
            return

        if team_service.delete_structure(self.current_structure_id):
            self.current_structure_id = None
            self.refresh()

    # ========================================================
    def _manage_positions(self):
        if self.current_structure_id is None:
            return
        s = team_service.get_structure(self.current_structure_id)
        name = s["name"] if s else ""
        dlg = PositionsManagerDialog(
            self, structure_id=self.current_structure_id, structure_name=name
        )
        dlg.exec_()
        self._load_current_view()
        self._update_stats()

    # ========================================================
    def _add_assignment(self):
        if self.current_structure_id is None:
            return
        positions = team_service.list_positions(
            self.current_structure_id, only_active=True
        )
        if not positions:
            QMessageBox.information(
                self, "تنبيه",
                "لا توجد مناصب في هذا الهيكل.\n"
                "أضف مناصب أولاً من «👔 إدارة المناصب»."
            )
            return

        dlg = AssignmentForm(self, structure_id=self.current_structure_id)
        if dlg.exec_() != QDialog.Accepted or not dlg.result_data:
            return

        d = dlg.result_data
        person_ids = d.get("person_ids") or [d.get("person_id")]

        success = []
        fail = []

        for pid in person_ids:
            aid = team_service.assign(
                structure_id=self.current_structure_id,
                person_id=pid,
                position_id=d["position_id"],
                reports_to_id=d["reports_to_id"],
                start_date=d["start_date"],
                end_date=d["end_date"],
                notes=d["notes"],
            )
            if aid:
                if not d["is_active"]:
                    team_service.update_assignment(aid, {"is_active": 0})
                success.append(pid)
            else:
                fail.append(pid)

        self._load_current_view()
        self._update_stats()

        if len(person_ids) == 1:
            if fail:
                QMessageBox.warning(
                    self, "تنبيه",
                    "تعذّر التعيين.\n"
                    "الأسباب المحتملة:\n"
                    "  • نفس الشخص معيّن مسبقًا في نفس المنصب\n"
                    "  • المسؤول المباشر يُنشئ حلقة إدارية"
                )
        else:
            msg = f"✅  نجح تعيين {len(success)} من {len(person_ids)}."
            if fail:
                msg += f"\n⚠️  فشل {len(fail)}."
            QMessageBox.information(self, "نتيجة التعيين", msg)

    def _edit_assignment(self):
        aid = self._selected_assignment_id()
        if not aid:
            QMessageBox.information(self, "تنبيه",
                                    "اختر تعيينًا أولاً.")
            return
        a = db.fetch_one(
            "SELECT ta.*, p.full_name AS person_name "
            "FROM team_assignments ta "
            "JOIN persons p ON p.id = ta.person_id "
            "WHERE ta.id = ?",
            (aid,),
        )
        if not a:
            return
        dlg = AssignmentForm(self, structure_id=self.current_structure_id,
                             assignment=a)
        if dlg.exec_() == QDialog.Accepted and dlg.result_data:
            d = dlg.result_data
            update_data = {
                "position_id": d["position_id"],
                "reports_to_id": d["reports_to_id"],
                "start_date": d["start_date"],
                "end_date": d["end_date"],
                "notes": d["notes"],
                "is_active": d["is_active"],
            }
            ok = team_service.update_assignment(aid, update_data)
            if not ok:
                QMessageBox.warning(
                    self, "تنبيه",
                    "تعذّر التحديث (قد يكون هناك حلقة إدارية)."
                )
                return
            if d["person_id"] != a["person_id"]:
                try:
                    db.execute(
                        "UPDATE team_assignments SET person_id = ? WHERE id = ?",
                        (d["person_id"], aid),
                    )
                except Exception as e:
                    QMessageBox.warning(self, "تنبيه",
                                        f"تعذّر تحديث الشخص: {e}")
                    return
            self._load_current_view()

    def _end_assignment(self):
        aid = self._selected_assignment_id()
        if not aid:
            QMessageBox.information(self, "تنبيه",
                                    "اختر تعيينًا أولاً.")
            return
        if QMessageBox.question(
            self, "تأكيد",
            "هل تريد إنهاء هذا التعيين؟\n"
            "(سيبقى في السجل بحالة «منتهي»)",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        ) != QMessageBox.Yes:
            return
        if team_service.deactivate_assignment(aid):
            self._load_current_view()
            self._update_stats()

    def _delete_assignment(self):
        aid = self._selected_assignment_id()
        if not aid:
            QMessageBox.information(self, "تنبيه",
                                    "اختر تعيينًا أولاً.")
            return
        if QMessageBox.question(
            self, "تأكيد الحذف",
            "هل تريد حذف هذا التعيين نهائيًا؟\n"
            "⚠️ الأبناء المباشرون سيصبحون بلا مدير.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        ) != QMessageBox.Yes:
            return
        if team_service.unassign(aid):
            self._load_current_view()
            self._update_stats()


# ============================================================
# اختبار مباشر
# ============================================================
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)

    w = TeamWindow()
    w.setWindowTitle("اختبار — الفريق العامل")
    w.resize(1100, 700)
    w.show()

    sys.exit(app.exec_())