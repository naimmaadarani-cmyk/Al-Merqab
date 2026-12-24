# -*- coding: utf-8 -*-
"""
============================================================
  main_window_widgets.py
  ----------------------------------------------------------
  Widgets عامة مستخرجة من main_window.py:

      • Card              — إطار بظل وزوايا مدوّرة
      • MapBridge         — جسر إشارات بين Qt والخريطة (JS)
      • LoadingOverlay    — سبينر + شريط تقدم
      • NetworkMonitor    — QThread يفحص الاتصال دورياً
      • NetworkIndicator  — مؤشر قوة الواي فاي (رسم يدوي)
      • SidebarButton     — زر القائمة الجانبية

  ⚠️  لا يوجد منطق MainWindow هنا — هذه مكوّنات مستقلة.

  يعتمد على:
      • main_window_utils  (COLORS, FONT_FAMILY, fs)
============================================================
"""

import socket
import time
from pathlib import Path

from PyQt5.QtCore import (
    Qt, QTimer, QObject, pyqtSlot, pyqtSignal, QThread, QSize,
)
from PyQt5.QtGui import QColor, QPainter, QPen, QMovie
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QProgressBar,
    QGraphicsDropShadowEffect, QSizePolicy,
)

from .main_window_utils import COLORS, FONT_FAMILY, fs, apply_local_style

WAIT_GIF_PATH = Path(__file__).resolve().parent / "w_s.gif"


