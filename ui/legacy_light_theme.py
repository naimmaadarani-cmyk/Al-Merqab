# -*- coding: utf-8 -*-
"""
============================================================
  legacy_light_theme.py — نسخة مطابقة لثيم النسخة الأصلية
------------------------------------------------------------
  بُني بعد قراءة كل ملفات ui/ و services/ من النسخة الأصلية.
  القيم مأخوذة حرفياً من:
    main_window_utils.py : COLORS, FONT_FAMILY, fs() = round(n*1.5)
    main_window_styles.py: button_qss / input_qss / table_qss /
                           tree_qss / scrollbar_qss
    main_window.py       : titlebar / sidebar / logo band / menus
    main_window_widgets.py : SidebarButton / Card / LoadingOverlay
    + باقي نوافذ ui (login, person_form, relations, groups, events, ...)
  هذه النسخة لم تُعدَّل — هذا الملف يخص المسار الحالي فقط.
============================================================
"""

LEGACY_LIGHT_QSS = r"""
/* ==================== الأساس ==================== */
* {
    font-family: "Segoe UI";
    font-size: 18px;                 /* fs(12) */
    color: #1E2A3A;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QWidget { background-color: #F4F6F9; color: #1E2A3A; border: 0px; }
QMainWindow, QDialog, QStackedWidget { background-color: #F4F6F9; }
QScrollArea { border: none; background: transparent; }

/* البطاقات العامة */
QFrame { background-color: #FFFFFF; border: none; border-radius: 12px; }
Card, ChartCard, DetailsCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}
QGroupBox {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    margin-top: 14px;
    padding-top: 10px;
    font-size: 18px;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top right;
    padding: 0 8px;
    left: 12px;
}

/* ==================== شريط العنوان ==================== */
QFrame#TitleBar {
    background-color: #FFFFFF;
    border: none;
    border-radius: 0px;
}
QLabel#BarTitle {
    font-family: "Segoe UI";
    font-size: 22px;                 /* fs(15) */
    font-weight: bold;
    color: #1E2A3A;
}

/* ==================== القائمة الجانبية ==================== */
QFrame#SidebarPanel {
    background-color: #047857;
    border: none;
    border-right: 1px solid #065F46;
    border-radius: 0px;
}
QScrollArea#SidebarScroll, QWidget#SidebarContent {
    background-color: #047857;
    border: none;
}
QScrollArea#SidebarScroll QScrollBar:vertical {
    background: #047857;
    width: 6px;
    border-radius: 3px;
    margin: 0;
}
QScrollArea#SidebarScroll QScrollBar::handle:vertical {
    background: rgba(255,255,255,0.35);
    border-radius: 3px;
    min-height: 30px;
}
QScrollArea#SidebarScroll QScrollBar::handle:vertical:hover {
    background: rgba(255,255,255,0.6);
}
QScrollArea#SidebarScroll QScrollBar::add-line:vertical,
QScrollArea#SidebarScroll QScrollBar::sub-line:vertical { height: 0; background: none; }
QScrollArea#SidebarScroll QScrollBar::add-page:vertical,
QScrollArea#SidebarScroll QScrollBar::sub-page:vertical { height: 0; background: none; }

QFrame#Divider { background: rgba(255,255,255,0.35); border: none; height: 1px; }
QFrame#TopShine {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 rgba(255,255,255,0.55), stop:1 rgba(255,255,255,0.08));
    border: none;
}
QLabel#SidebarTitle {
    font-family: "Segoe UI";
    font-size: 15px;                 /* fs(10) */
    font-weight: bold;
    color: #94A3B8;
    padding: 0 12px;
}
QLabel#SidebarStat {
    color: #ECF0F1;
    background: transparent;
    border: none;
}

/* SidebarButton — مطابق لـ main_window_widgets.py من النسخة الأصلية */
QPushButton#SidebarButton, QPushButton#SidebarSection {
    background-color: transparent;
    color: #ECF0F1;
    border: none;
    border-radius: 8px;
    text-align: right;
    padding: 0 18px;
    font-family: "Segoe UI";
    font-size: 20px;                 /* fs(13) */
    font-weight: bold;
}
QPushButton#SidebarSection { background-color: rgba(255,255,255,0.08); }
QPushButton#SidebarButton:hover, QPushButton#SidebarSection:hover,
QPushButton[collapsed="true"]:hover { background-color: #047857; }
QPushButton#SidebarButton:checked, QPushButton#SidebarSection:checked,
QPushButton[collapsed="true"]:checked { background-color: #059669; color: #FFFFFF; }
QPushButton[collapsed="true"] {
    background-color: transparent;
    color: #ECF0F1;
    border: none;
    border-radius: 8px;
    text-align: center;
    padding: 0;
    font-family: "Segoe UI";
    font-size: 27px;                 /* fs(18) */
    font-weight: bold;
}
QPushButton#ExitButton {
    background: transparent;
    color: #EF4444;
    border: none;
    border-radius: 8px;
    text-align: right;
    padding: 0 18px;
    font-size: 20px;                 /* fs(13) */
    font-weight: bold;
}
QPushButton#ExitButton:hover { background: rgba(239,68,68,0.15); }

/* ==================== الأزرار (button_qss) ==================== */
QPushButton {
    background-color: #097350;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 10px 18px;
    font-family: "Segoe UI";
    font-size: 18px;                 /* fs(12) */
    font-weight: bold;
    text-align: center;
}
QPushButton:hover { background-color: #18ab7b; }
QPushButton:pressed { background-color: #dcdedd; }
QPushButton:disabled { background-color: #CBD5E1; color: #94A3B8; }

QPushButton#GroupPrimaryBtn { background-color: #10B981; color: #FFFFFF; }
QPushButton#GroupPrimaryBtn:hover { background-color: #34D399; }
QPushButton#GroupDangerBtn { background-color: #EF4444; color: #FFFFFF; }
QPushButton#GroupDangerBtn:hover { background-color: #F87171; }
QPushButton#AddGroupButton {
    background: transparent;
    color: #0b8c61;
    border: none;
    font-size: 21px;                 /* fs(14) */
    font-weight: bold;
    padding: 40px;
    text-align: center;
}
QPushButton#AddGroupButton:hover { background: #DBEAFE; border-radius: 12px; }

/* أزرار شريط العنوان والتحكم — شفافة */
QPushButton#WindowCtrl, QPushButton#WindowClose, QPushButton#SidebarToggle,
QPushButton#LoginIconBtn, QPushButton#LoginClose, QPushButton#ThemeToggle {
    background: transparent;
    color: #64748B;
    border: none;
    border-radius: 6px;
    padding: 0;
    text-align: center;
    font-size: 22px;                 /* fs(15) */
    font-weight: bold;
}
QPushButton#WindowCtrl:hover, QPushButton#SidebarToggle:hover,
QPushButton#LoginIconBtn:hover, QPushButton#ThemeToggle:hover {
    background-color: #3B82F6;
    color: #FFFFFF;
}
QPushButton#WindowClose, QPushButton#LoginClose { color: #EF4444; }
QPushButton#WindowClose:hover, QPushButton#LoginClose:hover {
    background-color: #EF4444;
    color: #FFFFFF;
}

/* ==================== حقول الإدخال (input_qss) ==================== */
QLineEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
    padding: 8px 12px;
    font-family: "Segoe UI";
    font-size: 18px;                 /* fs(12) */
    color: #1E2A3A;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    text-align: right;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus,
QTimeEdit:focus, QSpinBox:focus { border: 2px solid #2563EB; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    padding: 4px;
}

/* ==================== الجداول والشجرة ==================== */
QTableWidget, QTableView, QTreeWidget, QTreeView, QListWidget, QListView {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    gridline-color: #E2E8F0;
    font-family: "Segoe UI";
    font-size: 18px;                 /* fs(12) */
    color: #1E2A3A;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: none;
}
QTableWidget::item, QListWidget::item {
    padding: 6px;
    border-bottom: 1px solid #E2E8F0;
}
QTableWidget::item:selected, QTreeWidget::item:selected,
QListWidget::item:selected { background-color: #2563EB; color: #FFFFFF; }
QTableWidget::item:hover { background-color: #DBEAFE; color: #1E2A3A; }
QTreeWidget::item { padding: 8px 6px; border-bottom: 1px solid #E2E8F0; min-height: 28px; }
QTreeWidget::item:hover:!selected { background-color: #DBEAFE; color: #1E2A3A; }
QHeaderView::section {
    background-color: #2563EB;
    color: #FFFFFF;
    padding: 10px 6px;
    border: none;
    font-family: "Segoe UI";
    font-size: 18px;
    font-weight: bold;
}

/* ==================== شريط التمرير (scrollbar_qss) ==================== */
QScrollBar:vertical { background: #F4F6F9; width: 10px; border-radius: 5px; margin: 2px; }
QScrollBar::handle:vertical { background: #94A3B8; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #64748B; }
QScrollBar:horizontal { background: #F4F6F9; height: 10px; border-radius: 5px; margin: 2px; }
QScrollBar::handle:horizontal { background: #94A3B8; border-radius: 5px; min-width: 30px; }
QScrollBar::handle:horizontal:hover { background: #64748B; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0px; width: 0px; }

/* ==================== القوائم ==================== */
QMenu {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 6px;
    font-family: "Segoe UI";
    font-size: 18px;
    color: #1E2A3A;
}
QMenu::item { padding: 10px 24px; border-radius: 6px; min-width: 280px; }
QMenu::item:selected { background-color: #DBEAFE; color: #1D4ED8; }
QMenu::item:disabled { color: #64748B; }
QMenu::separator { height: 1px; background: #E2E8F0; margin: 6px 12px; }

/* ==================== التبويبات ==================== */
QTabWidget::pane {
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    background: #FFFFFF;
    top: -1px;
}
QTabBar { qproperty-drawBase: 0; }
QTabBar::tab {
    background: #F4F6F9;
    color: #64748B;
    padding: 15px 32px;
    margin: 3px;
    border-radius: 10px 10px 0 0;
    font-size: 18px;                 /* fs(12) */
    font-weight: bold;
    min-width: 185px;
}
QTabBar::tab:selected { background: #2563EB; color: #FFFFFF; }
QTabBar::tab:hover:!selected { background: #DBEAFE; color: #2563EB; }

/* ==================== عناصر أخرى ==================== */
QCheckBox, QRadioButton { color: #1E2A3A; spacing: 8px; }
QCheckBox::indicator, QRadioButton::indicator {
    width: 18px; height: 18px;
    border: 2px solid #D1FAE5;
    background: #FFFFFF;
    border-radius: 4px;
}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {
    border: 2px solid #10B981;
    background: #10B981;
}
QProgressBar {
    background: #F4F6F9;
    border-radius: 6px;
    text-align: center;
    font-size: 16px;                 /* fs(11) */
    font-weight: bold;
    color: #1E2A3A;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #10B981, stop:1 #34D399);
    border-radius: 6px;
}
QToolTip {
    background: #FFFFFF;
    color: #1E2A3A;
    border: 1px solid #94A3B8;
    padding: 4px 8px;
}

/* ─── نوافذ الرسائل ─── */
QMessageBox {
    background-color: #FFFFFF;
    color: #1E2A3A;
}
QMessageBox QLabel {
    color: #1E2A3A;
    background: transparent;
}
QLabel#PageTitle {
    color: #1E2A3A;
    font-size: 33px;                 /* fs(22) */
    font-weight: bold;
}
QFrame#MainLogoBand {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #FFFFFF, stop:0.6 #FFFFFF, stop:1 #DBEAFE);
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

/* ─── عرض الملف في وضع ايكسل ─── */
QDialog#ExcelEditorDialog { background-color: #F8FAFC; }
QTableWidget#ExcelTable {
    background-color: #FFFFFF;
    alternate-background-color: #DCEAE2;
    border: 1px solid #A7F3D0;
    border-radius: 10px;
    gridline-color: #DCEAE2;
    font-family: "Segoe UI";
    font-size: 16px;
    color: #1E2A3A;
    selection-background-color: #10B981;
    selection-color: #FFFFFF;
    outline: none;
}
QTableWidget#ExcelTable::item {
    padding: 6px 8px;
    border-bottom: 1px solid #000000;
}
QTableWidget#ExcelTable::item:hover { background-color: #A7F3D0; }
QTableWidget#ExcelTable::item:selected {
    background-color: #10B981;
    color: #FFFFFF;
}
QTableWidget#ExcelTable QHeaderView::section {
    background-color: #065F46;
    color: #FFFFFF;
    border: 1px solid #047857;
    padding: 8px 6px;
    font-weight: bold;
}

/* زر تبديل الثيم — واضح ومتناسق مع الأخضر الأساسي */
QPushButton#ThemeToggle {
    background-color: #065F46;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 2px 10px;
    font-size: 16px;
    font-weight: bold;
}
QPushButton#ThemeToggle:hover {
    background-color: #047857;
    border-color: #10B981;
}
"""

__all__ = ["LEGACY_LIGHT_QSS"]
