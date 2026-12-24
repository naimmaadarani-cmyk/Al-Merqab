# -*- coding: utf-8 -*-
"""
============================================================
  cloud_settings_page.py
------------------------------------------------------------
  صفحة إعدادات الاتصال بالسحابة (Turso / libSQL).
  الوضع الافتراضي: محلي فقط بلا شبكة.
  التخطيط: بطاقتان متجاورتان (اتصالات + بيانات) + بطاقة إجراءات بالأسفل.
============================================================
"""

import uuid
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QCheckBox, QMessageBox,
    QListWidget, QListWidgetItem, QScrollArea, QFrame,
    QSizePolicy, QTabWidget, QFileDialog,
    QDialog, QGridLayout, QGraphicsOpacityEffect,
)
from PyQt5.QtGui import QPixmap

from ui.main_window_utils import COLORS, FONT_FAMILY, fs, apply_local_style
from ui.main_window_styles import button_qss, input_qss
from ui.update_gauge import UpdateGauge
from database import cloud_config as _cloud_cfg
from database.cloud_adapters import (
    PROVIDERS, PROVIDER_BY_ID, FIELD_LABELS, OPTIONAL_FIELDS,
)

CONFIG_PATH = _cloud_cfg.CONFIG_PATH
APP_SETTINGS_PATH = Path(__file__).resolve().parent.parent / "app_settings.json"


