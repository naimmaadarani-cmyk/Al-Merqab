# -*- coding: utf-8 -*-
"""
============================================================
  main_window_utils.py
  ----------------------------------------------------------
  الثوابت والدوال المساعدة المستخرجة من main_window.py.
============================================================
"""

from pathlib import Path
from PyQt5.QtCore import Qt

# ============================================================
#  المسارات
# ============================================================
LOGO_PATH = Path(__file__).resolve().parent / "Logo.png"

# ============================================================
#  الخطوط
# ============================================================
FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5

def fs(size):
    """يضرب حجم الخط بـ FONT_SCALE ويقرّبه."""
    return round(size * FONT_SCALE)

# ============================================================
#  الألوان
# ============================================================
COLORS = {
    # ─── الأزرق الأساسي ───
    "primary":          "#2563EB",
    "primary_hover":    "#3B82F6",
    "primary_pressed":  "#1D4ED8",
    "primary_light":    "#DBEAFE",

    # ─── الأخضر (النجاح) ───
    "success":          "#10B981",
    "success_hover":    "#34D399",
    "success_pressed":  "#059669",
    "success_light":    "#D1FAE5",

    # ─── الأحمر (الخطر) ───
    "danger":           "#EF4444",
    "danger_hover":     "#F87171",
    "danger_pressed":   "#DC2626",

    # ─── البرتقالي (التحذير) ───
    "warning":          "#F59E0B",
    "warning_hover":    "#FBBF24",
    "warning_pressed":  "#D97706",
    "warning_light":    "#FEF3C7",

    # ─── البنفسجي والوردي ───
    "purple":           "#8B5CF6",
    "purple_hover":     "#A78BFA",
    "purple_pressed":   "#7C3AED",
    "pink":             "#EC4899",

    # ─── النجمة (المسؤولون) ───
    "star":             "#F59E0B",
    "star_light":       "#FEF3C7",

    # ─── الخلفيات ───
    "bg":               "#F4F6F9",
    "card":             "#FFFFFF",

    # ─── القائمة الجانبية ───
    "sidebar":          "#065F46",
    "sidebar_hover":    "#047857",
    "sidebar_active":   "#059669",
    "sidebar_green":    "#047857",

    # ─── النصوص والحدود ───
    "border":           "#E2E8F0",
    "text":             "#1E2A3A",
    "text_muted":       "#64748B",
    "text_light":       "#94A3B8",
    "text_on_dark":     "#ECF0F1",

    # ─── ألوان رمادية محايدة ───
    "slate_400":        "#94A3B8",
    "slate_500":        "#64748B",
    "slate_700":        "#334155",

    # ─── واتساب ───
    "whatsapp":         "#25D366",
    "whatsapp_hover":   "#128C7E",
    "whatsapp_pressed": "#075E54",

    # ═══════════════════════════════════════════════════════
    # 🆕 ألوان شجرة العائلة (تمت إضافتها لإصلاح خطأ عدم الظهور)
    # ═══════════════════════════════════════════════════════
    "header_1":         "#1E1B4B",
    "header_2":         "#4C1D95",
    
    "male":             "#3B82F6",
    "male_light":       "#DBEAFE",
    "male_border":      "#2563EB",
    
    "female":           "#EC4899",
    "female_light":     "#FCE7F3",
    "female_border":    "#DB2777",
    
    "unknown":          "#94A3B8",
    "unknown_light":    "#F1F5F9",
    "unknown_border":   "#64748B",
    
    "root_1":           "#6366F1",
    "root_2":           "#8B5CF6",
    "root_border":      "#4338CA",
    
    "star":             "#F59E0B",
    "star_bg":          "#FFFBEB",
    "star_border":      "#FBBF24",
    
    "text_white":       "#FFFFFF",
    "bg_1":             "#F8FAFC",
    "grid":             "#E2E8F0",
    
    "line_parent":      "#94A3B8",
    "line_couple":      "#6366F1",
}

# ============================================================
#  أبعاد القائمة الجانبية
# ============================================================
SIDEBAR_EXPANDED_WIDTH  = 280
SIDEBAR_COLLAPSED_WIDTH = 70
SIDEBAR_MAX_WIDTH       = 360
SIDEBAR_ANIM_DURATION   = 280
SIDEBAR_TEXT_THRESHOLD  = 150

# ============================================================
#  أحجام الصفحات (Pagination)
# ============================================================
PERSONS_PAGE_SIZE_DEFAULT  = 50
FAMILIES_PAGE_SIZE_DEFAULT = 30

# ============================================================
#  الحقول ذات القوائم الديناميكية
# ============================================================
DYNAMIC_COMBO_FIELDS = {
    "region":            "المنطقة",
    "occupation":        "المهنة",
    "work_field":        "مجال العمل",
    "education_major":   "الاختصاص",
    "education_stage":   "المرحلة الدراسية",
    "preferred_contact": "وسيلة التواصل",
}

