# -*- coding: utf-8 -*-
"""
============================================================
  theme_schema.py
------------------------------------------------------------
  المخطط الهيكلي لنظام الثيمات.
  يحدد جميع الخصائص المتاحة في الثيم (ألوان، خطوط، أبعاد، مسافات).
  يُستخدم من قبل:
    • theme_validator.py (للتحقق من صحة الملفات).
    • theme_editor.py (لتوليد واجهة المحرر تلقائياً).
    • theme_loader.py (لتطبيق القيم الافتراضية عند فقدان أي قيمة).
============================================================
"""

# ═══════════════════════════════════════════════════════════
#  تعريف المخطط الكامل للثيم
#  type: نوع البيانات (color, int, float, str, font)
#  label: الاسم العربي الذي سيظهر في واجهة المحرر
#  default: القيمة الافتراضية
# ═══════════════════════════════════════════════════════════

THEME_SCHEMA = {
    "colors": {
        "label": "الألوان (Colors)",
        "type": "dict",
        "items": {
            # --- ألوان الخلفيات ---
            "window_bg": {
                "type": "color",
                "label": "خلفية النافذة الرئيسية",
                "default": "#F4F6F9",
                "group": "الخلفيات"
            },
            "sidebar_bg": {
                "type": "color",
                "label": "خلفية القائمة الجانبية",
                "default": "#047857",
                "group": "الخلفيات"
            },
            "card_bg": {
                "type": "color",
                "label": "خلفية البطاقات والألواح",
                "default": "#FFFFFF",
                "group": "الخلفيات"
            },
            "input_bg": {
                "type": "color",
                "label": "خلفية حقول الإدخال",
                "default": "#FFFFFF",
                "group": "الخلفيات"
            },
            
            # --- ألوان النصوص ---
            "text_primary": {
                "type": "color",
                "label": "النص الأساسي",
                "default": "#1E2A3A",
                "group": "النصوص"
            },
            "text_secondary": {
                "type": "color",
                "label": "النص الثانوي (الباهت)",
                "default": "#64748B",
                "group": "النصوص"
            },
            
            # --- ألوان الحالة والتفاعل ---
            "accent": {
                "type": "color",
                "label": "اللون الأساسي (Accent)",
                "default": "#2563EB",
                "group": "الحالات"
            },
            "success": {
                "type": "color",
                "label": "لون النجاح (Success)",
                "default": "#10B981",
                "group": "الحالات"
            },
            "danger": {
                "type": "color",
                "label": "لون الخطر/الحذف (Danger)",
                "default": "#EF4444",
                "group": "الحالات"
            },
            "warning": {
                "type": "color",
                "label": "لون التحذير (Warning)",
                "default": "#F59E0B",
                "group": "الحالات"
            },
            
            # --- الحدود ---
            "border": {
                "type": "color",
                "label": "لون الحدود والفواصل",
                "default": "#E2E8F0",
                "group": "الحدود"
            },

            # --- حالات اللون الأساسي ---
            "accent_hover": {
                "type": "color", "label": "اللون الأساسي عند التحويم",
                "default": "#3B82F6", "group": "الحالات"
            },
            "accent_pressed": {
                "type": "color", "label": "اللون الأساسي عند الضغط",
                "default": "#1D4ED8", "group": "الحالات"
            },
            "accent_light": {
                "type": "color", "label": "اللون الأساسي الفاتح",
                "default": "#DBEAFE", "group": "الحالات"
            },
            "selection": {
                "type": "color", "label": "لون التحديد",
                "default": "#2563EB", "group": "الحالات"
            },
            "text_on_accent": {
                "type": "color", "label": "نص فوق اللون الأساسي",
                "default": "#FFFFFF", "group": "النصوص"
            },

            # --- ألوان الحالة الفاتحة ---
            "success_light": {
                "type": "color", "label": "خلفية النجاح الفاتحة",
                "default": "#D1FAE5", "group": "الخلفيات"
            },
            "danger_light": {
                "type": "color", "label": "خلفية الخطر الفاتحة",
                "default": "#FEE2E2", "group": "الخلفيات"
            },
            "warning_light": {
                "type": "color", "label": "خلفية التحذير الفاتحة",
                "default": "#FEF3C7", "group": "الخلفيات"
            },

            # --- القائمة الجانبية ---
            "sidebar_active": {
                "type": "color", "label": "خلفية عنصر القائمة النشط",
                "default": "#059669", "group": "القائمة الجانبية"
            },
            "sidebar_text": {
                "type": "color", "label": "نص القائمة الجانبية",
                "default": "#ECF0F1", "group": "القائمة الجانبية"
            },

            # --- أسطح إضافية للصفحات الثانوية ---
            "titlebar_bg": {
                "type": "color", "label": "خلفية شريط العنوان",
                "default": "#FFFFFF", "group": "الخلفيات"
            },
            "alternating_row": {
                "type": "color", "label": "لون الصفوف البديلة",
                "default": "#F8FAFC", "group": "الخلفيات"
            },
            "tooltip_bg": {
                "type": "color", "label": "خلفية التلميحات",
                "default": "#FFFFFF", "group": "الخلفيات"
            },
            "scroll_handle": {
                "type": "color", "label": "مقبض شريط التمرير",
                "default": "#94A3B8", "group": "الحدود"
            },

            # --- أزرار القائمة الجانبية ---
            "sidebar_button_hover": {
                "type": "color", "label": "لون زر القائمة عند التحويم",
                "default": "#047857", "group": "القائمة الجانبية"
            },
            "sidebar_button_active": {
                "type": "color", "label": "لون زر القائمة المحدد",
                "default": "#059669", "group": "القائمة الجانبية"
            },
            "sidebar_button_text": {
                "type": "color", "label": "نص أزرار القائمة",
                "default": "#ECF0F1", "group": "القائمة الجانبية"
            },

            # --- أزرار الصفحات ---
            "page_button_color": {
                "type": "color", "label": "لون أزرار الصفحات الموحّد",
                "default": "#2563EB", "group": "أزرار الصفحات"
            }
        }
    },

    "button_options": {
        "label": "خيارات الأزرار (Buttons)",
        "type": "dict",
        "items": {
            "unified": {
                "type": "bool",
                "label": "توحيد لون أزرار الصفحات",
                "default": False
            }
        }
    },
    
    "typography": {
        "label": "الخطوط (Typography)",
        "type": "dict",
        "items": {
            "font_family": {
                "type": "font_family",
                "label": "نوع الخط",
                "default": "Segoe UI"
            },
            "font_size": {
                "type": "int",
                "label": "حجم الخط الأساسي (px)",
                "default": 14,
                "min": 8,
                "max": 36
            },
            "title_size": {
                "type": "int",
                "label": "حجم خط العناوين (px)",
                "default": 18,
                "min": 12,
                "max": 48
            },
            "button_size": {
                "type": "int",
                "label": "حجم خط الأزرار (px)",
                "default": 14,
                "min": 10,
                "max": 24
            }
        }
    },
    
    "dimensions": {
        "label": "الأبعاد (Dimensions)",
        "type": "dict",
        "items": {
            "sidebar_width": {
                "type": "int",
                "label": "عرض القائمة الجانبية المفتوحة (px)",
                "default": 250,
                "min": 200,
                "max": 400
            },
            "sidebar_collapsed_width": {
                "type": "int",
                "label": "عرض القائمة الجانبية المطوية (px)",
                "default": 60,
                "min": 40,
                "max": 100
            },
            "titlebar_height": {
                "type": "int",
                "label": "ارتفاع الشريط العلوي (px)",
                "default": 60,
                "min": 40,
                "max": 100
            },
            "button_height": {
                "type": "int",
                "label": "ارتفاع الأزرار الافتراضي (px)",
                "default": 36,
                "min": 24,
                "max": 60
            },
            "input_height": {
                "type": "int",
                "label": "ارتفاع حقول الإدخال (px)",
                "default": 38,
                "min": 24,
                "max": 60
            }
        }
    },
    
    "spacing": {
        "label": "المسافات (Spacing)",
        "type": "dict",
        "items": {
            "page_margin": {
                "type": "int",
                "label": "هامش الصفحة الخارجي (px)",
                "default": 16,
                "min": 0,
                "max": 50
            },
            "card_padding": {
                "type": "int",
                "label": "الحشو الداخلي للبطاقات (px)",
                "default": 16,
                "min": 0,
                "max": 50
            },
            "widget_spacing": {
                "type": "int",
                "label": "المسافة بين العناصر (px)",
                "default": 10,
                "min": 0,
                "max": 30
            }
        }
    },
    
    "borders": {
        "label": "الحواف (Borders)",
        "type": "dict",
        "items": {
            "radius_small": {
                "type": "int",
                "label": "استدارة الحواف الصغيرة (px)",
                "default": 6,
                "min": 0,
                "max": 20
            },
            "radius_medium": {
                "type": "int",
                "label": "استدارة الحواف المتوسطة (px)",
                "default": 10,
                "min": 0,
                "max": 30
            },
            "radius_large": {
                "type": "int",
                "label": "استدارة الحواف الكبيرة (px)",
                "default": 12,
                "min": 0,
                "max": 40
            },
            "width": {
                "type": "int",
                "label": "سُمك الحدود (px)",
                "default": 1,
                "min": 0,
                "max": 5
            }
        }
    }
}

