# -*- coding: utf-8 -*-
"""
============================================================
  pagination_widget.py
  ----------------------------------------------------------
  🆕 التعديل: دعم الثيم الداكن (أسود وأخضر) والفاتح (أبيض وأسود) ديناميكياً.
============================================================
"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QComboBox
)

# 🆕 استيراد آمن لدالة تطبيق الأنماط
try:
    from ui.main_window_utils import apply_local_style
except ImportError:
    def apply_local_style(widget, css):
        widget.setStyleSheet(css)

FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
def fs(s): return round(s * FONT_SCALE)


class PaginationBar(QFrame):
    """شريط تنقل بين الصفحات يتكيف مع الثيم."""

    page_changed      = pyqtSignal(int)   # فهرس الصفحة الجديد (0-based)
    page_size_changed = pyqtSignal(int)   # حجم الصفحة الجديد

    DEFAULT_SIZES = (25, 50, 100, 200)

    def __init__(self, page_size: int = 50, parent=None):
        super().__init__(parent)
        self._page_size = page_size
        self._current_page = 0
        self._total_items = 0
        self._total_pages = 1

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        # ─── أزرار التنقل ───
        self.first_btn = QPushButton("⏭️ الأولى")
        self.first_btn.setCursor(Qt.PointingHandCursor)
        self.first_btn.clicked.connect(lambda: self._go_to(0))
        layout.addWidget(self.first_btn)

        self.prev_btn = QPushButton("▶️ السابقة")
        self.prev_btn.setCursor(Qt.PointingHandCursor)
        self.prev_btn.clicked.connect(lambda: self._go_to(self._current_page - 1))
        layout.addWidget(self.prev_btn)

        # ─── معلومات الصفحة ───
        self.info_lbl = QLabel("")
        self.info_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.info_lbl)

        self.next_btn = QPushButton("التالية ◀️")
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.clicked.connect(lambda: self._go_to(self._current_page + 1))
        layout.addWidget(self.next_btn)

        self.last_btn = QPushButton("الأخيرة ⏮️")
        self.last_btn.setCursor(Qt.PointingHandCursor)
        self.last_btn.clicked.connect(lambda: self._go_to(self._total_pages - 1))
        layout.addWidget(self.last_btn)

        layout.addStretch()

        # ─── حجم الصفحة ───
        self.size_lbl = QLabel("لكل صفحة:")
        layout.addWidget(self.size_lbl)

        self.size_combo = QComboBox()
        for s in self.DEFAULT_SIZES:
            self.size_combo.addItem(str(s), s)
        idx = self.size_combo.findData(page_size)
        if idx >= 0:
            self.size_combo.setCurrentIndex(idx)
        self.size_combo.currentIndexChanged.connect(self._on_size_changed)
        layout.addWidget(self.size_combo)

        # 🆕 تطبيق ألوان الثيم عند البناء
        self._apply_theme_styles()
        self.update_info(0)

    # --------------------------------------------------------
    def _apply_theme_styles(self):
        """يحدد الألوان بناءً على الثيم الحالي (داكن أو فاتح)."""
        try:
            from ui import theme_manager
            is_dark = theme_manager.current() == "dark"
        except Exception:
            is_dark = False

        if is_dark:
            # ─── ألوان الثيم الداكن (أسود وأخضر) ───
            bg = "#000000"
            border = "#064E3B"
            text = "#10B981"
            info_bg = "#022C22"
            
            btn_bg = "#0A0A0A"
            btn_hover = "#064E3B"
            btn_pressed = "#10B981"
            btn_text = "#10B981"
            btn_disabled_bg = "#0A0A0A"
            btn_disabled_text = "#475569"
            
            combo_bg = "#0A0A0A"
            combo_border = "#064E3B"
            combo_text = "#10B981"
        else:
            # ─── ألوان الثيم الفاتح (أبيض وأسود) ───
            bg = "#FFFFFF"
            border = "#E2E8F0"
            text = "#1E2A3A"
            info_bg = "#DBEAFE"
            
            # الأزرار نبقها زرقاء لتتناسب مع التصميم الفاتح
            btn_bg = "#2563EB"
            btn_hover = "#3B82F6"
            btn_pressed = "#1D4ED8"
            btn_text = "#FFFFFF"
            btn_disabled_bg = "#CBD5E1"
            btn_disabled_text = "#94A3B8"
            
            combo_bg = "#FFFFFF"
            combo_border = "#E2E8F0"
            combo_text = "#1E2A3A"

        # 1. الخلفية الرئيسية للشريط
        apply_local_style(self, f"""
            PaginationBar {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 8px;
            }}
        """)

        # 2. نصوص معلومات الصفحة
        apply_local_style(self.info_lbl, f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
            color: {text if is_dark else "#2563EB"};
            background-color: {info_bg};
            border-radius: 6px;
            padding: 6px 16px;
        """)

        # 3. كلمة "لكل صفحة"
        apply_local_style(self.size_lbl, f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            color: {text};
        """)

        # 4. القائمة المنسدلة
        apply_local_style(self.size_combo, f"""
            QComboBox {{
                background: {combo_bg}; border: 1px solid {combo_border};
                border-radius: 6px; padding: 5px 10px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {combo_text};
                min-width: 70px;
            }}
            QComboBox QAbstractItemView {{
                background: {combo_bg};
                border: 1px solid {combo_border};
                selection-background-color: {btn_bg};
                selection-color: {btn_text};
            }}
        """)

        # 5. الأزرار
        btn_qss = f"""
            QPushButton {{
                background-color: {btn_bg}; color: {btn_text}; border: 1px solid {border if is_dark else "none"};
                border-radius: 6px; padding: 6px 14px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {btn_hover}; color: {"#FFFFFF" if not is_dark else btn_text}; }}
            QPushButton:pressed {{ background-color: {btn_pressed}; color: {"#000000" if is_dark else "#FFFFFF"}; }}
            QPushButton:disabled {{ background-color: {btn_disabled_bg}; color: {btn_disabled_text}; border-color: transparent; }}
        """
        for btn in [self.first_btn, self.prev_btn, self.next_btn, self.last_btn]:
            apply_local_style(btn, btn_qss)

    # --------------------------------------------------------
    def _go_to(self, page: int):
        if page < 0 or page >= self._total_pages:
            return
        if page == self._current_page:
            return
        self._current_page = page
        self.update_info(self._total_items)
        self.page_changed.emit(page)

    def _on_size_changed(self):
        new_size = self.size_combo.currentData()
        if not new_size or new_size == self._page_size:
            return
        self._page_size = new_size
        self._current_page = 0
        self.update_info(self._total_items)
        self.page_size_changed.emit(new_size)

    def reset(self, total_items: int):
        """يُستدعى عند تغيير الفلاتر — يعود للصفحة الأولى."""
        self._current_page = 0
        self.update_info(total_items)
        self.page_changed.emit(0)

    def update_info(self, total_items: int):
        """يحدّث المعلومات والأزرار حسب العدد الكلي."""
        self._total_items = max(0, total_items)
        self._total_pages = max(
            1,
            (self._total_items + self._page_size - 1) // self._page_size
        )
        if self._current_page >= self._total_pages:
            self._current_page = self._total_pages - 1
        if self._current_page < 0:
            self._current_page = 0

        if self._total_items == 0:
            self.info_lbl.setText("لا توجد بيانات")
        else:
            start = self._current_page * self._page_size + 1
            end = min(
                (self._current_page + 1) * self._page_size,
                self._total_items,
            )
            self.info_lbl.setText(
                f"صفحة {self._current_page + 1} من {self._total_pages}"
                f"   ({start}-{end} من {self._total_items})"
            )

        at_first = self._current_page <= 0
        at_last  = self._current_page >= self._total_pages - 1

        self.first_btn.setEnabled(not at_first)
        self.prev_btn.setEnabled(not at_first)
        self.next_btn.setEnabled(not at_last)
        self.last_btn.setEnabled(not at_last)

    def current_page(self) -> int:
        return self._current_page

    def page_size(self) -> int:
        return self._page_size

    def page_slice(self, items: list) -> list:
        """يعيد شريحة الصفحة الحالية من قائمة العناصر."""
        start = self._current_page * self._page_size
        return items[start:start + self._page_size]