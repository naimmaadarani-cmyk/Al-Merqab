# -*- coding: utf-8 -*-
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QMessageBox, QDialog, QLineEdit, QComboBox, QFormLayout,
    QFrame, QGraphicsDropShadowEffect, QCompleter,
    QSizePolicy, QCheckBox
)
from PyQt5.QtGui import QColor
from services.person_service import person_service
from services.event_service import event_service
from database.db_manager import db
from ui.pagination_widget import PaginationBar

COLORS = {
    "primary": "#2563EB", "primary_hover": "#3B82F6", "primary_pressed": "#1D4ED8", "primary_light": "#DBEAFE",
    "success": "#10B981", "success_hover": "#34D399", "success_pressed": "#059669",
    "danger": "#EF4444", "danger_hover": "#F87171", "danger_pressed": "#DC2626",
    "warning": "#F59E0B", "warning_hover": "#FBBF24", "warning_pressed": "#D97706", "warning_light": "#FEF3C7",
    "purple": "#8B5CF6", "purple_hover": "#A78BFA", "purple_pressed": "#7C3AED",
    "slate_400": "#94A3B8", "slate_500": "#64748B", "slate_700": "#334155",
    "sidebar": "#065F46", "bg": "#F4F6F9", "card": "#FFFFFF", "border": "#E2E8F0",
    "text": "#1E2A3A", "text_muted": "#64748B", "text_light": "#94A3B8",
}

def apply_theme_colors():
    try:
        from ui import theme_manager
        if theme_manager.current() == "dark":
            COLORS.update({
                "bg": "#000000", "card": "#0A0A0A", "border": "#064E3B", "text": "#E2E8F0",
                "text_muted": "#94A3B8", "text_light": "#64748B",
                "primary": "#10B981", "primary_hover": "#34D399", "primary_pressed": "#059669", "primary_light": "#022C22",
                "success": "#10B981", "success_hover": "#34D399", "success_pressed": "#059669",
                "danger": "#F87171", "danger_hover": "#FCA5A5", "danger_pressed": "#EF4444",
                "warning": "#FBBF24", "warning_hover": "#FDE68A", "warning_pressed": "#F59E0B", "warning_light": "#78350F",
                "purple": "#A78BFA", "purple_hover": "#C4B5FD", "purple_pressed": "#8B5CF6",
                "slate_400": "#64748B", "slate_500": "#94A3B8", "slate_700": "#CBD5E1", "sidebar": "#022C22",
            })
    except: pass

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
def fs(s): return round(s * FONT_SCALE)

DEFAULT_PAGE_SIZE = 50

def button_qss(bg, hover, pressed, padding="10px 18px", radius=8):
    return f"""
        QPushButton {{ background-color: {bg}; color: {COLORS['text'] if bg=='#F4F6F9' else 'white'}; border: none; border-radius: {radius}px; padding: {padding}; font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold; }}
        QPushButton:hover {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {pressed}; }}
        QPushButton:disabled {{ background-color: #CBD5E1; color: #94A3B8; }}
    """

def input_qss():
    return f"""
        QLineEdit, QComboBox {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 6px; padding: 8px 12px; font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; color: {COLORS['text']}; min-height: 22px; }}
        QLineEdit:focus, QComboBox:focus {{ border: 2px solid {COLORS['primary']}; }}
        QComboBox::drop-down {{ border: none; width: 24px; }}
        QComboBox QAbstractItemView {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 6px; selection-background-color: {COLORS['primary']}; selection-color: white; padding: 4px; }}
    """

def table_qss():
    return f"""
        QTableWidget {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 10px; gridline-color: {COLORS['border']}; font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; selection-background-color: {COLORS['primary']}; selection-color: white; outline: none; }}
        QHeaderView::section {{ background: {COLORS['primary']}; color: white; padding: 10px 6px; border: none; font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold; }}
        QTableWidget::item {{ padding: 6px; }}
        QTableWidget::item:selected {{ background: {COLORS['primary']}; color: white; }}
        QTableWidget::item:hover {{ background: {COLORS['primary_light']}; color: {COLORS['text']}; }}
    """

