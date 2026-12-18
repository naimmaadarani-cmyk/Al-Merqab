# -*- coding: utf-8 -*-
"""
============================================================
  events_window.py
  ----------------------------------------------------------
  🆕 إصلاح: استخدام apply_local_style لتجاوز فلتر الثيم الداكن
  وضمان إعادة تعيين الألوان بشكل صحيح في الثيم الفاتح.
============================================================
"""

from PyQt5.QtCore import Qt, QDate
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QLineEdit, QComboBox, QTextEdit, QPushButton, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QFrame, QDateEdit, QDialogButtonBox,
    QWidget, QScrollArea, QGridLayout, QSizePolicy
)

from services.event_service import event_service, EventService
from services.invitation_service import invitation_service
from services.person_service import person_service
from ui.pagination_widget import PaginationBar

# 🆕 استيراد دالة تطبيق الأنماط المحلية
from ui.main_window_utils import apply_local_style

# ============================================================
#  الألوان
# ============================================================
COLORS = {
    "primary": "#2563EB", "primary_hover": "#3B82F6", "primary_pressed": "#1D4ED8",
    "primary_light": "#DBEAFE",
    "success": "#10B981", "success_hover": "#34D399", "success_pressed": "#059669",
    "success_light": "#D1FAE5",
    "danger":  "#EF4444", "danger_hover":  "#F87171", "danger_pressed":  "#DC2626",
    "warning": "#F59E0B", "warning_hover": "#FBBF24", "warning_pressed": "#D97706",
    "warning_light": "#FEF3C7",
    "purple":  "#8B5CF6", "purple_hover":  "#A78BFA", "purple_pressed":  "#7C3AED",
    "star":    "#F59E0B", "star_light":    "#FEF3C7",
    "bg": "#F4F6F9", "card": "#FFFFFF", "sidebar": "#1E2A3A",
    "border": "#E2E8F0", "text": "#1E2A3A", "text_muted": "#64748B",
    "text_light": "#94A3B8",
}

# 🆕 دالة استشعار الثيم وإعادة تعيين الألوان
def apply_theme_colors():
    try:
        from ui import theme_manager
        if theme_manager.current() == "dark":
            COLORS.update({
                "bg": "#000000", "card": "#0A0A0A", "sidebar": "#022C22",
                "border": "#064E3B", "text": "#E2E8F0", "text_muted": "#94A3B8", "text_light": "#64748B",
                "primary": "#10B981", "primary_hover": "#34D399", "primary_pressed": "#059669", "primary_light": "#022C22",
                "success": "#10B981", "success_hover": "#34D399", "success_pressed": "#059669", "success_light": "#064E3B",
                "danger":  "#F87171", "danger_hover":  "#FCA5A5", "danger_pressed":  "#EF4444",
                "warning": "#FBBF24", "warning_hover": "#FDE68A", "warning_pressed": "#F59E0B", "warning_light": "#78350F",
                "purple":  "#A78BFA", "purple_hover":  "#C4B5FD", "purple_pressed":  "#8B5CF6",
                "star":    "#FBBF24", "star_light":    "#78350F",
            })
        else:
            # إعادة الألوان للوضع الفاتح عند التبديل
            COLORS.update({
                "primary": "#2563EB", "primary_hover": "#3B82F6", "primary_pressed": "#1D4ED8", "primary_light": "#DBEAFE",
                "success": "#10B981", "success_hover": "#34D399", "success_pressed": "#059669", "success_light": "#D1FAE5",
                "danger":  "#EF4444", "danger_hover":  "#F87171", "danger_pressed":  "#DC2626",
                "warning": "#F59E0B", "warning_hover": "#FBBF24", "warning_pressed": "#D97706", "warning_light": "#FEF3C7",
                "purple":  "#8B5CF6", "purple_hover":  "#A78BFA", "purple_pressed":  "#7C3AED",
                "star":    "#F59E0B", "star_light":    "#FEF3C7",
                "bg": "#F4F6F9", "card": "#FFFFFF", "sidebar": "#1E2A3A",
                "border": "#E2E8F0", "text": "#1E2A3A", "text_muted": "#64748B", "text_light": "#94A3B8",
            })
    except Exception:
        pass

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
def fs(s): return round(s * FONT_SCALE)
DEFAULT_PAGE_SIZE = 50

def btn_qss(bg, h, p, padding="10px 18px", size=None, radius=8):
    sz = size or fs(12)
    txt_color = "white" if bg not in (COLORS["bg"], COLORS["card"]) else COLORS["text"]
    return f"""
        QPushButton {{ background-color: {bg}; color: {txt_color}; border: none; border-radius: {radius}px; padding: {padding}; font-family: "{FONT_FAMILY}"; font-size: {sz}px; font-weight: bold; }}
        QPushButton:hover {{ background-color: {h}; }}
        QPushButton:pressed {{ background-color: {p}; }}
        QPushButton:disabled {{ background-color: #CBD5E1; color: #94A3B8; }}
    """

