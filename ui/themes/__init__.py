# ui/themes/__init__.py
# -*- coding: utf-8 -*-

"""
============================================================
  حزمة إدارة الثيمات (Themes Package)
------------------------------------------------------------
  نقطة الدخول الرئيسية لنظام الثيمات بالكامل.
  تجمع المحرك (Core) والمحرر (Editor) في واجهة واحدة.
============================================================
"""

# ═══════════════════════════════════════════════════════════
#  1. استيراد المحرك الأساسي (Core)
# ═══════════════════════════════════════════════════════════
from .core import (
    # إدارة الثيمات
    apply as apply_theme,
    toggle as toggle_theme,
    current as current_theme,
    current_data as current_theme_data,
    
    # تحميل وحفظ الثيمات
    load_theme,
    get_available_themes,
    save_theme,
    delete_theme,
    
    # النسخ الاحتياطي
    create_backup,
    list_backups,
    restore_backup,
    
    # التطبيق الديناميكي
    apply_theme as apply_dynamic_theme,
    register_dynamic_widget,
    register_theme_callback,
    
    # التحقق والمخطط
    validate_theme,
    THEME_SCHEMA,
    get_default_theme
)

# ═══════════════════════════════════════════════════════════
#  2. استيراد المحرر (Editor)
# ═══════════════════════════════════════════════════════════
# (نستخدم try-except لتجنب انهيار البرنامج إذا لم يتم إنشاء المحرر بعد)
try:
    from .editor import (
        ThemeEditorDialog,
        ColorPickerWidget,
        LivePreviewWidget,
        NumberEditorWidget,
        FontFamilyComboBox,
        SpacingEditorWidget,
        TypographyEditorWidget,
        ThemeLivePreview
    )
    HAS_EDITOR = True
except ImportError as e:
    print(f"[themes] ⚠️ تحذير: لم يتم تحميل واجهة المحرر: {e}")
    HAS_EDITOR = False

# ═══════════════════════════════════════════════════════════
#  تحديد ما يمكن استدعاؤه من خارج الحزمة
# ═══════════════════════════════════════════════════════════
__all__ = [
    # من المحرك (Core)
    "apply_theme",
    "toggle_theme",
    "current_theme",
    "current_theme_data",
    "load_theme",
    "get_available_themes",
    "save_theme",
    "delete_theme",
    "create_backup",
    "list_backups",
    "restore_backup",
    "apply_dynamic_theme",
    "register_dynamic_widget",
    "register_theme_callback",
    "validate_theme",
    "THEME_SCHEMA",
    "get_default_theme",
    
    # من المحرر (Editor)
    "ThemeEditorDialog",
    "ColorPickerWidget",
    "LivePreviewWidget",
    "NumberEditorWidget",
    "FontFamilyComboBox",
    "SpacingEditorWidget",
    "TypographyEditorWidget",
    "ThemeLivePreview",
    
    # حالة المحرر
    "HAS_EDITOR"
]

__version__ = "1.0.0"