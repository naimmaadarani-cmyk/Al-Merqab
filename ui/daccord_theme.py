# -*- coding: utf-8 -*-
"""
============================================================
  daccord_theme.py — الثيم الثالث المستقل: كحلي داكن
------------------------------------------------------------
  الأساس لون كحلي (ناوي) بدل الأسود، وباقي الألوان مطابقة
  للثيم الداكن، مع تحويل كل أخضر إلى أزرق (والأخضر الفاتح
  إلى أزرق فاتح) وبدرجات غير مزعجة للعين.
  يعمل في وضع الثيم الثالث فقط؛ الثيمان الفاتح والداكن
  لا يتأثران بأي تغيير.
============================================================
"""

import re

# ─── لوحة الثيم: كحلي + ألوان الثيم الداكن + أخضر→أزرق ───
DACCORD_COLORS = {
    "outer_1":      "#0B1324",
    "outer_2":      "#111C33",
    "content":      "#0F172A",
    "dark":         "#0B1324",
    "panel":        "#111C33",
    "row":          "#1E293B",
    "active":       "#1E3A5F",
    "deep":         "#0B1324",
    "text":         "#E2E8F0",
    "text_section": "#9AA0A6",
    "text_card":    "#D6D6D6",
    "muted":        "#94A3B8",
    "faint":        "#64748B",
    "cyan":         "#7DD3FC",
    "magenta":      "#60A5FA",
    "violet":       "#818CF8",
    "blue":         "#3B82F6",
    "teal":         "#60A5FA",
    "gold":         "#F4BF4F",
    "danger":       "#F87171",
    "online":       "#60A5FA",
}

# تحويل عام: ألوان الواجهة الفاتحة ← كحلي/ألوان الثيم الداكن،
# وكل أخضر ← أزرق بنفس درجة الإضاءة (لا ألوان نيون).
COLOR_MAP = {
    # أسطح فاتحة ← كحلي
    "#FFFFFF": "#E2E8F0", "white": "#E2E8F0",
    "#F9F9F9": "#1E293B", "#F8FAFC": "#0F1A2E",
    "#F4F6F9": "#0B1324", "#F1F5F9": "#111C33", "#EFF6FF": "#142B4A",
    "#DBEAFE": "#1E3A5F", "#D1FAE5": "#163B52", "#FEF3C7": "#3A2C4A",
    "#FEE2E2": "#4A2436", "#FCE7F3": "#332044", "#A7F3D0": "#1E4A6B",
    # نصوص فاتحة ← نصوص الثيم الداكن
    "#1E2A3A": "#E2E8F0", "#334155": "#94A3B8", "#64748B": "#9AA0A6",
    "#94A3B8": "#94A3B8", "#CBD5E1": "#64748B", "#0F172A": "#0B1324",
    # أزرق/أخضر ← أزرق غير مزعج
    "#2563EB": "#3B82F6", "#3B82F6": "#60A5FA", "#1D4ED8": "#1E40AF",
    "#10B981": "#3B82F6", "#34D399": "#7DD3FC", "#059669": "#2563EB",
    "#4ADE80": "#93C5FD", "#22C55E": "#60A5FA", "#15803D": "#3B82F6",
    "#065F46": "#1E40AF", "#047857": "#2563EB", "#064E3B": "#142B4A",
    "#022C22": "#0B1324", "#14352A": "#142B4A", "#1A2A22": "#111C33",
    "#6AB7C3": "#7DD3FC",
    # باقي ألوان الثيم الداكن كما هي
    "#EF4444": "#F87171", "#F87171": "#F87171", "#DC2626": "#E06C6C",
    "#F59E0B": "#F4BF4F", "#FBBF24": "#F4BF4F", "#D97706": "#D97706",
    "#8B5CF6": "#818CF8", "#A78BFA": "#A5B4FC", "#7C3AED": "#6366F1",
    "#EC4899": "#F472B6", "#0EA5E9": "#60A5FA", "#25D366": "#3B82F6",
    # أسود الثيم الداكن ← كحلي
    "#000000": "#0B1324", "#050505": "#0B1324", "#0A0A0A": "#111C33",
    "#101010": "#0F1A2E", "#141414": "#111C33", "#181818": "#142B4A",
    "#1C1C1C": "#1E293B", "#262626": "#1E293B", "#3F3F3F": "#334155",
    "#F92929": "#F87171", "#ED6A84": "#F87171", "#9E235F": "#E06C6C",
}

BG_COLOR_MAP = dict(COLOR_MAP)
BG_COLOR_MAP.update({
    "#FFFFFF": "#111C33", "white": "#111C33",
    "#F4F6F9": "#0B1324", "#EFF6FF": "#142B4A",
    "#DBEAFE": "#1E3A5F", "#D1FAE5": "#163B52",
    "#1E2A3A": "#111C33", "#0A0A0A": "#111C33", "#000000": "#0B1324",
    "#CBD5E1": "#334155", "#F4F8FF": "#0F172A",
})

