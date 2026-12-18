# -*- coding: utf-8 -*-
"""ui/profile/stats_builder.py — حبوب صغيرة"""

from PyQt5.QtWidgets import (
    QHBoxLayout, QWidget, QFrame, QLabel, QSizePolicy,
)

print("[PROFILE-STATS] v2 pills version loaded ✅")  # ← تحقق


def build_stats_row(data):
    stats = _collect_stats(data)
    if not stats:
        return None

    wrapper = QWidget()
    wrapper.setObjectName("ProfileStatsRow")
    hl = QHBoxLayout(wrapper)
    hl.setContentsMargins(0, 0, 0, 0)
    hl.setSpacing(8)

    for icon, label, value in stats[:8]:
        hl.addWidget(_make_pill(icon, label, value))
    hl.addStretch()
    return wrapper


def _collect_stats(data):
    cards = []
    if data["age"] is not None:
        cards.append(("🎂", "العمر", f"{data['age']}"))
    related = (len(data["children"]) + len(data["siblings"])
               + len(data["spouses"]))
    if related > 0:
        cards.append(("👨‍👩‍👦", "الأقارب", f"{related}"))
    if data["invitations"]:
        attended = sum(1 for i in data["invitations"] if i.get("attended"))
        cards.append(("🎉", "الفعاليات",
                      f"{attended}/{len(data['invitations'])}"))
    if data["families"]:
        cards.append(("🏠", "العائلات", f"{len(data['families'])}"))
    if data["team_events"]:
        cards.append(("⭐", "مسؤول عن", f"{len(data['team_events'])}"))
    if data["roles"]:
        cards.append(("🎭", "الأدوار", f"{len(data['roles'])}"))
    if data["locations"]:
        cards.append(("📍", "المواقع", f"{len(data['locations'])}"))
    if data["team_assignments"]:
        cards.append(("👥", "مناصب", f"{len(data['team_assignments'])}"))
    return cards


def _make_pill(icon, label, value):
    pill = QFrame()
    pill.setObjectName("ProfileStatPill")
    pill.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
    h = QHBoxLayout(pill)
    h.setContentsMargins(10, 5, 10, 5)
    h.setSpacing(6)

    icon_lbl = QLabel(icon)
    icon_lbl.setObjectName("ProfileStatIcon")
    h.addWidget(icon_lbl)

    val_lbl = QLabel(str(value))
    val_lbl.setObjectName("ProfileStatValue")
    h.addWidget(val_lbl)

    lbl = QLabel(label)
    lbl.setObjectName("ProfileStatLabel")
    h.addWidget(lbl)

    return pill


__all__ = ["build_stats_row"]