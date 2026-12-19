# -*- coding: utf-8 -*-
"""
family_map_adapter.py — تحويل بيانات البرنامج الحقيقية إلى بيانات المشهد ثلاثي الأبعاد.

لا ينشئ قاعدة بيانات ولا علاقات جديدة. يقرأ فقط من family_service /
relationship_service وطبقة db الموجودة، ويُنتج بنية وسيطة للعرض.
"""

from database.db_manager import db
from services.family_service import family_service
from services.relationship_service import relationship_service

STATUS_LABELS = {
    "team": "عضو الفريق",
    "single": "أعزب",
    "married": "متزوج",
    "divorced": "مطلق",
    "widowed": "أرمل",
    "male": "ذكر",
    "female": "أنثى",
    "other": "غير محدد",
}

RELATION_LABELS = {
    "parent": "قرابة الوالدين",
    "sibling": "أخوة / أخوات",
    "spouse": "زوجية",
    "influence": "له نفوذ عليه",
}


def _status_of(person: dict) -> str:
    if person.get("is_team_member"):
        return "team"
    marital = (person.get("marital_status") or "").strip()
    if marital in ("single", "married", "divorced", "widowed"):
        return marital
    gender = (person.get("gender") or "").strip()
    if gender in ("male", "female"):
        return gender
    return "other"


def _relation_rows():
    """العلاقات المخزّنة فعليًا باتجاهها الأصلي."""
    try:
        return db.fetch_all(
            "SELECT id, person_id, related_id, rel_type "
            "FROM relationships WHERE confirmed=1")
    except Exception as exc:
        print(f"[family_map_adapter] relations: {exc}")
        return []


def _parent_links():
    """علاقات الأب/الأم المخزّنة في أعمدة persons (لا تُخترع)."""
    try:
        return db.fetch_all(
            "SELECT id, father_id, mother_id FROM persons "
            "WHERE father_id IS NOT NULL OR mother_id IS NOT NULL")
    except Exception as exc:
        print(f"[family_map_adapter] parents: {exc}")
        return []


def build_scene_data() -> dict:
    """إرجاع العائلات ← أرقام السجلات ← الأشخاص + العلاقات المسجّلة."""
    families = []
    all_people = {}
    reg_map = family_service.get_all_registration_numbers()

    for family in family_service.list_all():
        fid = family["id"]
        registries = []
        numbers = reg_map.get(fid) or ["—"]
        for number in numbers:
            members = family_service.get_members_by_reg(fid, number)
            people = []
            for member in members:
                status = _status_of(member)
                people.append({
                    "id": member["id"],
                    "name": member["full_name"],
                    "region": member.get("region") or family.get("origin_region") or "",
                    "status": status,
                    "status_label": STATUS_LABELS.get(status, status),
                })
                all_people[member["id"]] = member
            registries.append({
                "id": str(number),
                "number": "—" if number == "—" else str(number),
                "people": people,
            })
        families.append({
            "id": fid,
            "name": family["name"],
            "region": family.get("origin_region") or "",
            "registries": registries,
        })

    seen = set()
    relationships = []
    for row in _relation_rows():
        source, target, kind = (row["person_id"], row["related_id"],
                                row["rel_type"])
        if source not in all_people or target not in all_people:
            continue
        key = (source, target, kind)
        if key in seen:
            continue
        seen.add(key)
        relationships.append({
            "id": f"rel_{row['id']}",
            "source": source,
            "target": target,
            "type": kind,
            "label": RELATION_LABELS.get(kind, kind),
            "direction": "out",
        })

    for row in _parent_links():
        child = row["id"]
        if child not in all_people:
            continue
        for column in ("father_id", "mother_id"):
            parent = row[column]
            if not parent or parent not in all_people:
                continue
            key = (parent, child, "parent")
            if key in seen:
                continue
            seen.add(key)
            relationships.append({
                "id": f"{column}_{child}",
                "source": parent,
                "target": child,
                "type": "parent",
                "label": RELATION_LABELS["parent"],
                "direction": "out",
            })

    regions = sorted({
        person["region"] for person in all_people.values() if person.get("region")
    })
    return {
        "families": families,
        "relationships": relationships,
        "regions": regions,
        "status_labels": STATUS_LABELS,
        "relation_labels": RELATION_LABELS,
        "stats": {
            "families": len(families),
            "people": len(all_people),
            "relationships": len(relationships),
        },
    }


__all__ = ["build_scene_data", "STATUS_LABELS", "RELATION_LABELS"]
