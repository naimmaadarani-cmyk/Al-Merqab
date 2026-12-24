# -*- coding: utf-8 -*-
"""
============================================================
  login_window.py  (تصميم أبيض نظيف + لمسات أخضر داكن)
  ----------------------------------------------------------
  - الخلفية بيضاء شفافة (اللون الأول).
  - الأخضر الداكن لمسات فقط (اللون الثاني).
  - ظهور تدريجي + خطوط مكبّرة.
  - يستخدم شعار Logo.png من مجلد ui.
============================================================
"""

import sys
from pathlib import Path

from PyQt5.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve
)
from PyQt5.QtGui import QColor, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QDialog, QFrame, QLabel, QLineEdit,
    QMessageBox, QPushButton,
    QGraphicsDropShadowEffect
)

from services.user_service import user_service


# ============================================================
#  الألوان (أبيض أولاً + أخضر داكن كلون ثانوي)
# ============================================================
COLORS = {
    # الخلفية الرئيسية — أبيض نظيف
    "bg":             "rgba(255, 255, 255, 250)",
    "bg_soft":        "rgba(240, 245, 242, 250)",

    # الأخضر الداكن (لمسات)
    "green_dark":     "#065F46",   # أخضر داكن جدًا
    "green":          "#047857",   # أخضر داكن
    "green_hover":    "#059669",   # أخضر متوسط عند المرور
    "green_light":    "rgba(6, 95, 70, 0.08)",

    # الحدود
    "border":         "rgba(6, 95, 70, 0.20)",
    "border_focus":   "rgba(6, 95, 70, 0.85)",

    # النصوص
    "text":           "#0F172A",
    "text_muted":     "#64748B",

    # زر الدخول (أخضر داكن)
    "btn_bg":         "#065F46",
    "btn_bg_hover":   "#047857",
    "btn_bg_pressed": "#064E3B",
    "btn_text":       "#FFFFFF",

    # إغلاق
    "danger":         "#EF4444",

    # لون الظل (يُستبدل حسب الثيم)
    "shadow_rgb":     (6, 95, 70),
    "frame_border":   "rgba(6, 95, 70, 40)",
    "btn_disabled_bg": "rgba(6, 95, 70, 100)",
    "soft_panel":     "rgba(6, 95, 70, 15)",
    "input_bg":       "#FFFFFF",
}


_DARK_LOGIN_PALETTE = {
    "bg": "rgba(10, 10, 10, 250)",
    "bg_soft": "rgba(20, 20, 20, 250)",
    "green_dark": "#10B981",
    "green": "#10B981",
    "green_hover": "#34D399",
    "green_light": "rgba(16, 185, 129, 0.10)",
    "border": "#064E3B",
    "border_focus": "#10B981",
    "text": "#E2E8F0",
    "text_muted": "#9AA0A6",
    "btn_bg": "#064E3B",
    "btn_bg_hover": "#065F46",
    "btn_bg_pressed": "#022C22",
    "shadow_rgb": (0, 0, 0),
    "frame_border": "#064E3B",
    "btn_disabled_bg": "rgba(16, 185, 129, 60)",
    "soft_panel": "rgba(16, 185, 129, 18)",
    "input_bg": "#000000",
}

_BLUE_LOGIN_PALETTE = {
    "bg": "rgba(255, 255, 255, 250)",
    "bg_soft": "rgba(232, 242, 255, 250)",
    "green_dark": "#1E40AF",
    "green": "#2563EB",
    "green_hover": "#1D4ED8",
    "green_light": "rgba(37, 99, 235, 0.08)",
    "border": "rgba(37, 99, 235, 0.25)",
    "border_focus": "#1D4ED8",
    "text": "#0B1930",
    "text_muted": "#5B7BBF",
    "btn_bg": "#1D4ED8",
    "btn_bg_hover": "#2563EB",
    "btn_bg_pressed": "#1E40AF",
    "shadow_rgb": (37, 99, 235),
    "frame_border": "rgba(37, 99, 235, 55)",
    "btn_disabled_bg": "rgba(37, 99, 235, 60)",
    "soft_panel": "rgba(37, 99, 235, 15)",
    "input_bg": "#FFFFFF",
}


