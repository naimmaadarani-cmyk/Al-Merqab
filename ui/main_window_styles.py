# -*- coding: utf-8 -*-
"""
============================================================
  main_window_styles.py
  ----------------------------------------------------------
  دوال QSS (أنماط Qt Style Sheets) المستخرجة من main_window.py.

  ⚠️  لا يوجد منطق — فقط دوال تُعيد نصوص QSS.

  كل الدوال تعتمد على:
      • fs()           — من main_window_utils
      • COLORS         — من main_window_utils
      • FONT_FAMILY    — من main_window_utils

  يعتمد عليه: كل ملفات main_window_* التي تحتوي على عناصر واجهة.
============================================================
"""

from .main_window_utils import (
    fs,
    COLORS,
    FONT_FAMILY,
)


# ============================================================
#  زر قياسي
# ============================================================
def button_qss(bg, hover, pressed, fg="white", radius=8, padding="10px 18px"):
    """
    يُعيد QSS لزر بخلفية ملوّنة.

    المعاملات:
        bg      : لون الخلفية العادي (hex)
        hover   : لون الخلفية عند المرور
        pressed : لون الخلفية عند الضغط
        fg      : لون النص (افتراضي: أبيض)
        radius  : نصف قطر الزوايا بالبكسل (افتراضي: 8)
        padding : الحشوة الداخلية (افتراضي: "10px 18px")
    """
    return f"""
        QPushButton {{
            background-color: {bg}; color: {fg};
            border: none; border-radius: {radius}px;
            padding: {padding};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {pressed}; }}
        QPushButton:disabled {{ background-color: #CBD5E1; color: #94A3B8; }}
    """


# ============================================================
#  حقول الإدخال
# ============================================================
def input_qss():
    """
    QSS لحقول الإدخال: QLineEdit + QComboBox + QDateEdit.
    """
    return f"""
        QLineEdit, QComboBox, QDateEdit {{
            background-color: #FFFFFF;
            border: 1px solid {COLORS['border']};
            border-radius: 6px;
            padding: 8px 12px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            color: {COLORS['text']};
        }}
        QLineEdit:focus, QComboBox:focus, QDateEdit:focus {{
            border: 2px solid {COLORS['primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 24px; }}
        QComboBox QAbstractItemView {{
            background-color: white;
            border: 1px solid {COLORS['border']};
            selection-background-color: {COLORS['primary']};
            selection-color: white;
            padding: 4px;
        }}
    """


# ============================================================
#  الجداول
# ============================================================
def table_qss():
    """
    QSS لجدول QTableWidget — مع رأس أزرق.
    ⚠️  عادةً يُستخدم مع scrollbar_qss() — انظر الأسفل.
    """
    return f"""
        QTableWidget {{
            background-color: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            gridline-color: {COLORS['border']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            selection-background-color: {COLORS['primary']};
            selection-color: white;
            outline: none;
        }}
        QHeaderView::section {{
            background-color: {COLORS['primary']};
            color: white; padding: 10px 6px; border: none;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        }}
        QTableWidget::item {{
            padding: 6px;
            border-bottom: 1px solid {COLORS['border']};
        }}
        QTableWidget::item:selected {{
            background-color: {COLORS['primary']};
            color: white;
        }}
        QTableWidget::item:hover {{
            background-color: {COLORS['primary_light']};
            color: {COLORS['text']};
        }}
    """


# ============================================================
#  شجرة العائلة (QTreeWidget)
# ============================================================
def tree_qss():
    """
    QSS لشجرة QTreeWidget.
    """
    return f"""
        QTreeWidget {{
            background-color: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            color: {COLORS['text']};
            outline: none;
            alternate-background-color: #F8FAFC;
        }}
        QTreeWidget::item {{
            padding: 8px 6px;
            border-bottom: 1px solid {COLORS['border']};
            min-height: 28px;
        }}
        QTreeWidget::item:selected {{
            background-color: {COLORS['primary']};
            color: white;
        }}
        QTreeWidget::item:hover:!selected {{
            background-color: {COLORS['primary_light']};
            color: {COLORS['text']};
        }}
        QHeaderView::section {{
            background-color: {COLORS['primary']};
            color: white; padding: 10px 6px; border: none;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        }}
    """


# ============================================================
#  شريط التمرير
# ============================================================
def scrollbar_qss():
    """
    QSS لشريط التمرير العمودي.
    الاستخدام المعتاد:
        widget.setStyleSheet(table_qss() + scrollbar_qss())
    """
    return f"""
        QScrollBar:vertical {{
            background: {COLORS['bg']};
            width: 10px; border-radius: 5px; margin: 2px;
        }}
        QScrollBar::handle:vertical {{
            background: {COLORS['text_light']};
            border-radius: 5px; min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{ background: {COLORS['text_muted']}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    """


# ============================================================
#  ما يُصدَّر عند  from ui.main_window_styles import *
# ============================================================
__all__ = [
    "button_qss",
    "input_qss",
    "table_qss",
    "tree_qss",
    "scrollbar_qss",
]