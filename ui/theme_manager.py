# -*- coding: utf-8 -*-
import json
from pathlib import Path
from PyQt5.QtCore import QObject, QEvent
from PyQt5.QtWidgets import QWidget, QApplication

from .cmd_theme import (
    CMD_DARK_QSS, replay_local_styles, clear_local_styles, reset_replay_state,
)

try:
    from .legacy_light_theme import LEGACY_LIGHT_QSS
except ImportError:
    LEGACY_LIGHT_QSS = ""

from .themes.core.theme_manager import apply as apply_json_engine


def _theme_exists(theme_id: str) -> bool:
    """هل يوجد ثيم مخصص بهذا المعرف في ملفات JSON؟"""
    try:
        from .themes.core.theme_loader import load_theme
        return load_theme(theme_id) is not None
    except Exception:
        return False


PREF_PATH = Path(__file__).resolve().parent.parent / "theme_pref.json"

_current = "light"
_event_filter = None

class _WindowShowFilter(QObject):
    def eventFilter(self, obj, event):
        if (event.type() == QEvent.Show
                and isinstance(obj, QWidget)
                and obj.isWindow()):
            replay_local_styles(obj)
        return False

def load_preference():
    try:
        if PREF_PATH.exists():
            data = json.loads(PREF_PATH.read_text(encoding="utf-8"))
            tid = data.get("theme")
            if tid in ("dark", "light", "corporate") or _theme_exists(tid):
                return tid
    except Exception:
        pass
    return "light"

def current():
    return _current

