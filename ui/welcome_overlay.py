# -*- coding: utf-8 -*-
"""
============================================================
  welcome_overlay.py
  ----------------------------------------------------------
  طبقة ترحيب ذكية تُظهر صورة m.png:

      • عند بدء التطبيق (initial mode)
        - تبقى حتى يختار المستخدم صفحة من Sidebar
        - لا تحجب Sidebar

      • بعد 5 دقائق من الخمول (idle mode)
        - تظهر فوق الصفحة الحالية
        - تختفي عند أي نشاط (ماوس/كيبورد)
        - النقر الأول لا يُنفَّذ على العناصر تحتها

  ⚠️  الطبقة لا تُوقف عمل الصفحة تحتها (مجرد رسم فوقها)
  ⚠️  تتكيف تلقائياً مع تغيير حجم المحتوى (إخفاء/إظهار Sidebar)

  يعتمد على:
      • main_window_utils  (FONT_FAMILY)
============================================================
"""

from pathlib import Path

from PyQt5.QtCore import (
    Qt, QTimer, QEvent, QPoint,
)
from PyQt5.QtGui import (
    QColor, QPainter, QPixmap, QFont,
)
from PyQt5.QtWidgets import (
    QWidget, QApplication,
)

from .main_window_utils import FONT_FAMILY


# ============================================================
#  الإعدادات
# ============================================================
IDLE_TIMEOUT_MS = 5 * 60 * 1000        # 5 دقائق
WELCOME_IMAGE_NAME = "m.png"           # اسم الصورة داخل مجلد ui/


