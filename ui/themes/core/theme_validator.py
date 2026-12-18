# -*- coding: utf-8 -*-
"""
============================================================
  theme_validator.py
------------------------------------------------------------
  يتحقق من صحة بيانات الثيم (JSON) قبل تطبيقه.
  يتأكد من:
    • وجود المفاتيح الأساسية (theme_id, name, colors).
    • أن جميع الألوان بتنسيق HEX صحيح (#RRGGBB).
    • أن جميع الحقول النصية والأرقام في أماكنها الصحيحة.
============================================================
"""

import re

# الألوان الإلزامية التي يجب أن يحتوي عليها أي ثيم
REQUIRED_COLORS = [
    "window_bg",
    "sidebar_bg",
    "card_bg",
    "input_bg",
    "text_primary",
    "text_secondary",
    "accent",
    "success",
    "danger",
    "warning",
    "border"
]

# نمط التحقق من لون HEX (يدعم #RRGGBB و #AARRGGBB)
HEX_COLOR_REGEX = re.compile(r'^#(?:[0-9a-fA-F]{3}){1,2}$|^#(?:[0-9a-fA-F]{4}){1,2}$')

def is_valid_hex(color_str: str) -> bool:
    """يتحقق مما إذا كانت القيمة هي لون HEX صالح"""
    if not isinstance(color_str, str):
        return False
    if not color_str.startswith("#"):
        return False
    return bool(HEX_COLOR_REGEX.match(color_str))

def validate_theme(theme_data: dict) -> tuple[bool, list[str]]:
    """
    يتحقق من صحة الثيم بالكامل.
    يعيد: (هل_صالح, قائمة_الأخطاء)
    """
    errors = []

    if not isinstance(theme_data, dict):
        return False, ["بيانات الثيم ليست قاموساً (Dictionary) صالحاً."]

    # 1. التحقق من المفاتيح الأساسية
    if "theme_id" not in theme_data or not isinstance(theme_data["theme_id"], str):
        errors.append("المفتاح 'theme_id' مفقود أو غير صالح.")
        
    if "name" not in theme_data or not isinstance(theme_data["name"], str):
        errors.append("المفتاح 'name' مفقود أو غير صالح.")

    if "colors" not in theme_data or not isinstance(theme_data["colors"], dict):
        errors.append("المفتاح 'colors' مفقود أو ليس قاموساً.")
        return False, errors  # لا فائدة من إكمال الفحص إذا لم توجد الألوان

    colors = theme_data["colors"]

    # 2. التحقق من وجود جميع الألوان الإلزامية
    for color_key in REQUIRED_COLORS:
        if color_key not in colors:
            errors.append(f"اللون المطلوب '{color_key}' مفقود.")
        elif not is_valid_hex(colors[color_key]):
            errors.append(f"قيمة اللون '{color_key}' غير صالحة ({colors[color_key]}). يجب أن تكون بصيغة HEX مثل #FFFFFF.")

    # 3. التحقق من الألوان الإضافية (إن وجدت)
    for key, value in colors.items():
        if key not in REQUIRED_COLORS:
            if not is_valid_hex(value):
                errors.append(f"قيمة اللون الإضافي '{key}' غير صالحة ({value}).")

    # 4. التحقق من الخصائص الاختيارية (إذا تم إضافتها مستقبلاً)
    if "typography" in theme_data:
        typo = theme_data["typography"]
        if isinstance(typo, dict):
            if "font_family" in typo and not isinstance(typo["font_family"], str):
                errors.append("خطأ في 'typography.font_family': يجب أن يكون نصاً.")
            for size_key in ("font_size", "title_size", "button_size"):
                if size_key in typo and not isinstance(typo[size_key], (int, float)):
                    errors.append(f"خطأ في 'typography.{size_key}': يجب أن يكون رقماً.")

    if "dimensions" in theme_data:
        dims = theme_data["dimensions"]
        if isinstance(dims, dict):
            for dim_key in ("sidebar_width", "titlebar_height", "button_height"):
                if dim_key in dims and not isinstance(dims[dim_key], (int, float)):
                    errors.append(f"خطأ في 'dimensions.{dim_key}': يجب أن يكون رقماً.")

    is_valid = len(errors) == 0
    return is_valid, errors


# ============================================================
#  للتجربة المباشرة (اختباري)
# ============================================================
if __name__ == "__main__":
    # مثال لثيم صحيح
    good_theme = {
        "theme_id": "test_theme",
        "name": "ثيم تجريبي",
        "colors": {
            "window_bg": "#FFFFFF",
            "sidebar_bg": "#F0F0F0",
            "card_bg": "#FFFFFF",
            "input_bg": "#FAFAFA",
            "text_primary": "#000000",
            "text_secondary": "#666666",
            "accent": "#2563EB",
            "success": "#10B981",
            "danger": "#EF4444",
            "warning": "#F59E0B",
            "border": "#E2E8F0"
        }
    }
    
    # مثال لثيم خاطئ (لون ناقص، ولون بصيغة خاطئة)
    bad_theme = {
        "theme_id": "bad_theme",
        "name": "ثيم خاطئ",
        "colors": {
            "window_bg": "أبيض", # خطأ: ليس HEX
            "sidebar_bg": "#F0F0F0",
            # ينقص card_bg
            "text_primary": "#000000",
        }
    }

    print("🔍 فحص الثيم الصحيح:")
    ok, errs = validate_theme(good_theme)
    print(f"  النتيجة: {'✅ صالح' if ok else '❌ غير صالح'}")
    if errs:
        for e in errs: print(f"  - {e}")

    print("\n🔍 فحص الثيم الخاطئ:")
    ok, errs = validate_theme(bad_theme)
    print(f"  النتيجة: {'✅ صالح' if ok else '❌ غير صالح'}")
    if errs:
        for e in errs: print(f"  - {e}")