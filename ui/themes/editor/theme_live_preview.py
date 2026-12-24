# -*- coding: utf-8 -*-
"""
============================================================
  theme_live_preview.py
------------------------------------------------------------
  نافذة معاينة شاملة (Full Mockup).
  تبني نسخة وهمية من واجهة البرنامج الرئيسية (شريط علوي،
  قائمة جانبية، بطاقات، جدول) وتطبق عليها الثيم الجديد.
  هذا يسمح للمستخدم برؤية النتيجة النهائية داخل المحرر.
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QLineEdit, QScrollArea
)

# نستورد المترجم لتحويل بيانات الثيم إلى QSS
from ..core.theme_compiler import compile_qss


class ThemeLivePreview(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LivePreviewRoot")
        self._build_mock_ui()

    def _build_mock_ui(self):
        """بناء الواجهة الوهمية التي تشبه البرنامج الحقيقي"""
        self.setStyleSheet("background-color: #1E293B; border-radius: 8px;")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ═══════════════════════════════════════════════════
        # 1. الشريط العلوي (Mock TitleBar)
        # ═══════════════════════════════════════════════════
        title_bar = QFrame()
        title_bar.setObjectName("TitleBar")
        title_bar.setFixedHeight(50)
        tb_layout = QHBoxLayout(title_bar)
        tb_layout.setContentsMargins(15, 0, 15, 0)
        
        lbl_logo = QLabel("🌳")
        lbl_logo.setStyleSheet("font-size: 20px; background: transparent;")
        tb_layout.addWidget(lbl_logo)
        
        lbl_title = QLabel("المِرقاب")
        lbl_title.setObjectName("BarTitle")
        lbl_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        tb_layout.addWidget(lbl_title)
        tb_layout.addStretch()
        
        # أزرار تحكم وهمية
        lbl_theme = QLabel("👑")
        lbl_theme.setStyleSheet("font-size: 16px; margin: 0 10px;")
        tb_layout.addWidget(lbl_theme)
        
        btn_close = QPushButton("✕")
        btn_close.setObjectName("WindowClose")
        btn_close.setFixedSize(30, 30)
        tb_layout.addWidget(btn_close)
        
        main_layout.addWidget(title_bar)

        # ═══════════════════════════════════════════════════
        # 2. الجسم (Sidebar + Content)
        # ═══════════════════════════════════════════════════
        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # --- القائمة الجانبية (Sidebar) ---
        sidebar = QFrame()
        sidebar.setObjectName("SidebarPanel")
        sidebar.setFixedWidth(180)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(10, 15, 10, 15)
        sb_layout.setSpacing(5)
        
        lbl_menu = QLabel("القائمة")
        lbl_menu.setObjectName("SidebarTitle")
        lbl_menu.setStyleSheet("font-size: 11px; font-weight: bold;")
        sb_layout.addWidget(lbl_menu)
        
        # أزرار القائمة الوهمية
        for text, icon in [("الأشخاص", "👥"), ("العائلات", "🏠"), ("الفعاليات", "📅")]:
            btn = QPushButton(f"{icon}  {text}")
            btn.setObjectName("SidebarButton")
            btn.setStyleSheet("text-align: right; padding: 8px;")
            sb_layout.addWidget(btn)
            
        sb_layout.addStretch()
        
        # زر خروج وهمي
        btn_exit = QPushButton("🚪  خروج")
        btn_exit.setObjectName("ExitButton")
        btn_exit.setStyleSheet("text-align: right; padding: 8px;")
        sb_layout.addWidget(btn_exit)
        
        body_layout.addWidget(sidebar)

        # --- منطقة المحتوى (Content) ---
        content = QWidget()
        content.setObjectName("PreviewContentArea")
        content.setStyleSheet("background-color: transparent;")
        c_layout = QVBoxLayout(content)
        c_layout.setContentsMargins(20, 20, 20, 20)
        c_layout.setSpacing(15)

        # عنوان الصفحة
        lbl_page_title = QLabel("👥 الأشخاص")
        lbl_page_title.setObjectName("PageTitle")
        lbl_page_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        c_layout.addWidget(lbl_page_title)

        # بطاقة البحث
        search_card = QFrame()
        search_card.setObjectName("Card")
        sc_layout = QHBoxLayout(search_card)
        sc_layout.setContentsMargins(15, 15, 15, 15)
        
        line_edit = QLineEdit()
        line_edit.setPlaceholderText("بحث عن شخص...")
        sc_layout.addWidget(line_edit)
        
        btn_search = QPushButton("بحث")
        btn_search.setObjectName("PrimaryBtn")
        sc_layout.addWidget(btn_search)
        
        c_layout.addWidget(search_card)

        # جدول وهمي
        table = QTableWidget(3, 3)
        table.setHorizontalHeaderLabels(["الاسم", "رقم السجل", "الهاتف"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        
        # بيانات وهمية
        data = [("محمد أحمد", "123", "03123456"), 
                ("علي محمود", "456", "03765432"), 
                ("فاطمة خالد", "789", "03987654")]
        for r, row_data in enumerate(data):
            for c, val in enumerate(row_data):
                table.setItem(r, c, QTableWidgetItem(val))
                
        c_layout.addWidget(table)
        
        body_layout.addWidget(content, 1)
        main_layout.addLayout(body_layout, 1)

    def update_theme(self, theme_data: dict):
        """
        تحديث المعاينة الشاملة بالثيم الجديد.
        نقوم بتوليد الـ QSS وتطبيقه على هذا الإطار فقط.
        """
        if not theme_data:
            return
            
        qss = compile_qss(theme_data)
        # تطبيق الـ QSS على هذا الـ widget فقط (وأبنائه)
        # هذا يعزل المعاينة عن باقي واجهة المحرر
        self.setStyleSheet(qss)


# ============================================================
#  للتجربة المباشرة
# ============================================================
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    from ..core.theme_loader import load_theme

    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)

    window = ThemeLivePreview()
    window.resize(800, 600)
    
    # تحميل ثيم الفخامة المؤسسية وتطبيقه على المعاينة
    theme = load_theme("corporate")
    if theme:
        window.update_theme(theme)
        
    window.setWindowTitle("معاينة الثيم - اختبار")
    window.show()
    sys.exit(app.exec_())