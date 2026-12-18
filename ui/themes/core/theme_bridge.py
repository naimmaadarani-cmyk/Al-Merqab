# -*- coding: utf-8 -*-
"""
theme_bridge.py — جسر الألوان المشتركة بين الثيمات وكل الصفحات.
------------------------------------------------------------
كل الصفحات (بما فيها وضع Excel، الرسوم، الإحصاءات، تعديل المجموعة)
تكتب أنماطها المحلية عبر setStyleSheet ويُسجَّل ذلك في cmd_theme.
هذه الطبقة تُترجم الألوان الافتراضية المسجَّلة إلى ألوان الثيم
المخصص/المعاينة قبل إعادة التطبيق، فتظهر التغييرات فورًا في كل
صفحة دون لمس ملفات الصفحات نفسها.
"""

import re

from .theme_schema import get_default_theme

_preview_data = None

_HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}\b")
_WORD_RE = re.compile(r"\b(white|black)\b", re.IGNORECASE)
_RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)
_DECL_RE = re.compile(r"([A-Za-z][\w-]*)\s*:\s*([^;]+)")


def set_preview_data(theme_data):
    """بيانات ثيم مؤقتة أثناء المعاينة الحية في المحرر."""
    global _preview_data
    _preview_data = theme_data


def clear_preview_data():
    global _preview_data
    _preview_data = None


_DARK_BRIDGE_DATA = {
    "colors": {
        "window_bg": "#000000", "sidebar_bg": "#065F46",
        "card_bg": "#0A0A0A", "input_bg": "#000000",
        "text_primary": "#E2E8F0", "text_secondary": "#94A3B8",
        "text_muted": "#94A3B8", "text_link": "#6AB7C3",
        "text_on_accent": "#FFFFFF", "text_on_sidebar": "#ECF0F1",
        "accent": "#10B981", "accent_hover": "#34D399",
        "accent_pressed": "#059669", "accent_light": "#022C22",
        "success": "#065F46", "success_light": "#064E3B",
        "danger": "#E06C6C", "danger_light": "#7F1D1D",
        "warning": "#22C55E", "warning_light": "#3F3F3F",
        "border": "#3F3F3F", "border_light": "#1F1F1F",
        "alternating_row": "#0A0A0A", "tooltip_bg": "#0A0A0A",
        "sidebar_active": "#10B981", "hover_bg": "#1C1C1C",
    }
}


def resolve():
    """بيانات الثيم الفعّالة (معاينة أو ثيم مخصص محفوظ)."""
    if _preview_data:
        return _preview_data
    try:
        from ui import theme_manager
        theme_id = theme_manager.current()
    except Exception:
        return None
    if theme_id == "light":
        return None
    if theme_id == "dark":
        return _DARK_BRIDGE_DATA
    try:
        from .theme_loader import load_theme
        return load_theme(theme_id) or None
    except Exception:
        return None


def active():
    return resolve() is not None


def _maps():
    """خرائط الترجمة: من ألوان الواجهة الافتراضية إلى ألوان الثيم."""
    data = resolve() or {}
    try:
        from ui import theme_manager
        theme_id = theme_manager.current()
    except Exception:
        theme_id = ""
    c = dict(get_default_theme().get("colors", {}))
    c.update(data.get("colors", {}))

    general = {
        "#F4F6F9": c["window_bg"], "#F8FAFC": c["window_bg"],
        "#EFF6FF": c["accent_light"], "#F1F5F9": c["window_bg"],
        "#FFFFFF": c["text_primary"], "white": c["text_primary"],
        "#1E2A3A": c["text_primary"], "#1E293B": c["text_primary"],
        "#0F172A": c["text_primary"], "#64748B": c["text_secondary"],
        "#94A3B8": c["text_secondary"], "#9CA3AF": c["text_secondary"],
        "#D1D5DB": c["text_secondary"], "#334155": c["text_secondary"],
        "#475569": c["text_secondary"], "#CBD5E1": c["border"],
        "#E2E8F0": c["border"],
        # ألوان الواجهة المستخدمة كنص → درجة فاتحة مقروءة على الأسطح الداكنة
        "#2563EB": c["text_link"], "#3B82F6": c["text_link"],
        "#1D4ED8": c["text_link"], "#1E40AF": c["text_link"],
        "#DBEAFE": c["accent_light"],
        "#10B981": c["success"], "#34D399": c["success"],
        "#059669": c["success"], "#0284C7": c["text_link"],
        "#D1FAE5": c["accent_light"],
        "#EF4444": c["danger"], "#F87171": c["danger"],
        "#DC2626": c["danger"], "#FEE2E2": c["danger_light"],
        "#F59E0B": c["warning"], "#FBBF24": c["warning"],
        "#D97706": c["warning"], "#FEF3C7": c["warning_light"],
        "#8B5CF6": c["text_link"], "#A78BFA": c["text_link"],
        "#047857": c["text_link"], "#065F46": c["text_link"],
    }
    background = dict(general)
    background.update({
        "#FFFFFF": c["card_bg"], "white": c["card_bg"],
        "#F4F6F9": c["window_bg"], "#F8FAFC": c["alternating_row"],
        "#1E2A3A": c["card_bg"], "#1E293B": c["card_bg"],
        "#0F172A": c["window_bg"], "#334155": c["border"],
        "#D1D5DB": c["border"], "#DBEAFE": c["accent_light"],
        "#D1FAE5": c["success_light"], "#FEE2E2": c["danger_light"],
        "#FEF2F2": c["danger_light"], "#FCE7F3": c["warning_light"],
        "#E0EBFF": c["accent_light"], "#F9FAFB": c["window_bg"],
        "#FEF3C7": c["warning_light"],
        "#2563EB": c["accent"], "#3B82F6": c["accent_hover"],
        "#1D4ED8": c["accent_pressed"], "#1E40AF": c["accent_pressed"],
        "#0284C7": c["success"], "#047857": c["sidebar_bg"],
        "#065F46": c["sidebar_bg"],
    })
    border = dict(general)
    border.update({
        "#E2E8F0": c["border"], "#CBD5E1": c["border"],
        "#FFFFFF": c["border"], "white": c["border"],
        "#DBEAFE": c["accent"], "#A7F3D0": c["success"],
    })

    # في الثيم الداكن: أي لون نص داكن يُترجم إلى نص فاتح.
    # تُطبَّق بعد نسخ خرائط الخلفية/الحدود حتى تبقى تلك الأسطح داكنة.
    try:
        from ui import theme_manager
        is_dark = theme_manager.current() == "dark"
    except Exception:
        is_dark = False
    if theme_id == "corporate":
        # في الثيم الأزرق، لون نص العناصر الخفيف يجب أن يبقى فاتحًا
        general["#94A3B8"] = c["text_primary"]
        general["#64748B"] = c["text_primary"]
        general["#0B1930"] = c["text_primary"]

    if is_dark:
        for dark_hex in (
            "#000000", "#050505", "#0A0A0A", "#0B0B0B", "#101010",
            "#141414", "#181818", "#1C1C1C", "#1E1E1E", "#0F172A",
            "#1E293B", "#1E2A3A", "#334155", "#3F3F3F", "#475569",
            "#065F46", "#047857", "#022C22", "#064E3B", "#14352A",
            "#E2E8F0", "#D6D6D6", "#ECF0F1", "#D1D5DB", "#94A3B8",
            "#10B981", "#34D399", "#22C55E", "#4ADE80", "#059669",
        ):
            general[dark_hex] = c["text_primary"]

    on_bright = dict(general)
    # نص داكن على الخلفيات الزرقاء الفاتحة (تباين أفضل)
    on_bright.update({
        "#FFFFFF": c["window_bg"], "white": c["window_bg"],
        "#F9F9F9": c["window_bg"], "#F8F8F8": c["window_bg"],
        "#EAF2FF": c["window_bg"], "#93C5FD": c["window_bg"],
    })
    return general, background, border, on_bright


