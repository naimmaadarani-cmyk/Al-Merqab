# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/sections_builder.py
  ----------------------------------------------------------
  يبني أقسام العرض في الملف الشخصي:

      • build_team_section       — الفريق العامل
      • build_locations_section  — المواقع والمجموعة
      • build_personal_section   — المعلومات الشخصية
      • build_contact_section    — معلومات التواصل
      • build_education_section  — التعليم والمهنة
      • build_families_section   — العائلات
      • build_roles_section      — الأدوار
      • build_interactions_section — مؤشرات التفاعل
      • build_notes_section      — الملاحظات

  كل دالة تُعيد QWidget جاهز للإضافة إلى layout.

  ⚠️  لا تُعيد None — إن لم توجد بيانات، تُعيد widget فارغ.
============================================================
"""

from PyQt5.QtWidgets import QWidget

from ..main_window_utils import COLORS


# ═══════════════════════════════════════════════════════════
#  الدالة المساعدة الأساسية (نفسها المستخدمة في main_window)
# ═══════════════════════════════════════════════════════════
def _make_section(parent, title, rows, color):
    """
    يبني قسماً واحداً باستخدام parent._profile_section_v2.
    """
    if hasattr(parent, "_profile_section_v2"):
        return parent._profile_section_v2(title, rows, color)
    # احتياط: إن لم توجد الدالة، نُرجع widget بسيط
    return _fallback_section(title, rows, color)


def _fallback_section(title, rows, color):
    """قسم احتياطي بسيط (يُستخدم فقط إن لم توجد الدالة الأصلية)."""
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QFrame, QVBoxLayout, QLabel
    from ..main_window_utils import FONT_FAMILY, fs

    card = QFrame()
    card.setStyleSheet(f"""
        QFrame {{
            background-color: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
        }}
    """)
    layout = QVBoxLayout(card)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)

    hdr = QLabel(title)
    hdr.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    hdr.setStyleSheet(f"""
        background-color: {color};
        color: white;
        font-family: "{FONT_FAMILY}";
        font-size: {fs(13)}px;
        font-weight: bold;
        padding: 10px 16px;
        border-top-left-radius: 10px;
        border-top-right-radius: 10px;
    """)
    layout.addWidget(hdr)

    body = QWidget()
    body_layout = QVBoxLayout(body)
    body_layout.setContentsMargins(14, 10, 14, 10)
    body_layout.setSpacing(6)

    for k, v in rows:
        row_lbl = QLabel(f"{k}:  {v}")
        row_lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        row_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            color: {COLORS['text']};
        """)
        body_layout.addWidget(row_lbl)

    layout.addWidget(body)
    return card


# ═══════════════════════════════════════════════════════════
#  1) قسم الفريق العامل
# ═══════════════════════════════════════════════════════════
def build_team_section(parent, data):
    """
    يبني قسم "الفريق العامل" (مناصب الشخص في هيكل الفريق).
    """
    rows = []
    for ta in data["team_assignments"]:
        icon = ta.get("position_icon") or "👥"
        label = (
            f"{icon}  {ta.get('position_title') or '—'}"
            f"  —  {ta.get('structure_name') or '—'}"
        )
        value_parts = []
        lvl = ta.get("position_level")
        if lvl:
            value_parts.append(f"مستوى {lvl}")
        mgr = ta.get("manager_name")
        if mgr:
            value_parts.append(f"👤 المدير: {mgr}")
        else:
            value_parts.append("👑 قمة الهرم")
        if ta.get("start_date"):
            value_parts.append(f"📅 {ta['start_date']}")
        if not ta.get("is_active", 1):
            value_parts.append("⛔ منتهي")
        value = "   •   ".join(value_parts) if value_parts else "-"
        rows.append((label, value))

    return _make_section(
        parent, "👥  الفريق العامل", rows, COLORS["purple"]
    )


