# -*- coding: utf-8 -*-
"""
============================================================
  classic_light_theme.py
------------------------------------------------------------
  ثيم فاتح كلاسيكي (كما كان مظهر البرنامج قبل الثيم الداكن):
  خلفية رمادية فاتحة، بطاقات بيضاء، أزرق أساسي وأخضر للنجاح.
  يُستخدم للبرنامج المستقل excel_cloud_uploader.pyw فقط.
============================================================
"""

LIGHT_QSS = r"""
* {
    font-family: "Segoe UI", Tahoma, sans-serif;
    font-size: 14px;
    color: #1E2A3A;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QWidget { background-color: #F4F6F9; color: #1E2A3A; border: 0px; }
QMainWindow, QDialog, QStackedWidget, QScrollArea { background-color: #F4F6F9; }
QFrame { background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; }
QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    margin-top: 14px;
    font-weight: bold;
}
QGroupBox::title { subcontrol-origin: margin; right: 12px; color: #065F46; }
QLabel { background: transparent; color: #1E2A3A; text-align: right; }
QLabel#PageTitle {
    color: #065F46; font-size: 20px; font-weight: bold;
    border-bottom: 1px solid #10B981; padding-bottom: 3px;
}
QPushButton {
    background-color: #FFFFFF;
    color: #1E2A3A;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 7px 15px;
    min-height: 32px;
    text-align: center;
}
QPushButton:hover {
    background-color: #EFF6FF;
    border-color: #2563EB;
    color: #1D4ED8;
}
QPushButton:pressed { background-color: #DBEAFE; }
QPushButton:disabled { background-color: #F1F5F9; color: #94A3B8; }
QPushButton#GroupPrimaryBtn {
    background-color: #10B981; color: #FFFFFF;
    border: 1px solid #059669; font-weight: bold;
}
QPushButton#GroupPrimaryBtn:hover { background-color: #059669; color: #FFFFFF; }
QPushButton#GroupDangerBtn {
    background-color: #FEE2E2;
    color: #B91C1C;
    border: 1px solid #F87171;
    font-weight: bold;
}
QPushButton#GroupDangerBtn:hover {
    background-color: #FECACA;
    border-color: #DC2626;
    color: #991B1B;
}
QLineEdit, QComboBox, QSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    color: #1E2A3A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    text-align: right;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QTextEdit:focus {
    border: 1px solid #2563EB;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF; color: #1E2A3A;
    border: 1px solid #CBD5E1;
    selection-background-color: #2563EB; selection-color: #FFFFFF;
}
QTableWidget, QTableView, QTreeWidget, QListWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    color: #1E2A3A;
    gridline-color: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QTableWidget::item, QTreeWidget::item, QListWidget::item {
    padding: 3px 5px;
    border-bottom: 1px solid #F1F5F9;
}
QHeaderView::section {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #1D4ED8;
    padding: 5px 6px;
    font-weight: bold;
}
QScrollBar:vertical { background: #F1F5F9; width: 12px; }
QScrollBar::handle:vertical { background: #94A3B8; border-radius: 6px; min-height: 20px; }
QScrollBar::handle:vertical:hover { background: #64748B; }
QScrollBar:horizontal { background: #F1F5F9; height: 12px; }
QScrollBar::handle:horizontal { background: #94A3B8; border-radius: 6px; min-width: 20px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; }
QProgressBar {
    background: #FFFFFF; color: #065F46;
    border: 1px solid #CBD5E1; border-radius: 6px; text-align: center;
}
QProgressBar::chunk { background: #10B981; border-radius: 5px; }
QCheckBox { color: #1E2A3A; spacing: 4px; }
QCheckBox::indicator {
    width: 14px; height: 14px;
    border: 1px solid #94A3B8; border-radius: 2px; background: #FFFFFF;
}
QCheckBox::indicator:checked { background: #2563EB; border-color: #2563EB; }
QMenu { background: #FFFFFF; color: #1E2A3A; border: 1px solid #CBD5E1; }
QMenu::item:selected { background: #2563EB; color: #FFFFFF; }
QToolTip { background: #FFFFFF; color: #1E2A3A; border: 1px solid #94A3B8; }
"""


def install_light(app):
    """ثيم فاتح للبرنامج المستقل مع اتجاه RTL."""
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QFont

    try:
        app.setStyle("Fusion")
    except Exception:
        pass
    app.setLayoutDirection(Qt.RightToLeft)
    app.setFont(QFont("Segoe UI", 11))
    app.setStyleSheet(LIGHT_QSS)


__all__ = ["LIGHT_QSS", "install_light"]