def _sub(text, mapping):
    def hx(m):
        return mapping.get(m.group(0).upper(), m.group(0))
    text = _HEX_RE.sub(hx, text)
    def wd(m):
        return mapping.get(m.group(0).lower(), m.group(0))
    return _WORD_RE.sub(wd, text)


def _brightness(hex_color):
    try:
        h = str(hex_color).lstrip("#")
        if len(h) != 6:
            return 0.5
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    except Exception:
        return 0.5


def _pick_text_map(segment, on_bright, background_map):
    """نص داكن فقط إذا كانت خلفية القاعدة فاتحة فعلًا."""
    for pm in _DECL_RE.finditer(segment):
        if "background" in pm.group(1).lower():
            found = _HEX_RE.findall(pm.group(2))
            if found:
                bg = background_map.get(found[0].upper(), found[0])
                return on_bright if _brightness(bg) > 0.62 else None
    return None


def remap_style(qss):
    """ترجمة نص QSS محلي إلى ألوان الثيم الفعّال."""
    if not qss or not active():
        return qss
    general, background, border, on_bright = _maps()
    theme_colors = dict(get_default_theme().get("colors", {}))
    theme_colors.update((resolve() or {}).get("colors", {}))

    def decl(match):
        prop, val = match.group(1), match.group(2)
        p = prop.lower()
        if "background" in p or "fill" in p:
            mapping = background
            mapped = _sub(val, mapping)

            def light_bg(match):
                hexv = match.group(0).upper()
                if hexv in mapping:
                    return hexv
                try:
                    r, g, b = (int(hexv[1:3], 16), int(hexv[3:5], 16),
                               int(hexv[5:7], 16))
                    if (0.299 * r + 0.587 * g + 0.114 * b) / 255.0 > 0.80:
                        return theme_colors["card_bg"]
                except Exception:
                    pass
                return hexv

            return prop + ":" + _HEX_RE.sub(light_bg, mapped)
        elif "border" in p or "outline" in p:
            mapping = border
        elif "color" in p:
            mapping = state["text_map"] or general
        else:
            mapping = general
        return prop + ":" + _sub(val, mapping)

    state = {"text_map": None}
    out, pos = [], 0
    for m in _RULE_RE.finditer(str(qss)):
        if m.start() > pos:
            seg = str(qss)[pos:m.start()]
            if seg.strip():
                state["text_map"] = _pick_text_map(seg, on_bright, background)
                out.append(_DECL_RE.sub(decl, seg))
        seg = m.group(2)
        state["text_map"] = _pick_text_map(seg, on_bright, background)
        out.append(m.group(1) + "{" + _DECL_RE.sub(decl, seg) + "}")
        pos = m.end()
    if pos < len(str(qss)):
        seg = str(qss)[pos:]
        if seg.strip():
            state["text_map"] = _pick_text_map(seg, on_bright, background)
            out.append(_DECL_RE.sub(decl, seg))
    return "".join(out)


__all__ = [
    "active", "resolve", "set_preview_data", "clear_preview_data",
    "remap_style",
]
