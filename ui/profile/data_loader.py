# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/data_loader.py
  ----------------------------------------------------------
  يجمع كل البيانات المطلوبة لعرض الملف الشخصي في dict واحد.

  يُستدعى من dialog_builder.build_profile_dialog().
============================================================
"""

from PyQt5.QtWidgets import QMessageBox


def load_profile_data(parent, pid):
    """
    يجلب كل بيانات الملف الشخصي.

    المعاملات:
        parent : MainWindow (يُستخدم لرسائل الخطأ)
        pid    : معرّف الشخص

    يُعيد:
        dict بكل البيانات، أو None إن فشل جلب الشخص الأساسي.
    """
    # ─── استيرادات الخدمات (مؤجلة لتجنب circular imports) ───
    from services.person_service import person_service
    from services.relationship_service import relationship_service
    from services.family_service import family_service

    try:
        from services.location_service import location_service
        HAS_LOCATION = True
    except ImportError:
        location_service = None
        HAS_LOCATION = False

    try:
        from services.team_service import team_service
        HAS_TEAM_SERVICE = True
    except ImportError:
        team_service = None
        HAS_TEAM_SERVICE = False

    # ─── 1) الشخص الأساسي ───
    try:
        person = person_service.get(pid)
        if not person:
            return None
    except Exception as e:
        QMessageBox.warning(
            parent, "تنبيه",
            f"تعذّر قراءة البيانات:\n{e}"
        )
        return None

    # ─── 2) معلومات الفريق ───
    is_team = person_service.is_team_member(pid)
    is_global = person_service.is_global_team_member(pid)
    team_events = person_service.get_team_events(pid)

    # ─── 3) العلاقات ───
    rs = relationship_service
    father = rs.get_father(pid)
    mother = rs.get_mother(pid)
    spouses = rs.get_spouses(pid)
    children = rs.get_children(pid)
    siblings = rs.get_siblings(pid)
    grandparents = rs.get_grandparents(pid)
    grandchildren = rs.get_grandchildren(pid)

    # ─── 4) المواقع والمجموعة ───
    locations = []
    person_group_name = None
    try:
        if HAS_LOCATION and location_service is not None:
            locations = location_service.list_by_person(pid)
            if locations:
                for loc in locations:
                    if loc.get("group_name"):
                        person_group_name = loc["group_name"]
                        break
    except Exception as e:
        print(f"[profile locations] {e}")

    if not person_group_name:
        try:
            from services.group_service import group_service
            g = group_service.group_of(pid)
            if g:
                person_group_name = g.get("name")
        except Exception:
            pass

    # ─── 5) العائلات ───
    try:
        families = family_service.families_of(pid)
    except Exception:
        families = []

    # ─── 6) الدعوات ───
    try:
        from database.db_manager import db
        invitations = db.fetch_all(
            """SELECT i.*, e.title AS event_title, e.event_date
               FROM invitations i
               JOIN events e ON e.id = i.event_id
               WHERE i.person_id=?
               ORDER BY e.event_date DESC""",
            (pid,),
        )
    except Exception:
        invitations = []

    # ─── 7) الملاحظات ───
    try:
        notes = person_service.get_notes(pid)
    except Exception:
        notes = []

    # ─── 8) الأدوار ───
    try:
        person_roles = person_service.get_roles(pid)
    except Exception:
        person_roles = []

    # ─── 9) مناصب الفريق ───
    person_team_assignments = []
    if HAS_TEAM_SERVICE:
        try:
            person_team_assignments = (
                team_service.get_person_positions(pid) or []
            )
        except Exception as e:
            print(f"[profile team] {e}")
            person_team_assignments = []

    # ─── 10) العمر ───
    try:
        age = person_service.age_of(pid)
    except Exception:
        age = None

    # ─── تجميع كل شيء ───
    return {
        # الشخص
        "person": person,
        "pid": pid,
        "age": age,
        # الفريق
        "is_team": is_team,
        "is_global": is_global,
        "team_events": team_events,
        "team_assignments": person_team_assignments,
        "has_team_service": HAS_TEAM_SERVICE,
        # العلاقات
        "father": father,
        "mother": mother,
        "spouses": spouses,
        "children": children,
        "siblings": siblings,
        "grandparents": grandparents,
        "grandchildren": grandchildren,
        # المواقع
        "locations": locations,
        "group_name": person_group_name,
        "has_location": HAS_LOCATION,
        # العائلات
        "families": families,
        # الدعوات
        "invitations": invitations,
        # الملاحظات
        "notes": notes,
        # الأدوار
        "roles": person_roles,
    }


__all__ = ["load_profile_data"]