# ═══════════════════════════════════════════════════════════
#  دوال مساعدة للتعامل مع المخطط
# ═══════════════════════════════════════════════════════════

def get_default_theme() -> dict:
    """
    ينشئ قاموس ثيم جديد بالقيم الافتراضية لجميع الخصائص.
    """
    default_theme = {
        "schema_version": 1,
        "theme_id": "new_theme",
        "name": "ثيم جديد",
        "type": "custom"
    }
    
    for section_key, section_data in THEME_SCHEMA.items():
        if section_data["type"] == "dict" and "items" in section_data:
            default_theme[section_key] = {}
            for prop_key, prop_data in section_data["items"].items():
                default_theme[section_key][prop_key] = prop_data.get("default")
                
    return default_theme


def get_property_info(section: str, prop: str) -> dict:
    """
    يعيد معلومات خاصية معينة (مثل النوع، التسمية، الحد الأدنى والأقصى).
    """
    return THEME_SCHEMA.get(section, {}).get("items", {}).get(prop, {})


def get_all_color_keys() -> list:
    """يعيد قائمة بكل مفاتيح الألوان المطلوبة."""
    return list(THEME_SCHEMA.get("colors", {}).get("items", {}).keys())


# ═══════════════════════════════════════════════════════════
#  للتجربة المباشرة
# ═══════════════════════════════════════════════════════════
if __name__ == "__main__":
    import json
    
    print("📋 اختبار إنشاء ثيم افتراضي من المخطط:")
    default_theme = get_default_theme()
    print(json.dumps(default_theme, indent=2, ensure_ascii=False))
    
    print("\n📋 اختبار جلب معلومات خاصية:")
    info = get_property_info("colors", "accent")
    print(f"  accent -> {info}")
    
    info2 = get_property_info("dimensions", "sidebar_width")
    print(f"  sidebar_width -> {info2}")