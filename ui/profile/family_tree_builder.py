# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/family_tree_builder.py  — v4 (Embed Real Tree)
------------------------------------------------------------
  ✅ يضمّن شجرة العائلة الحقيقية من ui/family_tree_view.py
  ✅ نفس الشكل والتفاعل الذي يعرفه المستخدم
  ✅ إذا تعذر التضمين → زر بديل لفتح الشجرة
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QWidget,
    QScrollArea,
)


def build_family_tree_section(parent, data, dialog):
    """
    يبني قسم شجرة العائلة داخل صفحة الملف الشخصي.

    يستخدم `ui.family_tree_view.FamilyTreeView` الحقيقية،
    ويعيد استخدام محتواها داخل الحاوية.
    """
    pid = data["pid"]

    card = QFrame()
    card.setObjectName("ProfileSection")
    v = QVBoxLayout(card)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(0)

    # ═══ الرأس ═══
    header = QHBoxLayout()
    header.setContentsMargins(16, 10, 16, 10)

    h_lbl = QLabel("🌳  شجرة العائلة")
    h_lbl.setObjectName("ProfileSectionTitle")
    h_lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    header.addWidget(h_lbl)
    header.addStretch()

    expand = QPushButton("⤢  نافذة كاملة")
    expand.setObjectName("ProfileTreeButton")
    expand.setCursor(Qt.PointingHandCursor)
    expand.clicked.connect(lambda: parent._open_tree_for(pid))
    header.addWidget(expand)

    v.addLayout(header)

    # ═══ الجسم ═══
    body = QWidget()
    body.setObjectName("ProfileTreeBody")
    bv = QVBoxLayout(body)
    bv.setContentsMargins(8, 8, 8, 8)

    # ═══ تضمين FamilyTreeView ═══
    embedded = False
    try:
        from ui.family_tree_view import FamilyTreeView

        # 1) إنشاء الشجرة (بدون exec_())
        viewer = FamilyTreeView(parent, person_id=pid)

        # 2) محاولة استخراج المحتوى
        inner = None

        # أ) إذا كانت QMainWindow → خذ centralWidget
        if hasattr(viewer, "centralWidget"):
            try:
                inner = viewer.centralWidget()
            except Exception:
                inner = None

        # ب) إذا كانت QDialog/QWidget → خذ الـ layout
        if inner is None:
            layout = viewer.layout()
            if layout is not None:
                inner = QWidget()
                inner.setLayout(layout)
                # نقل الملكية بأمان
                layout.setParent(inner)

        if inner is not None:
            inner.setParent(None)
            inner.setMinimumHeight(450)
            bv.addWidget(inner)
            embedded = True

    except Exception as e:
        print(f"[family_tree_builder] Cannot embed FamilyTreeView: {e}")

    # ═══ بديل في حال فشل التضمين ═══
    if not embedded:
        msg = QLabel(
            "تعذّر عرض الشجرة داخل الصفحة.\n"
            "اضغط الزر أدناه لعرضها في نافذة منفصلة."
        )
        msg.setAlignment(Qt.AlignCenter)
        msg.setWordWrap(True)
        msg.setStyleSheet(
            "color: #64748B; font-size: 13px; padding: 30px;"
            "background: transparent;")
        bv.addWidget(msg)

        btn = QPushButton("🌳  عرض شجرة العائلة")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(44)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #059669;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 10px 30px;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton:hover { background-color: #10B981; }
        """)
        btn.clicked.connect(lambda: parent._open_tree_for(pid))
        bv.addWidget(btn, alignment=Qt.AlignCenter)

    v.addWidget(body)
    return card


__all__ = ["build_family_tree_section"]