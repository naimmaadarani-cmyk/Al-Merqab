# -*- coding: utf-8 -*-
"""
============================================================
  map_server.schemas  —  نماذج Pydantic للتحقق من البيانات
  ----------------------------------------------------------
  تُستخدم هذه النماذج لـ:
      ① التحقق التلقائي من صحة مدخلات POST/PATCH.
      ② توليد توثيق Swagger UI تلقائيًا في /docs.
      ③ تحويل البيانات إلى dict جاهز لاستدعاء services/...

  النماذج:
      • LocationCreate   — إنشاء موقع جديد
      • LocationUpdate   — تعديل موقع (كل الحقول اختيارية)
      • ResolveRequest   — طلب تحليل نص/رابط
      • ResolveResponse  — رد تحليل النص/رابط

  ملاحظة:
      لا يوجد schemas للأشخاص أو المجموعات لأنها للقراءة فقط
      (GET) — لا تحتاج إلى body في الطلبات.
============================================================
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ═══════════════════════════════════════════════════════════
#  ① إنشاء موقع جديد
# ═══════════════════════════════════════════════════════════
class LocationCreate(BaseModel):
    """
    نموذج POST /api/locations

    الحقول الإلزامية:
        • person_id : معرف الشخص صاحب الموقع.
        • address   : نص العنوان (أو الإحداثيات أو رابط GMaps).

    الحقول الاختيارية:
        • label     : نوع المكان (منزل، عمل، ...). افتراضيًا: "منزل".
        • latitude  : خط العرض  — يُحسب تلقائيًا إن لم يُرسل.
        • longitude : خط الطول  — يُحسب تلقائيًا إن لم يُرسل.
        • color     : لون الدبوس. افتراضيًا: "#2563EB".
        • group_id  : معرف المجموعة (اختياري).
    """

    person_id: int = Field(..., gt=0, description="معرف الشخص")
    label: str = Field(default="منزل", max_length=100,
                       description="نوع المكان")
    address: str = Field(..., min_length=1, max_length=500,
                         description="نص العنوان أو الإحداثيات أو رابط Google Maps")
    latitude: Optional[float] = Field(default=None, ge=-90, le=90,
                                      description="خط العرض")
    longitude: Optional[float] = Field(default=None, ge=-180, le=180,
                                       description="خط الطول")
    color: str = Field(default="#2563EB", max_length=20,
                       description="لون الدبوس (HEX)")
    group_id: Optional[int] = Field(default=None,
                                    description="معرف المجموعة (اختياري)")

    @field_validator("address")
    @classmethod
    def _strip_address(cls, v: str) -> str:
        """إزالة الفراغات الزائدة والتأكد من أن النص غير فارغ."""
        v = (v or "").strip()
        if not v:
            raise ValueError("العنوان لا يمكن أن يكون فارغًا")
        return v

    @field_validator("label")
    @classmethod
    def _strip_label(cls, v: str) -> str:
        """إزالة الفراغات الزائدة من التسمية."""
        v = (v or "").strip()
        return v or "منزل"

    @field_validator("color")
    @classmethod
    def _validate_color(cls, v: str) -> str:
        """التحقق من صيغة اللون (يبدأ بـ # ويحتوي على 3 أو 6 خانات)."""
        v = (v or "").strip()
        if not v.startswith("#"):
            v = "#" + v
        if len(v) not in (4, 7):
            return "#2563EB"
        return v


# ═══════════════════════════════════════════════════════════
#  ② تعديل موقع موجود
# ═══════════════════════════════════════════════════════════
class LocationUpdate(BaseModel):
    """
    نموذج PATCH /api/locations/{id}

    كل الحقول اختيارية — فقط ما يُرسل هو ما يُعدَّل.
    لا يحتوي person_id (لا يُغيَّر مالك الموقع).
    """

    label: Optional[str] = Field(default=None, max_length=100)
    address: Optional[str] = Field(default=None,
                                   min_length=1, max_length=500)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    color: Optional[str] = Field(default=None, max_length=20)
    group_id: Optional[int] = Field(default=None)

    @field_validator("address")
    @classmethod
    def _strip_address(cls, v):
        if v is None:
            return None
        v = v.strip()
        if not v:
            raise ValueError("العنوان لا يمكن أن يكون فارغًا")
        return v

    @field_validator("label")
    @classmethod
    def _strip_label(cls, v):
        if v is None:
            return None
        return v.strip() or None


# ═══════════════════════════════════════════════════════════
#  ③ طلب تحليل نص/رابط
# ═══════════════════════════════════════════════════════════
class ResolveRequest(BaseModel):
    """
    نموذج POST /api/locations/resolve

    يُرسل النص ليتحلل:
        • عنوان نصي: "مثال: المدينة، المنطقة، البلد"
        • إحداثيات:  "33.8333, 35.8333"
        • رابط Google Maps (كامل أو مختصر)
    """

    text: str = Field(..., min_length=1, max_length=1000,
                      description="العنوان أو الإحداثيات أو رابط GMaps")

    @field_validator("text")
    @classmethod
    def _strip_text(cls, v: str) -> str:
        v = (v or "").strip()
        if not v:
            raise ValueError("النص لا يمكن أن يكون فارغًا")
        return v


# ═══════════════════════════════════════════════════════════
#  ④ رد تحليل النص/رابط
# ═══════════════════════════════════════════════════════════
class ResolveResponse(BaseModel):
    """
    رد POST /api/locations/resolve

    الحقول:
        • ok     : True إذا نجح التحليل.
        • lat/lng: الإحداثيات (None عند الفشل).
        • error  : رسالة الخطأ (None عند النجاح).
    """

    ok: bool = Field(..., description="هل نجح التحليل؟")
    lat: Optional[float] = Field(default=None, description="خط العرض")
    lng: Optional[float] = Field(default=None, description="خط الطول")
    error: Optional[str] = Field(default=None, description="رسالة الخطأ")