# ============================================================
#  WelcomeOverlay
# ============================================================
class WelcomeOverlay(QWidget):
    """
    طبقة ترحيب تظهر عند بدء التطبيق وعند الخمول.

    المعاملات:
        parent           : MainWindow (أو أي QWidget حاوٍ)
        content_widget   : الـ QStackedWidget الذي تُغطيه الطبقة
                           (يجب تمريره لتحديد الموضع بدقة، لا يغطي Sidebar)
    """

    def __init__(self, parent=None, content_widget=None):
        super().__init__(parent)

        self._content_widget = content_widget
        self._initial_mode = False
        self._active = False           # هل النظام جاهز؟ (يُفعّل بعد show_initial)
        self._pixmap = QPixmap()

        # ─── تحميل الصورة ───
        img_path = Path(__file__).resolve().parent / WELCOME_IMAGE_NAME
        if img_path.exists():
            self._pixmap = QPixmap(str(img_path))
            if self._pixmap.isNull():
                print(f"[WelcomeOverlay] ⚠️ m.png موجودة لكن فاشلة في التحميل")
        else:
            print(f"[WelcomeOverlay] ⚠️ m.png غير موجودة في: {img_path}")

        # ─── إعدادات المظهر ───
        self.setStyleSheet("background: transparent;")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setVisible(False)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.ArrowCursor)

        # ─── مؤقت الخمول ───
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.setInterval(IDLE_TIMEOUT_MS)
        self._idle_timer.timeout.connect(self._on_idle_timeout)

        # ─── مراقبة النشاط العام (على مستوى التطبيق) ───
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

        # ─── مراقبة تغيير حجم المحتوى (Sidebar collapse/expand) ───
        if self._content_widget is not None:
            self._content_widget.installEventFilter(self)

    # ========================================================
    #  واجهة التحكم (تُستدعى من MainWindow)
    # ========================================================
    def show_initial(self):
        """
        يُستدعى عند بدء التطبيق — تظهر الطبقة وتبقى
        حتى يختار المستخدم صفحة (عبر dismiss_initial).
        """
        self._active = True
        self._initial_mode = True
        self._idle_timer.stop()
        self._show_overlay()

    def dismiss_initial(self):
        """
        يُستدعى عند اختيار المستخدم صفحة من Sidebar —
        تُخفى الطبقة ويبدأ مؤقت الخمول.
        """
        if not self._initial_mode:
            return
        self._initial_mode = False
        self.hide()
        self._idle_timer.start()

    def refresh_position(self):
        """يُستدعى عند تغيير حجم النافذة أو المحتوى — لإعادة ضبط موضع الطبقة."""
        if self.isVisible():
            self._show_overlay()

    # ========================================================
    #  منطق الخمول
    # ========================================================
    def _on_idle_timeout(self):
        """يُستدعى بعد 5 دقائق من عدم النشاط."""
        if not self._initial_mode:
            self._show_overlay()

    def _show_overlay(self):
        """يضع الطبقة فوق مساحة المحتوى ويجعلها مرئية."""
        p = self.parentWidget()
        if p is None:
            return

        # تحديد الموضع: فوق content_widget إن مُرِّر، وإلا فوق النافذة كلها
        if self._content_widget is not None:
            try:
                top_left = self._content_widget.mapTo(p, QPoint(0, 0))
                self.setGeometry(
                    top_left.x(), top_left.y(),
                    self._content_widget.width(),
                    self._content_widget.height(),
                )
            except Exception as e:
                print(f"[WelcomeOverlay] _show_overlay position: {e}")
                self.setGeometry(p.rect())
        else:
            self.setGeometry(p.rect())

        self.raise_()
        self.show()
        self.setFocus()

    # ========================================================
    #  الرسم — الصورة تملأ المساحة بالكامل دون فراغات
    # ========================================================
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.Antialiasing, True)

        # خلفية احتياطية (تظهر فقط إذا فشل التحميل)
        painter.fillRect(self.rect(), QColor(15, 23, 42))

        if not self._pixmap.isNull():
            # تحجيم لملء المساحة بالكامل مع الحفاظ على النسبة (قص الزائد)
            scaled = self._pixmap.scaled(
                self.size(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            # تمركز: القص يحدث بالتساوي من الجهتين
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)
        else:
            # احتياط: نص بديل
            painter.setPen(QColor("white"))
            f = QFont(FONT_FAMILY)
            f.setPixelSize(28)
            f.setBold(True)
            painter.setFont(f)
            painter.drawText(
                self.rect(), Qt.AlignCenter,
                f"⚠️  {WELCOME_IMAGE_NAME} غير موجودة\n"
                f"ضع الصورة في: ui/{WELCOME_IMAGE_NAME}"
            )

    # ========================================================
    #  التفاعل مع الطبقة نفسها
    # ========================================================
    def mousePressEvent(self, event):
        self._on_user_activity()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        self._on_user_activity()
        super().mouseMoveEvent(event)

    def keyPressEvent(self, event):
        self._on_user_activity()
        super().keyPressEvent(event)

    def _on_user_activity(self):
        """عند نشاط داخل الطبقة نفسها (وضع idle فقط)."""
        if self._initial_mode:
            return
        if self.isVisible():
            self.hide()
        self._idle_timer.start()

    # ========================================================
    #  مراقبة النشاط العام + تغيير حجم المحتوى
    # ========================================================
    def eventFilter(self, obj, event):
        """
        يلتقط أحداث التطبيق كاملة. يستخدم لـ:

          1. إخفاء الطبقة عند النشاط (وضع idle)
          2. ابتلاع أول حدث عند إخفاء الطبقة
          3. تحديث موضع الطبقة عند تغيير حجم self._content_widget
             (عند إخفاء/إظهار Sidebar)
        """
        et = event.type()
        # تجاهل سريع لكل حدث غير معني قبل أي معالجة (أداء)
        interesting = (
            QEvent.Resize, QEvent.MouseMove, QEvent.MouseButtonPress,
            QEvent.MouseButtonDblClick, QEvent.KeyPress, QEvent.Wheel,
            QEvent.TouchBegin,
        )
        if et not in interesting:
            return False

        # ═══ 1) تغيير حجم المحتوى (Sidebar collapse/expand) ═══
        if (self._content_widget is not None
                and obj is self._content_widget
                and et == QEvent.Resize):
            if self.isVisible():
                self.refresh_position()
            return False   # لا نبتلع الحدث — نتركه يصل للـ stack

        if not self._active:
            return False

        # ─── في الوضع الابتدائي: لا تفعل شيئاً ───
        if self._initial_mode:
            return False

        # ─── في وضع الخمول: أعد تشغيل المؤقت وابتلع الحدث إن كانت الطبقة ظاهرة ───
        if self.isVisible():
            self.hide()
            self._idle_timer.start()
            return True   # ← ابتلاع الحدث

        # ─── الطبقة مخفية: فقط أعد تشغيل المؤقت ───
        if self._idle_timer.isActive():
            self._idle_timer.start()
        return False


# ============================================================
#  ما يُصدَّر
# ============================================================
__all__ = [
    "WelcomeOverlay",
    "IDLE_TIMEOUT_MS",
    "WELCOME_IMAGE_NAME",
]