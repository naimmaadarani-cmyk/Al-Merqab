# -*- coding: utf-8 -*-
"""
family_map_adapter.py — تحويل بيانات البرنامج الحقيقية إلى بيانات المشهد ثلاثي الأبعاد.

لا ينشئ قاعدة بيانات ولا علاقات جديدة. يقرأ فقط من family_service /
relationship_service وطبقة db الموجودة، ويُنتج بنية وسيطة للعرض.
"""

import re

from database.db_manager import db
from services.family_service import family_service
from services.relationship_service import relationship_service
from services.custom_field_service import custom_field_service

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


def _resolve_person(token, all_people):
    """تحلّل قيمة حقل «النفوذ» إلى معرّف شخص موجود فعلًا."""
    text = str(token or "").strip()
    if not text:
        return None
    if text.isdigit():
        person_id = int(text)
        return person_id if person_id in all_people else None
    lowered = text.lower()
    for person_id, person in all_people.items():
        name = str(person.get("full_name") or "").strip().lower()
        if name and name == lowered:
            return person_id
    return None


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
    definitions = custom_field_service.list_definitions()
    classification_id = next((
        item["id"] for item in definitions
        if item.get("field_label") == "التصنيف"
        or item.get("field_key") == "cf_1"), None)
    influence_id = next((
        item["id"] for item in definitions
        if item.get("field_label") == "النفوذ"
        or item.get("field_key") == "cf_2"), None)
    custom_values = custom_field_service.get_all_values_map()
    status_labels = dict(STATUS_LABELS)

    for family in family_service.list_all():
        fid = family["id"]
        registries = []
        numbers = list(reg_map.get(fid) or [])
        # الأشخاص بلا رقم سجل مجموعة مستقلة تحت "—" ولا يُسقطون من المشهد
        if family_service.get_members_by_reg(fid, "—"):
            numbers.append("—")
        if not numbers:
            numbers = ["—"]
        for number in numbers:
            members = family_service.get_members_by_reg(fid, number)
            people = []
            for member in members:
                status = _status_of(member)
                if classification_id:
                    classification = (custom_values.get(member["id"], {})
                                      or {}).get(classification_id)
                    if classification and str(classification).strip():
                        status = str(classification).strip()
                        status_labels.setdefault(status, status)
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

    # علاقة «له نفوذ عليه» من حقل النفوذ المخصّص (بيانات حقيقية فقط)
    if influence_id:
        for source_id, values in custom_values.items():
            if source_id not in all_people:
                continue
            raw = (values or {}).get(influence_id)
            if not raw:
                continue
            for token in re.split(r"[,،;؛]+", str(raw)):
                target = _resolve_person(token, all_people)
                if not target or target == source_id:
                    continue
                key = (source_id, target, "influence")
                if key in seen:
                    continue
                seen.add(key)
                relationships.append({
                    "id": f"influence_{source_id}_{target}",
                    "source": source_id,
                    "target": target,
                    "type": "influence",
                    "label": RELATION_LABELS["influence"],
                    "direction": "out",
                })

    regions = sorted({
        person["region"] for person in all_people.values() if person.get("region")
    })
    return {
        "families": families,
        "relationships": relationships,
        "regions": regions,
        "status_labels": status_labels,
        "relation_labels": RELATION_LABELS,
        "stats": {
            "families": len(families),
            "people": len(all_people),
            "relationships": len(relationships),
        },
    }


__all__ = ["build_scene_data", "STATUS_LABELS", "RELATION_LABELS"]
