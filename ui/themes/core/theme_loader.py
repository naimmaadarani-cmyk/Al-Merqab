# ui/themes/core/theme_loader.py
import json
from pathlib import Path

from .theme_schema import get_default_theme

THEMES_DIR = Path(__file__).resolve().parent.parent
BUILT_IN_DIR = THEMES_DIR / "built_in"
CUSTOM_DIR = THEMES_DIR / "custom"


def _complete(data: dict) -> dict:
    """استكمال أي مفاتيح مفقودة بالقيم الافتراضية من المخطط."""
    defaults = get_default_theme()
    if not data:
        return defaults
    result = dict(defaults)
    for section, values in data.items():
        if isinstance(values, dict) and isinstance(result.get(section), dict):
            merged = dict(result[section])
            merged.update(values)
            result[section] = merged
        else:
            result[section] = values
    return result


def _runtime_themes():
    """الثيمات الثلاثة المستخدمة فعليًا في التطبيق (تُعرَض دائمًا)."""
    try:
        from ui.main_window_utils import COLORS
    except Exception:
        COLORS = {}

    light = {
        "window_bg": COLORS.get("bg", "#F4F6F9"),
        "sidebar_bg": COLORS.get("sidebar_green", "#047857"),
        "card_bg": COLORS.get("card", "#FFFFFF"),
        "input_bg": "#FFFFFF",
        "text_primary": COLORS.get("text", "#1E2A3A"),
        "text_secondary": COLORS.get("text_muted", "#64748B"),
        "accent": COLORS.get("primary", "#2563EB"),
        "success": COLORS.get("success", "#10B981"),
        "danger": COLORS.get("danger", "#EF4444"),
        "warning": COLORS.get("warning", "#F59E0B"),
        "border": COLORS.get("border", "#E2E8F0"),
        "accent_hover": COLORS.get("primary_hover", "#3B82F6"),
        "accent_pressed": COLORS.get("primary_pressed", "#1D4ED8"),
        "accent_light": COLORS.get("primary_light", "#DBEAFE"),
        "success_light": COLORS.get("success_light", "#D1FAE5"),
        "danger_light": "#FEE2E2",
        "warning_light": COLORS.get("warning_light", "#FEF3C7"),
        "sidebar_active": COLORS.get("sidebar_active", "#059669"),
        "sidebar_text": COLORS.get("text_on_dark", "#ECF0F1"),
    }

    dark = {
        "window_bg": "#000000", "sidebar_bg": "#022C22",
        "card_bg": "#0A0A0A", "input_bg": "#000000",
        "text_primary": "#E2E8F0", "text_secondary": "#94A3B8",
        "accent": "#10B981", "success": "#10B981",
        "danger": "#E06C6C", "warning": "#F4BF4F",
        "border": "#3F3F3F", "accent_hover": "#064E3B",
        "accent_pressed": "#22C55E", "accent_light": "#022C22",
        "success_light": "#064E3B", "danger_light": "#7F1D1D",
        "warning_light": "#3F3F3F", "sidebar_active": "#064E3B",
        "sidebar_text": "#E2E8F0", "titlebar_bg": "#000000",
        "alternating_row": "#0A0A0A", "tooltip_bg": "#0A0A0A",
        "scroll_handle": "#3F3F3F",
    }

    # الثيم الثالث في النظام الحالي هو «corporate» ويُقرأ من ملف JSON،
    # لذلك يُترك للقائمة العامة ولا يُضاف هنا كثيم تشغيلي مزدوج.
    return {
        "light": {"theme_id": "light", "name": "فاتح", "type": "built_in", "colors": _complete(light)},
        "dark": {"theme_id": "dark", "name": "داكن", "type": "built_in", "colors": _complete(dark)},
    }


def load_theme(theme_id: str) -> dict:
    """يقرأ ملف الثيم من built_in أو custom، أو يعيد الثيم التشغيلي."""
    for folder in (BUILT_IN_DIR, CUSTOM_DIR):
        file_path = folder / f"{theme_id}.json"
        if file_path.exists():
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    return _complete(json.load(f))
            except Exception as e:
                print(f"[theme_loader] خطأ في قراءة {theme_id}: {e}")
    return _runtime_themes().get(theme_id)


def get_available_themes() -> list:
    """يعيد قائمة بكل الثيمات المتاحة (التشغيلية + ملفات JSON)."""
    themes, seen = [], set()
    for theme_id, data in _runtime_themes().items():
        themes.append({"id": theme_id, "name": data["name"]})
        seen.add(theme_id)

    for folder in (BUILT_IN_DIR, CUSTOM_DIR):
        if not folder.exists():
            continue
        for file_path in folder.glob("*.json"):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                theme_id = data.get("theme_id")
                if theme_id and theme_id not in seen:
                    themes.append({
                        "id": theme_id,
                        "name": data.get("name", theme_id)
                    })
                    seen.add(theme_id)
            except Exception:
                pass
    return themes
