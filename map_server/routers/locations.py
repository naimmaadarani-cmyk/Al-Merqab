# -*- coding: utf-8 -*-
"""
============================================================
  map_server.routers.locations  —  مسارات المواقع
  ----------------------------------------------------------
  كل المسارات هنا تبدأ بـ /api/locations (يُضيفها main.py).

  الـ Endpoints (11):
      GET    /api/locations                  → كل المواقع
      GET    /api/locations/labels           → قائمة التصنيفات
      GET    /api/locations/group-map        → قاموس مجموعة-لكل-شخص
      GET    /api/locations/by-person/{pid}  → مواقع شخص
      GET    /api/locations/by-group/{gid}   → مواقع مجموعة
      GET    /api/locations/{loc_id}         → موقع واحد
      POST   /api/locations                  → إنشاء موقع
      PATCH  /api/locations/{loc_id}         → تعديل موقع
      PATCH  /api/locations/{loc_id}/color   → تعديل اللون فقط
      PATCH  /api/locations/{loc_id}/group   → تعديل المجموعة فقط
      DELETE /api/locations/{loc_id}         → حذف موقع
      POST   /api/locations/resolve          → تحليل نص/رابط → إحداثيات

  ملاحظات:
      • ترتيب المسارات مهم: الثابتة قبل الديناميكية.
      • /resolve يوضع آخر POST ثابت.
      • نستخدم نفس الاستثناءات التي ترفعها الخدمات.
============================================================
"""

from fastapi import APIRouter, HTTPException, Query

from services.location_service import location_service
from map_server.schemas import (
    LocationCreate,
    LocationUpdate,
    ResolveRequest,
    ResolveResponse,
)


# ═══════════════════════════════════════════════════════════
#  الراوتر
# ═══════════════════════════════════════════════════════════
router = APIRouter()


# ═══════════════════════════════════════════════════════════
#  ① قائمة كل المواقع
# ═══════════════════════════════════════════════════════════
@router.get("", summary="كل المواقع")
def list_all_locations():
    """
    يعيد كل المواقع مع اسم الشخص واسم المجموعة.

    كل عنصر يحوي:
        - id, person_id, person_name
        - label, address
        - latitude, longitude, color, group_id, group_name
        - created_at
    """
    try:
        return location_service.list_all()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة المواقع: {e}",
        )


# ═══════════════════════════════════════════════════════════
#  ② قائمة التصنيفات (منزل، عمل، ...)
# ═══════════════════════════════════════════════════════════
@router.get("/labels", summary="تصنيفات المواقع")
def list_labels():
    """
    يعيد قائمة التصنيفات العربية المدعومة.

    Returns:
        {"labels": ["منزل", "منزل ثاني", "عمل", ...]}
    """
    try:
        return {"labels": list(location_service.LABELS)}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة التصنيفات: {e}",
        )


# ═══════════════════════════════════════════════════════════
#  ③ قاموس المجموعة لكل شخص
# ═══════════════════════════════════════════════════════════
@router.get("/group-map", summary="خريطة المجموعات لكل شخص")
def location_group_map():
    """
    قاموس: {person_id: {"count": N, "groups": [...], "colors": [...]}}

    يُستخدم لعرض:
        - عدد المواقع لكل شخص.
        - المجموعات التي ينتمي إليها.
        - الألوان المستخدمة في دبابيسه.
    """
    try:
        return location_service.get_location_group_map()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة خريطة المجموعات: {e}",
        )


# ═══════════════════════════════════════════════════════════
#  ④ مواقع شخص معيّن
# ═══════════════════════════════════════════════════════════
@router.get("/by-person/{person_id}", summary="مواقع شخص")
def locations_by_person(person_id: int):
    """
    يعيد كل مواقع شخص واحد (مع اسم المجموعة إن وُجد).

    Args:
        person_id: معرف الشخص.
    """
    try:
        return location_service.list_by_person(person_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة مواقع الشخص: {e}",
        )


# ═══════════════════════════════════════════════════════════
#  ⑤ مواقع مجموعة معيّنة
# ═══════════════════════════════════════════════════════════
@router.get("/by-group/{group_id}", summary="مواقع مجموعة")
def locations_by_group(group_id: int):
    """يعيد كل المواقع المرتبطة بمجموعة معيّنة."""
    try:
        return location_service.list_by_group(group_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر قراءة مواقع المجموعة: {e}",
        )


# ═══════════════════════════════════════════════════════════
#  ⑥ تحليل نص/رابط → إحداثيات
#  ⚠️ يوضع قبل /{loc_id} حتى لا يُطابق كمسار ديناميكي
# ═══════════════════════════════════════════════════════════
@router.post("/resolve", response_model=ResolveResponse,
             summary="تحليل عنوان/إحداثيات/رابط GMaps")
def resolve_location(body: ResolveRequest):
    """
    يحلّل النص المُرسل ويُرجع إحداثيات.

    يقبل:
        • عنوان نصي: "مثال: المدينة، المنطقة، البلد"
        • إحداثيات:  "33.8333, 35.8333"
        • رابط Google Maps كامل
        • رابط Google Maps مختصر (يتبع التحويل)

    Returns:
        ResolveResponse: {ok, lat, lng, error}
    """
    try:
        lat, lng = location_service.resolve_location(body.text)
    except Exception as e:
        # نُعيد ردًا واضحًا بدل استثناء
        return ResolveResponse(
            ok=False, lat=None, lng=None,
            error=f"فشل التحليل: {e}",
        )

    if lat is None or lng is None:
        return ResolveResponse(
            ok=False, lat=None, lng=None,
            error="لم يتم العثور على إحداثيات للنص المُدخل.",
        )

    return ResolveResponse(ok=True, lat=lat, lng=lng, error=None)