def scrollbar_qss():
    return f"""
        QScrollBar:vertical {{ background: {COLORS['bg']}; width: 10px; border-radius: 5px; margin: 2px; }}
        QScrollBar::handle:vertical {{ background: {COLORS['text_light']}; border-radius: 5px; min-height: 30px; }}
        QScrollBar::handle:vertical:hover {{ background: {COLORS['text_muted']}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    """

class AddRoleDialog(QDialog):
    def __init__(self, parent=None):
        apply_theme_colors()
        super().__init__(parent)
        self.setWindowTitle("➕  إضافة دور / مهمة جديدة")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background: {COLORS['bg']};")
        self.setMinimumSize(600, 480)
        self.resize(650, 520)
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setStyleSheet(f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {COLORS['warning']}, stop:1 {COLORS['purple']}); }}")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(24, 20, 24, 20)
        icon = QLabel("🎭")
        icon.setStyleSheet("font-size: 30px; background: transparent;")
        hl.addWidget(icon)
        t = QLabel("إضافة دور / مهمة جديدة")
        t.setStyleSheet(f"color: white; background: transparent; font-family: '{FONT_FAMILY}'; font-size: {fs(16)}px; font-weight: bold;")
        hl.addWidget(t)
        hl.addStretch()
        root.addWidget(header)

        body = QFrame()
        body.setStyleSheet(f"background: {COLORS['bg']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(25, 20, 25, 20)
        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)

        self.person_combo = QComboBox()
        self.person_combo.setEditable(True)
        self.person_combo.setStyleSheet(input_qss())
        self.person_combo.setMinimumHeight(42)
        self.person_combo.setInsertPolicy(QComboBox.NoInsert)
        form.addRow("الشخص *:", self.person_combo)

        self.role_combo = QComboBox()
        self.role_combo.setEditable(True)
        self.role_combo.setStyleSheet(input_qss())
        self.role_combo.setMinimumHeight(42)
        self.role_combo.setInsertPolicy(QComboBox.NoInsert)
        for r in person_service.DEFAULT_ROLES: self.role_combo.addItem(r)
        try:
            for r in person_service.get_distinct_role_names():
                if self.role_combo.findText(r) < 0: self.role_combo.addItem(r)
        except: pass
        form.addRow("الدور / المهمة *:", self.role_combo)

        self.event_combo = QComboBox()
        self.event_combo.setStyleSheet(input_qss())
        self.event_combo.setMinimumHeight(42)
        self.event_combo.addItem("— بدون فعالية —", None)
        form.addRow("مرتبط بفعالية:", self.event_combo)

        self.notes_input = QLineEdit()
        self.notes_input.setStyleSheet(input_qss())
        self.notes_input.setMinimumHeight(42)
        self.notes_input.setPlaceholderText("اختياري...")
        form.addRow("ملاحظات:", self.notes_input)
        bl.addLayout(form)

        hint = QLabel("💡  يمكنك كتابة اسم الدور بنفسك أو اختيار أحد الأدوار الجاهزة.")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"background: {COLORS['primary_light']}; color: {COLORS['primary_pressed']}; border-radius: 8px; padding: 12px; font-family: '{FONT_FAMILY}'; font-size: {fs(11)}px;")
        bl.addWidget(hint)
        bl.addStretch()
        root.addWidget(body, 1)

        footer = QFrame()
        footer.setStyleSheet(f"QFrame {{ background: {COLORS['card']}; border-top: 1px solid {COLORS['border']}; }}")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 14, 20, 14)
        fl.addStretch()

        cancel = QPushButton("❌  إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(44)
        cancel.setStyleSheet(button_qss(COLORS["slate_500"], COLORS["slate_400"], COLORS["slate_700"], padding="10px 28px"))
        cancel.clicked.connect(self.reject)
        fl.addWidget(cancel)

        save = QPushButton("💾  حفظ الدور")
        save.setCursor(Qt.PointingHandCursor)
        save.setMinimumHeight(44)
        save.setStyleSheet(button_qss(COLORS["success"], COLORS["success_hover"], COLORS["success_pressed"], padding="10px 32px"))
        save.clicked.connect(self._save)
        fl.addWidget(save)
        root.addWidget(footer)

    def _load_data(self):
        try: persons = person_service.list_all_with_team_marker()
        except: persons = []
        self._persons_map = {}
        labels = []
        for p in persons:
            try:
                name = p["full_name"] or "—"
                label = f"⭐ {name}" if p.get("_is_team") else name
                label += f"  (ID:{p['id']})"
            except: continue
            self._persons_map[label] = p["id"]
            labels.append(label)
        self.person_combo.addItem("", None)
        for label in labels: self.person_combo.addItem(label, self._persons_map[label])
        if labels:
            comp = QCompleter(labels, self)
            comp.setCaseSensitivity(Qt.CaseInsensitive)
            comp.setFilterMode(Qt.MatchContains)
            comp.setCompletionMode(QCompleter.PopupCompletion)
            comp.setMaxVisibleItems(15)
            comp.popup().setStyleSheet(input_qss())
            self.person_combo.setCompleter(comp)

        try: events = event_service.list_all()
        except: events = []
        for e in events:
            label = e["title"]
            if e.get("event_date"): label += f"  ({e['event_date']})"
            self.event_combo.addItem(label, e["id"])

    def _save(self):
        pid = self.person_combo.currentData()
        if not pid:
            text = self.person_combo.currentText().strip()
            pid = self._persons_map.get(text)
        if not pid:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار شخص صالح.")
            return
        role_name = self.role_combo.currentText().strip()
        if not role_name:
            QMessageBox.warning(self, "تنبيه", "الرجاء إدخال اسم الدور.")
            return
        event_id = self.event_combo.currentData()
        notes = self.notes_input.text().strip() or None
        try: person_service.add_role(pid, role_name, event_id=event_id, notes=notes)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
            return
        QMessageBox.information(self, "تم", "✅ تم إضافة الدور بنجاح.")
        self.accept()

class RolesWindow(QWidget):
    def __init__(self, parent=None):
        apply_theme_colors()
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background: {COLORS['bg']};")
        self._all_rows = []
        self._filtered_rows = []
        self._page_size = DEFAULT_PAGE_SIZE
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        add_btn = QPushButton("➕  إضافة دور جديد")
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.setMinimumHeight(44)
        add_btn.setStyleSheet(button_qss(COLORS["success"], COLORS["success_hover"], COLORS["success_pressed"], padding="12px 22px"))
        add_btn.clicked.connect(self.add_role)
        toolbar.addWidget(add_btn)

        del_btn = QPushButton("🗑️  حذف المحدد")
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.setMinimumHeight(44)
        del_btn.setStyleSheet(button_qss(COLORS["danger"], COLORS["danger_hover"], COLORS["danger_pressed"], padding="12px 22px"))
        del_btn.clicked.connect(self.delete_selected)
        toolbar.addWidget(del_btn)

        refresh_btn = QPushButton("🔄  تحديث")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setMinimumHeight(44)
        refresh_btn.setStyleSheet(button_qss(COLORS["warning"], COLORS["warning_hover"], COLORS["warning_pressed"], padding="12px 22px"))
        refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()

        self.counter_lbl = QLabel("")
        self.counter_lbl.setStyleSheet(f"background-color: {COLORS['primary_light']}; color: {COLORS['primary_pressed']}; border-radius: 8px; padding: 8px 18px; font-family: '{FONT_FAMILY}'; font-size: {fs(12)}px; font-weight: bold;")
        toolbar.addWidget(self.counter_lbl)
        layout.addLayout(toolbar)

        filter_card = QFrame()
        filter_card.setStyleSheet(f"QFrame {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 10px; }}")
        fl = QHBoxLayout(filter_card)
        fl.setContentsMargins(18, 12, 18, 12)
        fl.setSpacing(10)

        c1 = QVBoxLayout(); c1.setSpacing(3)
        l1 = QLabel("🔍  بحث بالاسم")
        l1.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: {fs(10)}px; font-weight: bold; color: {COLORS['text_muted']};")
        c1.addWidget(l1)
        self.search_input = QLineEdit()
        self.search_input.setStyleSheet(input_qss())
        self.search_input.setPlaceholderText("اكتب اسم الشخص...")
        self.search_input.textChanged.connect(self.refresh)
        c1.addWidget(self.search_input)
        fl.addLayout(c1, 3)

        c2 = QVBoxLayout(); c2.setSpacing(3)
        l2 = QLabel("🎭  الدور")
        l2.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: {fs(10)}px; font-weight: bold; color: {COLORS['text_muted']};")
        c2.addWidget(l2)
        self.role_filter = QComboBox()
        self.role_filter.setStyleSheet(input_qss())
        self.role_filter.addItem("— الكل —", None)
        self.role_filter.currentIndexChanged.connect(self.refresh)
        c2.addWidget(self.role_filter)
        fl.addLayout(c2, 2)

        c3 = QVBoxLayout(); c3.setSpacing(3)
        l3 = QLabel("🎉  الفعالية")
        l3.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: {fs(10)}px; font-weight: bold; color: {COLORS['text_muted']};")
        c3.addWidget(l3)
        self.event_filter = QComboBox()
        self.event_filter.setStyleSheet(input_qss())
        self.event_filter.addItem("— الكل —", None)
        self.event_filter.addItem("— بدون فعالية —", -1)
        self.event_filter.currentIndexChanged.connect(self.refresh)
        c3.addWidget(self.event_filter)
        fl.addLayout(c3, 2)
        layout.addWidget(filter_card)

        card = QFrame()
        card.setStyleSheet(f"QFrame {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 12px; }}")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(3, 3, 3, 3)
        cl.setSpacing(6)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["☑️", "الشخص", "الدور / المهمة", "الفعالية", "ملاحظات", "حذف"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet(table_qss() + scrollbar_qss())
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Interactive)
        h.setSectionResizeMode(2, QHeaderView.Interactive)
        h.setSectionResizeMode(3, QHeaderView.Interactive)
        h.setSectionResizeMode(4, QHeaderView.Stretch)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.setColumnWidth(1, 200)
        self.table.setColumnWidth(2, 180)
        self.table.setColumnWidth(3, 200)
        cl.addWidget(self.table, 1)

        self.pagination = PaginationBar(page_size=self._page_size)
        self.pagination.page_changed.connect(self._on_page_changed)
        self.pagination.page_size_changed.connect(self._on_page_size_changed)
        cl.addWidget(self.pagination)
        layout.addWidget(card, 1)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet(f"color: {COLORS['text_muted']}; font-family: '{FONT_FAMILY}'; font-size: {fs(11)}px; padding: 4px 0;")
        layout.addWidget(self.status_lbl)

    def _load_filters(self):
        current_role = self.role_filter.currentData()
        self.role_filter.blockSignals(True)
        self.role_filter.clear()
        self.role_filter.addItem("— الكل —", None)
        try:
            for r in person_service.get_distinct_role_names(): self.role_filter.addItem(r, r)
        except: pass
        if current_role:
            idx = self.role_filter.findData(current_role)
            if idx >= 0: self.role_filter.setCurrentIndex(idx)
        self.role_filter.blockSignals(False)

        current_event = self.event_filter.currentData()
        self.event_filter.blockSignals(True)
        self.event_filter.clear()
        self.event_filter.addItem("— الكل —", None)
        self.event_filter.addItem("— بدون فعالية —", -1)
        try:
            for e in event_service.list_all():
                label = e["title"]
                if e.get("event_date"): label += f"  ({e['event_date']})"
                self.event_filter.addItem(label, e["id"])
        except: pass
        if current_event is not None:
            idx = self.event_filter.findData(current_event)
            if idx >= 0: self.event_filter.setCurrentIndex(idx)
        self.event_filter.blockSignals(False)

    def refresh(self):
        self._load_filters()
        try:
            rows = db.fetch_all("SELECT pr.*, p.full_name AS person_name, e.title AS event_title, e.event_date FROM person_roles pr JOIN persons p ON p.id = pr.person_id LEFT JOIN events e ON e.id = pr.event_id ORDER BY p.full_name, pr.role_name")
        except Exception as e:
            QMessageBox.warning(self, "تنبيه", f"تعذّر تحميل الأدوار:\n{e}")
            rows = []
        self._all_rows = rows

        term = self.search_input.text().strip().lower()
        role_filter = self.role_filter.currentData()
        event_filter = self.event_filter.currentData()
        filtered = []
        for r in rows:
            if term and term not in (r.get("person_name") or "").lower(): continue
            if role_filter and r.get("role_name") != role_filter: continue
            if event_filter is not None:
                if event_filter == -1:
                    if r.get("event_id") is not None: continue
                else:
                    if r.get("event_id") != event_filter: continue
            filtered.append(r)
        self._filtered_rows = filtered
        self.pagination.reset(len(filtered))
        self._render_page()

    def _on_page_changed(self, page_index): self._render_page()
    def _on_page_size_changed(self, size):
        self._page_size = size
        self.pagination.reset(len(self._filtered_rows))
        self._render_page()

    def _render_page(self):
        page_rows = self.pagination.page_slice(self._filtered_rows)
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(0)
        self._checkboxes = {}

        for r in page_rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            chk = QCheckBox()
            chk.setStyleSheet(f"QCheckBox::indicator {{ width: 20px; height: 20px; background: {COLORS['card']}; border: 1px solid {COLORS['border']}; }} QCheckBox::indicator:checked {{ background: {COLORS['primary']}; }}")
            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setAlignment(Qt.AlignCenter)
            wl.addWidget(chk)
            self.table.setCellWidget(row, 0, wrap)
            self._checkboxes[row] = (chk, r["id"])

            try:
                p_obj = person_service.get(r["person_id"])
                person_disp = f"⭐ {r['person_name']}" if p_obj and person_service.is_team_member(r["person_id"]) else r["person_name"]
            except: person_disp = r.get("person_name") or "—"

            values = [person_disp, r.get("role_name") or "—", r.get("event_title") or "—", r.get("notes") or "—"]
            for c, val in enumerate(values, start=1):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter if c == 1 else Qt.AlignCenter)
                item.setData(Qt.UserRole, r["id"])
                self.table.setItem(row, c, item)

            del_btn = QPushButton("🗑️")
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setFixedSize(34, 30)
            del_btn.setStyleSheet(button_qss(COLORS["danger"], COLORS["danger_hover"], COLORS["danger_pressed"], padding="2px", radius=6))
            del_btn.clicked.connect(lambda _, rid=r["id"]: self._delete_role_by_id(rid))
            del_wrap = QWidget()
            dl = QHBoxLayout(del_wrap)
            dl.setContentsMargins(0, 0, 0, 0)
            dl.setAlignment(Qt.AlignCenter)
            dl.addWidget(del_btn)
            self.table.setCellWidget(row, 5, del_wrap)

        self.table.blockSignals(False)
        self.counter_lbl.setText(f"📋  عدد الأدوار: {len(self._filtered_rows)}")
        self.status_lbl.setText(f"📊  إجمالي الأدوار: {len(self._all_rows)}   •   المعروض في هذه الصفحة: {len(page_rows)}   •   بعد الفلاتر: {len(self._filtered_rows)}")

    def add_role(self):
        dlg = AddRoleDialog(self)
        if dlg.exec_() == QDialog.Accepted: self.refresh()

    def delete_selected(self):
        ids = [rid for chk, rid in self._checkboxes.values() if chk.isChecked()]
        if not ids:
            QMessageBox.information(self, "تنبيه", "لم تختر أي دور للحذف.")
            return
        if QMessageBox.question(self, "تأكيد الحذف", f"حذف {len(ids)} دور/مهمة؟", QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes: return
        for rid in ids:
            try: person_service.delete_role(rid)
            except: pass
        self.refresh()

    def _delete_role_by_id(self, role_id):
        if QMessageBox.question(self, "تأكيد الحذف", "حذف هذا الدور؟", QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes: return
        try: person_service.delete_role(role_id)
        except: pass
        self.refresh()