BORDER_COLOR_MAP = dict(COLOR_MAP)
BORDER_COLOR_MAP.update({
    "#E2E8F0": "#334155", "#CBD5E1": "#334155",
    "#FFFFFF": "#334155", "white": "#334155",
    "#DBEAFE": "#3B82F6", "#A7F3D0": "#60A5FA",
    "#FCA5A5": "#F87171", "#FCD34D": "#F4BF4F",
})

# نصوص على خلفيات زرقاء فاتحة: حبر كحلي داكن (قراءة مريحة، بلا نيون)
TEXT_ON_BRIGHT = dict(COLOR_MAP)
TEXT_ON_BRIGHT.update({
    "#FFFFFF": "#0B1324", "white": "#0B1324",
    "#F9F9F9": "#0B1324", "#F8F8F8": "#0B1324",
    "#F1F1F1": "#0B1324", "#EBEBEB": "#0B1324",
    "#E2E8F0": "#0B1324", "#1E2A3A": "#0B1324",
})

_HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}\b")
_WORD_RE = re.compile(r"\b(white|black)\b", re.IGNORECASE)
_RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)
_DECL_RE = re.compile(r"([A-Za-z][\w-]*)\s*:\s*([^;]+)")


def is_active():
    """هل الثيم الثالث مفعّل؟ (استيراد مؤجل لتجنب الدوران)"""
    try:
        from ui import theme_manager
        return theme_manager.current() == "daccord"
    except Exception:
        return False


def map_color(value):
    """ترجمة لون واحد إلى لوحة الثيم الكحلي — وإلا إعادته كما هو."""
    if not is_active() or value is None:
        return value
    key = str(value)
    upper = key.upper()
    if upper in COLOR_MAP:
        return COLOR_MAP[upper]
    low = key.lower()
    if low == "white":
        return COLOR_MAP["#FFFFFF"]
    if low == "black":
        return COLOR_MAP["#000000"]
    return value


def _replace(text, mapping):
    def hex_sub(m):
        return mapping.get(m.group(0).upper(), m.group(0))
    text = _HEX_RE.sub(hex_sub, text)
    def word_sub(m):
        return mapping.get(m.group(0).lower(), m.group(0))
    return _WORD_RE.sub(word_sub, text)


def _brightness(hex_color):
    """نسبة إضاءة لون hex (0 داكن، 1 فاتح)."""
    try:
        h = str(hex_color).lstrip("#")
        if len(h) != 6:
            return 0.5
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    except Exception:
        return 0.5


def _text_map_for(bg_hex):
    if bg_hex and _brightness(bg_hex) > 0.62:
        return TEXT_ON_BRIGHT
    return COLOR_MAP


def _pick_text_map(segment):
    """اختيار خريطة النص من خلفية التصريحات في مقطع QSS."""
    for pm in _DECL_RE.finditer(segment):
        if "background" in pm.group(1).lower():
            found = _HEX_RE.findall(pm.group(2))
            if found:
                return _text_map_for(
                    BG_COLOR_MAP.get(found[0].upper(), found[0]))
    return COLOR_MAP


def remap_qss(qss):
    """
    ترجمة ألوان QSS إلى اللوحة الكحلية حسب الخاصية والتباين.
    يعالج قواعد `selector { ... }` والنصوص الحرة بدون أقواس معًا.
    """
    if not qss or not is_active():
        return qss

    def replace_decl(match):
        prop, val = match.group(1), match.group(2)
        p = prop.lower()
        if "background" in p or p in ("fill", "background-color"):
            mapping = BG_COLOR_MAP
        elif "border" in p or "outline" in p:
            mapping = BORDER_COLOR_MAP
        elif "color" in p:
            mapping = _active_text_map[0]
        else:
            mapping = COLOR_MAP
        return prop + ":" + _replace(val, mapping)

    def replace_rule(match):
        selector, declarations = match.group(1), match.group(2)
        _active_text_map[0] = _pick_text_map(declarations)
        return selector + "{" + _DECL_RE.sub(replace_decl, declarations) + "}"

    text = str(qss)
    _active_text_map = [COLOR_MAP]
    out, pos = [], 0
    for match in _RULE_RE.finditer(text):
        if match.start() > pos:
            segment = text[pos:match.start()]
            if segment.strip():
                _active_text_map[0] = _pick_text_map(segment)
                out.append(_DECL_RE.sub(replace_decl, segment))
        out.append(replace_rule(match))
        pos = match.end()
    if pos < len(text):
        segment = text[pos:]
        if segment.strip():
            _active_text_map[0] = _pick_text_map(segment)
            out.append(_DECL_RE.sub(replace_decl, segment))
    return "".join(out)


