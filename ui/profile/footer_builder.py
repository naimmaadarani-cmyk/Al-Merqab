# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/footer_builder.py
  ----------------------------------------------------------
  يبني شريط الأزرار السفلي في نافذة الملف الشخصي:

      • 🔗 إدارة العلاقات
      • 👥 الفريق العامل (اختياري)
      • 🎭 صفحة الأدوار
      • 🌳 شجرة العائلة
      • ✏️ تعديل
      • إغلاق

  كل زر:
      • يغلق النافذة الحالية (dlg.accept())
      • يستدعي دالة من MainWindow (parent._open_xxx)

  يُستدعى من dialog_builder.build_profile_dialog().
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QPushButton, QDialog,
)

from ..main_window_utils import COLORS
from ..main_window_styles import button_qss


def build_footer(parent, dialog, data):
    """
    يبني شريط الأزرار السفلي.

    المعاملات:
        parent : MainWindow (يُستدعى parent._open_relations_for إلخ)
        dialog : QDialog (يُغلق عند النقر)
        data   : dict من data_loader.load_profile_data()

    يُعيد:
        QFrame — شريط الأزرار.
    """
    pid = data["pid"]

    # ─── الإطار الأساسي ───
    footer = QFrame()
    footer.setStyleSheet(f"""
        QFrame {{
            background: white;
            border-top: 1px solid {COLORS['border']};
        }}
    """)

    fl = QHBoxLayout(footer)
    fl.setContentsMargins(30, 14, 30, 14)
    fl.setSpacing(10)

    # ═══ 1) إدارة العلاقات ═══
    relations_btn = QPushButton("🔗  إدارة العلاقات")
    relations_btn.setCursor(Qt.PointingHandCursor)
    relations_btn.setMinimumHeight(44)
    relations_btn.setStyleSheet(button_qss(
        COLORS["purple"],
        COLORS["purple_hover"],
        COLORS["purple_pressed"],
        padding="10px 24px",
    ))

    def do_relations():
        dialog.accept()
        parent._open_relations_for(pid)

    relations_btn.clicked.connect(do_relations)
    fl.addWidget(relations_btn)

    # ═══ 2) الفريق العامل (إن وُجد) ═══
    if data["has_team_service"] and data["team_assignments"]:
        team_btn = QPushButton("👥  الفريق العامل")
        team_btn.setCursor(Qt.PointingHandCursor)
        team_btn.setMinimumHeight(44)
        team_btn.setStyleSheet(button_qss(
            COLORS["purple"],
            COLORS["purple_hover"],
            COLORS["purple_pressed"],
            padding="10px 24px",
        ))

        def do_team():
            dialog.accept()
            parent._open_team_for(pid)

        team_btn.clicked.connect(do_team)
        fl.addWidget(team_btn)

    # ═══ 3) صفحة الأدوار ═══
    roles_btn = QPushButton("🎭  صفحة الأدوار")
    roles_btn.setCursor(Qt.PointingHandCursor)
    roles_btn.setMinimumHeight(44)
    roles_btn.setStyleSheet(button_qss(
        COLORS["warning"],
        COLORS["warning_hover"],
        COLORS["warning_pressed"],
        padding="10px 24px",
    ))

    def do_roles():
        dialog.accept()
        parent._open_roles_for(pid)

    roles_btn.clicked.connect(do_roles)
    fl.addWidget(roles_btn)

    # ═══ 4) شجرة العائلة ═══
    tree_btn = QPushButton("🌳  شجرة العائلة")
    tree_btn.setCursor(Qt.PointingHandCursor)
    tree_btn.setMinimumHeight(44)
    tree_btn.setStyleSheet(button_qss(
        COLORS["primary"],
        COLORS["primary_hover"],
        COLORS["primary_pressed"],
        padding="10px 24px",
    ))

    def do_tree():
        dialog.accept()
        parent._open_tree_for(pid)

    tree_btn.clicked.connect(do_tree)
    fl.addWidget(tree_btn)

    # ═══ 5) تعديل ═══
    edit_btn = QPushButton("✏️  تعديل")
    edit_btn.setCursor(Qt.PointingHandCursor)
    edit_btn.setMinimumHeight(44)
    edit_btn.setStyleSheet(button_qss(
        COLORS["primary"],
        COLORS["primary_hover"],
        COLORS["primary_pressed"],
        padding="10px 24px",
    ))

    def do_edit():
        dialog.accept()
        try:
            from ui.person_form import PersonForm
            f = PersonForm(parent, person_id=pid)
            if f.exec_() == QDialog.Accepted:
                parent.refresh_persons()
        except Exception as e:
            print(f"[edit from profile] {e}")

    edit_btn.clicked.connect(do_edit)
    fl.addWidget(edit_btn)

    # ═══ مسافة مرنة ═══
    fl.addStretch()

    # ═══ 6) إغلاق ═══
    close_btn = QPushButton("إغلاق")
    close_btn.setCursor(Qt.PointingHandCursor)
    close_btn.setMinimumHeight(44)
    close_btn.setStyleSheet(button_qss(
        "#94A3B8", "#CBD5E1", "#64748B",
        padding="10px 30px",
    ))
    close_btn.clicked.connect(dialog.accept)
    fl.addWidget(close_btn)

    # توحيد الشكل مع تنسيق نافذة الملف
    footer.setObjectName("ProfileFooter")
    footer.setStyleSheet("")
    for btn in footer.findChildren(QPushButton):
        text = btn.text()
        btn.setStyleSheet("")
        if "حذف" in text:
            btn.setObjectName("ProfileDanger")
        else:
            btn.setObjectName("ProfileAction")

    return footer


__all__ = ["build_footer"]