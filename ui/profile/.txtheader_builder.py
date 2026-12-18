# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/header_builder.py
  ----------------------------------------------------------
  يبني رأس نافذة الملف الشخصي:
      • Avatar (أيقونة دائرية)
      • الاسم الكبير
      • سطر فرعي (رقم سجل • مهنة • منطقة)
      • شارات (badges): ⭐ فريق • 🎉 فعاليات • 🎭 أدوار • 🏠 عائلات • 📍 مواقع • 👥 مجموعة
      • زر إغلاق (✕) في الزاوية

  يُستدعى من dialog_builder.build_profile_dialog().
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
)

from ..main_window_utils import COLORS, FONT_FAMILY, fs


def build_header(dialog, data):
    """
    يبني رأس النافذة (QFrame) مع كل العناصر.

    المعاملات:
        dialog : QDialog (يُستخدم لربط زر الإغلاق)
        data   : dict من data_loader.load_profile_data()

    يُعيد:
        QFrame — رأس النافذة جاهز للإضافة إلى layout.
    """
    person = data["person"]

    # ─── الإطار الأساسي مع تدرج أخضر ───
    header = QFrame()
    header.setStyleSheet(f"""
        QFrame {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {COLORS['sidebar']}, stop:1 #047857);
        }}
    """)

    hl = QHBoxLayout(header)
    hl.setContentsMargins(35, 26, 35, 26)
    hl.setSpacing(22)

    # ─── 1) Avatar ───
    avatar = QLabel("👤")
    avatar.setFixedSize(100, 100)
    avatar.setAlignment(Qt.AlignCenter)
    avatar.setStyleSheet("""
        background-color: rgba(255,255,255,0.15);
        border: 2px solid rgba(255,255,255,0.3);
        border-radius: 50px;
        font-size: 48px;
    """)
    hl.addWidget(avatar)

    # ─── 2) عمود المعلومات ───
    info = QVBoxLayout()
    info.setSpacing(6)

    # 2.1) الاسم
    name_lbl = QLabel(person["full_name"])
    name_lbl.setStyleSheet(f"""
        color: white;
        font-family: "{FONT_FAMILY}";
        font-size: {fs(22)}px;
        font-weight: bold;
        background: transparent;
    """)
    info.addWidget(name_lbl)

    # 2.2) السطر الفرعي (رقم سجل • مهنة • منطقة)
    sub_parts = []
    if person.get("registration_number"):
        sub_parts.append(f"📋 {person['registration_number']}")
    if person.get("occupation"):
        sub_parts.append(f"💼 {person['occupation']}")
    if person.get("region"):
        sub_parts.append(f"📍 {person['region']}")
    if sub_parts:
        sub = QLabel("   •   ".join(sub_parts))
        sub.setStyleSheet(f"""
            color: rgba(255,255,255,0.8);
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            background: transparent;
        """)
        info.addWidget(sub)

    # 2.3) الشارات (badges)
    badges_row = _build_badges_row(data)
    if badges_row is not None:
        info.addLayout(badges_row)

    hl.addLayout(info, 1)

    # ─── 3) زر الإغلاق (✕) ───
    close_top = QPushButton("✕")
    close_top.setFixedSize(40, 40)
    close_top.setCursor(Qt.PointingHandCursor)
    close_top.setStyleSheet(f"""
        QPushButton {{
            background: rgba(255,255,255,0.15);
            color: white;
            border: 1px solid rgba(255,255,255,0.3);
            border-radius: 20px;
            font-size: 16px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background: {COLORS['danger']};
            border-color: {COLORS['danger']};
        }}
    """)
    close_top.clicked.connect(dialog.accept)
    hl.addWidget(close_top, alignment=Qt.AlignTop)

    return header


# ═══════════════════════════════════════════════════════════
#  الشارات (badges)
# ═══════════════════════════════════════════════════════════
def _build_badges_row(data):
    """
    يبني صف الشارات. يُعيد QHBoxLayout أو None إن لم توجد شارات.
    """
    badges = QHBoxLayout()
    badges.setSpacing(8)
    badges.setContentsMargins(0, 6, 0, 0)

    count = 0

    def add_badge(text, bg, fg):
        nonlocal count
        b = QLabel(text)
        b.setStyleSheet(f"""
            background: {bg};
            color: {fg};
            border-radius: 10px;
            padding: 5px 14px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            font-weight: bold;
        """)
        badges.addWidget(b)
        count += 1

    # ⭐ عضو فريق
    if data["is_global"]:
        add_badge(
            "⭐  عضو فريق (مسؤول عام)",
            COLORS["star_light"], COLORS["warning_pressed"],
        )
    elif data["is_team"]:
        add_badge(
            "⭐  عضو فريق",
            COLORS["star_light"], COLORS["warning_pressed"],
        )

    # 🎉 مسؤول عن فعاليات
    if data["team_events"]:
        add_badge(
            f"🎉  مسؤول عن {len(data['team_events'])} فعالية",
            COLORS["primary_light"], COLORS["primary_pressed"],
        )

    # 🎭 أدوار
    if data["roles"]:
        add_badge(
            f"🎭  {len(data['roles'])} دور/مهمة",
            COLORS["warning_light"], COLORS["warning_pressed"],
        )

    # 👥 مناصب الفريق
    if data["team_assignments"]:
        add_badge(
            f"👥  {len(data['team_assignments'])} منصب",
            "rgba(139,92,246,0.25)", "#DDD6FE",
        )

    # 🏠 عائلات
    if data["families"]:
        add_badge(
            f"🏠  {len(data['families'])} عائلة",
            "rgba(16,185,129,0.25)", "#A7F3D0",
        )

    # 📍 مواقع
    if data["locations"]:
        add_badge(
            f"📍  {len(data['locations'])} موقع",
            "rgba(37,99,235,0.25)", "#BFDBFE",
        )

    # 👥 المجموعة
    if data["group_name"]:
        add_badge(
            f"👥  {data['group_name']}",
            "rgba(139,92,246,0.25)", "#DDD6FE",
        )

    if count == 0:
        return None

    badges.addStretch()
    return badges


__all__ = ["build_header"]