# ============================================================
#  Card — إطار بظل وزوايا مدوّرة
# ============================================================
class Card(QFrame):
    """إطار أبيض بظل خفيف — يُستخدم كحاوية بصرية."""

    def __init__(self, parent=None, radius=12):
        super().__init__(parent)
        self.setStyleSheet(f"""
            Card {{
                background-color: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: {radius}px;
            }}
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setXOffset(0)
        shadow.setYOffset(3)
        shadow.setColor(QColor(0, 0, 0, 25))
        self.setGraphicsEffect(shadow)


# ============================================================
#  MapBridge — جسر إشارات مع خريطة JS
# ============================================================
class MapBridge(QObject):
    """
    يستخدم مع QWebChannel لربط أحداث الخريطة (JS) بـ Qt.

    الإشارات:
        coords_picked(lat, lng)  — عند النقر على الخريطة
        person_clicked(person_id) — عند النقر على شخص
    """

    coords_picked = pyqtSignal(float, float)
    person_clicked = pyqtSignal(int)

    @pyqtSlot(float, float)
    def onMapClick(self, lat, lng):
        self.coords_picked.emit(lat, lng)

    @pyqtSlot(int)
    def onPersonClick(self, person_id):
        self.person_clicked.emit(person_id)


# ============================================================
#  LoadingOverlay — طبقة تحميل شفافة
# ============================================================
class LoadingOverlay(QWidget):
    """طبقة شفافة تعرض سبينر وشريط تقدم فوق النافذة الرئيسية."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self.setVisible(False)
        self._symbol_idx = 0
        self._symbols = ["⏳", "⌛"]
        self._message = "يرجى الانتظار"
        self._total = 0
        self._current = 0
        self._recent = []

        self.setAttribute(Qt.WA_NoSystemBackground, False)
        self.setFocusPolicy(Qt.StrongFocus)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(40, 40, 40, 40)

        self._box = QFrame()
        self._box.setObjectName("WaitBox")
        self._box.setMinimumSize(760, 480)
        box_layout = QVBoxLayout(self._box)
        box_layout.setAlignment(Qt.AlignCenter)
        box_layout.setSpacing(14)
        box_layout.setContentsMargins(30, 24, 30, 24)

        # 1) الرسالة الرئيسية في أعلى المستطيل الأسود (فوق الصورة)
        self._msg_label = QLabel(self._message)
        self._msg_label.setAlignment(Qt.AlignCenter)
        self._msg_label.setStyleSheet(f"""
            font-family: "Segoe UI";
            font-size: 22px;
            font-weight: bold;
            color: {COLORS.get('success', '#34D399')};
            background: transparent;
            border: none;
            padding: 6px 20px;
        """)
        box_layout.addWidget(self._msg_label)

        # 2) صورة الانتظار المتحركة (w_s.gif) — مع بديل إيموجي إن تعذّر تحميلها
        self._movie = QMovie(str(WAIT_GIF_PATH))
        self._gif_ok = bool(self._movie.isValid() and self._movie.frameCount())
        self._spinner_label = QLabel()
        self._spinner_label.setAlignment(Qt.AlignCenter)
        if self._gif_ok:
            self._movie.setScaledSize(QSize(360, 360))
            self._spinner_label.setMovie(self._movie)
            self._spinner_label.setStyleSheet(
                "background: transparent; border: none;")
        else:
            self._spinner_label.setText("⏳")
            self._spinner_label.setStyleSheet("""
                font-size: 80px; color: #34D399;
                background: transparent; border: none;
            """)
        box_layout.addWidget(self._spinner_label, alignment=Qt.AlignCenter)

        # 3) شريط التقدم
        self._progress_bar = QProgressBar()
        self._progress_bar.setFixedWidth(620)
        self._progress_bar.setFixedHeight(18)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setStyleSheet("""
            QProgressBar {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 9px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #10B981, stop:1 #34D399);
                border-radius: 9px;
            }
        """)
        self._progress_bar.setVisible(False)
        box_layout.addWidget(self._progress_bar, alignment=Qt.AlignCenter)

        # 4) العدّاد (5 / 100)
        self._counter_label = QLabel("")
        self._counter_label.setAlignment(Qt.AlignCenter)
        self._counter_label.setStyleSheet("""
            font-family: "Segoe UI";
            font-size: 18px;
            font-weight: bold;
            color: #A7F3D0;
            background: transparent;
        """)
        self._counter_label.setVisible(False)
        box_layout.addWidget(self._counter_label)

        # 5) العنصر الحالي
        self._current_item_label = QLabel("")
        self._current_item_label.setAlignment(Qt.AlignCenter)
        self._current_item_label.setStyleSheet("""
            font-family: "Segoe UI";
            font-size: 16px;
            color: #A7F3D0;
            background: rgba(6,78,59,0.35);
            border-radius: 10px;
            padding: 10px 24px;
            min-width: 400px;
        """)
        self._current_item_label.setVisible(False)
        box_layout.addWidget(self._current_item_label)

        # 6) آخر 3 عناصر
        self._recent_items = QLabel("")
        self._recent_items.setAlignment(Qt.AlignCenter)
        self._recent_items.setStyleSheet("""
            font-family: "Segoe UI";
            font-size: 12px;
            color: #94A3B8;
            background: transparent;
            padding: 4px;
        """)
        self._recent_items.setVisible(False)
        box_layout.addWidget(self._recent_items)

        layout.addWidget(self._box, alignment=Qt.AlignCenter)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._apply_box_border()

    def _apply_box_border(self):
        """خافة المستطيل تتبع لون الثيم النشط (فاتح/داكن/أزرق/مخصص)."""
        try:
            from ui import theme_manager
            current_theme = theme_manager.current()
        except Exception:
            current_theme = "light"
        if current_theme in ("light", "dark"):
            accent = (COLORS.get("editor_sidebar_color")
                      or COLORS.get("success", "#10B981"))
        elif current_theme == "corporate":
            accent = COLORS.get("primary", "#2563EB")
        else:
            accent = (COLORS.get("sidebar_bg")
                      or COLORS.get("editor_sidebar_color")
                      or COLORS.get("primary", "#10B981"))
        apply_local_style(self._box, f"""
            QFrame#WaitBox {{
                background-color: #000000;
                border: 2px solid {accent};
                border-radius: 16px;
            }}
        """)

    def _animate(self):
        self._symbol_idx = (self._symbol_idx + 1) % len(self._symbols)
        self._spinner_label.setText(self._symbols[self._symbol_idx])

    def start(self, message="يرجى الانتظار", total=0):
        """يبدأ العرض. إذا total > 0 يُظهر شريط التقدم."""
        self._message = message
        self._msg_label.setText(message)
        self._apply_box_border()
        self._total = total
        self._current = 0
        self._recent = []

        if total > 0:
            self._progress_bar.setMaximum(total)
            self._progress_bar.setValue(0)
            self._progress_bar.setVisible(True)
            self._counter_label.setText(f"0 / {total}   (0%)")
            self._counter_label.setVisible(True)
            self._current_item_label.setText("جارٍ التحضير...")
            self._current_item_label.setVisible(True)
            self._recent_items.setText("")
            self._recent_items.setVisible(True)
        else:
            self._progress_bar.setVisible(False)
            self._counter_label.setVisible(False)
            self._current_item_label.setVisible(False)
            self._recent_items.setVisible(False)

        if self.parentWidget():
            self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.setFocus()
        if self._gif_ok:
            self._movie.start()
        else:
            self._timer.start(280)
        QApplication.processEvents()

    def update_progress(self, current, total, current_name=""):
        """يحدّث شريط التقدم والاسم الحالي."""
        try:
            self._progress_bar.setMaximum(total)
            self._progress_bar.setValue(current)
            pct = int(current / total * 100) if total else 0
            self._counter_label.setText(
                f"{current} / {total}   ({pct}%)")

            if current_name:
                self._current_item_label.setText(
                    f"🗑️  {current_name}")
                self._recent.append(current_name)
                if len(self._recent) > 4:
                    self._recent = self._recent[-4:]
                done = self._recent[:-1]
                if done:
                    txt = "   ✓   ".join(
                        f"✓ {n}" for n in done[-3:])
                    self._recent_items.setText(txt)
                else:
                    self._recent_items.setText("")

            QApplication.processEvents()
        except Exception as e:
            print(f"[update_progress] {e}")

    def stop(self):
        self._timer.stop()
        if self._gif_ok:
            self._movie.stop()
        self.hide()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 191))
        super().paintEvent(event)


