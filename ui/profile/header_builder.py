# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/header_builder.py — نسخة البطاقة (v3 + باركود)
------------------------------------------------------------
  شريط مؤسسي (logo + اسم + ختم + إغلاق) + صف هوية (Avatar + اسم)
  🆕 يقبل widget باركود اختياري ويضعه تحت الاسم بجانب الصورة
============================================================
"""

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QMessageBox, QFileDialog, QWidget,
)
from pathlib import Path


print("[PROFILE-HEADER] v3 ID-Card + Barcode version loaded ✅")


PIC_DIR = Path(__file__).resolve().parent.parent / "_pics"
FALLBACK_PIC = PIC_DIR / "pe.jpeg"
PERSON_PIC_DIR = PIC_DIR / "persons"


def _load_avatar(label, pid, size):
    target = PERSON_PIC_DIR / f"{pid}.jpeg"
    path = target if target.exists() else FALLBACK_PIC
    pix = QPixmap(str(path))
    if not pix.isNull():
        label.setPixmap(pix.scaled(
            size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
        return
    label.setText("👤")
    label.setStyleSheet(
        "font-size: 44px; color: #FFFFFF; background: transparent;")


def _upload_photo(label, pid, dialog, size):
    path, _ = QFileDialog.getOpenFileName(
        dialog, "اختر صورة شخصية", str(PIC_DIR),
        "الصور (*.png *.jpg *.jpeg *.bmp)")
    if not path:
        return
    try:
        PERSON_PIC_DIR.mkdir(parents=True, exist_ok=True)
        pix = QPixmap(path)
        if pix.isNull():
            raise ValueError("تعذّر قراءة الصورة")
        target = PERSON_PIC_DIR / f"{pid}.jpeg"
        if not pix.save(str(target), "JPEG", 90):
            raise ValueError("تعذّر حفظ الصورة")
        _load_avatar(label, pid, size)
    except Exception as e:
        QMessageBox.warning(dialog, "تنبيه", f"لم يتم حفظ الصورة:\n{e}")


def build_header(dialog, data, barcode_widget=None):
    """
    يبني رأس البطاقة.
    
    المعاملات:
        dialog          : الحوار الأب (لرفع الصورة/الإغلاق)
        data            : قاموس بيانات الشخص (person, pid, is_global, ...)
        barcode_widget  : (اختياري) QLabel يحتوي باركود PDF417 صغير
                          يُوضع تحت الاسم بجانب الصورة مباشرة.
    """
    person = data["person"]

    header = QFrame()
    header.setObjectName("ProfileHeader")

    main_v = QVBoxLayout(header)
    main_v.setContentsMargins(0, 0, 0, 0)
    main_v.setSpacing(0)

    # ═══ الصف 1: شريط المؤسسة ═══
    band = QWidget()
    band.setObjectName("ProfileOrgBand")
    band_hl = QHBoxLayout(band)
    band_hl.setContentsMargins(26, 12, 26, 12)
    band_hl.setSpacing(14)

    logo = QLabel("🏛️")
    logo.setObjectName("ProfileOrgLogo")
    logo.setFixedSize(34, 34)
    logo.setAlignment(Qt.AlignCenter)
    band_hl.addWidget(logo)

    org_name = QLabel("المِرقاب")
    org_name.setObjectName("ProfileOrgName")
    band_hl.addWidget(org_name)
    band_hl.addStretch()

    reg_val = person.get("registration_number") or "—"
    seal = QLabel(f"REG  {reg_val}")
    seal.setObjectName("ProfileSeal")
    seal.setToolTip("رقم السجل الرسمي")
    band_hl.addWidget(seal)

    close_btn = QPushButton("✕")
    close_btn.setObjectName("ProfileClose")
    close_btn.setFixedSize(36, 36)
    close_btn.setCursor(Qt.PointingHandCursor)
    close_btn.clicked.connect(dialog.accept)
    band_hl.addWidget(close_btn)

    main_v.addWidget(band)

    # ═══ الصف 2: صف الهوية ═══
    identity = QWidget()
    identity.setObjectName("ProfileIdentity")
    id_hl = QHBoxLayout(identity)
    id_hl.setContentsMargins(28, 18, 28, 22)
    id_hl.setSpacing(24)

    # ── الصورة الشخصية ──
    avatar = QLabel()
    avatar.setObjectName("ProfileAvatar")
    avatar.setFixedSize(130, 155)
    avatar.setAlignment(Qt.AlignCenter)
    avatar.setCursor(Qt.PointingHandCursor)
    avatar.setToolTip("اضغط لرفع صورة شخصية")
    _load_avatar(avatar, data["pid"], QSize(130, 155))
    avatar.mousePressEvent = lambda _e: _upload_photo(
        avatar, data["pid"], dialog, QSize(130, 155))
    id_hl.addWidget(avatar)

    # ── عمود المعلومات (الاسم + الباركود + السطر التقني + الشارات) ──
    info = QVBoxLayout()
    info.setSpacing(5)

    # 1) الاسم + شارة الدور
    name_row = QHBoxLayout()
    name_row.setSpacing(10)
    name = QLabel(person.get("full_name") or "—")
    name.setObjectName("ProfileName")
    name.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    name_row.addWidget(name)

    if data.get("is_global"):
        b = QLabel("⭐ مسؤول عام")
        b.setObjectName("ProfileBadge")
        name_row.addWidget(b)
    elif data.get("is_team"):
        b = QLabel("⭐ عضو فريق")
        b.setObjectName("ProfileBadge")
        name_row.addWidget(b)
    name_row.addStretch()
    info.addLayout(name_row)

    # 2) 🆕 الباركود — تحت الاسم وبجانب الصورة
    if barcode_widget is not None:
        bc_row = QHBoxLayout()
        bc_row.setContentsMargins(0, 2, 0, 2)
        bc_row.setSpacing(0)
        bc_row.addWidget(barcode_widget, 0, Qt.AlignLeft | Qt.AlignVCenter)
        bc_row.addStretch()
        info.addLayout(bc_row)

    # 3) السطر التقني
    tech_parts = [
        f"ID #{person.get('id', '-')}",
        f"REG {person.get('registration_number') or '-'}",
        f"TEL {person.get('phone') or '-'}",
    ]
    tech_lbl = QLabel("   •   ".join(tech_parts))
    tech_lbl.setObjectName("ProfileTechLine")
    tech_lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    info.addWidget(tech_lbl)

    # 4) الشارات
    badges_row = _build_badges(data)
    if badges_row is not None:
        info.addLayout(badges_row)

    info.addStretch()
    id_hl.addLayout(info, 1)
    main_v.addWidget(identity)

    return header


def _build_badges(data):
    row = QHBoxLayout()
    row.setSpacing(8)
    person = data["person"]
    items = []
    if person.get("gender") == "male":
        items.append("♂ ذكر")
    elif person.get("gender") == "female":
        items.append("♀ أنثى")
    if data.get("families"):
        items.append(f"🏠 {len(data['families'])} عائلة")
    if data.get("invitations"):
        items.append(f"🎉 {len(data['invitations'])} دعوة")
    if data.get("roles"):
        items.append(f"🎭 {len(data['roles'])} دور")
    if data.get("locations"):
        items.append(f"📍 {len(data['locations'])} موقع")
    if not items:
        return None
    for text in items[:6]:
        b = QLabel(text)
        b.setObjectName("ProfileBadge")
        row.addWidget(b)
    row.addStretch()
    return row


__all__ = ["build_header"]