# ============================================================
#  ألوان أزرار الشريط العلوي (متدرجة من لون القائمة الجانبية)
# ============================================================
def _toolbar_rgb(value, fallback="#047857"):
    """يحوّل لون QSS إلى (r, g, b)، ويقبل #RGB و #RRGGBB و rgb()/rgba()."""
    text = str(value or "").strip()
    if text.startswith(("rgb(", "rgba(")):
        nums = [int(n) for n in __import__("re").findall(r"\d+", text)[:3]]
        if len(nums) == 3:
            return tuple(max(0, min(255, n)) for n in nums)
    if text.startswith("#"):
        raw = text[1:]
        if len(raw) == 3:
            raw = "".join(ch * 2 for ch in raw)
        if len(raw) == 6:
            try:
                return tuple(int(raw[i:i + 2], 16) for i in (0, 2, 4))
            except ValueError:
                pass
    return _toolbar_rgb(fallback, "#047857")


def _toolbar_mix(first, second, ratio):
    """مزج لونين بنسبة ratio من اللون الثاني، بالنظام الست عشري #RRGGBB."""
    a = _toolbar_rgb(first)
    b = _toolbar_rgb(second)
    return "#" + "".join(
        f"{round(x + (y - x) * ratio):02X}" for x, y in zip(a, b)
    )


def toolbar_button_palette():
    """
    ثلاث درجات متناسقة: غامقة (لون القائمة الجانبية) ← متوسطة ← فاتحة غير مضيئة.
    تُشتقّ من ثيم التطبيق النشط، فتتناسق تلقائيًا مع الثيمات الأخرى.
    """
    base = (COLORS.get("editor_sidebar_color")
            or COLORS.get("sidebar_bg")
            or COLORS.get("sidebar")
            or COLORS.get("sidebar_green")
            or "#047857")
    dark = "#%02X%02X%02X" % _toolbar_rgb(base, "#047857")
    bg = COLORS.get("bg", "#F4F6F9")
    return {
        "dark": dark,
        "mid": _toolbar_mix(dark, "#FFFFFF", 0.13),
        "light": _toolbar_mix(dark, "#FFFFFF", 0.22),
        "hover_dark": _toolbar_mix(dark, "#FFFFFF", 0.05),
        "hover_mid": _toolbar_mix(dark, "#FFFFFF", 0.18),
        "hover_light": _toolbar_mix(dark, "#FFFFFF", 0.28),
        "disabled_bg": _toolbar_mix(dark, bg, 0.80),
        "disabled_text": COLORS.get("text", "#1E2A3A"),
        "text": COLORS.get("text_on_dark", "#ECF0F1"),
    }


# ============================================================
#  محاذاة النص الذكية
# ============================================================
def smart_text_align(text):
    """
    يُعيد محاذاة مناسبة حسب لغة النص:
      • عربي  → يمين
      • لاتيني → يسار
      • فارغ/مختلط → وسط
    """
    if text is None:
        return Qt.AlignCenter
    s = str(text).strip()
    if not s:
        return Qt.AlignCenter
    arabic_count = sum(1 for c in s if '\u0600' <= c <= '\u06FF')
    latin_count = sum(1 for c in s if c.isascii() and c.isalnum())
    if arabic_count > 0:
        return Qt.AlignRight | Qt.AlignAbsolute | Qt.AlignVCenter
    elif latin_count > 0:
        return Qt.AlignLeft | Qt.AlignAbsolute | Qt.AlignVCenter
    else:
        return Qt.AlignCenter

# ============================================================
#  تطبيق نمط محلي بشكل فوري
# ============================================================
def apply_local_style(widget, qss):
    """يطبّق QSS محليًا فورًا، مترجمًا إلى ألوان الثيم النشط."""
    # يُسجَّل النمط الأصلي دائمًا (مهم لعودة الثيمين سليمة)
    widget.setStyleSheet(qss)
    try:
        from ui import cmd_theme
        original = getattr(cmd_theme, "_ORIGINAL_SET_STYLE_SHEET", None)
        if original is not None:
            applied = qss
            try:
                from ui import theme_manager
                current = theme_manager.current()
                if current in ("corporate", "dark"):
                    from ui.themes.core import theme_bridge
                    applied = theme_bridge.remap_style(qss)
                else:
                    from ui import daccord_theme
                    if daccord_theme.is_active():
                        applied = daccord_theme.remap_qss(qss)
            except Exception:
                pass
            try:
                from ui.cmd_theme import _green_input_style
                applied = _green_input_style(widget, applied)
            except Exception:
                pass
            original(widget, applied)
    except Exception:
        pass

# ============================================================
#  ما يُصدَّر عند  from ui.main_window_utils import *
# ============================================================
__all__ = [
    "apply_local_style",
    "LOGO_PATH",
    "FONT_FAMILY",
    "FONT_SCALE",
    "fs",
    "COLORS",
    "SIDEBAR_EXPANDED_WIDTH",
    "SIDEBAR_COLLAPSED_WIDTH",
    "SIDEBAR_MAX_WIDTH",
    "SIDEBAR_ANIM_DURATION",
    "SIDEBAR_TEXT_THRESHOLD",
    "PERSONS_PAGE_SIZE_DEFAULT",
    "FAMILIES_PAGE_SIZE_DEFAULT",
    "DYNAMIC_COMBO_FIELDS",
    "smart_text_align",
    "toolbar_button_palette",
]