# ═══════════════════════════════════════════════════════════
#  2) قسم المواقع والمجموعة
# ═══════════════════════════════════════════════════════════
def build_locations_section(parent, data):
    """
    يبني قسم "المواقع والمجموعة".
    """
    locations = data["locations"]
    group_name = data["group_name"]

    rows = [
        ("عدد المواقع", str(len(locations))),
        ("المجموعة", group_name or "-"),
    ]

    for i, loc in enumerate(locations, 1):
        label_txt = loc.get("label") or "موقع"
        addr = loc.get("address") or "-"
        grp = loc.get("group_name") or "-"
        rows.append(
            (f"{i}. {label_txt}", f"{addr}  •  👥 {grp}")
        )

    if not locations:
        rows.append(
            ("⚠️ ملاحظة", "لا يوجد موقع على الخريطة بعد")
        )

    return _make_section(
        parent, "📍  المواقع والمجموعة", rows, COLORS["primary"]
    )


# ═══════════════════════════════════════════════════════════
#  3) قسم المعلومات الشخصية
# ═══════════════════════════════════════════════════════════
def build_personal_section(parent, data):
    """
    يبني قسم "المعلومات الشخصية".
    """
    p = data["person"]

    personal = [
        ("الاسم الكامل", p.get("full_name")),
        ("📋 رقم السجل", p.get("registration_number")),
        ("معرّف قاعدة البيانات", f"#{p.get('id')}"),
        ("الاسم الأول", p.get("first_name")),
        ("اسم الأب", p.get("father_name")),
        ("اسم العائلة", p.get("family_name")),
        ("👩 اسم الأم", p.get("mother_name")),
        ("الجنس", {"male": "ذكر", "female": "أنثى"}.get(p.get("gender"))),
        ("تاريخ الميلاد", p.get("birth_date")),
        ("العمر", f"{data.get('age')} سنة" if data.get("age") is not None else None),
        ("الحالة الاجتماعية", {
            "single": "أعزب/عزباء",
            "married": "متزوج/متزوجة",
            "divorced": "مطلق/مطلقة",
            "widowed": "أرمل/أرملة",
        }.get(p.get("marital_status"))),
        ("العنوان", p.get("address")),
        ("المنطقة", p.get("region")),
        ("تاريخ الإضافة", p.get("created_at")),
        ("آخر تحديث", p.get("updated_at")),
    ]
    personal = [(k, v) for k, v in personal if v]

    return _make_section(
        parent, "👤  معلومات شخصية", personal, COLORS["primary"]
    )


# ═══════════════════════════════════════════════════════════
#  4) قسم معلومات التواصل
# ═══════════════════════════════════════════════════════════
def build_contact_section(parent, data):
    """
    يبني قسم "معلومات التواصل".
    """
    p = data["person"]

    contact = [
        ("الهاتف", p.get("phone")),
        ("هاتف بديل", p.get("alt_phone")),
        ("وسيلة التواصل المفضلة", p.get("preferred_contact")),
        ("سهولة التواصل", {
            "easy": "سهل", "medium": "متوسط", "hard": "صعب"
        }.get(p.get("contact_ease"))),
        ("آخر تواصل", p.get("last_contact")),
        ("مستوى التفاعل", {
            "high": "مرتفع", "medium": "متوسط",
            "low": "منخفض", "unknown": "غير معروف"
        }.get(p.get("events_engagement"))),
        ("الاستجابة للدعوات", {
            "always": "دائماً", "sometimes": "أحياناً",
            "rarely": "نادراً", "unknown": "غير معروف"
        }.get(p.get("invitation_response"))),
        ("المشاركة في الفعاليات", {
            "active": "نشطة", "medium": "متوسطة",
            "limited": "محدودة", "unknown": "غير معروف"
        }.get(p.get("activities_participation"))),
        ("المساهمة في المبادرات", {
            "yes": "نعم", "sometimes": "أحياناً",
            "no": "لا", "unknown": "غير معروف"
        }.get(p.get("initiatives_contribution"))),
    ]
    contact = [(k, v) for k, v in contact if v]

    return _make_section(
        parent, "📞  معلومات التواصل", contact, COLORS["success"]
    )


