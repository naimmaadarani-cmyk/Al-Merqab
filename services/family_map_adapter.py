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
    "single_male": "أعزب",
    "married_male": "متزوج",
    "single_female": "عزباء",
    "married_female": "متزوجة",
    "single": "أعزب (بدون جنس)",
    "married": "متزوج/ة (بدون جنس)",
    "divorced": "مطلق/ة",
    "widowed": "أرمل/ة",
    "male": "ذكر",
    "female": "أنثى",
    "other": "غير محدد",
}

RELATION_LABELS = {
    "parent": "قرابة الوالدين",
    "father": "الأب",
    "mother": "الأم",
    "son": "الابن",
    "daughter": "الابنة",
    "brother": "الأخ",
    "sister": "الأخت",
    "grandfather": "الجد",
    "grandmother": "الجدة",
    "grandson": "الحفيد",
    "granddaughter": "الحفيدة",
    "uncle": "العم / الخال",
    "aunt": "العمة / الخالة",
    "cousin": "ابن العم / الخال",
    "nephew": "ابن الأخ / الأخت",
    "niece": "ابنة الأخ / الأخت",
    "sibling": "أخوة / أخوات",
    "spouse": "زوجية",
    "influence": "له نفوذ عليه",
    "family": "خط العائلة",
}


def _status_of(person: dict) -> str:
    if person.get("is_team_member"):
        return "team"
    marital = (person.get("marital_status") or "").strip()
    gender = (person.get("gender") or "").strip()
    if marital in ("single", "married") and gender in ("male", "female"):
        return f"{marital}_{gender}"
    if marital in ("single", "married", "divorced", "widowed"):
        return marital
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


def _detailed_relations(all_people) -> list:
    """أنواع القرابة المطلوبة، مشتقة من الخدمة الحالية لا من تخمين جديد."""
    relations = []
    pair_seen = {}

    def add(source, target, kind, symmetric=False):
        if source == target or source not in all_people or target not in all_people:
            return
        key = tuple(sorted((source, target))) if symmetric else (source, target)
        if key in pair_seen:
            return
        pair_seen[key] = kind
        relations.append({
            "id": f"kin_{kind}_{source}_{target}",
            "source": source,
            "target": target,
            "type": kind,
            "label": RELATION_LABELS.get(kind, kind),
            "direction": "out",
        })

    def gender_of(person_id):
        return all_people.get(person_id, {}).get("gender")

    for person_id in all_people:
        for parent in relationship_service.get_parents(person_id):
            kind = "father" if parent.get("gender") == "male" else "mother"
            add(parent["id"], person_id, kind)
        for child in relationship_service.get_children(person_id):
            kind = "son" if child.get("gender") == "male" else "daughter"
            add(person_id, child["id"], kind)
        for sibling in relationship_service.get_siblings(person_id):
            kind = "brother" if sibling.get("gender") == "male" else "sister"
            add(person_id, sibling["id"], kind, symmetric=True)
        for spouse in relationship_service.get_spouses(person_id):
            add(person_id, spouse["id"], "spouse", symmetric=True)
        for grandparent in relationship_service.get_grandparents(person_id):
            kind = "grandfather" if grandparent.get("gender") == "male" else "grandmother"
            add(grandparent["id"], person_id, kind)
        for grandchild in relationship_service.get_grandchildren(person_id):
            kind = "grandson" if grandchild.get("gender") == "male" else "granddaughter"
            add(person_id, grandchild["id"], kind)
        for relative in relationship_service.get_uncles_aunts(person_id):
            kind = "uncle" if relative.get("gender") == "male" else "aunt"
            add(relative["id"], person_id, kind)
        for cousin in relationship_service.get_cousins(person_id):
            add(person_id, cousin["id"], "cousin", symmetric=True)
        for relative in relationship_service.get_nephews_nieces(person_id):
            kind = "nephew" if relative.get("gender") == "male" else "niece"
            add(person_id, relative["id"], kind)
    return relations


def build_scene_data() -> dict:
    """إرجاع العائلات ← أرقام السجلات ← الأشخاص + العلاقات المسجّلة."""
    families = []
    all_people = {}
    reg_map = family_service.get_all_registration_numbers()
    family_list = family_service.list_all()
    family_by_name = {item["name"].strip(): item["id"] for item in family_list}
    # احتياطي: إن فقدت روابط person_family تُجمَع الأرقام من الأعمدة الحقيقية
    fallback_regs = {}
    for row in db.fetch_all(
            "SELECT family_name, registration_number FROM persons "
            "WHERE registration_number IS NOT NULL AND registration_number <> ''"):
        family_id = family_by_name.get((row["family_name"] or "").strip())
        if not family_id:
            continue
        numbers = fallback_regs.setdefault(family_id, [])
        number = str(row["registration_number"])
        if number not in numbers:
            numbers.append(number)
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

    for family in family_list:
        fid = family["id"]
        registries = []
        numbers = list(reg_map.get(fid) or fallback_regs.get(fid) or [])
        numbers = list(dict.fromkeys(numbers))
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
                    "gender": member.get("gender") or "",
                    "region": member.get("region") or family.get("origin_region") or "",
                    "status": status,
                    "status_label": status_labels.get(status, status),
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

    # لا يُسقط أي شخص من المشهد: غير المرتبطين بعائلة تظهر مجموعة عرض افتراضية
    unlinked_people = []
    for person in db.fetch_all("SELECT * FROM persons ORDER BY full_name"):
        if person["id"] in all_people:
            continue
        all_people[person["id"]] = person
        status = _status_of(person)
        if classification_id:
            classification = (custom_values.get(person["id"], {})
                              or {}).get(classification_id)
            if classification and str(classification).strip():
                status = str(classification).strip()
                status_labels.setdefault(status, status)
        unlinked_people.append({
            "id": person["id"],
            "name": person["full_name"],
            "gender": person.get("gender") or "",
            "region": person.get("region") or "",
            "status": status,
            "status_label": status_labels.get(status, status),
        })
    if unlinked_people:
        families.append({
            "id": "none",
            "name": "بدون عائلة",
            "region": "",
            "virtual": True,
            "registries": [{
                "id": "—", "number": "—", "people": unlinked_people,
            }],
        })

    relationships = _detailed_relations(all_people)
    seen = {(item["source"], item["target"], item["type"])
            for item in relationships}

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
