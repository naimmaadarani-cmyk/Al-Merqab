# -*- coding: utf-8 -*-
"""
============================================================
  theme_editor.py  (إعادة تصميم)
------------------------------------------------------------
  • تبويبات منظمة: الألوان / الخيارات / المعاينة
  • تصنيف الألوان في مجموعات منطقية
  • حقل اسم للثيم
  • إصلاح باغ جديد/نسخ
  • حفظ مع طلب اسم عند الحاجة
============================================================
"""

import copy
import uuid

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor
from PyQt5.QtWidgets import (
    QDialog, QHBoxLayout, QVBoxLayout, QWidget, QLabel,
    QListWidget, QListWidgetItem, QPushButton, QScrollArea,
    QGroupBox, QMessageBox, QFrame, QSplitter, QCheckBox,
    QApplication, QInputDialog, QLineEdit, QTabWidget,
)

from ..core.theme_loader import get_available_themes, load_theme
from ..core.theme_saver import save_theme, delete_theme
from ..core.theme_schema import THEME_SCHEMA, get_default_theme
from ..core.theme_applier import apply_theme
from ..core.theme_manager import (
    current as current_theme_id, apply as apply_theme_manager,
    set_current as set_current_theme_id,
)

from .theme_color_picker import ColorPickerWidget
from .theme_live_preview import ThemeLivePreview


# ترتيب الثيمات الأساسية
BUILTIN_ORDER = {"light": 0, "dark": 1, "corporate": 2}

# تصنيف الألوان في مجموعات منطقية (المفاتيح غير الموجودة تُهمَل تلقائياً)
COLOR_CATEGORIES = [
    ("🪟 الخلفيات والأسطح", [
        "window_bg", "card_bg", "input_bg", "alternating_row",
        "hover_bg", "dialog_bg", "menu_bg", "tooltip_bg", "popup_bg",
    ]),
    ("✍️ النصوص", [
        "text_primary", "text_secondary", "text_muted", "text_disabled",
        "text_link", "text_on_accent", "text_on_sidebar",
    ]),
    ("🎨 الألوان الأساسية", [
        "accent", "accent_hover", "accent_pressed",
        "accent_light", "accent_dark",
    ]),
    ("🚦 حالات التنبيه", [
        "success", "success_light", "success_dark",
        "danger", "danger_light", "danger_dark",
        "warning", "warning_light", "warning_dark",
        "info", "info_light", "info_dark",
    ]),
    ("📋 القائمة الجانبية", [
        "sidebar_bg", "sidebar_button_hover", "sidebar_button_active",
        "sidebar_button_text", "sidebar_text", "sidebar_icon",
    ]),
    ("🔲 الحدود والفواصل", [
        "border", "border_light", "border_dark", "divider", "focus_border",
    ]),
]


def _set_fixed_style(widget, qss):
    """نمط ثابت لا يُسجَّل ولا يتأثر بتبديل الثيمات."""
    try:
        from ui.cmd_theme import _ORIGINAL_SET_STYLE_SHEET
        original = _ORIGINAL_SET_STYLE_SHEET
    except Exception:
        original = None
    if original is not None:
        original(widget, qss)
    else:
        widget.setStyleSheet(qss)


class ThemeEditorDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.current_data = {}
        self.color_pickers = {}
        self.is_builtin = False
        self._live_preview_enabled = True

        try:
            from ui import theme_manager as runtime
            set_current_theme_id(runtime.current())
        except Exception:
            pass

        self.setWindowTitle("🎨 محرر الثيمات - المِرقاب")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumSize(1000, 700)
        self.resize(1150, 820)

        self.setObjectName("ThemeEditor")
        _set_fixed_style(self, """
            QDialog#ThemeEditor {
                background-color: #FFFFFF; color: #111827;
                font-family: "Segoe UI"; font-size: 14px;
            }
            QWidget { background-color: #FFFFFF; color: #111827; }
            QLabel { color: #111827; background: transparent; border: none; }
            QListWidget {
                background-color: #FFFFFF; color: #111827;
                border: 1px solid #D1D5DB; border-radius: 8px;
                padding: 4px; font-size: 14px;
            }
            QListWidget::item { padding: 10px; border-bottom: 1px solid #E5E7EB; }
            QListWidget::item:selected {
                background-color: #DBEAFE; color: #111827; font-weight: bold;
            }
            QGroupBox {
                background-color: #FFFFFF; color: #111827;
                border: 1px solid #D1D5DB; border-radius: 8px;
                margin-top: 14px; padding-top: 10px; font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin; subcontrol-position: top right;
                padding: 0 8px; color: #111827;
            }
            QScrollArea { border: none; background-color: #FFFFFF; }
            QSplitter::handle { background-color: #E5E7EB; width: 2px; }
            QCheckBox { color: #111827; font-weight: bold; }
            QLineEdit {
                background: #FFFFFF; color: #111827;
                border: 1px solid #D1D5DB; border-radius: 6px;
                padding: 6px 10px; font-size: 13px;
            }
            QLineEdit:focus { border: 1px solid #2563EB; }
            QTabWidget::pane {
                border: 1px solid #D1D5DB; border-radius: 8px;
                background-color: #FFFFFF; top: -1px;
            }
            QTabBar::tab {
                background-color: #F3F4F6; color: #111827;
                padding: 10px 18px; border: 1px solid #D1D5DB;
                border-bottom: none;
                border-top-left-radius: 8px; border-top-right-radius: 8px;
                margin-left: 2px; font-weight: bold;
            }
            QTabBar::tab:selected { background-color: #2563EB; color: #FFFFFF; }
            QPushButton.action-btn {
                background-color: #F3F4F6; color: #111827;
                border: 1px solid #D1D5DB; border-radius: 6px;
                padding: 8px; font-weight: bold;
            }
            QPushButton.action-btn:hover { background-color: #E5E7EB; }
            QPushButton.primary-btn {
                background-color: #2563EB; color: #FFFFFF;
                border: none; border-radius: 6px;
                padding: 10px 22px; font-weight: bold;
            }
            QPushButton.primary-btn:hover { background-color: #1D4ED8; }
        """)

        self._build_ui()
        self._load_theme_list()

    # ──────────────────────── البناء ────────────────────────

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(12)

        # ── شريط علوي ──
        top_bar = QHBoxLayout()
        title_lbl = QLabel("🎨 إدارة وتصميم الثيمات")
        title_lbl.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: #111827;")
        top_bar.addWidget(title_lbl)
        top_bar.addStretch()

        self.chk_live_preview = QCheckBox("معاينة مباشرة")
        self.chk_live_preview.setChecked(True)
        self.chk_live_preview.setStyleSheet(
            "color: #111827; font-weight: bold;")
        self.chk_live_preview.stateChanged.connect(
            self._on_live_preview_toggled)
        top_bar.addWidget(self.chk_live_preview)
        main_layout.addLayout(top_bar)

        # ── سبليتر ──
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_theme_list_panel())
        splitter.addWidget(self._build_editor_panel())
        splitter.setSizes([280, 720])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        main_layout.addWidget(splitter, 1)

        # ── شريط سفلي ──
        bottom_bar = QHBoxLayout()
        bottom_bar.addStretch()
        self.btn_cancel = QPushButton("إغلاق")
        self.btn_cancel.setProperty("class", "action-btn")
        self.btn_cancel.setMinimumWidth(100)
        self.btn_cancel.clicked.connect(self.reject)
        bottom_bar.addWidget(self.btn_cancel)

        self.btn_save = QPushButton("💾 حفظ التعديلات")
        self.btn_save.setProperty("class", "primary-btn")
        self.btn_save.clicked.connect(self._save)
        bottom_bar.addWidget(self.btn_save)
        main_layout.addLayout(bottom_bar)

    def _build_theme_list_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        lbl = QLabel("📚 الثيمات المتاحة")
        lbl.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(lbl)

        self.theme_list = QListWidget()
        self.theme_list.currentItemChanged.connect(self._on_theme_selected)
        layout.addWidget(self.theme_list, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.btn_new = QPushButton("➕ جديد")
        self.btn_copy = QPushButton("📋 نسخ")
        self.btn_delete = QPushButton("🗑️ حذف")
        for btn in (self.btn_new, self.btn_copy, self.btn_delete):
            btn.setProperty("class", "action-btn")
            btn_row.addWidget(btn)
        self.btn_new.clicked.connect(self._create_new)
        self.btn_copy.clicked.connect(self._copy_current)
        self.btn_delete.clicked.connect(self._delete_current)
        layout.addLayout(btn_row)
        return panel

    def _build_editor_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 0, 0, 0)
        layout.setSpacing(8)

        # صف الاسم
        name_row = QHBoxLayout()
        name_lbl = QLabel("اسم الثيم:")
        name_lbl.setStyleSheet("font-weight: bold;")
        name_row.addWidget(name_lbl)

        self.txt_theme_name = QLineEdit()
        self.txt_theme_name.setPlaceholderText("أدخل اسم الثيم...")
        self.txt_theme_name.editingFinished.connect(self._on_name_edited)
        name_row.addWidget(self.txt_theme_name, 1)

        self.lbl_theme_id = QLabel("")
        self.lbl_theme_id.setStyleSheet(
            "color: #6B7280; font-size: 11px;"
            " font-family: Consolas, monospace;")
        name_row.addWidget(self.lbl_theme_id)
        layout.addLayout(name_row)

        # التبويبات
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_colors_tab(), "🎨 الألوان")
        self.tabs.addTab(self._build_options_tab(), "⚙️ الخيارات")
        self.tabs.addTab(self._build_preview_tab(), "👁️ المعاينة")
        layout.addWidget(self.tabs, 1)
        return panel

    def _build_colors_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(6, 8, 6, 6)
        layout.setSpacing(8)

        toolbar = QHBoxLayout()
        self.btn_reset = QPushButton("↩️ استعادة القيم الافتراضية")
        self.btn_reset.setProperty("class", "action-btn")
        self.btn_reset.clicked.connect(self._reset_defaults)
        toolbar.addWidget(self.btn_reset)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(4, 4, 4, 4)
        content_layout.setSpacing(12)

        colors_schema = THEME_SCHEMA.get("colors", {}).get("items", {})
        all_keys = list(colors_schema.keys())
        grouped = self._categorize_colors(all_keys)

        for group_label, keys in grouped.items():
            if not keys:
                continue
            grp = QGroupBox(group_label)
            grp_layout = QVBoxLayout(grp)
            grp_layout.setSpacing(6)
            for key in keys:
                info = colors_schema.get(key, {})
                label = info.get("label", key)
                picker = ColorPickerWidget(
                    label, info.get("default", "#FFFFFF"))
                picker.color_changed.connect(
                    lambda color, k=key: self._on_color_changed(k, color))
                self.color_pickers[key] = picker
                grp_layout.addWidget(picker)
            content_layout.addWidget(grp)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        return tab

    def _build_options_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        group = QGroupBox("🔘 أزرار الصفحات")
        g_layout = QVBoxLayout(group)

        self.chk_unify_buttons = QCheckBox(
            "توحيد لون أزرار الصفحات (بدل الألوان المتعددة)")
        self.chk_unify_buttons.setChecked(False)
        self.chk_unify_buttons.stateChanged.connect(self._on_unify_changed)
        g_layout.addWidget(self.chk_unify_buttons)

        hint = QLabel(
            "عند التفعيل، ستأخذ جميع أزرار الصفحات اللون الأساسي (accent) "
            "بدلاً من ألوانها المتعددة.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #6B7280; font-size: 12px;")
        g_layout.addWidget(hint)
        layout.addWidget(group)
        layout.addStretch()
        return tab

    def _build_preview_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        self.live_preview = ThemeLivePreview(self)
        self.live_preview.setMinimumHeight(320)
        layout.addWidget(self.live_preview, 1)
        return tab

    @staticmethod
    def _categorize_colors(all_keys):
        grouped, used = {}, set()
        for label, keys in COLOR_CATEGORIES:
            present = [k for k in keys if k in all_keys]
            if present:
                grouped[label] = present
                used.update(present)
        others = [k for k in all_keys if k not in used]
        if others:
            grouped["🔧 أخرى"] = others
        return grouped

    # ──────────────────── القائمة والاختيار ────────────────────

    @staticmethod
    def _theme_icon(theme_data):
        colors = theme_data.get("colors", {})
        pix = QPixmap(60, 24)
        pix.fill(QColor(colors.get("window_bg", "#FFFFFF")))
        painter = QPainter(pix)
        try:
            painter.fillRect(0, 0, 15, 24,
                             QColor(colors.get("sidebar_bg", "#047857")))
            painter.fillRect(15, 0, 15, 24,
                             QColor(colors.get("accent", "#2563EB")))
            painter.fillRect(30, 0, 15, 24,
                             QColor(colors.get("card_bg", "#FFFFFF")))
            painter.fillRect(45, 0, 15, 24,
                             QColor(colors.get("success", "#10B981")))
        finally:
            painter.end()
        return QIcon(pix)

    def _load_theme_list(self):
        self.theme_list.blockSignals(True)
        self.theme_list.clear()

        themes = get_available_themes()
        current_id = current_theme_id()

        # الترتيب: الأساسية أولاً (light/dark/corporate)، ثم المخصصة أبجدياً
        def sort_key(t):
            tid = t["id"]
            if tid in BUILTIN_ORDER:
                return (0, BUILTIN_ORDER[tid], "")
            return (1, 0, t.get("name", ""))

        themes.sort(key=sort_key)

        target_item = None
        for t in themes:
            item = QListWidgetItem(t["name"])
            item.setData(Qt.UserRole, t["id"])
            data = load_theme(t["id"])
            if data:
                item.setIcon(self._theme_icon(data))
            self.theme_list.addItem(item)
            if t["id"] == current_id:
                target_item = item

        self.theme_list.blockSignals(False)

        if target_item is None and self.theme_list.count() > 0:
            target_item = self.theme_list.item(0)

        if target_item is not None:
            self.theme_list.blockSignals(True)
            self.theme_list.setCurrentItem(target_item)
            self.theme_list.blockSignals(False)
            self._on_theme_selected(target_item)

    def _on_theme_selected(self, item, _previous=None):
        if item is None:
            return
        theme_id = item.data(Qt.UserRole)
        data = load_theme(theme_id)
        if not data:
            return
        self.current_data = copy.deepcopy(data)
        self.is_builtin = theme_id in BUILTIN_ORDER
        self._populate_editor()

    # ──────────────────── تحديث المحرر ────────────────────

    def _populate_editor(self):
        """يملأ كل واجهة المحرر من self.current_data (يُستخدم من عدة أماكن)."""
        if not self.current_data:
            return

        data = self.current_data
        theme_id = data.get("theme_id", "")
        name = data.get("name", "")

        self.txt_theme_name.blockSignals(True)
        self.txt_theme_name.setText(name)
        self.txt_theme_name.setReadOnly(self.is_builtin)
        self.txt_theme_name.blockSignals(False)
        self.lbl_theme_id.setText(theme_id)

        colors = data.get("colors", {})
        for key, picker in self.color_pickers.items():
            picker.set_color(colors.get(key, "#FFFFFF"))

        opts = data.get("button_options", {})
        self.chk_unify_buttons.blockSignals(True)
        self.chk_unify_buttons.setChecked(bool(opts.get("unified", False)))
        self.chk_unify_buttons.blockSignals(False)

        if hasattr(self, "live_preview"):
            self.live_preview.update_theme(data)

        if self.is_builtin:
            self.btn_save.setText("💾 حفظ كنسخة جديدة")
        else:
            self.btn_save.setText("💾 حفظ التعديلات")

    def _on_name_edited(self):
        if self.is_builtin:
            return
        name = self.txt_theme_name.text().strip()
        if name:
            self.current_data["name"] = name

    # ──────────────────── الأحداث ────────────────────

    def _on_color_changed(self, key, color):
        self.current_data.setdefault("colors", {})[key] = color
        self._refresh_preview()

    def _on_unify_changed(self, state):
        self.current_data.setdefault("button_options", {})["unified"] = (
            state == Qt.Checked)
        self._refresh_preview()

    def _on_live_preview_toggled(self, state):
        self._live_preview_enabled = (state == Qt.Checked)
        if self._live_preview_enabled:
            self._refresh_preview()

    def _refresh_preview(self):
        if hasattr(self, "live_preview"):
            self.live_preview.update_theme(self.current_data)
        if self._live_preview_enabled:
            apply_theme(self.current_data)
            self._sync_runtime_colors()

    def _reset_defaults(self):
        defaults = get_default_theme().get("colors", {})
        self.current_data.setdefault("colors", {}).update(defaults)
        for key, picker in self.color_pickers.items():
            if key in defaults:
                picker.set_color(defaults[key])
        self._refresh_preview()

    # ──────────────────── إنشاء / نسخ / حذف ────────────────────

    def _create_new(self):
        name, ok = QInputDialog.getText(
            self, "ثيم جديد", "اسم الثيم الجديد:",
            text="ثيم مخصص جديد")
        if not ok or not name.strip():
            return
        name = name.strip()

        new_data = get_default_theme()
        new_data["theme_id"] = f"custom_{uuid.uuid4().hex[:6]}"
        new_data["name"] = name

        self.current_data = new_data
        self.is_builtin = False

        item = QListWidgetItem(name)
        item.setData(Qt.UserRole, new_data["theme_id"])
        self.theme_list.blockSignals(True)
        self.theme_list.addItem(item)
        self.theme_list.setCurrentItem(item)
        self.theme_list.blockSignals(False)

        self._populate_editor()

    def _copy_current(self):
        if not self.current_data:
            return
        base = self.current_data.get("name", "ثيم")
        name, ok = QInputDialog.getText(
            self, "نسخ الثيم", "اسم النسخة الجديدة:",
            text=f"{base} (نسخة)")
        if not ok or not name.strip():
            return
        name = name.strip()

        copy_data = copy.deepcopy(self.current_data)
        copy_data["theme_id"] = f"custom_{uuid.uuid4().hex[:6]}"
        copy_data["name"] = name

        self.current_data = copy_data
        self.is_builtin = False

        item = QListWidgetItem(name)
        item.setData(Qt.UserRole, copy_data["theme_id"])
        self.theme_list.blockSignals(True)
        self.theme_list.addItem(item)
        self.theme_list.setCurrentItem(item)
        self.theme_list.blockSignals(False)

        self._populate_editor()

    def _delete_current(self):
        if self.is_builtin:
            QMessageBox.warning(
                self, "تنبيه", "لا يمكن حذف الثيمات الأساسية.")
            return
        theme_id = self.current_data.get("theme_id")
        name = self.current_data.get("name", theme_id)
        reply = QMessageBox.question(
            self, "تأكيد", f"هل تريد حذف الثيم '{name}'؟",
            QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        success, msg = delete_theme(theme_id)
        if success:
            self.theme_list.takeItem(self.theme_list.currentRow())
            if self.theme_list.count() > 0:
                self.theme_list.setCurrentRow(0)
        else:
            QMessageBox.critical(self, "خطأ", msg)

    # ──────────────────── الحفظ ────────────────────

    def _save(self):
        if not self.current_data:
            return

        name = self.txt_theme_name.text().strip()
        if not name:
            QMessageBox.warning(
                self, "تنبيه", "الرجاء إدخال اسم للثيم.")
            return

        if self.is_builtin:
            # حفظ كنسخة جديدة
            self.current_data["theme_id"] = f"custom_{uuid.uuid4().hex[:6]}"
            self.current_data["name"] = name
            is_new = True
        else:
            self.current_data["name"] = name
            is_new = False

        success, msg = save_theme(self.current_data, is_new=is_new)
        if success:
            self.is_builtin = False
            QMessageBox.information(self, "تم", msg)
            self._load_theme_list()
            if self._live_preview_enabled:
                self._refresh_preview()
        else:
            QMessageBox.critical(self, "خطأ", msg)

    # ──────────────────── مزامنة الألوان مع الواجهة ────────────────────

    def _sync_runtime_colors(self):
        colors = self.current_data.get("colors", {})
        if not colors:
            return
        try:
            from ui.main_window_utils import COLORS
            mapping = {
                "bg": "window_bg", "card": "card_bg", "border": "border",
                "text": "text_primary", "text_muted": "text_secondary",
                "primary": "accent", "primary_hover": "accent_hover",
                "primary_pressed": "accent_pressed",
                "primary_light": "accent_light",
                "success": "success", "danger": "danger",
                "warning": "warning",
                "sidebar_hover": "sidebar_button_hover",
                "sidebar_active": "sidebar_button_active",
                "text_on_dark": "sidebar_button_text",
                "success_light": "success_light",
                "danger_light": "danger_light",
                "warning_light": "warning_light",
            }
            for target_key, source_key in mapping.items():
                value = colors.get(source_key)
                if value:
                    COLORS[target_key] = value
            sidebar = colors.get("sidebar_bg")
            if sidebar:
                COLORS["editor_sidebar_color"] = sidebar
                COLORS["sidebar_bg"] = sidebar
        except Exception:
            pass

        parent = self.parent()
        try:
            if parent is not None and hasattr(parent, "_apply_sidebar_style"):
                parent._apply_sidebar_style()
            if parent is not None and hasattr(
                    parent, "_apply_sidebar_widget_styles"):
                parent._apply_sidebar_widget_styles()
            if parent is not None and hasattr(
                    parent, "_reapply_map_link_styles"):
                parent._reapply_map_link_styles()
            from ui.themes.core import theme_bridge
            theme_bridge.set_preview_data(self.current_data)
            import ui.cmd_theme as ct
            ct.replay_local_styles(force=True)
        except Exception:
            pass

    # ──────────────────── الإغلاق ────────────────────

    def closeEvent(self, event):
        try:
            from ui.themes.core import theme_bridge
            theme_bridge.clear_preview_data()
        except Exception:
            pass
        try:
            from ui import theme_manager as runtime
            runtime.apply(QApplication.instance(), runtime.current())
        except Exception:
            try:
                apply_theme_manager(
                    QApplication.instance(), current_theme_id())
            except Exception:
                pass
        try:
            from ui.main_window_utils import COLORS
            COLORS.pop("editor_sidebar_color", None)
            parent = self.parent()
            if parent is not None and hasattr(parent, "_apply_sidebar_style"):
                parent._apply_sidebar_style()
        except Exception:
            pass
        super().closeEvent(event)