def load_app_settings() -> dict:
    """اسم البرنامج ومسار الشعار المحفوظان داخل ملفات المشروع."""
    data = {
        "app_name": "🌳 المِرقاب",
        "titlebar_title": "",
        "header_title": "",
        "login_subtitle": "🌳منصة لإدارة البيانات والعلاقات والفعاليات🌳",
        "logo_path": "",
    }
    try:
        if APP_SETTINGS_PATH.exists():
            import json
            raw = json.loads(APP_SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data.update(raw)
    except Exception:
        pass
    return data


def save_app_settings(data: dict) -> bool:
    try:
        import json
        APP_SETTINGS_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True
    except Exception:
        return False

DEFAULT_CONFIG = {
    "enabled": False,
    "provider": "local",
    "url": "",
    "token": "",
    "auto_sync": True,
}


def load_config() -> dict:
    """قراءة الإعدادات المحلية (لا تُطبع أبدًا)."""
    data = dict(DEFAULT_CONFIG)
    data.update(_cloud_cfg.load())
    return data


def save_config(data: dict) -> bool:
    return _cloud_cfg.save(data)


class CloudSwitchDialog(QDialog):
    """اختيار ماذا نفعل بالبيانات بعد تغيير الاتصال — زرّان في كل سطر."""

    OPTIONS = [
        ("download", "⬇️ تحميل السحابة الجديدة\n(نسخة احتياطية)", "success"),
        ("upload", "⬆️ رفع المحلي\nإلى السحابة الجديدة", "primary"),
        ("fresh", "🆕 نسخة محلية جديدة\nمن السحابة", "purple"),
        ("keep", "✋ الإبقاء على المحلي\nبلا سحب", "warning"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("بعد تغيير الاتصال")
        self.action = None
        layout = QGridLayout(self)
        info = QLabel(
            "تم حفظ الاتصال الجديد. ماذا تريد أن تفعل بالبيانات؟\n"
            "ستُنشأ جداول السحابة الجديدة تلقائيًا إن لم تكن موجودة.")
        info.setWordWrap(True)
        layout.addWidget(info, 0, 0, 1, 2)
        for index, (key, label, color) in enumerate(self.OPTIONS):
            button = QPushButton(label)
            button.setCursor(Qt.PointingHandCursor)
            button.setMinimumHeight(58)
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS[color]}; color:#FFFFFF;
                    border:none; border-radius:10px; padding:8px 12px;
                    font-weight:bold; font-size:13px;
                }}
                QPushButton:hover {{ background-color: {COLORS[color + '_hover']}; }}
            """)
            button.clicked.connect(lambda _, value=key: self._choose(value))
            layout.addWidget(button, 1 + index // 2, index % 2)

    def _choose(self, value):
        self.action = value
        self.accept()


class CloudSettingsPage(QWidget):
    """واجهة ضبط الاتصال بالسحابة داخل التطبيق."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        apply_local_style(self, f"background-color: {COLORS['bg']};")
        self.connections = []
        self.current_connection_id = None
        self._build_ui()
        self.reload()

    # --------------------------------------------------------
    #  مساعدات بناء البطاقات
    # --------------------------------------------------------
    def _make_card(self, icon: str, title: str, subtitle: str = None):
        """يبني بطاقة بعنوان ورأس مُلوّن ويُعيد (البطاقة، تخطيط الجسم)."""
        card = QWidget()
        card.setObjectName("cloudCard")
        apply_local_style(card, f"""
            QWidget#cloudCard {{
                background-color: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)

        outer = QVBoxLayout(card)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ─── رأس البطاقة ───
        header = QWidget()
        header.setObjectName("cloudCardHeader")
        apply_local_style(header, f"""
            QWidget#cloudCardHeader {{
                background-color: {COLORS['primary_light']};
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                border-bottom: 1px solid {COLORS['border']};
            }}
        """)

        hl = QVBoxLayout(header)
        hl.setContentsMargins(18, 12, 18, 12)
        hl.setSpacing(2)

        row = QHBoxLayout()
        row.setSpacing(8)

        icon_lbl = QLabel(icon)
        apply_local_style(icon_lbl, f"""
            font-size: {fs(16)}px;
            background: transparent; border: none;
        """)
        row.addWidget(icon_lbl)

        title_lbl = QLabel(title)
        apply_local_style(title_lbl, f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
            color: {COLORS['primary']};
            background: transparent; border: none;
        """)
        row.addWidget(title_lbl, 1)
        hl.addLayout(row)

        if subtitle:
            sub_lbl = QLabel(subtitle)
            sub_lbl.setWordWrap(True)
            apply_local_style(sub_lbl, f"""
                font-size: {fs(10)}px;
                color: {COLORS['text_muted']};
                background: transparent; border: none;
            """)
            hl.addWidget(sub_lbl)

        outer.addWidget(header)

        # ─── جسم البطاقة ───
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(18, 16, 18, 16)
        body_layout.setSpacing(12)
        outer.addWidget(body)

        return card, body_layout

    def _build_extra_field(self, parent_layout):
        """يبني صفاً واحداً لحقل إضافي ويعيد (lbl, edit, row)."""
        row = QHBoxLayout()
        row.setSpacing(8)
        lbl = QLabel("")
        edit = QLineEdit()
        apply_local_style(lbl, f"""
            font-weight: bold; color: {COLORS['text']};
            background: transparent;
        """)
        apply_local_style(edit, input_qss())
        row.addWidget(lbl)
        row.addWidget(edit, 1)
        parent_layout.addLayout(row)
        return lbl, edit, row

    # --------------------------------------------------------
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        apply_local_style(
            scroll, "QScrollArea { border: none; background: transparent; }")

        container = QWidget()
        apply_local_style(container, f"background-color: {COLORS['bg']};")

        root = QVBoxLayout(container)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # ═══════════════════════════════════════════
        #  الرأس (عنوان فقط)
        # ═══════════════════════════════════════════
        title = QLabel("⚙️  الإعدادات")
        apply_local_style(title, f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(16)}px; font-weight: bold;
            color: {COLORS['primary']};
        """)
        root.addWidget(title)

        # ═══════════════════════════════════════════
        #  بناء البطاقة 1: الاتصالات المحفوظة
        # ═══════════════════════════════════════════
        card1, body1 = self._make_card(
            "🔗", "الاتصالات المحفوظة",
            "أضف اتصالاً لكل مزوّد تريد العمل معه "
            "(Turso, Supabase, سيرفر خاص...)",
        )

        self.connections_list = QListWidget()
        self.connections_list.setMinimumHeight(120)
        self.connections_list.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.connections_list.currentItemChanged.connect(
            self._on_connection_selected)
        self.connections_list.itemClicked.connect(
            self._on_connection_selected)
        apply_local_style(self.connections_list, f"""
            QListWidget {{
                background: {COLORS['bg']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px; padding: 6px;
                color: {COLORS['text']};
                font-size: {fs(12)}px;
            }}
            QListWidget::item {{
                padding: 8px;
                border-radius: 6px;
            }}
            QListWidget::item:selected {{
                background: {COLORS['primary_light']};
                color: {COLORS['text']};
            }}
        """)
        body1.addWidget(self.connections_list, 1)

        add_row = QHBoxLayout()
        add_row.setSpacing(8)

        self.new_provider_combo = QComboBox()
        for provider in PROVIDERS:
            if provider["id"] == "local":
                continue
            self.new_provider_combo.addItem(
                provider["label"], provider["id"])
        self.new_provider_combo.setToolTip("اختر المزوّد ثم اضغط إضافة")
        default_idx = self.new_provider_combo.findData("custom_server")
        if default_idx >= 0:
            self.new_provider_combo.setCurrentIndex(default_idx)
        apply_local_style(self.new_provider_combo, input_qss())
        add_row.addWidget(self.new_provider_combo, 1)

        self.add_conn_btn = QPushButton("➕ إضافة")
        self.remove_conn_btn = QPushButton("🗑️ حذف")
        self.activate_conn_btn = QPushButton("⭐ تعيين كنشط")
        for b in (self.add_conn_btn, self.remove_conn_btn,
                  self.activate_conn_btn):
            b.setCursor(Qt.PointingHandCursor)
            apply_local_style(b, button_qss(
                COLORS["primary"], COLORS["primary_hover"],
                COLORS["primary_pressed"], padding="6px 12px"))
        self.add_conn_btn.clicked.connect(self._add_connection)
        self.remove_conn_btn.clicked.connect(self._remove_connection)
        self.activate_conn_btn.clicked.connect(self._activate_connection)
        add_row.addWidget(self.add_conn_btn)
        add_row.addWidget(self.remove_conn_btn)
        add_row.addWidget(self.activate_conn_btn)
        body1.addLayout(add_row)
        body1.addStretch()

        # ═══════════════════════════════════════════
        #  بناء البطاقة 2: بيانات الاتصال المختار
        # ═══════════════════════════════════════════
        card2, body2 = self._make_card(
            "⚙️", "بيانات الاتصال",
            "المزوّد والرابط والرمز الخاص بالاتصال المختار",
        )

        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        mode_lbl = QLabel("وضع العمل:")
        apply_local_style(mode_lbl, f"""
            font-weight: bold; color: {COLORS['text']};
            background: transparent;
        """)
        self.mode_combo = QComboBox()
        for provider in PROVIDERS:
            self.mode_combo.addItem(provider["label"], provider["id"])
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        apply_local_style(self.mode_combo, input_qss())
        mode_row.addWidget(mode_lbl)
        mode_row.addWidget(self.mode_combo, 1)
        body2.addLayout(mode_row)

        # ─── URL ───
        self.url_row = QHBoxLayout()
        self.url_row.setSpacing(8)
        self.url_lbl = QLabel(FIELD_LABELS["url"])
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://...")
        apply_local_style(self.url_lbl, f"""
            font-weight: bold; color: {COLORS['text']};
            background: transparent;
        """)
        apply_local_style(self.url_edit, input_qss())
        self.url_row.addWidget(self.url_lbl)
        self.url_row.addWidget(self.url_edit, 1)
        body2.addLayout(self.url_row)

        # ─── Token ───
        self.token_row = QHBoxLayout()
        self.token_row.setSpacing(8)
        self.token_lbl = QLabel(FIELD_LABELS["token"])
        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.Password)
        self.token_edit.setPlaceholderText("••••••••••••")
        self.show_token_btn = QPushButton("👁️")
        self.show_token_btn.setToolTip("إظهار/إخفاء الرمز")
        self.show_token_btn.setFixedWidth(42)
        self.show_token_btn.clicked.connect(self._toggle_token)
        apply_local_style(self.token_lbl, f"""
            font-weight: bold; color: {COLORS['text']};
            background: transparent;
        """)
        apply_local_style(self.token_edit, input_qss())
        apply_local_style(self.show_token_btn, button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="4px"))
        self.token_row.addWidget(self.token_lbl)
        self.token_row.addWidget(self.token_edit, 1)
        self.token_row.addWidget(self.show_token_btn)
        body2.addLayout(self.token_row)

        # ─── حقول إضافية (تظهر حسب المزوّد) ───
        self.extra1_lbl, self.extra1_edit, self.extra1_row = \
            self._build_extra_field(body2)
        self.extra2_lbl, self.extra2_edit, self.extra2_row = \
            self._build_extra_field(body2)
        self.extra3_lbl, self.extra3_edit, self.extra3_row = \
            self._build_extra_field(body2)
        self.extra4_lbl, self.extra4_edit, self.extra4_row = \
            self._build_extra_field(body2)
        body2.addStretch()

        # ═══════════════════════════════════════════
        #  بناء البطاقة 3: المزامنة والإجراءات
        # ═══════════════════════════════════════════
        card3, body3 = self._make_card(
            "💾", "المزامنة والإجراءات",
            "اختبار الاتصال، حفظ الإعدادات، والمزامنة الآن",
        )

        self.auto_sync_chk = QCheckBox("تفعيل المزامنة التلقائية عند الحفظ")
        self.auto_sync_chk.setChecked(True)
        apply_local_style(self.auto_sync_chk, f"color: {COLORS['text']};")
        body3.addWidget(self.auto_sync_chk)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        apply_local_style(self.status_lbl, f"""
            font-weight: bold; color: {COLORS['text_muted']};
            background: {COLORS['bg']}; padding: 10px 14px;
            border: 1px solid {COLORS['border']}; border-radius: 8px;
        """)
        body3.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.test_btn = QPushButton("🔌 اختبار الاتصال")
        self.save_btn = QPushButton("💾 حفظ وتطبيق")
        self.sync_btn = QPushButton("☁️ مزامنة الآن")
        self.rebuild_btn = QPushButton("🔄 إعادة بناء النسخة المحلية")
        for b, color in (
                (self.test_btn, "primary"),
                (self.save_btn, "success"),
                (self.sync_btn, "purple"),
                (self.rebuild_btn, "warning")):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(38)
            apply_local_style(b, button_qss(
                COLORS[color], COLORS[color + "_hover"],
                COLORS[color + "_pressed"], padding="9px 18px"))
            btn_row.addWidget(b)
        btn_row.addStretch()
        body3.addLayout(btn_row)

        self.test_btn.clicked.connect(self._test_connection)
        self.save_btn.clicked.connect(self._save_settings)
        self.sync_btn.clicked.connect(self._sync_now)
        self.rebuild_btn.clicked.connect(self._rebuild_replica)

        # ═══════════════════════════════════════════
        #  تجميع البطاقات:
        #  الصف 1: بطاقتان متجاورتان (اتصالات + بيانات)
        #  الصف 2: الإجراءات بعرض كامل
        # ═══════════════════════════════════════════
        row1 = QHBoxLayout()
        row1.setSpacing(16)
        row1.addWidget(card1, 1)
        row1.addWidget(card2, 1)
        root.addLayout(row1)

        root.addWidget(card3)
        root.addStretch()

        scroll.setWidget(container)

        # ─── تبويبات: السحابة + البرنامج ───
        self.tabs = QTabWidget()
        apply_local_style(self.tabs, f"""
            QTabWidget::pane {{
                border: 1px solid {COLORS['border']};
                border-radius: 10px;
                background: {COLORS['card']};
                margin-top: 2px;
            }}
            QTabBar {{ qproperty-drawBase: 0; }}
            QTabBar::tab {{
                background: transparent;
                color: {COLORS['text']};
                padding: 10px 26px;
                margin: 6px 4px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px;
                font-weight: bold;
                border: 1px solid {COLORS['border']};
                border-radius: 24px;
            }}
            QTabBar::tab:selected {{
                background: {COLORS['primary']};
                color: #FFFFFF;
                border: 1px solid {COLORS['primary']};
            }}
            QTabBar::tab:!selected:hover {{
                background: {COLORS['primary_light']};
                color: {COLORS['primary']};
            }}
        """)
        cloud_tab = QWidget()
        cloud_layout = QVBoxLayout(cloud_tab)
        cloud_layout.setContentsMargins(0, 0, 0, 0)
        cloud_layout.addWidget(scroll)
        self.tabs.addTab(cloud_tab, "☁️ إعدادات السحابة")
        self.tabs.addTab(self._build_program_tab(), "🖥️ إعدادات البرنامج")
        try:
            from ui.accounts_page import AccountsPage
            owner = getattr(self.window(), "username", "") or ""
            self.tabs.addTab(AccountsPage(owner, self), "👤 الحسابات")
        except Exception as exc:
            print(f"[cloud_settings] Accounts tab unavailable: {exc}")
        outer.addWidget(self.tabs)

    # --------------------------------------------------------
    def _build_program_tab(self):
        """تبويب تعديل اسم البرنامج والشعار."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        title = QLabel("🖥️ إعدادات البرنامج")
        apply_local_style(title, f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(16)}px; font-weight: bold;
            color: {COLORS['primary']};
        """)
        layout.addWidget(title)

        card = QWidget()
        card.setObjectName("programCard")
        apply_local_style(card, f"""
            QWidget#programCard {{
                background-color: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        body = QVBoxLayout(card)
        body.setContentsMargins(18, 16, 18, 16)
        body.setSpacing(12)

        name_lbl = QLabel("اسم البرنامج:")
        self.app_name_edit = QLineEdit()
        apply_local_style(name_lbl, f"font-weight: bold; color: {COLORS['text']};")
        apply_local_style(self.app_name_edit, input_qss())
        name_row = QHBoxLayout()
        name_row.addWidget(name_lbl)
        name_row.addWidget(self.app_name_edit, 1)
        body.addLayout(name_row)

        bar_title_lbl = QLabel("عنوان شريط الأدوات:")
        self.titlebar_title_edit = QLineEdit()
        self.titlebar_title_edit.setPlaceholderText(
            "النص في الشريط الذي فيه زر الإعدادات")
        apply_local_style(bar_title_lbl, f"font-weight: bold; color: {COLORS['text']};")
        apply_local_style(self.titlebar_title_edit, input_qss())
        bar_row = QHBoxLayout()
        bar_row.addWidget(bar_title_lbl)
        bar_row.addWidget(self.titlebar_title_edit, 1)
        body.addLayout(bar_row)

        header_title_lbl = QLabel("عنوان الشريط العلوي:")
        self.header_title_edit = QLineEdit()
        self.header_title_edit.setPlaceholderText("النص بجانب الشعار")
        apply_local_style(header_title_lbl, f"font-weight: bold; color: {COLORS['text']};")
        apply_local_style(self.header_title_edit, input_qss())
        header_row = QHBoxLayout()
        header_row.addWidget(header_title_lbl)
        header_row.addWidget(self.header_title_edit, 1)
        body.addLayout(header_row)

        login_lbl = QLabel("عنوان شاشة الدخول:")
        self.login_subtitle_edit = QLineEdit()
        self.login_subtitle_edit.setPlaceholderText(
            "الجملة التي تظهر تحت الشعار في تسجيل الدخول")
        apply_local_style(login_lbl, f"font-weight: bold; color: {COLORS['text']};")
        apply_local_style(self.login_subtitle_edit, input_qss())
        login_row = QHBoxLayout()
        login_row.addWidget(login_lbl)
        login_row.addWidget(self.login_subtitle_edit, 1)
        body.addLayout(login_row)

        logo_lbl = QLabel("الشعار:")
        self.logo_path_edit = QLineEdit()
        self.logo_path_edit.setPlaceholderText("مسار ملف الصورة...")
        self.choose_logo_btn = QPushButton("🖼️ اختيار صورة")
        self.choose_logo_btn.setCursor(Qt.PointingHandCursor)
        self.choose_logo_btn.clicked.connect(self._choose_logo)
        apply_local_style(logo_lbl, f"font-weight: bold; color: {COLORS['text']};")
        apply_local_style(self.logo_path_edit, input_qss())
        apply_local_style(self.choose_logo_btn, button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="8px 14px"))
        logo_row = QHBoxLayout()
        logo_row.addWidget(logo_lbl)
        logo_row.addWidget(self.logo_path_edit, 1)
        logo_row.addWidget(self.choose_logo_btn)
        body.addLayout(logo_row)

        self.logo_preview = QLabel()
        self.logo_preview.setFixedSize(72, 72)
        self.logo_preview.setAlignment(Qt.AlignCenter)
        self.logo_preview.setStyleSheet(
            "border: 1px solid #CBD5E1; border-radius: 8px;")
        body.addWidget(self.logo_preview)

        save_app_btn = QPushButton("💾 حفظ اسم البرنامج والشعار")
        save_app_btn.setCursor(Qt.PointingHandCursor)
        save_app_btn.clicked.connect(self._save_app_settings)
        apply_local_style(save_app_btn, button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="10px 18px"))
        body.addWidget(save_app_btn)
        layout.addWidget(card)

        # ═══ بطاقة التحديثات ═══
        upd_card = QWidget()
        upd_card.setObjectName("updateCard")
        apply_local_style(upd_card, f"""
            QWidget#updateCard {{
                background-color: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        ub = QVBoxLayout(upd_card)
        ub.setContentsMargins(18, 16, 18, 16)
        ub.setSpacing(10)

        try:
            from ui.update_checker import current_version
            version_text = current_version()
        except Exception:
            version_text = "غير معروف"
        self.version_lbl = QLabel(f"الإصدار الحالي: {version_text}")
        apply_local_style(
            self.version_lbl, f"font-weight: bold; color: {COLORS['text']};")
        ub.addWidget(self.version_lbl)

        self.update_status_lbl = QLabel("لم يتم التحقق من التحديثات بعد.")
        self.update_status_lbl.setWordWrap(True)
        apply_local_style(
            self.update_status_lbl, f"color: {COLORS['text_muted']};")
        ub.addWidget(self.update_status_lbl)

        # نص ثابت الحجم — الوميض بالشفافية فقط حتى لا يتغيّر مقاسه
        apply_local_style(self.update_status_lbl, f"""
            font-weight:bold; color:{COLORS['success']};
            background:{COLORS['success']}22;
            border-radius:6px; padding:4px 8px;
        """)
        self.update_status_lbl.setMinimumHeight(32)
        self._blink_effect = QGraphicsOpacityEffect(self.update_status_lbl)
        self.update_status_lbl.setGraphicsEffect(self._blink_effect)

        self.update_gauge = UpdateGauge(
            COLORS["success"], COLORS["border"], COLORS["text"], self)
        ub.addWidget(self.update_gauge, 0, Qt.AlignHCenter)
        self._blink_timer = QTimer(self)
        self._blink_timer.setInterval(320)
        self._blink_timer.timeout.connect(self._tick_update_blink)
        self._blink_on = False

        upd_row = QHBoxLayout()
        self.check_update_btn = QPushButton("🔄 التحقق من التحديث")
        self.check_update_btn.setCursor(Qt.PointingHandCursor)
        self.check_update_btn.clicked.connect(self._check_for_update)
        apply_local_style(self.check_update_btn, button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="9px 18px"))
        self.download_update_btn = QPushButton("⬇️ فتح صفحة التحميل")
        self.download_update_btn.setCursor(Qt.PointingHandCursor)
        self.download_update_btn.setEnabled(False)
        self.download_update_btn.clicked.connect(self._open_update_page)
        apply_local_style(self.download_update_btn, button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="9px 18px"))
        self.install_update_btn = QPushButton("⬆️ تحديث الآن")
        self.install_update_btn.setCursor(Qt.PointingHandCursor)
        self.install_update_btn.setEnabled(False)
        self.install_update_btn.clicked.connect(self._install_update)
        apply_local_style(self.install_update_btn, button_qss(
            COLORS["purple"], COLORS["purple_hover"],
            COLORS["purple_pressed"], padding="9px 18px"))
        upd_row.addWidget(self.check_update_btn)
        upd_row.addWidget(self.download_update_btn)
        upd_row.addWidget(self.install_update_btn)
        upd_row.addStretch()
        ub.addLayout(upd_row)
        layout.addWidget(upd_card)
        layout.addStretch()

        cfg = load_app_settings()
        self.app_name_edit.setText(cfg.get("app_name", ""))
        self.titlebar_title_edit.setText(cfg.get("titlebar_title", ""))
        self.header_title_edit.setText(cfg.get("header_title", ""))
        self.login_subtitle_edit.setText(
            cfg.get("login_subtitle", "🌳منصة لإدارة البيانات والعلاقات والفعاليات🌳"))
        self.logo_path_edit.setText(cfg.get("logo_path", ""))
        self._update_logo_preview()
        return tab

    def _check_for_update(self):
        """فحص أحدث إصدار من GitHub دون تعديل أي ملف."""
        self.update_status_lbl.setText("جارٍ التحقق من GitHub...")
        self.download_update_btn.setEnabled(False)
        self.install_update_btn.setEnabled(False)
        try:
            from ui import update_checker
            result = update_checker.check()
        except Exception as exc:
            self.update_status_lbl.setText(f"تعذّر التحقق: {exc}")
            return
        if not result.get("ok"):
            self.update_status_lbl.setText(
                "فشل التحقق: " + (result.get("error") or "خطأ غير معروف"))
            return
        try:
            from ui.update_checker import RELEASES_URL
        except Exception:
            RELEASES_URL = "https://github.com/naimmaadarani-cmyk/Al-Merqab/releases"
        self.latest_update_url = result.get("url") or RELEASES_URL
        self.latest_zip_url = result.get("zip_url") or ""
        if result.get("newer"):
            published = result.get("published") or ""
            message = f"يتوفر تحديث جديد: الإصدار {result.get('latest')}"
            if published:
                message += f" — {published}"
            self.update_status_lbl.setText(message)
            self.download_update_btn.setEnabled(True)
            self.install_update_btn.setEnabled(True)
        else:
            self.update_status_lbl.setText(
                f"أنت على أحدث إصدار ({result.get('current')}).")

    def _open_update_page(self):
        import webbrowser
        url = getattr(self, "latest_update_url", None) or (
            "https://github.com/naimmaadarani-cmyk/Al-Merqab/releases")
        webbrowser.open(url)

    def _tick_update_blink(self):
        # تغيير الشفافية فقط: النص ومقاسه لا يتغيران أبدًا
        self._blink_on = not self._blink_on
        self._blink_effect.setOpacity(1.0 if self._blink_on else 0.45)

    def _start_update_animation(self):
        self._blink_on = False
        self._blink_effect.setOpacity(1.0)
        self.update_status_lbl.setText("⏳ جارٍ تنزيل التحديث...")
        self._blink_timer.start()
        self.update_gauge.start()

    def _stop_update_animation(self):
        self._blink_timer.stop()
        self._blink_effect.setOpacity(1.0)
        self.update_gauge.stop()

    def _install_update(self):
        """تنزيل الإصدار الجديد وتثبيته في نفس مجلد البرنامج مع حفظ البيانات."""
        import os
        import shutil
        import subprocess
        import sys
        import tempfile
        import zipfile
        from PyQt5.QtWidgets import QApplication

        zip_url = getattr(self, "latest_zip_url", "")
        if not zip_url:
            self.update_status_lbl.setText("لا يوجد رابط تنزيل لهذا الإصدار.")
            return
        project = Path(__file__).resolve().parent.parent
        helper = project / "update_helper.py"
        if not helper.exists():
            self.update_status_lbl.setText("ملف مساعد التحديث غير موجود.")
            return
        temp = Path(tempfile.gettempdir())
        zip_path = temp / "almerqab_update_latest.zip"
        source = temp / "almerqab_update_source"
        shutil.rmtree(source, ignore_errors=True)

        def progress(done, total):
            # النص والشريط يديرهما المؤقت، نكتفي بتحديث الواجهة هنا
            QApplication.processEvents()

        try:
            self._start_update_animation()
            QApplication.processEvents()
            from ui import update_checker
            update_checker.download(zip_url, str(zip_path), progress)
            self.update_status_lbl.setText("جارٍ تجهيز الملفات...")
            QApplication.processEvents()
            with zipfile.ZipFile(zip_path) as archive:
                archive.extractall(source)
            folders = [item for item in source.iterdir() if item.is_dir()]
            new_files = folders[0] if len(folders) == 1 else source
            if not (new_files / "main.pyw").exists():
                self.update_status_lbl.setText(
                    "محتوى التحديث غير صالح — لم يُثبّت شيء.")
                return
            creationflags = 0x08000000 if os.name == "nt" else 0
            subprocess.Popen(
                [sys.executable, str(helper), str(os.getpid()),
                 str(new_files), str(project)],
                cwd=str(project), creationflags=creationflags)
            self.update_status_lbl.setText(
                "جارٍ التحديث — سيعاد تشغيل البرنامج تلقائيًا.")
            QApplication.processEvents()
            QApplication.instance().quit()
        except Exception as exc:
            QMessageBox.warning(self, "تنبيه", f"فشل التحديث: {exc}")
        finally:
            self._stop_update_animation()

    def _update_logo_preview(self):
        path = self.logo_path_edit.text().strip()
        pix = QPixmap(path) if path and Path(path).exists() else QPixmap()
        if not pix.isNull():
            self.logo_preview.setPixmap(
                pix.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.logo_preview.clear()
            self.logo_preview.setText("🖼️")

    def _choose_logo(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "اختيار شعار البرنامج", "",
            "الصور (*.png *.jpg *.jpeg *.bmp *.svg)")
        if path:
            self.logo_path_edit.setText(path)
            self._update_logo_preview()

    def _save_app_settings(self):
        data = {
            "app_name": self.app_name_edit.text().strip(),
            "titlebar_title": self.titlebar_title_edit.text().strip(),
            "header_title": self.header_title_edit.text().strip(),
            "login_subtitle": self.login_subtitle_edit.text().strip(),
            "logo_path": self.logo_path_edit.text().strip(),
        }
        if not save_app_settings(data):
            QMessageBox.critical(self, "خطأ", "تعذّر حفظ إعدادات البرنامج")
            return
        try:
            parent = getattr(self, "_main_window", None) or self.parent()
            if parent is not None and hasattr(parent, "apply_app_identity"):
                parent.apply_app_identity()
        except Exception:
            pass
        QMessageBox.information(self, "تم", "تم حفظ اسم البرنامج والشعار.")

    # --------------------------------------------------------
    def reload(self):
        cfg = load_config()
        self.connections = [dict(c) for c in cfg.get("connections", [])]
        active_id = cfg.get("active_id")
        target = active_id
        if not any(c.get("id") == target for c in self.connections):
            target = (self.connections[0].get("id")
                      if self.connections else None)
        self.current_connection_id = target
        self._refresh_list(target)

        if not self.connections:
            self._load_fields_into_form({
                "provider": "local", "enabled": False, "extra": {},
            })
            self._set_status("لا توجد اتصالات — العمل محلي فقط", "muted")
        else:
            conn = next(c for c in self.connections if c.get("id") == target)
            self._load_fields_into_form(conn)
            active = any(c.get("enabled") for c in self.connections)
            self._set_status(
                f"{len(self.connections)} اتصال/اتصالات محفوظة",
                "success" if active else "muted")

        # تنبيه واضح إن تعذّر الاتصال بالسحابة
        try:
            from database import db_manager
            err = db_manager.cloud_dependency_error()
            if err and any(c.get("provider") == "turso" and c.get("enabled")
                           for c in self.connections):
                self._set_status(err, "danger")
        except Exception:
            pass

    def _refresh_list(self, select_id=None):
        """إعادة بناء قائمة الاتصالات من الذاكرة (لا من القرص)."""
        self.connections_list.blockSignals(True)
        self.connections_list.clear()
        for conn in self.connections:
            label = PROVIDER_BY_ID.get(
                conn.get("provider"), {}).get("label", conn.get("provider"))
            mark = "✅" if conn.get("enabled") else "⏸️"
            url = str(conn.get("url") or "").strip()
            short = (url.replace("libsql://", "").replace("turso://", "")
                        .replace("https://", "")[:28])
            text = f"{mark} {label}" + (f" — {short}" if short else "")
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, conn.get("id"))
            self.connections_list.addItem(item)
        self.connections_list.blockSignals(False)
        target = select_id or self.current_connection_id
        if target:
            for i in range(self.connections_list.count()):
                item = self.connections_list.item(i)
                if item.data(Qt.UserRole) == target:
                    self.connections_list.setCurrentItem(item)
                    break

    def _load_fields_into_form(self, conn):
        provider = conn.get("provider", "local")
        if provider not in PROVIDER_BY_ID:
            provider = "local"
        idx = self.mode_combo.findData(provider)
        if idx >= 0:
            self.mode_combo.blockSignals(True)
            self.mode_combo.setCurrentIndex(idx)
            self.mode_combo.blockSignals(False)
        self.url_edit.setText(conn.get("url", ""))
        self.token_edit.setText(conn.get("token", ""))
        extra = conn.get("extra") or {}
        for index, key in enumerate(self._extra_keys(provider)):
            _, edit, _ = self._extra_row(index)
            if edit is not None:
                edit.setText(str(extra.get(key, "")))
        self.auto_sync_chk.setChecked(bool(conn.get("auto_sync", True)))
        self.current_connection_id = conn.get("id")
        self._on_mode_changed()

    def _on_connection_selected(self, item, previous=None):
        if item is None:
            return
        conn_id = item.data(Qt.UserRole)
        conn = _cloud_cfg.get_connection(
            {"connections": self.connections}, conn_id)
        if conn:
            self._load_fields_into_form(conn)
            label = PROVIDER_BY_ID.get(
                conn.get("provider"), {}).get("label", conn.get("provider"))
            self._set_status(f"تم عرض بيانات «{label}» للتعديل", "muted")

    def _activate_connection(self):
        """جعل الاتصال المختار هو الاتصال المستخدم في الرفع والمزامنة."""
        if not self.current_connection_id:
            QMessageBox.information(self, "تنبيه", "اختر اتصالًا أولًا.")
            return
        config = _cloud_cfg.load()
        config["active_id"] = self.current_connection_id
        if _cloud_cfg.save(config):
            self.reload()
            self._set_status("تم تعيين الاتصال كنشط ✅", "success")
        else:
            self._set_status("تعذّر حفظ الاتصال النشط", "danger")

    def _add_connection(self):
        provider = self.new_provider_combo.currentData() or "custom_server"
        conn = {
            "id": f"conn_{uuid.uuid4().hex[:8]}",
            "provider": provider, "enabled": True,
            "url": "", "token": "", "extra": {}, "auto_sync": True,
        }
        self.connections.append(conn)
        self.current_connection_id = conn["id"]
        self._refresh_list(conn["id"])
        self._load_fields_into_form(conn)
        # الحفظ فورًا حتى لا يضيع الاتصال عند مغادرة الصفحة
        if self._persist():
            self._set_status("تمت إضافة الاتصال وحفظه ✅", "success")
        else:
            self._set_status("تعذّر حفظ الاتصال — تحقق من صلاحية الكتابة",
                             "danger")

    def _remove_connection(self):
        if not self.current_connection_id:
            return
        conn = _cloud_cfg.get_connection(
            {"connections": self.connections}, self.current_connection_id)
        label = PROVIDER_BY_ID.get(
            (conn or {}).get("provider"), {}).get("label", "الاتصال")
        reply = QMessageBox.question(
            self, "تأكيد الحذف",
            f"هل تريد حذف «{label}» نهائيًا؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        self.connections = [
            c for c in self.connections
            if c.get("id") != self.current_connection_id
        ]
        self._persist()
        self.current_connection_id = (
            self.connections[0].get("id") if self.connections else None)
        self._refresh_list(self.current_connection_id)
        if self.current_connection_id:
            conn = _cloud_cfg.get_connection(
                {"connections": self.connections},
                self.current_connection_id)
            if conn:
                self._load_fields_into_form(conn)
        else:
            self._load_fields_into_form({"provider": "local", "extra": {}})

    @staticmethod
    def _extra_keys(provider):
        fields = PROVIDER_BY_ID.get(provider, {}).get("fields", [])
        return [f for f in fields if f not in ("url", "token")]

    def _extra_row(self, index):
        rows = (
            (self.extra1_lbl, self.extra1_edit, self.extra1_row),
            (self.extra2_lbl, self.extra2_edit, self.extra2_row),
            (self.extra3_lbl, self.extra3_edit, self.extra3_row),
            (self.extra4_lbl, self.extra4_edit, self.extra4_row),
        )
        return rows[index] if index < len(rows) else (None, None, None)

    def _set_extra_fields(self, provider, show=True):
        extras = self._extra_keys(provider)
        for index in range(4):
            lbl, edit, row = self._extra_row(index)
            if lbl is None:
                continue
            if index < len(extras):
                key = extras[index]
                lbl.setText(FIELD_LABELS.get(key, key))
                row.itemAt(0).widget().setVisible(show)
                row.itemAt(1).widget().setVisible(show)
            else:
                lbl.setText("")
                edit.setText("")
                row.itemAt(0).widget().setVisible(False)
                row.itemAt(1).widget().setVisible(False)

    def _set_status(self, text, kind="muted"):
        colors = {
            "muted": COLORS["text_muted"],
            "success": COLORS["success"],
            "danger": COLORS["danger"],
        }
        apply_local_style(self.status_lbl, f"""
            font-weight: bold;
            color: {colors.get(kind, colors['muted'])};
            background: {COLORS['bg']}; padding: 10px 14px;
            border: 1px solid {COLORS['border']}; border-radius: 8px;
        """)
        self.status_lbl.setText(text)

    def _on_mode_changed(self):
        provider = self.mode_combo.currentData()
        fields = PROVIDER_BY_ID.get(provider, {}).get("fields", [])
        enabled = provider != "local"
        extras = self._extra_keys(provider)

        def show_row(row, visible):
            for i in range(row.count()):
                widget = row.itemAt(i).widget()
                if widget is not None:
                    widget.setVisible(visible)

        show_row(self.url_row, "url" in fields)
        show_row(self.token_row, "token" in fields)
        self._set_extra_fields(provider, show=True)

        self.url_edit.setEnabled("url" in fields)
        self.token_edit.setEnabled("token" in fields)
        self.show_token_btn.setEnabled("token" in fields)
        for index in range(4):
            _, edit, _ = self._extra_row(index)
            if edit is not None:
                edit.setEnabled(index < len(extras))
        self.auto_sync_chk.setEnabled(enabled)
        self.test_btn.setEnabled(enabled)
        self.sync_btn.setEnabled(enabled)
        if not enabled:
            self._set_status("العمل محلي فقط — لا حاجة للاتصال", "muted")

    def _toggle_token(self):
        if self.token_edit.echoMode() == QLineEdit.Password:
            self.token_edit.setEchoMode(QLineEdit.Normal)
            self.show_token_btn.setText("🙈")
        else:
            self.token_edit.setEchoMode(QLineEdit.Password)
            self.show_token_btn.setText("👁️")

    def _current_config(self):
        provider = self.mode_combo.currentData()
        fields = PROVIDER_BY_ID.get(provider, {}).get("fields", [])
        extra = {}
        for index, key in enumerate(self._extra_keys(provider)):
            _, edit, _ = self._extra_row(index)
            if edit is not None:
                extra[key] = edit.text().strip()
        return {
            "id": (self.current_connection_id
                   or f"conn_{len(self.connections) + 1}"),
            "enabled": provider != "local",
            "provider": provider,
            "url": (self.url_edit.text().strip()
                    if "url" in fields else ""),
            "token": (self.token_edit.text().strip()
                      if "token" in fields else ""),
            "extra": extra,
            "auto_sync": self.auto_sync_chk.isChecked(),
        }

    def _save_settings(self):
        cfg = self._current_config()
        if cfg["enabled"]:
            fields = PROVIDER_BY_ID.get(
                cfg["provider"], {}).get("fields", [])
            if "url" in fields and not cfg["url"]:
                QMessageBox.warning(self, "تنبيه", "أدخل رابط المزوّد")
                return
            if (cfg["provider"] == "turso"
                    and not cfg["url"].startswith(
                        ("libsql://", "turso://", "https://"))):
                QMessageBox.warning(
                    self, "تنبيه",
                    "رابط Turso يجب أن يبدأ بـ libsql:// أو turso:// أو https://")
                return
            if "token" in fields and not cfg["token"]:
                QMessageBox.warning(
                    self, "تنبيه", "أدخل رمز الوصول (Token)")
                return
            for key, value in cfg["extra"].items():
                if key in OPTIONAL_FIELDS:
                    continue
                if not value:
                    QMessageBox.warning(
                        self, "تنبيه",
                        f"أدخل {FIELD_LABELS.get(key, key)}")
                    return
        replaced = False
        for index, conn in enumerate(self.connections):
            if conn.get("id") == cfg["id"]:
                self.connections[index] = cfg
                replaced = True
                break
        if not replaced:
            self.connections.append(cfg)
        self.current_connection_id = cfg["id"]
        if not self._persist():
            QMessageBox.critical(self, "خطأ", "تعذّر حفظ الإعدادات")
            return
        self.reload()
        self._choose_cloud_action(cfg)

    def _choose_cloud_action(self, cfg):
        """سؤال المستخدم بعد تغيير الاتصال: أي بيانات نعرض/نرفع؟"""
        if cfg.get("provider") != "turso" or not cfg.get("enabled"):
            self._set_status(
                "تم الحفظ — المزامنة تشمل كل الاتصالات المفعّلة", "success")
            return

        dialog = CloudSwitchDialog(self)
        dialog.exec_()
        choice = dialog.action
        if not choice:
            return

        loading_text = {
            "download": "⬇️ جارٍ تحميل بيانات السحابة الجديدة...",
            "upload": "☁️ جارٍ رفع البيانات المحلية إلى السحابة...",
            "fresh": "🆕 جارٍ إنشاء نسخة محلية جديدة...",
        }.get(choice, "⏳ جارٍ المعالجة...")
        main_window = self.window()
        if hasattr(main_window, "_show_loading"):
            main_window._show_loading(loading_text)
        try:
            from database import db_manager
            if choice == "download":
                db_manager.backup_local_db()
                result = db_manager.initial_sync()
                message = "تم تحميل بيانات السحابة الجديدة ✅"
            elif choice == "upload":
                result = db_manager.upload_now()
                message = "تم رفع البيانات المحلية إلى السحابة الجديدة ✅"
            elif choice == "fresh":
                result = db_manager.reset_local_replica()
                message = "تم إنشاء نسخة محلية جديدة من السحابة ✅"
            else:
                result = {"ok": True}
                message = "تم تغيير الاتصال — البيانات المحلية كما هي ✅"
            if result.get("error"):
                self._set_status("تعذّرت العملية: " + str(result["error"]),
                                 "danger")
            else:
                self._set_status(message, "success")
        except Exception as exc:
            self._set_status(f"تعذّرت العملية: {exc}", "danger")
        finally:
            if hasattr(main_window, "_hide_loading"):
                main_window._hide_loading()

    def _persist(self):
        ok = save_config({
            "connections": self.connections,
            "active_id": self.current_connection_id,
        })
        if not ok:
            print("[cloud_settings] WARNING: فشل حفظ cloud_config.json")
            return False
        try:
            from database import db_manager
            db_manager.reload_config()
        except Exception:
            pass
        return True

    def _sync_form_into_memory(self):
        """نسخ تعديلات النموذج للذاكرة دون الكتابة بقيم فارغة فوق محفوظة."""
        if not self.current_connection_id:
            return
        conn = _cloud_cfg.get_connection(
            {"connections": self.connections}, self.current_connection_id)
        if not conn:
            return
        fields = PROVIDER_BY_ID.get(conn.get("provider"), {}).get("fields", [])
        cfg = self._current_config()
        if "url" in fields and not cfg.get("url"):
            return
        if "token" in fields and not cfg.get("token"):
            return
        for index, existing in enumerate(self.connections):
            if existing.get("id") == self.current_connection_id:
                cfg["id"] = self.current_connection_id
                self.connections[index] = cfg
                break

    def hideEvent(self, event):
        """حفظ تلقائي لأي تغييرات عند مغادرة صفحة الإعدادات."""
        try:
            if getattr(self, "connections", None) is not None:
                self._sync_form_into_memory()
                self._persist()
        except Exception as exc:
            print(f"[cloud_settings] auto-save skipped: {exc}")
        super().hideEvent(event)

    def _test_connection(self):
        cfg = self._current_config()
        if not cfg["enabled"]:
            self._set_status(
                "الوضع المحلي لا يحتاج اختبار اتصال", "muted")
            return
        try:
            from database import db_manager
            result = db_manager.test_cloud_connection(cfg)
        except Exception as exc:
            result = {"ok": False, "error": str(exc)}
        if result.get("ok"):
            self._set_status("الاتصال ناجح ✅", "success")
        else:
            self._set_status(
                f"فشل الاتصال: {result.get('error') or 'غير معروف'}",
                "danger")

    def _sync_now(self):
        try:
            from database.db_manager import commit_sync
            result = commit_sync()
        except Exception as exc:
            self._set_status(f"تعذّر المزامنة: {exc}", "danger")
            return
        results = result.get("results") or []
        if result.get("ok"):
            self._set_status(
                f"تمت مزامنة {len(results)} اتصال في "
                f"{result.get('duration', 0)} ثانية", "success")
        else:
            self._set_status(
                result.get("error") or "فشل المزامنة", "danger")

    def _rebuild_replica(self):
        reply = QMessageBox.question(
            self, "تأكيد إعادة البناء",
            "سيتم أخذ نسخة احتياطية ثم حذف النسخة المحلية لسحبها من جديد "
            "من السحابة. أكد إغلاق كل نسخ التطبيق الأخرى.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        try:
            from database import db_manager
            result = db_manager.rebuild_local_replica()
        except Exception as exc:
            self._set_status(f"تعذّر إعادة البناء: {exc}", "danger")
            return
        if result.get("ok"):
            self._set_status(
                f"تمت إعادة البناء — النسخة الاحتياطية: {result['backup']}",
                "success")
        else:
            self._set_status(
                result.get("error") or "فشل إعادة البناء", "danger")