def input_qss():
    return f"""
        QLineEdit, QComboBox, QTextEdit, QDateEdit {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 8px; padding: 9px 14px; font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; color: {COLORS['text']}; min-height: 22px; }}
        QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QDateEdit:focus {{ border: 2px solid {COLORS['primary']}; }}
        QComboBox::drop-down {{ border: none; width: 26px; }}
        QComboBox QAbstractItemView {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 8px; padding: 4px; selection-background-color: {COLORS['primary']}; selection-color: white; }}
        QComboBox QAbstractItemView::item {{ padding: 8px 12px; min-height: 24px; }}
    """

def table_qss():
    return f"""
        QTableWidget {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 10px; gridline-color: {COLORS['border']}; font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; selection-background-color: {COLORS['primary']}; selection-color: white; outline: none; }}
        QHeaderView::section {{ background: {COLORS['primary']}; color: white; padding: 10px 6px; border: none; font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold; }}
        QTableWidget::item {{ padding: 6px; border-bottom: 1px solid {COLORS['border']}; }}
        QTableWidget::item:selected {{ background: {COLORS['primary']}; color: white; }}
        QTableWidget::item:hover {{ background: {COLORS['primary_light']}; color: {COLORS['text']}; }}
    """

# ============================================================
#  نموذج إضافة/تعديل فعالية
# ============================================================
class EventForm(QDialog):
    def __init__(self, parent=None, event_id=None):
        apply_theme_colors()
        super().__init__(parent)
        self.event_id = event_id
        self.is_edit = event_id is not None
        self.setWindowTitle("✏️  تعديل فعالية" if self.is_edit else "➕  فعالية جديدة")
        self.setMinimumSize(620, 620)
        self.resize(660, 660)
        self.setLayoutDirection(Qt.RightToLeft)
        apply_local_style(self, f"background-color: {COLORS['bg']};")
        self._build_ui()
        if self.is_edit:
            self._load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QLabel("✏️   تعديل فعالية" if self.is_edit else "➕   فعالية جديدة")
        apply_local_style(header, f"background-color: {COLORS['sidebar']}; color: white; font-family: '{FONT_FAMILY}'; font-size: {fs(17)}px; font-weight: bold; padding: 18px 25px;")
        root.addWidget(header)

        body = QFrame()
        apply_local_style(body, f"background-color: {COLORS['bg']};")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(25, 20, 25, 20)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)

        self.title_edit = QLineEdit()
        apply_local_style(self.title_edit, input_qss())
        self.title_edit.setMinimumHeight(42)
        form.addRow("العنوان *:", self.title_edit)

        self.type_combo = QComboBox()
        apply_local_style(self.type_combo, input_qss())
        self.type_combo.setMinimumHeight(42)
        for ar, code in EventService.EVENT_TYPES: self.type_combo.addItem(ar, code)
        form.addRow("النوع:", self.type_combo)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate.currentDate())
        apply_local_style(self.date_edit, input_qss())
        self.date_edit.setMinimumHeight(42)
        form.addRow("التاريخ:", self.date_edit)

        self.time_edit = QLineEdit()
        self.time_edit.setPlaceholderText("HH:MM")
        apply_local_style(self.time_edit, input_qss())
        self.time_edit.setMinimumHeight(42)
        form.addRow("الوقت:", self.time_edit)

        self.location_edit = QLineEdit()
        apply_local_style(self.location_edit, input_qss())
        self.location_edit.setMinimumHeight(42)
        form.addRow("المكان:", self.location_edit)

        self.status_combo = QComboBox()
        apply_local_style(self.status_combo, input_qss())
        self.status_combo.setMinimumHeight(42)
        for ar, code in EventService.STATUSES: self.status_combo.addItem(ar, code)
        form.addRow("الحالة:", self.status_combo)

        self.responsible_combo = QComboBox()
        apply_local_style(self.responsible_combo, input_qss())
        self.responsible_combo.setMinimumHeight(42)
        self.responsible_combo.addItem("— بدون مسؤول —", None)
        try:
            for p in person_service.list_all_with_team_marker():
                label = person_service.display_name_with_id(p)
                self.responsible_combo.addItem(label, p["id"])
        except: pass

        resp_wrap = QWidget()
        rw_layout = QVBoxLayout(resp_wrap)
        rw_layout.setContentsMargins(0, 0, 0, 0)
        rw_layout.setSpacing(3)
        rw_layout.addWidget(self.responsible_combo)

        resp_hint = QLabel("⭐ = عضو فريق (مسؤول في فعالية أخرى)")
        apply_local_style(resp_hint, f"color: {COLORS['star']}; background: {COLORS['star_light']}; border-radius: 6px; padding: 4px 10px; font-family: '{FONT_FAMILY}'; font-size: {fs(10)}px; font-weight: bold;")
        rw_layout.addWidget(resp_hint)
        form.addRow("مسؤول الفعالية:", resp_wrap)

        self.desc_edit = QTextEdit()
        apply_local_style(self.desc_edit, input_qss())
        self.desc_edit.setFixedHeight(100)
        form.addRow("الوصف:", self.desc_edit)

        body_layout.addLayout(form)
        body_layout.addStretch()
        root.addWidget(body, 1)

        footer = QFrame()
        apply_local_style(footer, f"QFrame {{ background-color: {COLORS['card']}; border-top: 1px solid {COLORS['border']}; }}")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 14, 20, 14)
        fl.addStretch()

        cancel = QPushButton("❌  إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(44)
        apply_local_style(cancel, btn_qss("#94A3B8", "#CBD5E1", "#64748B", padding="10px 28px"))
        cancel.clicked.connect(self.reject)
        fl.addWidget(cancel)

        save = QPushButton("💾  حفظ")
        save.setCursor(Qt.PointingHandCursor)
        save.setMinimumHeight(44)
        apply_local_style(save, btn_qss(COLORS["success"], COLORS["success_hover"], COLORS["success_pressed"], padding="10px 32px"))
        save.clicked.connect(self.save)
        fl.addWidget(save)

        root.addWidget(footer)

    def _load(self):
        e = event_service.get(self.event_id)
        if not e:
            QMessageBox.critical(self, "خطأ", "لم يتم العثور على الفعالية")
            self.reject()
            return
        self.title_edit.setText(e["title"] or "")
        idx = self.type_combo.findData(e["event_type"])
        if idx >= 0: self.type_combo.setCurrentIndex(idx)
        if e["event_date"]:
            d = QDate.fromString(e["event_date"], "yyyy-MM-dd")
            if d.isValid(): self.date_edit.setDate(d)
        self.time_edit.setText(e["event_time"] or "")
        self.location_edit.setText(e["location"] or "")
        idx = self.status_combo.findData(e["status"])
        if idx >= 0: self.status_combo.setCurrentIndex(idx)
        rid = e.get("responsible_person_id")
        if rid:
            idx = self.responsible_combo.findData(rid)
            if idx >= 0: self.responsible_combo.setCurrentIndex(idx)
        self.desc_edit.setPlainText(e["description"] or "")

    def save(self):
        data = {
            "title": self.title_edit.text().strip(),
            "event_type": self.type_combo.currentData(),
            "event_date": self.date_edit.date().toString("yyyy-MM-dd"),
            "event_time": self.time_edit.text().strip() or None,
            "location": self.location_edit.text().strip() or None,
            "description": self.desc_edit.toPlainText().strip() or None,
            "status": self.status_combo.currentData(),
            "responsible_person_id": self.responsible_combo.currentData(),
        }
        if not data["title"]:
            QMessageBox.warning(self, "تنبيه", "عنوان الفعالية مطلوب")
            self.title_edit.setFocus()
            return
        try:
            if self.is_edit: event_service.update(self.event_id, data)
            else: event_service.create(data)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
            return
        QMessageBox.information(self, "تم", "✅ تم الحفظ بنجاح")
        self.accept()

# ============================================================
#  نافذة إدارة الفعاليات
# ============================================================
class EventsWindow(QWidget):
    def __init__(self, parent=None):
        apply_theme_colors()
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        apply_local_style(self, f"background-color: {COLORS['bg']};")
        self._all_results = []
        self._page_size = DEFAULT_PAGE_SIZE
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        actions = [
            ("➕  فعالية جديدة",     self.add_event,        COLORS["success"], COLORS["success_hover"], COLORS["success_pressed"]),
            ("✏️  تعديل",           self.edit_event,       COLORS["primary"], COLORS["primary_hover"], COLORS["primary_pressed"]),
            ("📨  إدارة الدعوات",    self.manage_invitations, COLORS["purple"],  COLORS["purple_hover"],  COLORS["purple_pressed"]),
            ("🗑️  حذف",             self.delete_event,     COLORS["danger"],  COLORS["danger_hover"],  COLORS["danger_pressed"]),
            ("🔄  تحديث",           self.refresh,          COLORS["warning"], COLORS["warning_hover"], COLORS["warning_pressed"]),
        ]
        for text, slot, bg, hov, pre in actions:
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            # 🔥 التعديل الأساسي: استخدام apply_local_style لمنع النظام من تجاهل اللون
            apply_local_style(b, btn_qss(bg, hov, pre))
            b.clicked.connect(slot)
            toolbar.addWidget(b)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍  بحث بالعنوان / المكان / الوصف...")
        apply_local_style(self.search_input, input_qss())
        self.search_input.textChanged.connect(self.refresh)
        search_row.addWidget(self.search_input, 1)

        self.type_filter = QComboBox()
        apply_local_style(self.type_filter, input_qss())
        self.type_filter.addItem("كل الأنواع", None)
        for ar, code in EventService.EVENT_TYPES: self.type_filter.addItem(ar, code)
        self.type_filter.currentIndexChanged.connect(self.refresh)
        search_row.addWidget(self.type_filter)

        self.status_filter = QComboBox()
        apply_local_style(self.status_filter, input_qss())
        self.status_filter.addItem("كل الحالات", None)
        for ar, code in EventService.STATUSES: self.status_filter.addItem(ar, code)
        self.status_filter.currentIndexChanged.connect(self.refresh)
        search_row.addWidget(self.status_filter)

        layout.addLayout(search_row)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["#", "العنوان", "التاريخ", "المكان", "الحالة", "المسؤول"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        apply_local_style(self.table, table_qss())
        
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.doubleClicked.connect(self.edit_event)
        layout.addWidget(self.table, 1)

        self.pagination = PaginationBar(page_size=self._page_size)
        self.pagination.page_changed.connect(self._on_page_changed)
        self.pagination.page_size_changed.connect(self._on_page_size_changed)
        layout.addWidget(self.pagination)

        self.status_lbl = QLabel("")
        apply_local_style(self.status_lbl, f"color: {COLORS['text_muted']}; font-family: '{FONT_FAMILY}'; font-size: {fs(11)}px; padding: 4px 0;")
        layout.addWidget(self.status_lbl)

    def refresh(self):
        try: events = event_service.list_all() or []
        except Exception as e:
            QMessageBox.warning(self, "تنبيه", f"تعذّر التحميل:\n{e}")
            events = []
        
        term = self.search_input.text().strip().lower()
        type_f = self.type_filter.currentData()
        status_f = self.status_filter.currentData()
        
        filtered = []
        for e in events:
            if term and term not in (e.get("title") or "").lower() and term not in (e.get("location") or "").lower(): continue
            if type_f and e.get("event_type") != type_f: continue
            if status_f and e.get("status") != status_f: continue
            filtered.append(e)
            
        self._all_results = filtered
        self.pagination.reset(len(filtered))
        self._render_page()

    def _on_page_changed(self, index): self._render_page()
    def _on_page_size_changed(self, size):
        self._page_size = size
        self.pagination.reset(len(self._all_results))
        self._render_page()

    def _render_page(self):
        page_rows = self.pagination.page_slice(self._all_results)
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(0)
        
        for i, e in enumerate(page_rows, 1):
            r = self.table.rowCount()
            self.table.insertRow(r)
            eid = e.get("id")
            vals = [str(i), e.get("title") or "-", e.get("event_date") or "-", e.get("location") or "-", e.get("status") or "-", e.get("responsible_name") or "-"]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter if c == 1 else Qt.AlignCenter)
                item.setData(Qt.UserRole, eid)
                self.table.setItem(r, c, item)
                
        self.table.blockSignals(False)
        self.status_lbl.setText(f"📋 إجمالي الفعاليات: {len(self._all_results)}")

    def add_event(self):
        dlg = EventForm(self)
        if dlg.exec_() == QDialog.Accepted: self.refresh()

    def edit_event(self):
        sel = self.table.selectedItems()
        if not sel:
            QMessageBox.information(self, "تنبيه", "الرجاء تحديد فعالية للتعديل.")
            return
        eid = self.table.item(sel[0].row(), 0).data(Qt.UserRole)
        dlg = EventForm(self, event_id=eid)
        if dlg.exec_() == QDialog.Accepted: self.refresh()

    def delete_event(self):
        sel = self.table.selectedItems()
        if not sel:
            QMessageBox.information(self, "تنبيه", "الرجاء تحديد فعالية للحذف.")
            return
        eid = self.table.item(sel[0].row(), 0).data(Qt.UserRole)
        if QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف هذه الفعالية؟", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            try:
                event_service.delete(eid)
                self.refresh()
            except Exception as e:
                QMessageBox.critical(self, "خطأ", str(e))

    def manage_invitations(self):
        sel = self.table.selectedItems()
        if not sel:
            QMessageBox.information(self, "تنبيه", "الرجاء تحديد فعالية لإدارة دعواتها.")
            return
        QMessageBox.information(self, "تنبيه", "سيتم توجيهك لصفحة الدعوات قريباً.")