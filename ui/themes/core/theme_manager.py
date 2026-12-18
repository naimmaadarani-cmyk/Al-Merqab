# ui/themes/core/theme_manager.py
from PyQt5.QtWidgets import QApplication
from .theme_loader import load_theme, get_available_themes
from .theme_compiler import compile_qss

_CURRENT_THEME_ID = "light"
_CURRENT_THEME_DATA = {}

def apply(theme_id: str, app: QApplication = None) -> bool:
    global _CURRENT_THEME_ID, _CURRENT_THEME_DATA
    data = load_theme(theme_id)
    if not data:
        print(f"[theme_manager] ❌ الثيم {theme_id} غير موجود.")
        return False
        
    _CURRENT_THEME_ID = theme_id
    _CURRENT_THEME_DATA = data
    
    if app is None:
        app = QApplication.instance()
        
    if app:
        app.setStyleSheet(compile_qss(data))
        print(f"[theme_manager] ✅ تم تطبيق ثيم: {data.get('name')}")
    return True

def current() -> str:
    return _CURRENT_THEME_ID


def set_current(theme_id: str):
    """مزامنة معرف الثيم مع المدير التشغيلي للتطبيق."""
    global _CURRENT_THEME_ID
    _CURRENT_THEME_ID = theme_id

def current_data() -> dict:
    return _CURRENT_THEME_DATA

def toggle(app: QApplication = None):
    """يبدل الثيم إلى الثيم التالي في القائمة"""
    themes = [t["id"] for t in get_available_themes()]
    if not themes:
        return
        
    try:
        idx = themes.index(_CURRENT_THEME_ID)
    except ValueError:
        idx = 0
        
    next_idx = (idx + 1) % len(themes)
    apply(themes[next_idx], app)