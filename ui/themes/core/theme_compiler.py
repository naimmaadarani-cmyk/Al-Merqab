# -*- coding: utf-8 -*-
"""
theme_compiler.py — تحويل بيانات الثيم إلى QSS شامل يغطي
الصفحات الرئيسية والثانوية (الحواريات، التقويم، الجداول،
القوائم، التبويبات، شريطPagination، ...) Guess.
"""

def compile_qss(theme_data: dict) -> str:
    """يحول بيانات الثيم إلى كود QSS شامل لكل الصفحات."""
    if not theme_data or "colors" not in theme_data:
        return ""

    c = theme_data["colors"]

    def v(key, fallback):
        value = c.get(key)
        return value if value else c.get(fallback, "")

    window_bg   = v("window_bg", "card_bg")
    sidebar_bg  = v("sidebar_bg", "accent")
    card_bg     = v("card_bg", "window_bg")
    input_bg    = v("input_bg", "card_bg")
    text_p      = v("text_primary", "border")
    text_s      = v("text_secondary", "text_primary")
    accent      = v("accent", "text_primary")
    accent_h    = v("accent_hover", "accent")
    accent_p    = v("accent_pressed", "accent")
    accent_l    = v("accent_light", "window_bg")
    selection   = v("selection", "accent")
    on_accent   = v("text_on_accent", "input_bg")
    success     = v("success", "accent")
    danger      = v("danger", "accent")
    warning     = v("warning", "accent")
    success_l   = v("success_light", "window_bg")
    danger_l    = v("danger_light", "window_bg")
    warning_l   = v("warning_light", "window_bg")
    border      = v("border", "text_secondary")
    side_active = v("sidebar_active", "accent")
    side_text   = v("sidebar_text", "text_primary")
    sb_hover    = v("sidebar_button_hover", "sidebar_active")
    sb_active   = v("sidebar_button_active", "sidebar_active")
    sb_text     = v("sidebar_button_text", "sidebar_text")
    page_btn    = v("page_button_color", "accent")
    unified     = bool(theme_data.get("button_options", {}).get(
        "unified", False))
    main_btn    = page_btn if unified else accent
    primary_btn = page_btn if unified else success
    danger_btn  = page_btn if unified else danger
    title_bg    = v("titlebar_bg", "card_bg")
    alt_row     = v("alternating_row", "window_bg")
    tooltip_bg  = v("tooltip_bg", "card_bg")
    scroll_h    = v("scroll_handle", "border")

    return f"""
    /* ═══════════ الأساسيات ═══════════ */
    * {{
        font-family: "Segoe UI";
        color: {text_p};
        selection-background-color: {selection};
        selection-color: {on_accent};
    }}
    QWidget, QMainWindow, QDialog, QStackedWidget {{
        background-color: {window_bg};
        color: {text_p};
        border: 0px;
    }}

    /* ═══════════ شريط العنوان ═══════════ */
    QFrame#TitleBar {{ background-color: {title_bg}; border: none; }}
    QLabel#BarTitle {{ color: {text_p}; font-weight: bold; font-size: 18px; }}
    QPushButton#WindowCtrl, QPushButton#WindowClose,
    QPushButton#SidebarToggle, QPushButton#ThemeToggle {{
        background: transparent; color: {text_s}; border: none; border-radius: 6px;
        padding: 0; font-size: 18px; font-weight: bold;
    }}
    QPushButton#WindowCtrl:hover, QPushButton#SidebarToggle:hover,
    QPushButton#ThemeToggle:hover {{ background-color: {accent_l}; color: {accent}; }}
    QPushButton#WindowClose {{ color: {danger}; }}
    QPushButton#WindowClose:hover {{ background-color: {danger_l}; color: {danger}; }}

    /* ═══════════ القائمة الجانبية ═══════════ */
    QFrame#SidebarPanel, QScrollArea#SidebarScroll, QWidget#SidebarContent {{
        background-color: {sidebar_bg}; border: none;
    }}
    QScrollArea#SidebarScroll QScrollBar:vertical {{ background: {sidebar_bg}; width: 6px; }}
    QScrollArea#SidebarScroll QScrollBar::handle:vertical {{ background: {side_text}; border-radius: 3px; }}
    QLabel#SidebarTitle, QLabel#SidebarStat {{
        color: {side_text}; background: transparent; font-weight: bold; padding: 6px 12px;
    }}
    QPushButton#SidebarButton, QPushButton#SidebarSection {{
        background: transparent; color: {side_text}; border: none;
        border-radius: 8px; text-align: right; padding: 8px 18px; font-weight: bold;
    }}
    QPushButton#SidebarButton:hover, QPushButton#SidebarSection:hover {{
        background-color: {sb_hover}; color: {sb_text};
    }}
    QPushButton#SidebarButton:checked, QPushButton#SidebarSection:checked {{
        background-color: {sb_active}; color: {sb_text};
    }}
    QPushButton#ExitButton {{
        background: transparent; color: {danger}; border: none;
        text-align: right; padding: 8px 18px; font-weight: bold;
    }}
    QPushButton#ExitButton:hover {{ background-color: {danger_l}; }}

    /* ═══════════ البطاقات والصفحات الثانوية ═══════════ */
    QFrame {{
        background-color: {card_bg};
        border: 1px solid {border};
        border-radius: 10px;
    }}
    QFrame#Card, QFrame#ProfileSection, QFrame#MainLogoBand {{
        background-color: {card_bg};
        border: 1px solid {border};
        border-radius: 12px;
    }}
    QLabel {{ color: {text_p}; background: transparent; border: none; }}
    QLabel#PageTitle {{ color: {text_p}; font-size: 26px; font-weight: bold; }}
    QGroupBox {{
        background: {card_bg}; border: 1px solid {border}; border-radius: 10px;
        margin-top: 14px; padding-top: 10px; font-weight: bold; color: {text_p};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin; subcontrol-position: top right;
        padding: 0 8px; color: {accent};
    }}

    /* ═══════════ الأزرار (كل الحالات) ═══════════ */
    QPushButton {{
        background-color: {main_btn}; color: {on_accent};
        border: none; border-radius: 8px; padding: 10px 18px;
        font-family: "Segoe UI"; font-size: 18px; font-weight: bold;
        text-align: center;
    }}
    QPushButton:hover {{ background-color: {accent_h}; }}
    QPushButton:pressed {{ background-color: {accent_p}; }}
    QPushButton:checked {{ background-color: {side_active}; color: {on_accent}; }}
    QPushButton:disabled {{ background-color: {border}; color: {text_s}; }}
    QPushButton:focus {{ border: 1px solid {accent_p}; }}
    QPushButton#GroupPrimaryBtn {{ background-color: {primary_btn}; }}
    QPushButton#GroupPrimaryBtn:hover {{ background-color: {accent_h}; }}
    QPushButton#GroupDangerBtn {{ background-color: {danger_btn}; }}
    QPushButton#GroupDangerBtn:hover {{ background-color: {danger_l}; color: {danger_btn}; }}
    QPushButton#GroupMutedBtn {{ background-color: {border}; color: {text_p}; }}
    QPushButton#AddGroupButton {{
        background: transparent; color: {main_btn}; border: 1px dashed {border};
        font-size: 21px; font-weight: bold; padding: 40px;
    }}
    QPushButton#AddGroupButton:hover {{ background: {accent_l}; border-radius: 12px; }}
    QToolButton {{ background: {card_bg}; color: {text_p}; border: 1px solid {border}; border-radius: 6px; }}
    QToolButton:hover {{ background: {accent_l}; }}

    /* ═══════════ حقول الإدخال والتواريخ ═══════════ */
    QLineEdit, QComboBox, QTextEdit, QPlainTextEdit,
    QDateEdit, QTimeEdit, QSpinBox, QDoubleSpinBox {{
        background-color: {input_bg}; border: 1px solid {border};
        border-radius: 6px; padding: 8px 12px; color: {text_p};
        selection-background-color: {selection}; selection-color: {on_accent};
    }}
    QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
        border: 2px solid {accent};
    }}
    QComboBox::drop-down {{ border: none; width: 24px; }}
    QComboBox QAbstractItemView, QCompleter QListView {{
        background: {card_bg}; border: 1px solid {border}; border-radius: 6px;
        selection-background-color: {selection}; selection-color: {on_accent};
    }}

    /* ═══════════ الجداول والقوائم (صفحات التقارير/المواقع) ═══════════ */
    QTableWidget, QTableView, QTreeWidget, QTreeView, QListWidget, QListView {{
        background-color: {card_bg};
        alternate-background-color: {alt_row};
        border: 1px solid {border}; border-radius: 10px;
        gridline-color: {border}; color: {text_p};
        selection-background-color: {selection}; selection-color: {on_accent};
        outline: none;
    }}
    QTableWidget::item, QListWidget::item, QTreeWidget::item {{ padding: 6px; }}
    QTableWidget::item:hover, QListWidget::item:hover {{ background: {accent_l}; }}
    QTableWidget::item:selected, QTreeWidget::item:selected,
    QListWidget::item:selected {{ background: {selection}; color: {on_accent}; }}
    QHeaderView::section {{
        background-color: {accent}; color: {on_accent};
        padding: 10px 6px; border: none; font-weight: bold;
    }}
    QHeaderView::section:hover {{ background-color: {accent_h}; }}

    /* ═══════════ التبويبات (صفحة الفعاليات/العلاقات) ═══════════ */
    QTabWidget::pane {{ border: 1px solid {border}; border-radius: 12px; background: {card_bg}; }}
    QTabBar {{
        qproperty-drawBase: 0;
    }}
    QTabBar::tab {{
        background: {window_bg}; color: {text_s}; padding: 15px 32px;
        margin: 3px; border-radius: 10px; font-size: 18px; font-weight: bold;
    }}
    QTabBar::tab:selected {{ background: {accent}; color: {on_accent}; }}
    QTabBar::tab:hover:!selected {{ background: {accent_l}; color: {accent}; }}

    /* ═══════════ اختيارات/مؤشرات ═══════════ */
    QCheckBox, QRadioButton {{ color: {text_p}; spacing: 8px; }}
    QCheckBox::indicator, QRadioButton::indicator {{
        width: 18px; height: 18px; border: 2px solid {border};
        background: {input_bg}; border-radius: 4px;
    }}
    QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
        border: 2px solid {accent}; background: {accent};
    }}
    QSlider::groove:horizontal {{ background: {border}; height: 6px; border-radius: 3px; }}
    QSlider::handle:horizontal {{ background: {accent}; width: 16px; border-radius: 8px; }}

    /* ═══════════ أشرطة التمرير والفاصل ═══════════ */
    QScrollArea {{ border: none; background: transparent; }}
    QScrollBar:vertical {{ background: {window_bg}; width: 10px; border-radius: 5px; margin: 2px; }}
    QScrollBar:horizontal {{ background: {window_bg}; height: 10px; border-radius: 5px; margin: 2px; }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: {scroll_h}; border-radius: 5px; min-height: 30px; min-width: 30px;
    }}
    QScrollBar::handle:hover {{ background: {accent}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
    QSplitter::handle {{ background: {border}; width: 2px; }}
    QFrame#Divider {{ background: {border}; height: 1px; border: none; }}

    /* ═══════════ القوائم والنوافذ المنبثقة ═══════════ */
    QMenuBar {{ background: {title_bg}; color: {text_p}; }}
    QMenu {{
        background: {card_bg}; border: 1px solid {border};
        border-radius: 10px; padding: 6px; color: {text_p};
    }}
    QMenu::item {{ padding: 10px 24px; border-radius: 6px; }}
    QMenu::item:selected {{ background: {accent_l}; color: {accent}; }}
    QMenu::separator {{ height: 1px; background: {border}; margin: 6px 12px; }}
    QToolTip {{
        background: {tooltip_bg}; color: {text_p};
        border: 1px solid {border}; padding: 4px 8px;
    }}
    QMessageBox {{ background-color: {card_bg}; color: {text_p}; }}
    QMessageBox QLabel {{ color: {text_p}; background: transparent; }}
    QInputDialog, QFileDialog, QPrintDialog {{ background: {card_bg}; color: {text_p}; }}

    /* ═══════════ التقدم والتقويم (الصفحات الثانوية) ═══════════ */
    QProgressBar {{
        background: {window_bg}; border-radius: 6px;
        text-align: center; color: {text_p};
    }}
    QProgressBar::chunk {{ background: {accent}; border-radius: 6px; }}
    QCalendarWidget {{ background: {card_bg}; }}
    QCalendarWidget QWidget {{ background-color: {card_bg}; }}
    QCalendarWidget QToolButton {{ color: {accent}; background: transparent; font-weight: bold; }}
    QCalendarWidget QAbstractItemView:enabled {{
        color: {text_p}; background: {card_bg};
        selection-background-color: {selection}; selection-color: {on_accent};
    }}
    QCalendarWidget QAbstractItemView:disabled {{ color: {text_s}; }}
    QDockWidget {{ background: {card_bg}; color: {text_p}; }}
    QDockWidget::title {{ background: {accent}; color: {on_accent}; padding: 6px; }}
    """
