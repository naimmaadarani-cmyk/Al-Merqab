# -*- coding: utf-8 -*-
"""
============================================================
  cmd_theme.py — محرك الأنماط المحلية والثيم الداكن
============================================================
"""
import weakref
import re

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QWidget, QLineEdit, QTextEdit, QPlainTextEdit, QComboBox,
    QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit,
    QTableWidget, QHeaderView,
)


_INPUT_WIDGETS = (
    QLineEdit, QTextEdit, QPlainTextEdit, QComboBox,
    QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit,
)


def _green_input_style(widget, qss):
    """حدود خضراء موحّدة لكل حقول الإدخال (كصفحة إعدادات السحابة)."""
    if not qss or not isinstance(widget, _INPUT_WIDGETS):
        return qss

    def fix_rule(match):
        selector, declarations = match.group(1), match.group(2)
        color = "#065F46" if ":focus" in selector else "#064E3B"

        def fix_decl(decl):
            prop = decl.group(1).lower()
            is_border = (
                prop == "border"
                or bool(re.match(
                    r"border(?:-(?:top|bottom|left|right))?"
                    r"(?:-(?:color|width|style))?$", prop))
            )
            if is_border:
                return decl.group(1) + ":1px solid " + color
            if prop == "selection-background-color":
                return decl.group(1) + ":#065F46"
            return decl.group(0)

        return selector + "{" + re.sub(
            r"([-\w]+)\s*:\s*([^;{}]+)", fix_decl, declarations) + "}"

    return re.sub(r"([^{}]+)\{([^{}]*)\}", fix_rule, str(qss))

