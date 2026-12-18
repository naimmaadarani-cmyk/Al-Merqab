# -*- coding: utf-8 -*-
"""
============================================================
  map_server.routers.persons  —  مسارات الأشخاص
  ----------------------------------------------------------
  كل المسارات هنا تبدأ بـ /api/persons (يُضيفها main.py).

  الـ Endpoints:
      GET  /api/persons                    → كل الأشخاص مع علامة الفريق
      GET  /api/persons/with-locations     → الأشخاص الذين لهم موقع
      GET  /api/persons/without-locations  → الأشخاص بلا موقع
      GET  /api/persons/{person_id}        → شخص واحد بالتفصيل

  ملاحظات:
      • كل الدوال للقراءة فقط (لا POST/PATCH/DELETE).
      • التعديل يتم من PyQt فقط — الواجهة عرض فقط للأشخاص.
      • ترتيب المسارات مهم: الثابتة قبل الديناميكية.
============================================================
"""

from fastapi import APIRouter, HTTPException

from services.person_service import person_service
from services.location_service import location_service


# ═══════════════════════════════════════════════════════════
#  الراوتر
# ═══════════════════════════════════════════════════════════
router = APIRouter()


# ═══════════════════════════════════════════════════════════
#  ① قائمة كل الأشخاص
# ═══════════════════════════════════════════════════════════
@router.get("", summary="كل الأشخاص")
def list_persons():
    """
    يعيد قائمة كل الأشخاص مع علامة «عضو فريق» (_is_team).

    الاستخدام:
        - القائمة الجانبية في الواجهة.
        - قوائم الاختيار في النماذج.

    Returns:
        list[dict]: كل عنصر يحوي:
            - id
            - full_name
            - phone
            - region
            - is_team (bool)  ← مُعاد تسميته من _is_team
    """
    try:
        rows = person_service.list_all_with_team_marker()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة الأشخاص: {e}",
        )

    # تنظيف المخرجات — نحوّل _is_team إلى is_team (أنظف للـ JS)
    result = []
    for p in rows:
        result.append({
            "id": p["id"],
            "full_name": p.get("full_name") or "—",
            "phone": p.get("phone"),
            "region": p.get("region"),
            "is_team": bool(p.get("_is_team", False)),
        })
    return result


# ═══════════════════════════════════════════════════════════
#  ② الأشخاص الذين لهم موقع على الخريطة
# ═══════════════════════════════════════════════════════════
@router.get("/with-locations", summary="أشخاص لهم مواقع")
def persons_with_locations():
    """
    يعيد الأشخاص الذين لهم موقع واحد على الأقل.

    كل عنصر يحوي:
        - person_id, person_name, phone, region
        - location_count : عدد المواقع
        - group_names    : أسماء المجموعات (مفصولة بفواصل) أو None

    مفيد لعرض عدّاد في القائمة الجانبية.
    """
    try:
        return location_service.get_persons_with_locations()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة الأشخاص مع المواقع: {e}",
        )


# ═══════════════════════════════════════════════════════════
#  ③ الأشخاص بلا موقع
# ═══════════════════════════════════════════════════════════
@router.get("/without-locations", summary="أشخاص بلا مواقع")
def persons_without_locations():
    """
    يعيد الأشخاص الذين لا يوجد لهم أي موقع محفوظ.

    مفيد لاقتراح "أضف موقعًا لهؤلاء".
    """
    try:
        return location_service.get_persons_without_locations()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة الأشخاص بلا مواقع: {e}",
        )


# ═══════════════════════════════════════════════════════════
#  ④ شخص واحد بالتفصيل
# ═══════════════════════════════════════════════════════════
@router.get("/{person_id}", summary="شخص واحد")
def get_person(person_id: int):
    """
    يعيد بيانات شخص واحد.

    Args:
        person_id (int): معرف الشخص.

    Raises:
        404: إذا لم يوجد الشخص.

    Returns:
        dict: كل حقول جدول persons.
    """
    try:
        p = person_service.get(person_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"خطأ في قراءة الشخص: {e}",
        )

    if not p:
        raise HTTPException(
            status_code=404,
            detail=f"لا يوجد شخص بالمعرف {person_id}",
        )
    return p