# ═══════════════════════════════════════════════════════════
#  ⑦ موقع واحد
# ═══════════════════════════════════════════════════════════
@router.get("/{loc_id}", summary="موقع واحد")
def get_location(loc_id: int):
    """يعيد موقعًا واحدًا بالتفصيل. يعيد 404 إن لم يوجد."""
    try:
        loc = location_service.get(loc_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"خطأ في قراءة الموقع: {e}",
        )

    if not loc:
        raise HTTPException(
            status_code=404,
            detail=f"لا يوجد موقع بالمعرف {loc_id}",
        )
    return loc


# ═══════════════════════════════════════════════════════════
#  ⑧ إنشاء موقع جديد
# ═══════════════════════════════════════════════════════════
@router.post("", summary="إنشاء موقع جديد")
def create_location(body: LocationCreate):
    """
    يُنشئ موقعًا جديدًا لشخص.

    Body:
        - person_id  (مطلوب، int)
        - address    (مطلوب، نص)
        - label      (افتراضي "منزل")
        - latitude   (اختياري — إن لم يُرسل، نحاول تحليله من address)
        - longitude  (اختياري — نفس الملاحظة)
        - color      (افتراضي "#2563EB")
        - group_id   (اختياري)

    Returns:
        {"id": <int>, "ok": True}
    """
    lat = body.latitude
    lng = body.longitude

    # ─── إن لم تُرسل إحداثيات، نحاول تحليلها من address ───
    if lat is None or lng is None:
        try:
            lat2, lng2 = location_service.resolve_location(body.address)
            if lat2 is not None and lng2 is not None:
                lat = lat2
                lng = lng2
        except Exception as e:
            # نتابع بدون إحداثيات — الموقع يُحفظ حتى بدون تحديد جغرافي
            print(f"[locations.create] resolve fail: {e}")

    try:
        loc_id = location_service.create(
            person_id=body.person_id,
            label=body.label,
            address=body.address,
            latitude=lat,
            longitude=lng,
            color=body.color,
            group_id=body.group_id,
        )
    except ValueError as e:
        # مثال: شخص غير موجود، عنوان فارغ
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر إنشاء الموقع: {e}",
        )

    return {"id": loc_id, "ok": True}


# ═══════════════════════════════════════════════════════════
#  ⑨ تعديل موقع
# ═══════════════════════════════════════════════════════════
@router.patch("/{loc_id}", summary="تعديل موقع")
def update_location(loc_id: int, body: LocationUpdate):
    """
    يُعدّل حقول موقع موجود.

    كل الحقول اختيارية — فقط ما يُرسل هو ما يُعدَّل.

    Returns:
        {"ok": True}
    """
    # نستخرج فقط الحقول المُرسلة (exclude_unset)
    payload = body.model_dump(exclude_unset=True, exclude_none=False)

    # احذف أي حقل قيمته None إذا كان المستخدم لم يُرسله فعلاً
    # (نُبقي None إذا أرسلها المستخدم صراحة لإفراغ الحقل)
    sent_fields = body.model_fields_set
    payload = {k: v for k, v in payload.items() if k in sent_fields}

    if not payload:
        raise HTTPException(
            status_code=400,
            detail="لا توجد حقول للتحديث.",
        )

    try:
        ok = location_service.update(loc_id, payload)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر التحديث: {e}",
        )

    if not ok:
        raise HTTPException(
            status_code=404,
            detail=f"لا يوجد موقع بالمعرف {loc_id}",
        )

    return {"ok": True}


# ═══════════════════════════════════════════════════════════
#  ⑩ تعديل لون الدبوس فقط
# ═══════════════════════════════════════════════════════════
@router.patch("/{loc_id}/color", summary="تعديل لون الدبوس")
def update_color(
    loc_id: int,
    color: str = Query(..., min_length=4, max_length=20,
                       description="اللون بصيغة HEX مثل '#2563EB'"),
):
    """
    يُعدّل لون دبوس الموقع فقط.

    Query:
        color (str): اللون (مثل "#2563EB")
    """
    try:
        location_service.update_color(loc_id, color)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر تحديث اللون: {e}",
        )
    return {"ok": True, "color": color}


# ═══════════════════════════════════════════════════════════
#  ⑪ تعديل مجموعة الموقع فقط
# ═══════════════════════════════════════════════════════════
@router.patch("/{loc_id}/group", summary="تعديل مجموعة الموقع")
def update_group(
    loc_id: int,
    group_id: int = Query(..., description="معرف المجموعة"),
):
    """
    يُعدّل مجموعة الموقع فقط.

    Query:
        group_id (int): معرف المجموعة الجديدة.
    """
    try:
        location_service.update_group(loc_id, group_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر تحديث المجموعة: {e}",
        )
    return {"ok": True, "group_id": group_id}


# ═══════════════════════════════════════════════════════════
#  ⑫ حذف موقع
# ═══════════════════════════════════════════════════════════
@router.delete("/{loc_id}", summary="حذف موقع")
def delete_location(loc_id: int):
    """
    يحذف موقعًا. لا يفشل إذا لم يكن موجودًا (idempotent).

    Returns:
        {"ok": True}
    """
    try:
        location_service.delete(loc_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"تعذّر الحذف: {e}",
        )
    return {"ok": True}