CMD_DARK_QSS = r"""
/* ─── الأساس ─── */
* { font-family: "Segoe UI"; font-size: 18px; color: #E2E8F0; selection-background-color: #15803D; selection-color: #FFFFFF; }
QWidget { background-color: #000000; color: #E2E8F0; border: 0px; }
QMainWindow, QDialog, QStackedWidget, QScrollArea, QTabWidget, QTabWidget::pane { background-color: #000000; border: 0px; }
QFrame { background-color: #0A0A0A; border: none; border-radius: 6px; }

/* ─── القائمة الجانبية ─── */
QFrame#SidebarPanel { background-color: #022C22; border: none; border-right: 1px solid #064E3B; border-radius: 0px; }
QScrollArea#SidebarScroll, QWidget#SidebarContent { background-color: #022C22; border: none; }
QScrollArea#SidebarScroll QScrollBar:vertical { background: #022C22; width: 6px; border-radius: 3px; margin: 0; }
QScrollArea#SidebarScroll QScrollBar::handle:vertical { background: rgba(16, 185, 129, 0.4); border-radius: 3px; min-height: 30px; }
QScrollArea#SidebarScroll QScrollBar::handle:vertical:hover { background: rgba(16, 185, 129, 0.8); }
QScrollArea#SidebarScroll QScrollBar::add-line:vertical, QScrollArea#SidebarScroll QScrollBar::sub-line:vertical { height: 0; background: none; }
QScrollArea#SidebarScroll QScrollBar::add-page:vertical, QScrollArea#SidebarScroll QScrollBar::sub-page:vertical { background: none; }
QFrame#Divider, QFrame#TopShine { background-color: #064E3B; border: none; border-radius: 0px; }

/* ─── النصوص ─── */
QLabel { background: transparent; color: #E2E8F0; border: none; text-align: right; }
QLabel#PageTitle { color: #10B981; font-size: 21px; font-weight: bold; border-bottom: 1px solid #064E3B; padding-bottom: 3px; text-align: right; }
QLabel#SidebarTitle { color: #10B981; font-size: 15px; font-weight: bold; text-align: right; }
QLabel#SidebarStat { color: #34D399; font-weight: bold; text-align: right; background: transparent; border: none; }
QGroupBox::title { color: #10B981; font-weight: bold; subcontrol-origin: margin; subcontrol-position: top right; }

/* ─── الأزرار ─── */
QPushButton { background-color: #0A0A0A; color: #E2E8F0; border: 1px solid #064E3B; border-radius: 6px; padding: 7px 16px; min-height: 34px; font-weight: 600; text-align: right; }
QPushButton:hover { background-color: #064E3B; color: #10B981; border-color: #10B981; }
QPushButton:pressed { background-color: #10B981; color: #000000; }
QPushButton:checked { background-color: #022C22; color: #10B981; border: 1px solid #10B981; }
QPushButton:checked:hover { background-color: #064E3B; color: #34D399; }
QPushButton:disabled { background-color: #000000; color: #475569; border-color: #1E293B; }

/* ─── أزرار القائمة الجانبية ─── */
QPushButton#SidebarButton { background-color: transparent; color: #94A3B8; border: 1px solid transparent; border-radius: 6px; padding: 7px 14px; text-align: right; }
QPushButton#SidebarButton:hover { background-color: #064E3B; color: #10B981; border-color: #064E3B; }
QPushButton#SidebarButton:checked { background-color: #022C22; color: #10B981; border-color: #10B981; }
QPushButton#SidebarButton:checked:hover { background-color: #064E3B; color: #34D399; }

QPushButton#SidebarSection { background-color: transparent; color: #10B981; border: 1px solid transparent; border-radius: 6px; padding: 7px 14px; font-size: 17px; font-weight: bold; text-align: right; }
QPushButton#SidebarSection:hover { background-color: #064E3B; border-color: #064E3B; color: #34D399; }

/* ─── الوضع المطوي ─── */
QPushButton#SidebarButton[collapsed="true"], QPushButton#SidebarSection[collapsed="true"], QPushButton#ExitButton[collapsed="true"] { background-color: transparent; color: #94A3B8; border: none; border-radius: 10px; padding: 0; min-width: 52px; min-height: 50px; font-size: 28px; font-weight: bold; text-align: center; }
QPushButton#SidebarButton[collapsed="true"]:hover, QPushButton#SidebarSection[collapsed="true"]:hover { background-color: transparent; color: #10B981; }
QPushButton#SidebarButton[collapsed="true"]:checked { background-color: transparent; color: #10B981; }

/* ─── زر الخروج ─── */
QPushButton#ExitButton { color: #F87171; }
QPushButton#ExitButton[collapsed="true"] { background-color: transparent; color: #F87171; border-color: transparent; }
QPushButton#ExitButton:hover { background-color: #7F1D1D; border-color: #F87171; color: #FFFFFF; }

/* ─── شريط العنوان ─── */
QFrame#TitleBar { background-color: #000000; border: none; border-radius: 0px; }
QPushButton#WindowCtrl, QPushButton#WindowClose { background-color: transparent; color: #94A3B8; border: 1px solid transparent; border-radius: 5px; padding: 0; min-width: 44px; min-height: 38px; font-size: 20px; font-weight: bold; text-align: center; }
QPushButton#WindowCtrl:hover { background-color: #064E3B; border-color: #10B981; color: #10B981; }
QPushButton#WindowClose { color: #F87171; }
QPushButton#WindowClose:hover { background-color: #7F1D1D; border-color: #F87171; color: #FFFFFF; }
QPushButton#ThemeToggle { background-color: #022C22; color: #10B981; border: none; border-radius: 8px; padding: 2px 10px; font-size: 16px; font-weight: bold; }
QPushButton#ThemeToggle:hover { background-color: #064E3B; color: #34D399; }

/* ─── حقول الإدخال ─── */
QLineEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit { background-color: #050505; color: #10B981; border: 1px solid #064E3B; border-radius: 6px; padding: 6px 12px; selection-background-color: #15803D; selection-color: #FFFFFF; text-align: right; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus { border: 1px solid #10B981; }
QComboBox QAbstractItemView { background-color: #050505; color: #E2E8F0; border: 1px solid #064E3B; selection-background-color: #15803D; selection-color: #FFFFFF; padding: 2px; }
QComboBox::drop-down { border: 1px solid #064E3B; width: 18px; }

/* ─── الجداول ─── */
QTableWidget, QTableView, QTreeWidget, QTreeView, QListWidget, QListView { background-color: #050505; alternate-background-color: #0A0A0A; color: #E2E8F0; gridline-color: #064E3B; border: 1px solid #064E3B; border-radius: 4px; selection-background-color: #15803D; selection-color: #FFFFFF; }
QTableWidget::item, QTreeWidget::item, QListWidget::item { padding: 5px 8px; border-bottom: 1px solid #064E3B; }
QTableWidget::item:selected, QTreeWidget::item:selected, QListWidget::item:selected { background-color: #15803D; color: #FFFFFF; }
QHeaderView { background-color: #050505; }
QHeaderView::section { background-color: #0A0A0A; color: #10B981; border: 1px solid #064E3B; border-radius: 0px; padding: 6px 10px; font-weight: bold; }
QHeaderView::section:hover { color: #34D399; background-color: #022C22; }

/* ─── التمرير والقوائم ─── */
QScrollBar:vertical { background: #000000; width: 12px; margin: 0px; border: 1px solid #064E3B; }
QScrollBar::handle:vertical { background: #064E3B; border-radius: 6px; min-height: 20px; }
QScrollBar::handle:vertical:hover { background: #10B981; }
QScrollBar:horizontal { background: #000000; height: 12px; margin: 0px; border: 1px solid #064E3B; }
QScrollBar::handle:horizontal { background: #064E3B; border-radius: 6px; min-width: 20px; }
QScrollBar::handle:horizontal:hover { background: #10B981; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: #000000; }
QMenu { background-color: #0A0A0A; color: #E2E8F0; border: 1px solid #064E3B; border-radius: 6px; padding: 2px; }
QMenu::item { padding: 6px 22px; }
QMenu::item:selected { background-color: #15803D; color: #FFFFFF; }
QMenu::separator { height: 1px; background: #064E3B; }

/* ─── نوافذ ورسائل ─── */
QMessageBox { background-color: #0A0A0A; color: #E2E8F0; }
QMessageBox QLabel { color: #E2E8F0; background: transparent; }
QSplitter::handle { background: #064E3B; }
QStatusBar { background: #000000; color: #10B981; }
"""