NAVY_DARK_QSS = r"""
/* ─── الثيم الثالث: كحلي داكن (نفس طابع الثيم الداكن، أخضر→أزرق) ─── */
* {
    font-family: "Segoe UI";
    font-size: 18px;
    color: #E2E8F0;
    selection-background-color: #1E40AF;
    selection-color: #FFFFFF;
}
QWidget, QMainWindow, QDialog, QStackedWidget {
    background-color: #0B1324;
    color: #E2E8F0;
    border: 0px;
}
QFrame {
    background-color: #111C33;
    border: 1px solid #334155;
    border-radius: 8px;
}
QLabel {
    color: #E2E8F0;
    background: transparent;
    border: none;
}
QPushButton {
    background-color: #1E3A5F;
    color: #E2E8F0;
    border: 1px solid #3B82F6;
    border-radius: 6px;
    padding: 10px 18px;
    font-weight: bold;
    text-align: right;
}
QPushButton:hover   { background-color: #1E4A7A; color: #93C5FD; }
QPushButton:pressed { background-color: #2563EB; color: #FFFFFF; }
QPushButton:disabled { background-color: #1E293B; color: #64748B; }
QPushButton:focus   { border: 1px solid #93C5FD; }

QLineEdit, QComboBox, QTextEdit, QPlainTextEdit,
QDateEdit, QTimeEdit, QSpinBox, QDoubleSpinBox {
    background-color: #111C33;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 8px 12px;
    color: #E2E8F0;
    selection-background-color: #1E40AF;
    selection-color: #FFFFFF;
}
QLineEdit:focus, QComboBox:focus { border: 1px solid #60A5FA; }
QComboBox QAbstractItemView {
    background-color: #111C33;
    border: 1px solid #334155;
    selection-background-color: #1E40AF;
    selection-color: #FFFFFF;
}
QComboBox::drop-down { border: none; width: 24px; }

QTableWidget, QTableView, QTreeWidget, QTreeView,
QListWidget, QListView {
    background-color: #111C33;
    alternate-background-color: #0F1A2E;
    border: 1px solid #334155;
    border-radius: 8px;
    gridline-color: #334155;
    color: #E2E8F0;
    selection-background-color: #1E40AF;
    selection-color: #FFFFFF;
    outline: none;
}
QTableWidget::item, QListWidget::item { padding: 6px; }
QTableWidget::item:hover { background-color: #1E293B; }
QHeaderView::section {
    background-color: #1E3A5F;
    color: #93C5FD;
    padding: 10px 6px;
    border: none;
    font-weight: bold;
}

QGroupBox {
    background-color: #111C33;
    border: 1px solid #334155;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 10px;
    font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top right; padding: 0 8px; }

QScrollArea { border: none; background: transparent; }
QScrollBar:vertical   { background: #0B1324; width: 10px; border-radius: 5px; margin: 2px; }
QScrollBar::horizontal { background: #0B1324; height: 10px; border-radius: 5px; margin: 2px; }
QScrollBar::handle:vertical,
QScrollBar::handle:horizontal { background: #334155; border-radius: 5px; min-height: 30px; min-width: 30px; }
QScrollBar::handle:hover { background: #3B82F6; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; }

QMenu {
    background-color: #111C33;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 6px;
    color: #E2E8F0;
}
QMenu::item { padding: 10px 24px; border-radius: 6px; }
QMenu::item:selected { background-color: #1E40AF; color: #FFFFFF; }
QMenu::separator { height: 1px; background: #334155; margin: 6px 12px; }

QTabWidget::pane { border: 1px solid #334155; border-radius: 8px; background: #111C33; }
QTabBar::tab {
    background: #0F1A2E; color: #94A3B8; padding: 15px 32px;
    margin: 3px; border-radius: 8px; font-weight: bold;
}
QTabBar::tab:selected { background: #1E3A5F; color: #93C5FD; }
QTabBar::tab:hover:!selected { background: #1E293B; color: #E2E8F0; }

QCheckBox, QRadioButton { color: #E2E8F0; spacing: 8px; }
QCheckBox::indicator, QRadioButton::indicator {
    width: 18px; height: 18px; border: 2px solid #334155;
    background: #111C33; border-radius: 4px;
}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {
    border: 2px solid #3B82F6; background: #2563EB;
}
QToolTip { background: #111C33; color: #E2E8F0; border: 1px solid #334155; padding: 4px 8px; }
QMessageBox { background-color: #0B1324; color: #E2E8F0; }
QMessageBox QLabel { color: #E2E8F0; background: transparent; }
QProgressBar { background: #0F1A2E; border-radius: 6px; color: #E2E8F0; text-align: center; }
QProgressBar::chunk {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #1E3A5F, stop:0.5 #2563EB, stop:1 #3B82F6);
    border-radius: 6px;
}
"""


# الاسم القديم محفوظ للتوافق مع بقية الوحدات
DACCORD_QSS = NAVY_DARK_QSS


__all__ = [
    "DACCORD_COLORS", "DACCORD_QSS", "NAVY_DARK_QSS",
    "COLOR_MAP", "BG_COLOR_MAP", "BORDER_COLOR_MAP", "TEXT_ON_BRIGHT",
    "is_active", "map_color", "remap_qss",
]