def apply(app, name=None):
    global _current, _event_filter
    if name not in ("dark", "light", "corporate") and not _theme_exists(name):
        name = _current
    
    _current = name

    if _event_filter is None:
        _event_filter = _WindowShowFilter(app)
        app.installEventFilter(_event_filter)

    # 1. تطبيق الأنماط
    if name == "dark":
        clear_local_styles()
        app.setStyleSheet(CMD_DARK_QSS)
    elif name == "light":
        reset_replay_state()
        if LEGACY_LIGHT_QSS:
            app.setStyleSheet(LEGACY_LIGHT_QSS)
        else:
            app.setStyleSheet("""
                QWidget { background-color: #F4F6F9; color: #1E2A3A; }
                QMainWindow, QDialog, QStackedWidget { background-color: #F4F6F9; }
                QFrame#SidebarPanel { background-color: #047857; }
                QFrame#Card { background-color: #FFFFFF; border: 1px solid #E2E8F0; }
                QLineEdit, QComboBox, QTextEdit { background-color: #FFFFFF; border: 1px solid #E2E8F0; color: #1E2A3A; }
                QTableWidget { background-color: #FFFFFF; alternate-background-color: #F4F6F9; color: #1E2A3A; }
                QHeaderView::section { background-color: #047857; color: white; }
            """)
        replay_local_styles()
    elif name in ("corporate",) or _theme_exists(name):
        clear_local_styles()
        apply_json_engine(name, app)
        replay_local_styles()

    # 2. تحديث قاموس COLORS
    try:
        from ui.main_window_utils import COLORS
        # أي تبديل ثيم يُلغي لون القائمة المخصص القادم من محرر الثيمات
        COLORS.pop("editor_sidebar_color", None)
        COLORS.pop("sidebar_bg", None)

        if name not in ("light", "dark", "corporate"):
            try:
                from .themes.core.theme_loader import load_theme
                cc = (load_theme(name) or {}).get("colors", {})
                COLORS.update({
                    "bg": cc.get("window_bg", COLORS["bg"]),
                    "card": cc.get("card_bg", COLORS["card"]),
                    "border": cc.get("border", COLORS["border"]),
                    "text": cc.get("text_primary", COLORS["text"]),
                    "text_muted": cc.get("text_secondary", COLORS["text_muted"]),
                    "primary": cc.get("accent", COLORS["primary"]),
                    "primary_hover": cc.get("accent_hover", COLORS["primary_hover"]),
                    "primary_pressed": cc.get("accent_pressed", COLORS["primary_pressed"]),
                    "success": cc.get("success", COLORS["success"]),
                    "danger": cc.get("danger", COLORS["danger"]),
                    "warning": cc.get("warning", COLORS["warning"]),
                    "sidebar_bg": cc.get("sidebar_bg", COLORS.get("sidebar_green")),
                    "sidebar_hover": cc.get("sidebar_button_hover", COLORS["sidebar_hover"]),
                    "sidebar_active": cc.get("sidebar_button_active", COLORS["sidebar_active"]),
                    "text_on_dark": cc.get("sidebar_button_text", COLORS["text_on_dark"]),
                })
            except Exception:
                pass
        elif name == "corporate":
            # الأزرق المؤسسي — كل اللونات تميل للأزرق
            COLORS.update({
                "bg": "#0B1930", "card": "#152B4A", "border": "#2A4A73",
                "text": "#EAF2FF", "text_muted": "#A9C6E6",
                "text_light": "#9FC0E0",
                "primary": "#2563EB", "primary_hover": "#1D4ED8",
                "primary_pressed": "#1E40AF",
                "primary_light": "rgba(59, 130, 246, 0.15)",
                "sidebar": "#122F57", "sidebar_hover": "#1E40AF",
                "sidebar_active": "#2563EB", "sidebar_green": "#122F57",
                "danger": "#F87171", "success": "#0284C7",
                "warning": "#38BDF8",
                "purple": "#6366F1", "pink": "#38BDF8",
                "star": "#93C5FD", "star_light": "rgba(147, 197, 253, 0.2)",
                "card_border": "#3B82F6"
            })
            
        elif name == "dark":
            COLORS.update({
                "bg": "#000000", "card": "#0A0A0A", "border": "#064E3B",
                "text": "#E2E8F0", "text_muted": "#94A3B8", "text_light": "#64748B",
                "primary": "#10B981", "primary_hover": "#34D399", "primary_pressed": "#059669",
                "primary_light": "rgba(16, 185, 129, 0.15)",
                "sidebar": "#022C22", "sidebar_hover": "#064E3B", "sidebar_active": "#10B981",
                "sidebar_green": "#022C22",
                "danger": "#F87171", "success": "#10B981", "warning": "#F59E0B",
                "purple": "#A78BFA", "pink": "#F472B6",
                "star": "#F59E0B", "star_light": "rgba(245, 158, 11, 0.2)",
                "card_border": "#10B981"  # 🆕
            })
            
        else: # light
            COLORS.update({
                "bg": "#F4F6F9", "card": "#FFFFFF", "border": "#E2E8F0",
                "text": "#1E2A3A", "text_muted": "#64748B", "text_light": "#94A3B8",
                "primary": "#2563EB", "primary_hover": "#3B82F6", "primary_pressed": "#1D4ED8",
                "primary_light": "#DBEAFE",
                "sidebar": "#047857", "sidebar_hover": "#065F46", "sidebar_active": "#10B981",
                "sidebar_green": "#065F46",
                "danger": "#EF4444", "success": "#10B981", "warning": "#F59E0B",
                "purple": "#8B5CF6", "pink": "#EC4899",
                "star": "#F59E0B", "star_light": "#FEF3C7",
                "card_border": "#047857"  # 🆕 (اللون الأخضر)
            })
            
    except Exception as e:
        print(f"[theme_manager] خطأ في تحديث COLORS: {e}")

    # أزرار نوافذ الرسائل (Yes/No...) ترث القاعدة العامة QPushButton
    # التي تجعل النص أبيض، فتصبح غير مقروءة على خلفية فاتحة.
    # نضيف قاعدة خاصة بها في كل الثيمات، ونزيل النسخة القديمة عند كل تبديل.
    try:
        marker = "/* Al-Merqab messagebox buttons */"
        base_qss = app.styleSheet() or ""
        if marker in base_qss:
            base_qss = base_qss.split(marker, 1)[0]
        app.setStyleSheet(base_qss + marker + f"""
QMessageBox QPushButton, QDialogButtonBox QPushButton {{
    background-color: {COLORS.get('card', '#FFFFFF')};
    color: {COLORS.get('text', '#1E2A3A')};
    border: 1px solid {COLORS.get('border', '#E2E8F0')};
    border-radius: 6px;
    padding: 5px 16px;
    font-weight: bold;
}}
QMessageBox QPushButton:hover, QDialogButtonBox QPushButton:hover {{
    background-color: {COLORS.get('primary_light', COLORS.get('card', '#FFFFFF'))};
}}
""")
    except Exception as e:
        print(f"[theme_manager] messagebox buttons: {e}")

    try:
        PREF_PATH.write_text(json.dumps({"theme": name}), encoding="utf-8")
    except Exception:
        pass
        
    return _current

_THEME_ORDER = ("light", "dark", "corporate")

def toggle(app):
    idx = _THEME_ORDER.index(_current) if _current in _THEME_ORDER else 0
    return apply(app, _THEME_ORDER[(idx + 1) % len(_THEME_ORDER)])

__all__ = ["apply", "toggle", "current", "load_preference"]