_INSTALLED = False
_RTL_TIMER = None
_ORIGINAL_SET_STYLE_SHEET = None
_ORIGINAL_SET_GRAPHICS_EFFECT = None
_STYLE_REGISTRY = []

# تم إزالة الألوان الخضراء من هذه القائمة حتى لا تُحذف في الثيم الفاتح
_DARK_MARKERS = (
    "#0A0A0A", "#0B0B0B", "#101010", "#141414", "#181818", "#1C1C1C",
    "#262626", "#3F3F3F", "#050505", "#14352A", "#1A2A22", 
    "#E06C6C", "#6E2B2B", "#022C22", "#064E3B", "#F87171", "#7F1D1D"
)
_APPLIED_STYLES = set()

def _is_corporate():
    try:
        from ui import theme_manager
        return theme_manager.current() == "corporate"
    except Exception:
        return False

def _is_dark_theme():
    try:
        from ui import theme_manager
        return theme_manager.current() == "dark"
    except Exception:
        return False


def _daccord_active():
    try:
        from ui import theme_manager
        return theme_manager.current() == "daccord"
    except Exception:
        return False

def _themed_style(style):
    if not _daccord_active():
        return style
    try:
        from ui.daccord_theme import remap_qss
        return remap_qss(style)
    except Exception:
        return style

