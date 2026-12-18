# -*- coding: utf-8 -*-
"""
============================================================
  custom_date_picker.py
  ----------------------------------------------------------
  نافذة تقويم منبثقة احترافية.
  - خلفية بيضاء مائلة للاخضرار الهادئ.
  - حدود واضحة وأعرض قليلاً.
============================================================
"""

from PyQt5.QtCore import Qt, QDate, pyqtSignal, QLocale
from PyQt5.QtGui import QColor, QFont, QIntValidator
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QDialog, QCalendarWidget, QComboBox, QFrame
)

# ============================================================
# نافذة التقويم المنبثقة
# ============================================================
class DatePickerDialog(QDialog):
    def __init__(self, parent=None, current_date=None):
        super().__init__(parent)
        
        try:
            from ui import theme_manager
            self.is_dark = theme_manager.current() == "dark"
        except Exception:
            self.is_dark = False

        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.setLayoutDirection(Qt.RightToLeft)
        self.setFixedSize(540, 500) 

        # إطار مخصص يملأ النافذة بالكامل
        self.main_frame = QFrame(self)
        self.main_frame.setGeometry(0, 0, 540, 500)
        self.main_frame.setAttribute(Qt.WA_StyledBackground, True)

        layout = QVBoxLayout(self.main_frame)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # 1. الترويسة
        self.header = QLabel("📅  اختر التاريخ")
        self.header.setAlignment(Qt.AlignCenter)
        self.header.setStyleSheet("background: transparent; font-size: 18px; font-weight: bold; margin-bottom: 5px;")
        layout.addWidget(self.header)

        # 2. شريط التنقل المخصص
        top_bar = QHBoxLayout()
        top_bar.setSpacing(10)
        
        self.btn_prev = QPushButton("❮")
        self.btn_prev.setFixedSize(45, 45)
        self.btn_prev.setCursor(Qt.PointingHandCursor)
        self.btn_prev.clicked.connect(lambda: self.calendar.showPreviousMonth())

        self.month_combo = QComboBox()
        months = [
            "01 - كانون الثاني (Jan)", "02 - شباط (Feb)", "03 - آذار (Mar)",
            "04 - نيسان (Apr)", "05 - أيار (May)", "06 - حزيران (Jun)",
            "07 - تموز (Jul)", "08 - آب (Aug)", "09 - أيلول (Sep)",
            "10 - تشرين الأول (Oct)", "11 - تشرين الثاني (Nov)", "12 - كانون الأول (Dec)"
        ]
        self.month_combo.addItems(months)
        self.month_combo.setMinimumHeight(45)
        self.month_combo.setMaxVisibleItems(12)
        
        self.year_combo = QComboBox()
        self.year_combo.setEditable(True)
        self.year_combo.setMinimumHeight(45)
        self.year_combo.setMaxVisibleItems(15)
        self.year_combo.lineEdit().setAlignment(Qt.AlignCenter)
        self.year_combo.setValidator(QIntValidator(1900, 2100, self))
        for y in range(1900, 2101):
            self.year_combo.addItem(str(y), y)

        self.btn_next = QPushButton("❯")
        self.btn_next.setFixedSize(45, 45)
        self.btn_next.setCursor(Qt.PointingHandCursor)
        self.btn_next.clicked.connect(lambda: self.calendar.showNextMonth())

        top_bar.addWidget(self.btn_prev)
        top_bar.addWidget(self.month_combo, 1)
        top_bar.addWidget(self.year_combo)
        top_bar.addWidget(self.btn_next)
        layout.addLayout(top_bar)

        # 3. التقويم
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True) 
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.calendar.setHorizontalHeaderFormat(QCalendarWidget.ShortDayNames)
        self.calendar.setNavigationBarVisible(False)
        self.calendar.setSelectedDate(current_date if current_date else QDate.currentDate())
        self.calendar.setLocale(QLocale(QLocale.Arabic, QLocale.Lebanon))
        layout.addWidget(self.calendar)

        self.month_combo.currentIndexChanged.connect(self._update_calendar_page)
        self.year_combo.currentIndexChanged.connect(self._update_calendar_page)
        self.year_combo.lineEdit().editingFinished.connect(self._update_calendar_page)
        self.calendar.currentPageChanged.connect(self._sync_page_controls)

        # 4. الأزرار
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        self.btn_ok = QPushButton("تأكيد ✅")
        self.btn_ok.setCursor(Qt.PointingHandCursor)
        self.btn_ok.setMinimumHeight(45)
        self.btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_ok, 1)
        
        self.btn_cancel = QPushButton("إلغاء ❌")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setMinimumHeight(45)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel, 1)
        
        layout.addLayout(btn_layout)

        self._sync_page_controls(self.calendar.yearShown(), self.calendar.monthShown())
        self._apply_theme()

    def _sync_page_controls(self, year, month):
        self.year_combo.blockSignals(True)
        self.month_combo.blockSignals(True)
        self.year_combo.setCurrentText(str(year))
        self.month_combo.setCurrentIndex(month - 1)
        self.year_combo.blockSignals(False)
        self.month_combo.blockSignals(False)

    def _update_calendar_page(self):
        month = self.month_combo.currentIndex() + 1
        try:
            year = int(self.year_combo.currentText())
            if year < 1900: year = 1900
            if year > 2100: year = 2100
        except ValueError:
            year = self.calendar.yearShown()
        self.calendar.setCurrentPage(year, month)

    def _apply_theme(self):
        if self.is_dark:
            bg_color = "#0A0A0A"
            border_color = "#064E3B"
            text_color = "#E2E8F0"
            accent_color = "#10B981"
            grid_line = "#10B981" 
            
            # 🆕 حدود عريضة جداً وواضحة (3px) للثيم الداكن
            self.main_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {bg_color};
                    border-radius: 12px;
                    border: 3px solid {accent_color}; 
                }}
            """)
            
            self.header.setStyleSheet(f"color: {accent_color}; background: transparent;")
            
            top_bar_qss = f"""
                QPushButton {{
                    background: {bg_color}; color: {accent_color};
                    border: 1px solid {border_color}; border-radius: 6px; 
                    font-weight: bold; font-size: 22px;
                }}
                QPushButton:hover {{ background: {border_color}; }}
                QComboBox {{
                    background: {bg_color}; color: {accent_color};
                    border: 1px solid {border_color}; border-radius: 6px; padding: 4px;
                    font-size: 15px; font-weight: bold;
                }}
                QComboBox::drop-down {{ border: none; width: 25px; }}
                QComboBox QAbstractItemView {{
                    background: {bg_color}; color: {text_color};
                    selection-background-color: {accent_color}; selection-color: #000;
                }}
            """
            
            cal_qss = f"""
                QCalendarWidget QWidget {{ background-color: {bg_color}; }}
                QCalendarWidget QTableView {{ gridline-color: {grid_line}; }} 
                QCalendarWidget QTableView QHeaderView::section {{
                    background-color: #022C22; color: {accent_color};
                    font-weight: bold; font-size: 14px; border: none; padding: 5px;
                }}
                QCalendarWidget QAbstractItemView:enabled {{ 
                    color: {text_color}; background-color: {bg_color}; 
                    selection-background-color: {accent_color}; selection-color: #000000; 
                    font-size: 16px; outline: none;
                }}
                QCalendarWidget QAbstractItemView:disabled {{ color: #475569; }}
            """
            btn_ok_qss = f"background: {accent_color}; color: #000000; border: none; border-radius: 8px; font-size: 16px; font-weight: bold;"
            btn_ok_hover = f"background: #34D399;"
            btn_cancel_qss = f"background: #1E293B; color: #F87171; border: 1px solid #7F1D1D; border-radius: 8px; font-size: 16px; font-weight: bold;"
            btn_cancel_hover = f"background: #7F1D1D; color: white;"
        else:
            # لون أبيض مائل للاخضرار (نعناعي هادئ جداً)
            bg_color = "#F0F8F3"  
            
            border_color = "#D1E7DD" 
            text_color = "#1E293B"
            accent_color = "#2563EB"
            
            # خطوط الشبكة داكنة وواضحة
            grid_line = "#94A3B8" 
            
            # 🆕 حدود أعرض قليلاً (2px) للثيم الفاتح
            self.main_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {bg_color};
                    border-radius: 12px;
                    border: 2px solid #10B981;
                }}
            """)
            
            self.header.setStyleSheet(f"color: {text_color}; background: transparent;")
            
            top_bar_qss = f"""
                QPushButton {{
                    background: #FFFFFF; color: {text_color};
                    border: 1px solid {border_color}; border-radius: 8px; 
                    font-weight: bold; font-size: 20px; 
                }}
                QPushButton:hover {{ background: #E8F5E9; color: {accent_color}; border-color: #A5D6A7; }}
                QComboBox {{
                    background: #FFFFFF; color: {text_color};
                    border: 1px solid {border_color}; border-radius: 8px; padding: 4px;
                    font-size: 15px; font-weight: bold;
                }}
                QComboBox:hover {{ background: #F1F5F9; }}
                QComboBox::drop-down {{ border: none; width: 25px; }}
                QComboBox QAbstractItemView {{
                    background: #FFFFFF; color: {text_color};
                    selection-background-color: {accent_color}; selection-color: #FFF;
                    border: 1px solid {border_color}; outline: none;
                }}
            """
            
            cal_qss = f"""
                QCalendarWidget QWidget {{ background-color: {bg_color}; }}
                QCalendarWidget QTableView {{ gridline-color: {grid_line}; }}
                QCalendarWidget QTableView QHeaderView::section {{
                    background-color: #E8F5E9; color: #475569;
                    font-weight: bold; font-size: 14px; border: none; 
                    padding: 8px; border-bottom: 2px solid {grid_line};
                }}
                QCalendarWidget QAbstractItemView:enabled {{ 
                    color: {text_color}; background-color: {bg_color}; 
                    selection-background-color: {accent_color}; selection-color: #FFFFFF; 
                    font-size: 16px; outline: none;
                }}
                QCalendarWidget QAbstractItemView:disabled {{ color: #CBD5E1; }}
            """
            btn_ok_qss = f"background: {accent_color}; color: #FFFFFF; border: none; border-radius: 8px; font-size: 16px; font-weight: bold;"
            btn_ok_hover = f"background: #3B82F6;"
            btn_cancel_qss = f"background: #FFFFFF; color: #EF4444; border: 1px solid #FCA5A5; border-radius: 8px; font-size: 16px; font-weight: bold;"
            btn_cancel_hover = f"background: #FEE2E2;"

        self.btn_prev.setStyleSheet(top_bar_qss)
        self.btn_next.setStyleSheet(top_bar_qss)
        self.month_combo.setStyleSheet(top_bar_qss)
        self.year_combo.setStyleSheet(top_bar_qss)
        
        self.calendar.setStyleSheet(cal_qss)
        
        fmt = self.calendar.headerTextFormat()
        fmt.setFontWeight(QFont.Bold)
        self.calendar.setHeaderTextFormat(fmt)

        self.btn_ok.setStyleSheet(f"QPushButton {{ {btn_ok_qss} }} QPushButton:hover {{ {btn_ok_hover} }}")
        self.btn_cancel.setStyleSheet(f"QPushButton {{ {btn_cancel_qss} }} QPushButton:hover {{ {btn_cancel_hover} }}")


# ============================================================
# حقل التاريخ المخصص (النص + الزر)
# ============================================================
class CustomDateEdit(QWidget):
    dateChanged = pyqtSignal()

    def __init__(self, parent=None, initial_date=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.current_date = initial_date or QDate.currentDate()
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.line_edit = QLineEdit()
        self.line_edit.setReadOnly(True)
        self.line_edit.setText(self.current_date.toString("yyyy-MM-dd"))

        self.btn = QPushButton("📅")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.clicked.connect(self.open_calendar)
        self.line_edit.mousePressEvent = self.open_calendar 

        layout.addWidget(self.line_edit, 1)
        layout.addWidget(self.btn)
        
        self._apply_theme()

    def _apply_theme(self):
        try:
            from ui import theme_manager
            is_dark = theme_manager.current() == "dark"
        except Exception:
            is_dark = False
            
        if is_dark:
            self.line_edit.setStyleSheet("QLineEdit { background: #050505; color: #10B981; border: 1px solid #064E3B; border-top-right-radius: 6px; border-bottom-right-radius: 6px; border-left: none; padding: 6px 10px; font-family: 'Segoe UI'; }")
            self.btn.setStyleSheet("QPushButton { background: #0A0A0A; color: #10B981; border: 1px solid #064E3B; border-top-left-radius: 6px; border-bottom-left-radius: 6px; padding: 6px 10px; font-size: 16px; } QPushButton:hover { background: #064E3B; }")
        else:
            self.line_edit.setStyleSheet("QLineEdit { background: white; color: #1E2A3A; border: 1px solid #E2E8F0; border-top-right-radius: 6px; border-bottom-right-radius: 6px; border-left: none; padding: 6px 10px; font-family: 'Segoe UI'; }")
            self.btn.setStyleSheet("QPushButton { background: #F4F6F9; color: #1E2A3A; border: 1px solid #E2E8F0; border-top-left-radius: 6px; border-bottom-left-radius: 6px; padding: 6px 10px; font-size: 16px; } QPushButton:hover { background: #E2E8F0; }")

    def open_calendar(self, event=None):
        dlg = DatePickerDialog(self, self.current_date)
        if dlg.exec_() == QDialog.Accepted:
            self.current_date = dlg.calendar.selectedDate()
            self.line_edit.setText(self.current_date.toString("yyyy-MM-dd"))
            self.dateChanged.emit()

    def get_date_string(self):
        return self.current_date.toString("yyyy-MM-dd")

    def set_date(self, qdate):
        self.current_date = qdate
        self.line_edit.setText(self.current_date.toString("yyyy-MM-dd"))
        self.dateChanged.emit()

    def setEnabled(self, enabled):
        super().setEnabled(enabled)
        self.line_edit.setEnabled(enabled)
        self.btn.setEnabled(enabled)