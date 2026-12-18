# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/detail_sections.py
------------------------------------------------------------
  أقسام إضافية تثري صفحة عرض الملف الشخصي:
    • سجل البيانات التقني
    • خط زمني للنشاط
    • المواقع والتفاصيل الجغرافية
    • المجموعات
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
)

from ..main_window_utils import COLORS
from .sections_builder import _make_section


def build_record_section(parent, data):
    p = data["person"]
    rows = [
        ("معرّف السجل", f"#{p.get('id')}"),
        ("رقم السجل", p.get("registration_number") or "-"),
        ("عضو الفريق", "نعم" if data.get("is_team") else "لا"),
        ("عام", "نعم" if data.get("is_global") else "لا"),
        ("الأقارب المسجّلون",
         len(data.get("children") or []) +
         len(data.get("siblings") or []) +
         len(data.get("spouses") or [])),
        ("العائلات", len(data.get("families") or [])),
        ("الدعوات", len(data.get("invitations") or [])),
        ("الأدوار", len(data.get("roles") or [])),
        ("المواقع", len(data.get("locations") or [])),
        ("الملاحظات", len(data.get("notes") or [])),
        ("تاريخ الإضافة", p.get("created_at") or "-"),
        ("آخر تحديث", p.get("updated_at") or "-"),
    ]
    return _make_section(parent, "🗂️  سجل البيانات", rows, COLORS["warning"])


def build_timeline_section(parent, data):
    events = []
    for inv in (data.get("invitations") or []):
        events.append((
            inv.get("event_date") or "",
            f"🎉 {inv.get('event_title') or 'دعوة'}",
            "حضر" if inv.get("attended") else
            ("ردّ" if inv.get("responded") else "مدعو"),
        ))
    for role in (data.get("roles") or []):
        events.append((
            role.get("created_at") or "",
            f"🎭 {role.get('role_name') or 'دور'}",
            "دور مسجّل",
        ))
    last = data["person"].get("last_contact")
    if last:
        events.append((last, "📞 آخر تواصل", "معلومة تواصل"))
    events = sorted((e for e in events if e[0]), key=lambda x: x[0], reverse=True)[:12]
    if not events:
        return None

    card = QFrame()
    card.setObjectName("ProfileSection")
    v = QVBoxLayout(card)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(8)
    title = QLabel("🕒  خط النشاط الزمني")
    title.setObjectName("ProfileSectionTitle")
    title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    v.addWidget(title)
    body = QVBoxLayout()
    body.setContentsMargins(12, 4, 12, 12)
    body.setSpacing(6)
    for date_txt, label, status in events:
        item = QFrame()
        item.setObjectName("ProfileTimelineItem")
        h = QHBoxLayout(item)
        h.setContentsMargins(10, 6, 10, 6)
        h.setSpacing(10)
        d = QLabel(date_txt)
        d.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        d.setStyleSheet("font-family: Consolas, monospace; font-weight: bold;")
        d.setFixedWidth(110)
        h.addWidget(d)
        l = QLabel(label)
        l.setWordWrap(True)
        l.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        h.addWidget(l, 1)
        s = QLabel(status)
        s.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        s.setStyleSheet("font-weight: bold;")
        h.addWidget(s)
        body.addWidget(item)
    v.addLayout(body)
    return card


def build_locations_detail_section(parent, data):
    locations = data.get("locations") or []
    rows = []
    for loc in locations:
        lat, lng = loc.get("latitude"), loc.get("longitude")
        coord = f"{lat:.5f}, {lng:.5f}" if lat is not None and lng is not None else "-"
        rows.extend([
            (f"📍 {loc.get('label') or 'موقع'} — العنوان", loc.get("address")),
            (f"📍 {loc.get('label') or 'موقع'} — الإحداثيات", coord),
        ])
    if not rows:
        rows = [("المواقع", "لا توجد مواقع مسجّلة")]
    return _make_section(parent, "🗺️  تفاصيل المواقع", rows, COLORS["success"])


def build_groups_section(parent, data):
    group = data.get("group_name")
    rows = [
        ("المجموعة", group or "لا توجد مجموعة"),
        ("عدد العائلات", len(data.get("families") or [])),
        ("الحالة", "عضو في مجموعة" if group else "بدون مجموعة"),
    ]
    return _make_section(parent, "👥  المجموعة", rows, COLORS["pink"])


__all__ = [
    "build_record_section", "build_timeline_section",
    "build_locations_detail_section", "build_groups_section",
]