# ============================================================
#  NetworkMonitor — فحص الاتصال في الخلفية
# ============================================================
class NetworkMonitor(QThread):
    """QThread يفحص الاتصال بـ 1.1.1.1 كل ~5 ثوانٍ."""

    status_changed = pyqtSignal(bool, int)

    def __init__(self):
        super().__init__()
        self._running = True

    def run(self):
        while self._running:
            try:
                start_time = time.time()
                socket.create_connection(("1.1.1.1", 53), timeout=2)
                ping = int((time.time() - start_time) * 1000)
                self.status_changed.emit(True, ping)
            except Exception:
                self.status_changed.emit(False, -1)

            for _ in range(50):
                if not self._running:
                    break
                self.msleep(100)

    def stop(self):
        self._running = False
        self.wait()


# ============================================================
#  NetworkIndicator — مؤشر قوة الواي فاي (38×38)
# ============================================================
class NetworkIndicator(QWidget):
    """أيقونة صغيرة تُظهر حالة الاتصال (4 أعمدة بارتفاع متدرج)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._connected = None
        self._ping = -1
        self.setFixedSize(38, 38)
        self.setToolTip("جارٍ فحص الاتصال...")
        self.setStyleSheet("background: transparent;")

    def set_status(self, connected: bool, ping: int):
        self._connected = connected
        self._ping = ping
        if not connected:
            self.setToolTip("⚠️  لا يوجد اتصال بالإنترنت")
        else:
            if ping < 60:
                quality = "ممتاز"
            elif ping < 150:
                quality = "جيد"
            elif ping < 350:
                quality = "متوسط"
            else:
                quality = "ضعيف"
            self.setToolTip(f"✅  متصل — {quality}  ({ping}ms)")
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0

        if self._connected is None:
            painter.setPen(QPen(QColor("#CBD5E1"), 2))
            painter.setBrush(QColor("#F1F5F9"))
            painter.drawEllipse(int(cx) - 13, int(cy) - 13, 26, 26)
            painter.setPen(QPen(QColor("#94A3B8"), 2))
            painter.drawText(self.rect(), Qt.AlignCenter, "…")
            return

        if not self._connected:
            painter.setPen(QPen(QColor("#EF4444"), 2))
            painter.setBrush(QColor("#FEE2E2"))
            painter.drawEllipse(int(cx) - 14, int(cy) - 14, 28, 28)
            painter.setPen(QPen(QColor("#DC2626"), 2.5, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(int(cx) - 5, int(cy) - 5, int(cx) + 5, int(cy) + 5)
            painter.drawLine(int(cx) + 5, int(cy) - 5, int(cx) - 5, int(cy) + 5)
            return

        if self._ping < 60:
            bars, color = 4, QColor("#10B981")
        elif self._ping < 150:
            bars, color = 3, QColor("#84CC16")
        elif self._ping < 350:
            bars, color = 2, QColor("#F59E0B")
        else:
            bars, color = 1, QColor("#EF4444")

        bar_w, gap = 4, 2
        total_w = 4 * bar_w + 3 * gap
        start_x = cx - total_w / 2.0
        base_y = cy + 11
        heights = [7, 11, 15, 19]
        for i in range(4):
            bh = heights[i]
            x = start_x + i * (bar_w + gap)
            y = base_y - bh
            painter.setBrush(color if i < bars else QColor("#E2E8F0"))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(int(x), int(y), bar_w, bh, 1, 1)


# ============================================================
#  SidebarButton — زر القائمة الجانبية (قابل للطي)
# ============================================================
class SidebarButton(QPushButton):
    """زر القائمة الجانبية — مطابق لنسخة النسخة الأصلية بالضبط."""

    def __init__(self, icon, text, parent=None,
                 is_sub=False, is_section_header=False):
        super().__init__(parent)
        self.icon = icon
        self.text = text
        self.is_sub = is_sub
        self.is_section_header = is_section_header
        self.collapsed = False
        self._children_expanded = False

        self.setProperty("collapsed", False)
        self.setProperty("force_ltr", True)
        self.setLayoutDirection(Qt.LeftToRight)
        self.setObjectName("SidebarButton")
        if is_section_header:
            self.setObjectName("SidebarSection")

        self.setCheckable(not is_section_header)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(38 if is_sub else 44)

        self._update_text()
        self._refresh_style()

    def set_expanded(self, expanded):
        if self._children_expanded == expanded:
            return
        self._children_expanded = expanded
        self._update_text()

    def set_collapsed(self, collapsed):
        if self.collapsed == collapsed:
            return
        self.collapsed = collapsed
        self.setProperty("collapsed", collapsed)
        self._update_text()
        self._refresh_style()
        try:
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()
        except Exception:
            pass

    def _update_text(self):
        if self.collapsed:
            self.setText(self.icon)
            self.setToolTip(self.text)
            return
        if self.is_section_header:
            arrow = "▲" if self._children_expanded else "▼"
            self.setText(f"  {arrow}    {self.icon}    {self.text}")
        elif self.is_sub:
            self.setText(f"        {self.icon}    {self.text}")
        else:
            self.setText(f"  {self.icon}    {self.text}")
        self.setToolTip("")

    def _refresh_style(self):
        # محدد بمعرّف (ID) مطابق لمحددات قالب الثيم — حتى لا تتأثر القائمة
        # بإعادة تطبيق الـ QSS العام عند كل تبديل ثيم.
        sel = f"QPushButton#{self.objectName() or 'SidebarButton'}"
        if self.collapsed:
            icon_size = 23 if self.is_sub else 23
            apply_local_style(self, f"""
                {sel} {{
                    background-color: transparent;
                    color: {COLORS['text_on_dark']};
                    border: none; border-radius: 8px;
                    text-align: center; padding: 0;
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(icon_size)}px; font-weight: bold;
                }}
                {sel}:hover {{ background-color: {COLORS['sidebar_hover']}; }}
                {sel}:checked {{
                    background-color: {COLORS['sidebar_active']}; color: white;
                }}
            """)
            return

        if self.is_section_header:
            bg = "rgba(255,255,255,0.08)"
            font_size = fs(13)
            padding = "0 13px"
        elif self.is_sub:
            bg = "transparent"
            font_size = fs(13)
            padding = "0 0 0 30px"
        else:
            bg = "transparent"
            font_size = fs(13)
            padding = "0 13px"

        apply_local_style(self, f"""
            {sel} {{
                background-color: {bg};
                color: {COLORS['text_on_dark']};
                border: none; border-radius: 8px;
                text-align: left; padding: {padding};
                font-family: "{FONT_FAMILY}";
                font-size: {font_size}px; font-weight: bold;
            }}
            {sel}:hover {{ background-color: {COLORS['sidebar_hover']}; }}
            {sel}:checked {{
                background-color: {COLORS['sidebar_active']}; color: white;
            }}
        """)


# ============================================================
#  ما يُصدَّر عند  from ui.main_window_widgets import *
# ============================================================
__all__ = [
    "Card",
    "MapBridge",
    "LoadingOverlay",
    "NetworkMonitor",
    "NetworkIndicator",
    "SidebarButton",
]