def install(app):
    global _INSTALLED, _RTL_TIMER, _ORIGINAL_SET_STYLE_SHEET, _ORIGINAL_SET_GRAPHICS_EFFECT
    if _INSTALLED:
        return
    _INSTALLED = True

    _ORIGINAL_SET_STYLE_SHEET = QWidget.setStyleSheet
    _ORIGINAL_SET_GRAPHICS_EFFECT = QWidget.setGraphicsEffect
    try:
        app.setStyle("Fusion")
    except Exception:
        pass

    base_font = QFont("Segoe UI")
    base_font.setPixelSize(18)
    app.setFont(base_font)
    app.setLayoutDirection(Qt.RightToLeft)

    _TABLE_STATE = {}
    def _fit_tables():
        for top in app.topLevelWidgets():
            if not isinstance(top, QWidget): continue
            for tbl in top.findChildren(QTableWidget):
                if tbl.property("skip_autofit"): continue
                try:
                    cols = tbl.columnCount()
                    hdr = tbl.horizontalHeader()
                    changed = False
                    for c in range(cols):
                        if hdr.sectionResizeMode(c) == QHeaderView.Interactive:
                            hdr.setSectionResizeMode(c, QHeaderView.ResizeToContents)
                            changed = True
                    state = (tbl.rowCount(), cols)
                    if changed or _TABLE_STATE.get(id(tbl)) != state:
                        tbl.resizeColumnsToContents()
                        _TABLE_STATE[id(tbl)] = state
                except Exception:
                    pass

    def _force_rtl():
        for top in app.topLevelWidgets():
            if not isinstance(top, QWidget): continue
            if top.layoutDirection() != Qt.RightToLeft and not top.property("force_ltr"):
                top.setLayoutDirection(Qt.RightToLeft)
            for child in top.findChildren(QWidget):
                if child.layoutDirection() != Qt.RightToLeft and not child.property("force_ltr"):
                    child.setLayoutDirection(Qt.RightToLeft)
                try:
                    if isinstance(child, (QLineEdit, QTextEdit)):
                        if not (child.alignment() & Qt.AlignRight):
                            child.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    elif isinstance(child, QComboBox) and child.isEditable():
                        le = child.lineEdit()
                        if le is not None and not (le.alignment() & Qt.AlignRight):
                            le.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                except Exception:
                    pass

    _RTL_TIMER = QTimer(app)
    _RTL_TIMER.timeout.connect(_force_rtl)
    _RTL_TIMER.timeout.connect(_fit_tables)
    _RTL_TIMER.start(400)

    def _record_style(self, style):
        try:
            _STYLE_REGISTRY.append((weakref.ref(self), style))
        except Exception:
            pass

        if _daccord_active():
            try:
                _ORIGINAL_SET_STYLE_SHEET(
                    self, _green_input_style(self, _themed_style(style)))
            except Exception:
                pass
        elif _is_dark_theme() or _is_corporate():
            # الداكن والأزرق: تُترجم الأنماط المحلية لألوان الثيم
            try:
                from ui.themes.core import theme_bridge
                _ORIGINAL_SET_STYLE_SHEET(
                    self, _green_input_style(
                        self, theme_bridge.remap_style(style)))
            except Exception:
                pass
        else:
            try:
                _ORIGINAL_SET_STYLE_SHEET(self, _green_input_style(self, style))
            except Exception:
                pass
        return None

    QWidget.setStyleSheet = _record_style

    def _no_effect(self, effect):
        return None
    QWidget.setGraphicsEffect = _no_effect

def replay_local_styles(root=None, force=False):
    if _ORIGINAL_SET_STYLE_SHEET is None:
        return

    # ─── ثيم مخصص/معاينة محرر الثيمات: ترجمة كل الأنماط المحلية ───
    try:
        from ui.themes.core import theme_bridge
        if theme_bridge.active():
            for ref, style in list(_STYLE_REGISTRY):
                if not style:
                    continue
                widget = ref()
                if widget is None:
                    continue
                if root is not None and widget is not root \
                        and not root.isAncestorOf(widget):
                    continue
                try:
                    _ORIGINAL_SET_STYLE_SHEET(
                        widget, _green_input_style(
                            widget, theme_bridge.remap_style(style)))
                except Exception:
                    pass
            return
    except Exception:
        pass

    if _is_corporate():
        return

    if _daccord_active():
        for ref, style in list(_STYLE_REGISTRY):
            if not style: continue
            widget = ref()
            if widget is None: continue
            if root is not None and widget is not root and not root.isAncestorOf(widget): continue
            try:
                _ORIGINAL_SET_STYLE_SHEET(
                    widget, _green_input_style(widget, _themed_style(style)))
            except Exception:
                pass
        return

    for ref, style in list(_STYLE_REGISTRY):
        if not style or any(m in style for m in _DARK_MARKERS): continue
        widget = ref()
        if widget is None: continue
        if root is not None and widget is not root and not root.isAncestorOf(widget): continue
        key = (id(widget), style)
        if not force and key in _APPLIED_STYLES: continue
        try:
            _ORIGINAL_SET_STYLE_SHEET(
                widget, _green_input_style(widget, style))
            _APPLIED_STYLES.add(key)
        except Exception:
            pass

def reset_replay_state():
    _APPLIED_STYLES.clear()

def clear_local_styles():
    if _ORIGINAL_SET_STYLE_SHEET is None:
        return
    for ref, _style in list(_STYLE_REGISTRY):
        widget = ref()
        if widget is None: continue
        try:
            _ORIGINAL_SET_STYLE_SHEET(widget, "")
        except Exception:
            pass
    _APPLIED_STYLES.clear()