def _palette_for_current_theme():
    """لوحة نافذة الدخول حسب الثيم الفعّال."""
    try:
        from ui import theme_manager
        current = theme_manager.current()
    except Exception:
        return {}
    if current == "dark":
        return _DARK_LOGIN_PALETTE
    if current == "corporate":
        return _BLUE_LOGIN_PALETTE
    return {}


def _fixed_style(widget, qss):
    """نمط الدخول يُطبَّق كما هو، دون تحويل ألوان الثيم العام."""
    try:
        from ui.cmd_theme import _ORIGINAL_SET_STYLE_SHEET
        if _ORIGINAL_SET_STYLE_SHEET is not None:
            _ORIGINAL_SET_STYLE_SHEET(widget, qss)
            return
    except Exception:
        pass
    _fixed_style(widget, qss)


FONT_FAMILY = "Segoe UI"

# مسار الشعار
LOGO_PATH = Path(__file__).resolve().parent / "Logo.png"


# ============================================================
#  النافذة
# ============================================================
class LoginWindow(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.user_data = None
        self.old_pos = None
        self.colors = dict(COLORS)
        self.colors.update(_palette_for_current_theme())
        try:
            from ui import theme_manager
            self._center_inputs = theme_manager.current() == "dark"
        except Exception:
            self._center_inputs = False

        self.setWindowTitle("تسجيل الدخول")
        self.setFixedSize(460, 670)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setLayoutDirection(Qt.RightToLeft)

        self.setup_ui()
        self._start_fade_in()

    # ========================================================
    def setup_ui(self):
        # ── الإطار الرئيسي — خلفية بيضاء ──
        self.main_frame = QFrame(self)
        self.main_frame.setGeometry(15, 15, 430, 640)
        _fixed_style(self.main_frame, f"""
            QFrame {{
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 {self.colors['bg']},
                    stop:1 {self.colors['bg_soft']}
                );
                border: 1.5px solid {self.colors['frame_border']};
                border-radius: 24px;
            }}
        """)

        # ظل ناعم أخضر داكن
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(55)
        shadow.setXOffset(0)
        shadow.setYOffset(12)
        shadow.setColor(QColor(*self.colors['shadow_rgb'], 90))
        self.main_frame.setGraphicsEffect(shadow)

        # ═══ الشعار ═══
        logo = QLabel(self.main_frame)
        logo.setGeometry(0, 30, 430, 175)
        logo.setAlignment(Qt.AlignCenter)
        _fixed_style(logo, "background: transparent; border: none;")

        pix_loaded = False
        try:
            if LOGO_PATH.exists():
                pix = QPixmap(str(LOGO_PATH))
                if not pix.isNull():
                    pix = pix.scaled(
                        170, 170,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                    logo.setPixmap(pix)
                    pix_loaded = True
        except Exception:
            pix_loaded = False

        if not pix_loaded:
            logo.setText("🌳")
            _fixed_style(logo, 
                "font-size: 120px; background: transparent; border: none;"
            )

        # ═══ العنوان — أخضر داكن ═══
        title = QLabel("المِرقاب", self.main_frame)
        title.setGeometry(0, 220, 430, 50)
        title.setAlignment(Qt.AlignCenter)
        _fixed_style(title, f"""
            color: {self.colors['green_dark']};
            font-size: 26px;
            font-weight: bold;
            font-family: "{FONT_FAMILY}";
            background: transparent;
            border: none;
        """)

        try:
            from ui.cloud_settings_page import load_app_settings
            _cfg = load_app_settings()
        except Exception:
            _cfg = {}
        _subtitle_text = (
            _cfg.get("login_subtitle")
            or "🌳منصة لإدارة البيانات والعلاقات والفعاليات🌳"
        )
        subtitle = QLabel(_subtitle_text, self.main_frame)
        subtitle.setGeometry(0, 268, 430, 30)
        subtitle.setAlignment(Qt.AlignCenter)
        _fixed_style(subtitle, f"""
            color: {self.colors['text_muted']};
            font-size: 15px;
            font-family: "{FONT_FAMILY}";
            background: transparent;
            border: none;
        """)

        # خط فاصل زخرفي أخضر
        divider = QFrame(self.main_frame)
        divider.setGeometry(160, 312, 110, 3)
        _fixed_style(divider, f"""
            background-color: {self.colors['green']};
            border-radius: 2px;
        """)

        # ═══ نمط الحقول (أبيض مع حدود رمادية، أخضر عند التركيز) ═══
        text_align = "text-align: center;" if self._center_inputs else ""
        input_style = f"""
            QLineEdit {{
                {text_align}
                background-color: {self.colors['input_bg']};
                border: 1.5px solid {self.colors['border']};
                border-radius: 12px;
                padding: 0 18px;
                color: {self.colors['text']};
                font-size: 16px;
                font-family: "{FONT_FAMILY}";
                font-weight: 500;
            }}
            QLineEdit::placeholder {{
                color: {self.colors['text_muted']};
            }}
            QLineEdit:focus {{
                border: 2px solid {self.colors['border_focus']};
                background-color: {self.colors['input_bg']};
            }}
        """

        # ═══ اسم المستخدم ═══
        self.username = QLineEdit(self.main_frame)
        self.username.setGeometry(50, 345, 330, 56)
        self.username.setPlaceholderText("👤   اسم المستخدم")
        _fixed_style(self.username, input_style)
        self.username.setLayoutDirection(Qt.RightToLeft)
        if self._center_inputs:
            self.username.setAlignment(Qt.AlignCenter)

        # ═══ كلمة المرور ═══
        self.password = QLineEdit(self.main_frame)
        self.password.setGeometry(50, 420, 330, 56)
        self.password.setPlaceholderText("🔒   كلمة المرور")
        self.password.setEchoMode(QLineEdit.Password)
        _fixed_style(self.password, input_style)
        self.password.setLayoutDirection(Qt.RightToLeft)
        if self._center_inputs:
            self.password.setAlignment(Qt.AlignCenter)

        # ═══ زر إظهار كلمة المرور ═══
        self.show_pass_btn = QPushButton("👁", self.main_frame)
        self.show_pass_btn.setObjectName("LoginIconBtn")
        self.show_pass_btn.setGeometry(60, 431, 36, 36)
        self.show_pass_btn.setCursor(Qt.PointingHandCursor)
        self.show_pass_btn.setCheckable(True)
        _fixed_style(self.show_pass_btn, f"""
            QPushButton {{
                background: transparent;
                border: none;
                font-size: 17px;
                color: {self.colors['text_muted']};
            }}
            QPushButton:hover {{ color: {self.colors['green_dark']}; }}
            QPushButton:checked {{ color: {self.colors['green_dark']}; }}
        """)
        self.show_pass_btn.toggled.connect(self._toggle_password)

        # ═══ زر الدخول — أخضر داكن ═══
        self.login_button = QPushButton("تسجيل الدخول  ←", self.main_frame)
        self.login_button.setObjectName("LoginPrimary")
        self.login_button.setGeometry(50, 500, 330, 60)
        self.login_button.setCursor(Qt.PointingHandCursor)
        _fixed_style(self.login_button, f"""
            QPushButton {{
                background-color: {self.colors['btn_bg']};
                border: none;
                border-radius: 12px;
                color: {self.colors['btn_text']};
                font-size: 17px;
                font-weight: bold;
                font-family: "{FONT_FAMILY}";
            }}
            QPushButton:hover {{
                background-color: {self.colors['btn_bg_hover']};
            }}
            QPushButton:pressed {{
                background-color: {self.colors['btn_bg_pressed']};
            }}
            QPushButton:disabled {{
                background-color: {self.colors['btn_disabled_bg']};
                color: rgba(255, 255, 255, 200);
            }}
        """)
        self.login_button.clicked.connect(self.login)

        # ═══ تلميح ═══
        hint = QLabel("💡 الافتراضي: admin / admin", self.main_frame)
        hint.setGeometry(0, 572, 430, 26)
        hint.setAlignment(Qt.AlignCenter)
        _fixed_style(hint, f"""
            color: {self.colors['text_muted']};
            font-size: 13px;
            font-family: "{FONT_FAMILY}";
            background: transparent;
            border: none;
        """)

        # ═══ زر الإغلاق ═══
        self.close_button = QPushButton("✕", self.main_frame)
        self.close_button.setObjectName("LoginClose")
        self.close_button.setGeometry(385, 20, 34, 34)
        self.close_button.setCursor(Qt.PointingHandCursor)
        _fixed_style(self.close_button, f"""
            QPushButton {{
                background: {self.colors['soft_panel']};
                color: {self.colors['green_dark']};
                border: none;
                font-size: 16px;
                font-weight: bold;
                border-radius: 17px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['danger']};
                color: white;
            }}
        """)
        self.close_button.clicked.connect(self.reject)

        # ═══ ربط Enter ═══
        self.password.returnPressed.connect(self.login)
        self.username.returnPressed.connect(lambda: self.password.setFocus())

        self.username.setFocus()

    # ========================================================
    #  تأثير الظهور التدريجي
    # ========================================================
    def _start_fade_in(self):
        try:
            self.setWindowOpacity(0.0)
            self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
            self._fade_anim.setDuration(500)
            self._fade_anim.setStartValue(0.0)
            self._fade_anim.setEndValue(1.0)
            self._fade_anim.setEasingCurve(QEasingCurve.OutCubic)
            self._fade_anim.start()
        except Exception as e:
            print(f"[fade_in] {e}")

    # ========================================================
    def _toggle_password(self, checked):
        if checked:
            self.password.setEchoMode(QLineEdit.Normal)
            self.show_pass_btn.setText("🚫")
        else:
            self.password.setEchoMode(QLineEdit.Password)
            self.show_pass_btn.setText("👁")

    # ========================================================
    def login(self):
        print("[LOGIN] Login button clicked", flush=True)

        username = self.username.text().strip()
        password = self.password.text()
        print(f"[LOGIN] username={username!r}  password_len={len(password)}", flush=True)

        if not username or not password:
            print("[LOGIN] Empty fields", flush=True)
            QMessageBox.warning(self, "تنبيه",
                                "الرجاء إدخال اسم المستخدم وكلمة المرور.")
            return

        self.login_button.setEnabled(False)
        self.login_button.setText("جاري التحقق...")
        QApplication.processEvents()

        try:
            print("[LOGIN] Calling user_service.verify...", flush=True)
            result = user_service.verify(username, password)
            print(f"[LOGIN] verify returned: {result}", flush=True)
        except Exception as e:
            import traceback
            print("[LOGIN] Exception during verify:", flush=True)
            traceback.print_exc()
            self.login_button.setEnabled(True)
            self.login_button.setText("تسجيل الدخول  ←")
            QMessageBox.critical(self, "خطأ", f"فشل التحقق:\n{e}")
            return

        self.login_button.setEnabled(True)
        self.login_button.setText("تسجيل الدخول  ←")

        if result:
            print("[LOGIN] [OK] Success — calling accept()", flush=True)
            self.user_data = result
            self._animate_close()
        else:
            print("[LOGIN] [FAIL] Invalid credentials", flush=True)
            QMessageBox.warning(
                self, "خطأ في الدخول",
                "اسم المستخدم أو كلمة المرور غير صحيحة.\n\n"
                "تلميح: احذف local_family.db لإنشاء admin/admin جديد."
            )
            self.password.clear()
            self.password.setFocus()

    # ========================================================
    def _animate_close(self):
        try:
            self._close_anim = QPropertyAnimation(self, b"windowOpacity")
            self._close_anim.setDuration(250)
            self._close_anim.setStartValue(1.0)
            self._close_anim.setEndValue(0.0)
            self._close_anim.setEasingCurve(QEasingCurve.InCubic)
            self._close_anim.finished.connect(self.accept)
            self._close_anim.start()
        except Exception:
            self.accept()

    # ========================================================
    #  السحب
    # ========================================================
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.old_pos = event.globalPos()

    def mouseMoveEvent(self, event):
        if self.old_pos is not None:
            delta = event.globalPos() - self.old_pos
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPos()

    def mouseReleaseEvent(self, event):
        self.old_pos = None


# ============================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")

    user_service.ensure_default_admin()

    login = LoginWindow()
    if login.exec_() == QDialog.Accepted:
        print(f"[OK] Login successful: {login.user_data}")
    else:
        print("[INFO] Cancelled")