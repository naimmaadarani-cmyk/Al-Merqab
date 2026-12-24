# -*- coding: utf-8 -*-
"""
accounts_page.py — إدارة الحسابات والصلاحيات داخل صفحة الإعدادات.

• الصفحة الرئيسية تعرض «الحسابات الموجودة» وأزرارها فقط.
• إنشاء حساب جديد أو تعديل صلاحيات حساب موجود يتم في نافذة منفصلة
  (AccountDialog)، وإغلاقها يعود إلى قائمة الحسابات.
• تغيير كلمة المرور يتم في نافذة صغيرة مستقلة.

الحسابات في جدول users عبر user_service، والصلاحيات محليًا في
account_permissions.json عبر services/account_permissions.py.
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QCheckBox, QListWidget,
    QListWidgetItem, QFrame, QScrollArea, QMessageBox, QGroupBox,
)

from ui.main_window_utils import COLORS, FONT_FAMILY, fs, apply_local_style
from ui.main_window_styles import button_qss, input_qss
from services import account_permissions as ap
from services.user_service import user_service


# ═══════════════════════════════════════════════════════════
#  أدوات تنسيق مشتركة
# ═══════════════════════════════════════════════════════════
def _label(text, size=12, bold=False, color=None):
    lbl = QLabel(text)
    apply_local_style(lbl, f"""
        font-family: "{FONT_FAMILY}";
        font-size: {fs(size)}px;
        font-weight: {"bold" if bold else "normal"};
        color: {color or COLORS['text']};
        background: transparent;
    """)
    return lbl


def _card(title):
    box = QGroupBox(title)
    apply_local_style(box, f"""
        QGroupBox {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            margin-top: 12px; padding: 16px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
            color: {COLORS['primary']};
        }}
        QGroupBox::title {{ subcontrol-origin: margin; right: 14px;
                           padding: 0 6px; }}
    """)
    return box


def _input(password=False):
    edit = QLineEdit()
    edit.setEchoMode(QLineEdit.Password if password else QLineEdit.Normal)
    edit.setStyleSheet(input_qss())
    edit.setMinimumHeight(34)
    return edit


def _button(text, bg=None, slot=None):
    bg = bg or COLORS["primary"]
    btn = QPushButton(text)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setMinimumHeight(36)
    if slot is not None:
        btn.clicked.connect(slot)
    apply_local_style(btn, button_qss(
        bg, COLORS.get("primary_hover", bg), COLORS.get("primary_pressed", bg),
        padding="7px 16px"))
    return btn


def _style_status(lbl, text, kind="muted"):
    color = {
        "muted": COLORS["text_muted"],
        "success": COLORS["success"],
        "danger": COLORS["danger"],
    }.get(kind, COLORS["text_muted"])
    apply_local_style(lbl, f"""
        font-family: "{FONT_FAMILY}";
        font-size: {fs(11)}px; font-weight: bold;
        color: {color}; background: {COLORS['bg']};
        border: 1px solid {COLORS['border']};
        border-radius: 8px; padding: 8px 12px;
    """)
    lbl.setText(text)


def _page_checkboxes():
    """خانات الصفحات بهيئة نسخة مصغّرة من القائمة الجانبية للبرنامج."""
    checks, group_checks = {}, {}
    sidebar_bg = (COLORS.get("editor_sidebar_color")
                  or COLORS.get("sidebar")
                  or COLORS.get("sidebar_green")
                  or "#047857")
    text_light = COLORS.get("text_on_dark", "#ECF0F1")

    holder = QFrame()
    holder.setObjectName("MiniSidebar")
    holder.setLayoutDirection(Qt.RightToLeft)
    apply_local_style(holder, f"""
        QFrame#MiniSidebar {{
            background-color: {sidebar_bg};
            border: 1px solid rgba(255,255,255,0.16);
            border-radius: 10px;
        }}
    """)
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(2)

    indicator = """
        QCheckBox::indicator {
            width: 14px; height: 14px; border-radius: 3px;
            border: 1px solid rgba(255,255,255,0.45);
            background: rgba(255,255,255,0.08);
        }
        QCheckBox::indicator:checked { background: #10B981; border-color: #10B981; }
        QCheckBox::indicator:indeterminate { background: #34D399; border-color: #34D399; }
    """
    header_style = f"""
        QCheckBox {{
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
            color: {text_light};
            background: rgba(255,255,255,0.10);
            border-radius: 6px; padding: 5px 8px; spacing: 6px;
        }}
        {indicator}
    """
    item_style = f"""
        QCheckBox {{
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px; font-weight: bold;
            color: {text_light};
            background: transparent;
            border-radius: 5px; padding: 4px 8px; spacing: 6px;
        }}
        QCheckBox:hover {{ background: rgba(255,255,255,0.10); }}
        {indicator}
    """

    def add_item(key, indent=False):
        chk = QCheckBox(ap.PAGE_LABELS[key])
        apply_local_style(chk, item_style)
        checks[key] = chk
        if indent:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 22, 0)
            row.addWidget(chk)
            layout.addLayout(row)
        else:
            layout.addWidget(chk)

    for group_title, keys in ap.SECTION_GROUPS:
        if group_title in ("أعلى القائمة", "⚙️ الإعدادات"):
            for key in keys:
                add_item(key)
            continue
        sec_chk = QCheckBox(group_title)
        sec_chk.setTristate(True)
        apply_local_style(sec_chk, header_style)
        group_checks[group_title] = sec_chk
        layout.addWidget(sec_chk)
        for key in keys:
            add_item(key, indent=True)
    return holder, checks, group_checks


# ═══════════════════════════════════════════════════════════
#  نافذة إنشاء / تعديل حساب
# ═══════════════════════════════════════════════════════════
class AccountDialog(QDialog):
    """نافذة منفصلة لإنشاء حساب جديد أو تعديل صلاحيات حساب موجود."""

    def __init__(self, mode, current_username="", target_user=None, parent=None):
        super().__init__(parent)
        self.mode = mode                    # "create" | "edit"
        self.current_username = current_username
        self.target_user = target_user or {}
        self.setWindowTitle(
            "➕ إنشاء حساب جديد" if mode == "create"
            else f"✏️ تعديل الحساب: {self.target_user.get('username', '')}")
        self.setMinimumSize(900, 600)
        self.setLayoutDirection(Qt.RightToLeft)
        apply_local_style(self, f"background-color: {COLORS['bg']};")
        self._build_ui()
        self.setWindowState(Qt.WindowMaximized)
        if mode == "edit":
            self._load_user(self.target_user)

    # --------------------------------------------------------
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(16)

        outer.addWidget(_label(
            "➕ إنشاء حساب جديد" if self.mode == "create"
            else "✏️ تعديل صلاحيات الحساب", 16, True))

        # ─── القالب الجاهز (يظهر أولًا في وضع الإنشاء) ───
        tpl_card = _card("قالب جاهز")
        tpl_row = QHBoxLayout(tpl_card)
        self.template_combo = QComboBox()
        if self.mode == "create":
            self.template_combo.addItem("— اختر نوع الحساب —", "")
        for key, info in ap.TEMPLATES.items():
            self.template_combo.addItem(info["label"], key)
        self.template_combo.setStyleSheet(input_qss())
        self.template_combo.currentIndexChanged.connect(
            self._on_template_selected)
        tpl_row.addWidget(_label("نوع الحساب:", 12, True))
        tpl_row.addWidget(self.template_combo, 1)
        outer.addWidget(tpl_card)

        # ─── باقي الخيارات: عمودان يستفيدان من عرض الشاشة ───
        self.options_widget = QWidget()
        opt = QHBoxLayout(self.options_widget)
        opt.setContentsMargins(0, 0, 0, 0)
        opt.setSpacing(20)
        self.options_widget.setVisible(self.mode == "edit")

        left = QVBoxLayout()
        left.setSpacing(14)
        access_row = QHBoxLayout()
        self.access_combo = QComboBox()
        self.access_combo.addItem("✏️ إدخال وتعديل البيانات", "write")
        self.access_combo.addItem("👁️ قراءة فقط", "read")
        self.access_combo.setStyleSheet(input_qss())
        access_row.addWidget(_label("نوع الوصول:", 12, True))
        access_row.addWidget(self.access_combo)
        left.addLayout(access_row)

        form_card = _card("بيانات الحساب")
        form = QFormLayout(form_card)
        form.setSpacing(12)
        self.username_edit = _input()
        self.fullname_edit = _input()
        form.addRow(_label("اسم المستخدم:", 11, True), self.username_edit)
        form.addRow(_label("الاسم الكامل:", 11, True), self.fullname_edit)
        if self.mode == "create":
            self.password_edit = _input(password=True)
            self.confirm_edit = _input(password=True)
            form.addRow(_label("كلمة المرور:", 11, True), self.password_edit)
            form.addRow(_label("تأكيد كلمة المرور:", 11, True), self.confirm_edit)
        else:
            self.password_edit = _input(password=True)
            self.confirm_edit = _input(password=True)
            self.password_edit.setPlaceholderText("اتركها فارغة للإبقاء على الحالية")
            form.addRow(_label("كلمة مرور جديدة (اختياري):", 11, True),
                        self.password_edit)
            form.addRow(_label("تأكيد كلمة المرور الجديدة:", 11, True),
                        self.confirm_edit)
        left.addWidget(form_card)
        left.addStretch()
        opt.addLayout(left, 1)

        pages_card = _card("الصفحات التي تظهر للحساب")
        pv = QVBoxLayout(pages_card)
        pv.setSpacing(12)
        select_row = QHBoxLayout()
        select_row.addWidget(_button(
            "✅ تحديد الكل", COLORS["primary"],
            lambda: self._set_all_pages(True)))
        select_row.addWidget(_button(
            "⬜ إلغاء الكل", COLORS["slate_500"],
            lambda: self._set_all_pages(False)))
        select_row.addStretch()
        pv.addLayout(select_row)

        page_scroll = QScrollArea()
        page_scroll.setWidgetResizable(True)
        page_scroll.setFrameShape(QFrame.NoFrame)
        page_scroll.setMinimumHeight(360)
        holder, self._page_checks, self._group_checks = _page_checkboxes()
        for group_title, keys in ap.SECTION_GROUPS:
            sec_chk = self._group_checks.get(group_title)
            if sec_chk is not None:
                sec_chk.stateChanged.connect(
                    lambda state, ks=keys: self._on_group_toggle(ks, state))
        for chk in self._page_checks.values():
            chk.toggled.connect(self._sync_group_checks)
        page_scroll.setWidget(holder)
        pv.addWidget(page_scroll)
        opt.addWidget(pages_card, 2)
        outer.addWidget(self.options_widget, 1)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        _style_status(
            self.status_lbl,
            "اختر نوع الحساب أولًا لظهور باقي الخيارات." if self.mode == "create"
            else "", "muted")
        outer.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()
        self.submit_btn = _button(
            "➕ إنشاء الحساب" if self.mode == "create" else "💾 حفظ التعديلات",
            COLORS["success"], self._submit)
        cancel_btn = _button("↩️ رجوع", COLORS["slate_500"], self.reject)
        btn_row.addWidget(self.submit_btn)
        btn_row.addWidget(cancel_btn)
        btn_row.addStretch()
        outer.addLayout(btn_row)

    # --------------------------------------------------------
    def _on_template_selected(self, _index=None):
        key = self.template_combo.currentData()
        if not key:
            self.options_widget.setVisible(False)
            _style_status(
                self.status_lbl,
                "اختر نوع الحساب أولًا لظهور باقي الخيارات.", "muted")
            return
        self.options_widget.setVisible(True)
        if self.mode == "create":
            self._apply_template()

    def _apply_template(self):
        key = self.template_combo.currentData()
        if not key:
            return
        info = ap.TEMPLATES[key]
        self.access_combo.setCurrentIndex(1 if info["read_only"] else 0)
        for page, chk in self._page_checks.items():
            chk.blockSignals(True)
            chk.setChecked(page in info["allowed_pages"])
            chk.blockSignals(False)
        self._sync_group_checks()

    def _mark_custom(self):
        self.template_combo.blockSignals(True)
        self.template_combo.setCurrentIndex(
            1 + list(ap.TEMPLATES).index("custom"))
        self.template_combo.blockSignals(False)

    def _sync_group_checks(self, *_args):
        for title, keys in ap.SECTION_GROUPS:
            sec_chk = self._group_checks.get(title)
            if sec_chk is None:
                continue
            states = {self._page_checks[k].isChecked() for k in keys}
            sec_chk.blockSignals(True)
            if states == {True}:
                sec_chk.setCheckState(Qt.Checked)
            elif states == {False}:
                sec_chk.setCheckState(Qt.Unchecked)
            else:
                sec_chk.setCheckState(Qt.PartiallyChecked)
            sec_chk.blockSignals(False)

    def _on_group_toggle(self, keys, state):
        if state == Qt.PartiallyChecked:
            return
        self._mark_custom()
        for key in keys:
            self._page_checks[key].setChecked(state == Qt.Checked)
        self._sync_group_checks()

    def _set_all_pages(self, checked):
        self._mark_custom()
        for chk in self._page_checks.values():
            chk.setChecked(checked)
        self._sync_group_checks()

    def _collect_permissions(self):
        template = self.template_combo.currentData() or "custom"
        read_only = self.access_combo.currentData() == "read"
        pages = [page for page, chk in self._page_checks.items()
                 if chk.isChecked()]
        return template, read_only, pages

    @staticmethod
    def _role_for(template, read_only):
        if template == "admin":
            return "admin"
        return "viewer" if read_only else "editor"

    def _load_user(self, user):
        self._selected_user_id = user.get("id")
        username = user.get("username") or ""
        perms = ap.get_permissions(username)
        self.username_edit.setText(username)
        self.fullname_edit.setText(user.get("full_name") or "")
        self.password_edit.clear()
        self.confirm_edit.clear()
        self.access_combo.setCurrentIndex(1 if perms["read_only"] else 0)

        tpl = perms.get("template", "custom")
        if tpl not in ap.TEMPLATES:
            tpl = "custom"
        self.template_combo.blockSignals(True)
        self.template_combo.setCurrentIndex(
            1 + list(ap.TEMPLATES).index(tpl))
        self.template_combo.blockSignals(False)
        self.options_widget.setVisible(True)
        for page, chk in self._page_checks.items():
            chk.setChecked(page in perms.get("allowed_pages", ap.ALL_KEYS))
        self._sync_group_checks()
        _style_status(self.status_lbl, "", "muted")

    # --------------------------------------------------------
    def _submit(self):
        template, read_only, pages = self._collect_permissions()
        username = self.username_edit.text().strip()
        old_username = (self.target_user.get("username") or ""
                        if self.mode == "edit" else "")
        pwd = self.password_edit.text()
        confirm = self.confirm_edit.text()

        if self.mode == "edit" and (
                old_username == self.current_username
                or old_username.lower() == "admin") and (
                read_only or "cloud_settings" not in pages):
            _style_status(
                self.status_lbl,
                "لا يمكن تقييد صلاحيات حساب المدير العام أو حسابك الحالي "
                "أو إخفاء صفحة الإعدادات عنه.",
                "danger")
            return

        if self.mode == "edit" and old_username.lower() == "admin" and (
                username.lower() != "admin"):
            _style_status(
                self.status_lbl,
                "لا يمكن تغيير اسم حساب المدير العام admin.",
                "danger")
            return

        if pwd or confirm:
            if pwd != confirm:
                _style_status(
                    self.status_lbl,
                    "كلمة المرور وتأكيدها غير متطابقين.", "danger")
                return

        if self.mode == "create":
            if not username:
                _style_status(self.status_lbl, "اسم المستخدم مطلوب.", "danger")
                return
            if not pwd:
                _style_status(self.status_lbl, "كلمة المرور مطلوبة.", "danger")
                return
            try:
                user_service.create(
                    username, pwd, self.fullname_edit.text().strip(),
                    self._role_for(template, read_only))
                ap.save_permissions(username, template, read_only, pages)
            except Exception as exc:
                _style_status(
                    self.status_lbl, f"تعذّر إنشاء الحساب: {exc}", "danger")
                return
        else:
            user = user_service.get(self._selected_user_id)
            if user is None:
                _style_status(self.status_lbl, "الحساب غير موجود.", "danger")
                return
            old_username = user["username"]
            if old_username == self.current_username and username != old_username:
                _style_status(
                    self.status_lbl,
                    "لا يمكن تغيير اسم حسابك الحالي أثناء التشغيل.",
                    "danger")
                return
            try:
                user_service.update_profile(
                    user["id"], username, self.fullname_edit.text().strip())
                if username != old_username:
                    ap.delete_permissions(old_username)
                ap.save_permissions(username, template, read_only, pages)
                if pwd:
                    user_service.update_password(user["id"], pwd)
            except Exception as exc:
                _style_status(
                    self.status_lbl, f"تعذّر حفظ التعديلات: {exc}", "danger")
                return
        self.accept()


# ═══════════════════════════════════════════════════════════
#  نافذة تغيير كلمة المرور
# ═══════════════════════════════════════════════════════════
class PasswordDialog(QDialog):
    def __init__(self, target_username="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("🔑 تغيير كلمة المرور")
        self.setMinimumSize(600, 420)
        self.setLayoutDirection(Qt.RightToLeft)
        apply_local_style(self, f"background-color: {COLORS['bg']};")

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 20)
        root.addStretch()

        card = _card("🔑 تغيير كلمة المرور")
        card.setMaximumWidth(720)
        cv = QVBoxLayout(card)
        cv.setSpacing(16)

        form = QFormLayout()
        form.setSpacing(14)
        self.user_combo = QComboBox()
        self.user_combo.setStyleSheet(input_qss())
        for user in user_service.list_all():
            self.user_combo.addItem(user["username"], user["id"])
        if target_username:
            idx = self.user_combo.findText(target_username)
            if idx >= 0:
                self.user_combo.setCurrentIndex(idx)
        self.new_pwd = _input(password=True)
        self.confirm_pwd = _input(password=True)
        form.addRow(_label("الحساب:", 11, True), self.user_combo)
        form.addRow(_label("كلمة المرور الجديدة:", 11, True), self.new_pwd)
        form.addRow(_label("تأكيد كلمة المرور:", 11, True), self.confirm_pwd)
        cv.addLayout(form)

        self.status_lbl = QLabel("")
        cv.addWidget(self.status_lbl)
        _style_status(self.status_lbl, "", "muted")

        row = QHBoxLayout()
        row.addWidget(_button("🔑 تغيير", COLORS["purple"], self._submit))
        row.addWidget(_button("↩️ رجوع", COLORS["slate_500"], self.reject))
        row.addStretch()
        cv.addLayout(row)

        root.addWidget(card, 0, Qt.AlignCenter)
        root.addStretch()
        self.setWindowState(Qt.WindowMaximized)

    def _submit(self):
        uid = self.user_combo.currentData()
        pwd, confirm = self.new_pwd.text(), self.confirm_pwd.text()
        if uid is None:
            return
        if not pwd:
            _style_status(self.status_lbl, "أدخل كلمة المرور الجديدة.", "danger")
            return
        if pwd != confirm:
            _style_status(
                self.status_lbl,
                "كلمة المرور الجديدة وتأكيدها غير متطابقين.", "danger")
            return
        try:
            user_service.update_password(uid, pwd)
        except Exception as exc:
            _style_status(self.status_lbl, str(exc), "danger")
            return
        self.accept()


# ═══════════════════════════════════════════════════════════
#  الصفحة الرئيسية: قائمة الحسابات الموجودة
# ═══════════════════════════════════════════════════════════
class AccountsPage(QWidget):
    """تبويب إدارة الحسابات: يعرض الحسابات الموجودة ويفتح نوافذ منفصلة."""

    def __init__(self, current_username="", parent=None):
        super().__init__(parent)
        self.current_username = current_username
        self._build_ui()
        self._refresh_users()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        root = QVBoxLayout(content)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        root.addWidget(_label("👤 إدارة الحسابات والصلاحيات", 16, True))

        card = _card("الحسابات الموجودة")
        cv = QVBoxLayout(card)
        self.users_list = QListWidget()
        self.users_list.setMinimumHeight(300)
        apply_local_style(self.users_list, f"""
            QListWidget {{
                background: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                padding: 4px;
            }}
            QListWidget::item {{ padding: 9px; border-bottom: 1px solid {COLORS['border']}; }}
            QListWidget::item:selected {{
                background: {COLORS['primary_light']};
                color: {COLORS['primary']}; font-weight: bold;
            }}
        """)
        cv.addWidget(self.users_list)

        create_row = QHBoxLayout()
        create_row.addWidget(_button(
            "➕ إنشاء حساب جديد", COLORS["success"], self._open_create))
        create_row.addStretch()
        cv.addLayout(create_row)

        act_row = QHBoxLayout()
        self.edit_btn = _button(
            "✏️ تعديل الصلاحيات", COLORS["primary"], self._open_edit)
        self.pwd_btn = _button(
            "🔑 تغيير كلمة المرور", COLORS["purple"], self._open_password)
        self.active_btn = _button(
            "🔓 تفعيل / تعطيل", COLORS["warning"], self._toggle_active)
        self.delete_btn = _button(
            "🗑️ حذف", COLORS["danger"], self._delete_account)
        for btn in (self.edit_btn, self.pwd_btn, self.active_btn,
                    self.delete_btn):
            act_row.addWidget(btn)
        cv.addLayout(act_row)
        root.addWidget(card)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        _style_status(self.status_lbl, "", "muted")
        root.addWidget(self.status_lbl)
        root.addStretch()

        scroll.setWidget(content)
        outer.addWidget(scroll)
        self._page_scroll = scroll

    # --------------------------------------------------------
    def _selected_user(self):
        item = self.users_list.currentItem()
        if item is None:
            return None
        return user_service.get(item.data(Qt.UserRole))

    def _refresh_users(self, select_username=None):
        try:
            users = user_service.list_all()
        except Exception as exc:
            _style_status(self.status_lbl, f"تعذّر قراءة الحسابات: {exc}", "danger")
            return
        self.users_list.blockSignals(True)
        self.users_list.clear()
        for user in users:
            perms = ap.get_permissions(user["username"])
            mode = "قراءة فقط" if perms["read_only"] else "إدخال"
            pages = len(perms.get("allowed_pages") or [])
            state = "مفعّل" if user["is_active"] else "معطّل"
            item = QListWidgetItem(
                f"{user['username']}  —  {user['full_name'] or '—'}  "
                f"| {mode} | {pages} عنصر | {state}")
            item.setData(Qt.UserRole, user["id"])
            item.setData(Qt.UserRole + 1, user["username"])
            self.users_list.addItem(item)
        self.users_list.blockSignals(False)
        if self.users_list.count() and self.users_list.currentItem() is None:
            self.users_list.setCurrentRow(0)
        if select_username:
            for i in range(self.users_list.count()):
                if self.users_list.item(i).data(Qt.UserRole + 1) == select_username:
                    self.users_list.setCurrentRow(i)
                    break

    # --------------------------------------------------------
    def _open_create(self):
        dlg = AccountDialog("create", self.current_username, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            self._refresh_users()
            _style_status(self.status_lbl, "تم إنشاء الحساب بنجاح ✅", "success")

    def _open_edit(self):
        user = self._selected_user()
        if user is None:
            _style_status(self.status_lbl, "اختر حسابًا أولًا.", "danger")
            return
        dlg = AccountDialog(
            "edit", self.current_username, target_user=user, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            new_name = dlg.username_edit.text().strip() or user["username"]
            self._refresh_users(new_name)
            _style_status(
                self.status_lbl,
                f"تم حفظ تعديلات «{new_name}» ✅", "success")

    def _open_password(self):
        user = self._selected_user()
        dlg = PasswordDialog(
            user["username"] if user else "", parent=self)
        if dlg.exec_() == QDialog.Accepted:
            _style_status(self.status_lbl, "تم تغيير كلمة المرور ✅", "success")

    def _toggle_active(self):
        user = self._selected_user()
        if user is None:
            _style_status(self.status_lbl, "اختر حسابًا أولًا.", "danger")
            return
        if user["username"] == self.current_username:
            _style_status(self.status_lbl, "لا يمكن تعطيل حسابك الحالي.", "danger")
            return
        if user["username"].lower() == "admin":
            _style_status(
                self.status_lbl,
                "لا يمكن تعطيل حساب المدير العام admin.", "danger")
            return
        user_service.set_active(user["id"], not bool(user["is_active"]))
        self._refresh_users(user["username"])
        _style_status(self.status_lbl, "تم تحديث حالة الحساب.", "success")

    def _delete_account(self):
        user = self._selected_user()
        if user is None:
            _style_status(self.status_lbl, "اختر حسابًا أولًا.", "danger")
            return
        if user["username"] == self.current_username:
            _style_status(self.status_lbl, "لا يمكن حذف حسابك الحالي.", "danger")
            return
        if user["username"].lower() == "admin":
            _style_status(
                self.status_lbl,
                "حساب المدير العام admin محمي ولا يمكن حذفه.", "danger")
            return
        if QMessageBox.question(
                self, "تأكيد الحذف", f"حذف الحساب «{user['username']}»؟",
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        user_service.delete(user["id"])
        ap.delete_permissions(user["username"])
        self._refresh_users()
        _style_status(self.status_lbl, "تم حذف الحساب.", "success")
