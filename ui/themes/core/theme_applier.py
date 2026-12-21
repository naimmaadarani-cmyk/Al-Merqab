# -*- coding: utf-8 -*-
"""
============================================================
  theme_applier.py
------------------------------------------------------------
  مسؤول عن تطبيق الثيم على التطبيق بالكامل:
    1. تطبيق QSS الشامل على QApplication.
    2. تطبيق الخطوط والأبعاد (Typography) التي لا يدعمها QSS.
    3. إدارة سجل للعناصر (Registry) التي تحتاج لتحديث يدوي
       (مثل العناصر المرسومة بـ QPainter أو الجداول الديناميكية).
============================================================
"""

import weakref
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton
from PyQt5.QtGui import QFont

from .theme_compiler import compile_qss

class ThemeApplier:
    """مدير تطبيق الثيمات وإدارة العناصر الديناميكية."""

    def __init__(self):
        # نستخدم weakref لتجنب تسريب الذاكرة (لا نريد منع إغلاق النوافذ)
        self._registered_widgets = []
        self._callbacks = []

    def register_widget(self, widget: QWidget):
        """
        تسجيل عنصر يحتاج لتحديث يدوي عند تبديل الثيم.
        مثال: الرسم البياني، شجرة العائلة، أو عناصر مخصصة.
        """
        if widget is None:
            return
        # التحقق من عدم وجوده مسبقاً
        for ref in self._registered_widgets:
            if ref() is widget:
                return
        self._registered_widgets.append(weakref.ref(widget))

    def register_callback(self, fn):
        """تسجيل دالة تحديث ألوان على مستوى الوحدة (صفحات ثانوية)."""
        if callable(fn) and fn not in self._callbacks:
            self._callbacks.append(fn)

    def unregister_widget(self, widget: QWidget):
        """إزالة عنصر من السجل (يُستدعى عند حذف العنصر)."""
        self._registered_widgets = [
            ref for ref in self._registered_widgets 
            if ref() is not None and ref() is not widget
        ]

    def apply(self, app: QApplication, theme_data: dict):
        """
        تطبيق الثيم بالكامل (QSS + الخطوط).
        """
        if not theme_data:
            return False

        # 1. تطبيق QSS الشامل
        qss = compile_qss(theme_data)
        if app:
            app.setStyleSheet(qss)

        # 2. تطبيق الخطوط (Fonts)
        self._apply_typography(app, theme_data)

        # 3. وضع أزرار الصفحات (ملوّنة أو موحّدة)
        self._apply_button_mode(theme_data, app)

        # 4. تحديث العناصر المسجلة يدوياً
        self._update_registered_widgets(theme_data)

        return True

    def _apply_typography(self, app: QApplication, theme_data: dict):
        """تطبيق الخط الأساسي على مستوى التطبيق."""
        typo = theme_data.get("typography", {})
        if not typo:
            return

        family = typo.get("font_family", "Segoe UI")
        size = typo.get("font_size", 14)

        # إنشاء الخط وتطبيقه على مستوى التطبيق
        font = QFont(family)
        font.setPixelSize(int(size))
        
        if app:
            app.setFont(font)

    def _apply_button_mode(self, theme_data: dict, app: QApplication):
        """توحيد لون أزرار الصفحات أو إعادتها لألوانها الأصلية."""
        options = theme_data.get("button_options", {})
        unified = bool(options.get("unified", False))
        colors = theme_data.get("colors", {})
        color = colors.get("page_button_color") or colors.get("accent")
        try:
            from ui.cmd_theme import _ORIGINAL_SET_STYLE_SHEET
            original = _ORIGINAL_SET_STYLE_SHEET
        except Exception:
            original = None
        if original is None or app is None:
            return

        skip = {
            "WindowCtrl", "WindowClose", "SidebarButton", "SidebarSection",
            "ExitButton", "ThemeToggle", "SidebarToggle",
            "LoginIconBtn", "LoginClose", "LoginPrimary",
            "CloudSettingsBtn", "UploadBtn",
        }
        for top in app.topLevelWidgets():
            if getattr(top, "objectName", lambda: "")() == "ThemeEditor":
                continue
            for btn in top.findChildren(QPushButton):
                if btn.objectName() in skip:
                    continue
                if unified and color:
                    if not btn.property("_theme_orig_qss_valid"):
                        btn.setProperty("_theme_orig_qss", btn.styleSheet())
                        btn.setProperty("_theme_orig_qss_valid", True)
                    original(btn, f"""
                        QPushButton {{
                            background-color: {color}; color: #FFFFFF;
                            border: none; border-radius: 8px;
                            padding: 8px 16px; font-weight: bold;
                        }}
                    """)
                elif btn.property("_theme_orig_qss_valid"):
                    original(btn, btn.property("_theme_orig_qss") or "")
                    btn.setProperty("_theme_orig_qss_valid", False)

    def _update_registered_widgets(self, theme_data: dict):
        """تحديث العناصر التي لا يدعمها QSS تلقائياً."""
        # تنظيف المراجع الميتة
        active_refs = []
        for ref in self._registered_widgets:
            widget = ref()
            if widget is not None:
                active_refs.append(ref)
                # إذا كان العنصر يحتوي على دالة مخصصة لتحديث الثيم، نستدعيها
                if hasattr(widget, "apply_theme"):
                    try:
                        widget.apply_theme(theme_data)
                    except Exception as e:
                        print(f"[theme_applier] خطأ في تحديث عنصر: {e}")
                elif hasattr(widget, "apply_theme_colors"):
                    try:
                        widget.apply_theme_colors()
                    except Exception as e:
                        print(f"[theme_applier] خطأ في تحديث ألوان عنصر: {e}")
        
        self._registered_widgets = active_refs

        # دوال الوحدات المسجّلة (الصفحات الثانوية)
        for fn in self._callbacks:
            try:
                fn()
            except Exception as e:
                print(f"[theme_applier] خطأ في تحديث صفحة ثانوية: {e}")

# إنشاء نسخة عالمية (Singleton) لاستخدامها في كل مكان
applier = ThemeApplier()

# ============================================================
#  دوال مساعدة للاستدعاء السريع (Wrapper Functions)
# ============================================================
def apply_theme(theme_data: dict, app: QApplication = None):
    """دالة مختصرة لتطبيق الثيم."""
    if app is None:
        app = QApplication.instance()
    return applier.apply(app, theme_data)

def register_dynamic_widget(widget: QWidget):
    """دالة مختصرة لتسجيل عنصر ديناميكي."""
    applier.register_widget(widget)


def register_theme_callback(fn):
    """دالة مختصرة لتسجيل دالة تحديث ألوان لصفحة ثانوية."""
    applier.register_callback(fn)