# ═══════════════════════════════════════════════════════════
#  5) قسم التعليم والمهنة
# ═══════════════════════════════════════════════════════════
def build_education_section(parent, data):
    """
    يبني قسم "التعليم والمهنة".
    """
    p = data["person"]

    edu = [
        ("الحالة التعليمية", {
            "student": "طالب",
            "employee": "موظف",
            "graduate": "خريج",
            "other": "أخرى",
        }.get(p.get("education_status"))),
        ("المدرسة/الجامعة", p.get("school_university")),
        ("الاختصاص", p.get("education_major")),
        ("المرحلة الدراسية", p.get("education_stage")),
        ("المهنة", p.get("occupation")),
        ("مكان العمل", p.get("workplace")),
        ("مجال العمل", p.get("work_field")),
    ]
    edu = [(k, v) for k, v in edu if v]

    return _make_section(
        parent, "🎓  التعليم والمهنة", edu, COLORS["purple"]
    )


# ═══════════════════════════════════════════════════════════
#  6) قسم العائلات
# ═══════════════════════════════════════════════════════════
def build_families_section(parent, data):
    """
    يبني قسم "العائلات".
    """
    families = data["families"]
    rows = []

    # استيراد family_service مؤجل
    try:
        from services.family_service import family_service
        HAS_FS = True
    except ImportError:
        HAS_FS = False

    for f in families:
        try:
            if HAS_FS:
                fam_nums = family_service.get_registration_numbers(f["id"])
            else:
                fam_nums = []
        except Exception:
            fam_nums = []

        label = f["name"]
        if fam_nums:
            label += f"   •   📋 {'، '.join(fam_nums[:3])}"
            if len(fam_nums) > 3:
                label += f"  (+{len(fam_nums) - 3})"
        rows.append((label, "عضو"))

    return _make_section(
        parent, "🏠  العائلات", rows, COLORS["pink"]
    )


# ═══════════════════════════════════════════════════════════
#  7) قسم الأدوار
# ═══════════════════════════════════════════════════════════
def build_roles_section(parent, data):
    """
    يبني قسم "الأدوار والمهام الإضافية".
    """
    roles = data["roles"]
    rows = []

    for r in roles:
        label = r.get("role_name") or "-"
        val_parts = []
        if r.get("event_title"):
            val_parts.append(f"🎉 {r['event_title']}")
        if r.get("notes"):
            val_parts.append(f"📝 {r['notes']}")
        value = "   •   ".join(val_parts) if val_parts else "-"
        rows.append((label, value))

    return _make_section(
        parent, "🎭  الأدوار والمهام الإضافية", rows,
        COLORS["warning"],
    )


# ═══════════════════════════════════════════════════════════
#  8) قسم مؤشرات التفاعل
# ═══════════════════════════════════════════════════════════
def build_interactions_section(parent, data):
    """
    يبني قسم "مؤشرات التفاعل".
    """
    p = data["person"]

    ind = [
        ("التفاعل مع الفعاليات", {
            "high": "مرتفع",
            "medium": "متوسط",
            "low": "منخفض",
        }.get(p.get("events_engagement"))),
        ("الاستجابة للدعوات", {
            "always": "غالبًا",
            "sometimes": "أحيانًا",
            "rarely": "نادرًا",
        }.get(p.get("invitation_response"))),
        ("المشاركة في الأنشطة", {
            "active": "نشط",
            "medium": "متوسط",
            "limited": "محدود",
        }.get(p.get("activities_participation"))),
        ("المساهمة في المبادرات", {
            "yes": "يشارك",
            "sometimes": "أحيانًا",
            "no": "لا يشارك",
        }.get(p.get("initiatives_contribution"))),
    ]
    ind = [(k, v) for k, v in ind if v]

    return _make_section(
        parent, "📊  مؤشرات التفاعل", ind, COLORS["primary"]
    )


# ═══════════════════════════════════════════════════════════
#  9) قسم الملاحظات
# ═══════════════════════════════════════════════════════════
def build_notes_section(parent, data):
    """
    يبني قسم "الملاحظات".
    """
    notes = data["notes"]
    rows = [
        (n["created_at"][:10], n["content"]) for n in notes
    ]

    return _make_section(
        parent, "📝  الملاحظات", rows, COLORS["text_muted"]
    )


# ═══════════════════════════════════════════════════════════
#  التصدير
# ═══════════════════════════════════════════════════════════
__all__ = [
    "build_team_section",
    "build_locations_section",
    "build_personal_section",
    "build_contact_section",
    "build_education_section",
    "build_families_section",
    "build_roles_section",
    "build_interactions_section",
    "build_notes_section",
]