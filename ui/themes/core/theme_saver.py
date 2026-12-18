# -*- coding: utf-8 -*-
"""
============================================================
  theme_saver.py
------------------------------------------------------------
  مسؤول عن حفظ الثيمات في مجلد custom/ مع تطبيق أعلى معايير الأمان:
    1. التحقق من صحة الثيم قبل الحفظ.
    2. أخذ نسخة احتياطية تلقائية قبل استبدال أي ثيم موجود.
    3. الحفظ الذري (Atomic Save): يُكتب الملف في مسار مؤقت ثم يُستبدل، 
       لتجنب تلف الملف إذا أغلق البرنامج فجأة أثناء الحفظ.
============================================================
"""

import json
import os
import shutil
from pathlib import Path
from datetime import datetime

# استيراد المدقق للتأكد من أن الثيم صالح قبل الحفظ
from .theme_validator import validate_theme

# المسارات الأساسية
THEMES_ROOT = Path(__file__).resolve().parent.parent
CUSTOM_DIR = THEMES_ROOT / "custom"
BACKUP_DIR = THEMES_ROOT / "backups"

# الثيمات الأساسية التي لا يمكن الكتابة فوقها
PROTECTED_THEMES = ["light", "dark", "corporate"]


def _ensure_dirs():
    """التأكد من وجود المجلدات، وإنشائها إذا لم تكن موجودة."""
    CUSTOM_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def _create_backup(theme_id: str, current_file: Path):
    """أخذ نسخة احتياطية من الثيم الحالي قبل تعديله."""
    if not current_file.exists():
        return
        
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"{theme_id}_{timestamp}.json"
    
    try:
        shutil.copy2(current_file, backup_file)
        print(f"[theme_saver] 💾 تم أخذ نسخة احتياطية: {backup_file.name}")
    except Exception as e:
        print(f"[theme_saver] ⚠️ فشل أخذ النسخة الاحتياطية: {e}")


def save_theme(theme_data: dict, is_new: bool = False) -> tuple[bool, str]:
    """
    حفظ بيانات الثيم في مجلد custom.
    
    المعاملات:
        theme_data: قاموس يحتوي على بيانات الثيم.
        is_new: هل هذا ثيم جديد أم تعديل لثيم موجود؟ (لأخذ نسخة احتياطية).
        
    يعيد:
        (نجاح العملية: bool, رسالة النتيجة: str)
    """
    
    # 1. التحقق من الصحة
    is_valid, errors = validate_theme(theme_data)
    if not is_valid:
        error_msg = "بيانات الثيم غير صالحة:\n" + "\n".join(errors)
        print(f"[theme_saver] ❌ {error_msg}")
        return False, error_msg

    theme_id = theme_data.get("theme_id")
    if not theme_id:
        return False, "معرف الثيم (theme_id) مفقود."

    # 2. حماية الثيمات الأساسية (اختياري: إذا أردت منع تعديل الثيمات المدمجة)
    # ملاحظة: إذا كنت تريد السماح للمستخدم بعمل "نسخ وتعديل" لثيم مدمج،
    # يجب أن يقوم المحرر بتغيير الـ theme_id قبل استدعاء هذه الدالة.
    if theme_id in PROTECTED_THEMES:
        msg = f"لا يمكن حفظ الثيم '{theme_id}' لأنه ثيم أساسي. يرجى استخدام (نسخ كـ) أولاً."
        print(f"[theme_saver] ⚠️ {msg}")
        return False, msg

    _ensure_dirs()
    
    # مسار الملف المستهدف
    target_file = CUSTOM_DIR / f"{theme_id}.json"
    temp_file = CUSTOM_DIR / f"{theme_id}.json.tmp"

    # 3. أخذ نسخة احتياطية (إذا لم يكن جديداً)
    if not is_new:
        _create_backup(theme_id, target_file)

    # 4. الحفظ الذري (Atomic Save)
    try:
        # الكتابة في ملف مؤقت أولاً
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(theme_data, f, indent=4, ensure_ascii=False)
            
        # استبدال الملف الأصلي بالملف المؤقت (عملية فورية وآمنة)
        os.replace(temp_file, target_file)
        
        success_msg = f"✅ تم حفظ الثيم '{theme_data.get('name', theme_id)}' بنجاح."
        print(f"[theme_saver] {success_msg}")
        return True, success_msg
        
    except Exception as e:
        # تنظيف الملف المؤقت في حال حدوث خطأ
        if temp_file.exists():
            try:
                temp_file.unlink()
            except Exception:
                pass
                
        error_msg = f"فشل حفظ الثيم:\n{str(e)}"
        print(f"[theme_saver] ❌ {error_msg}")
        return False, error_msg


def delete_theme(theme_id: str) -> tuple[bool, str]:
    """حذف ثيم مخصص."""
    if theme_id in PROTECTED_THEMES:
        return False, "لا يمكن حذف ثيم أساسي."
        
    target_file = CUSTOM_DIR / f"{theme_id}.json"
    if not target_file.exists():
        return False, "ملف الثيم غير موجود."

    try:
        # أخذ نسخة احتياطية قبل الحذف
        _create_backup(theme_id, target_file)
        # الحذف
        target_file.unlink()
        return True, f"✅ تم حذف الثيم '{theme_id}'."
    except Exception as e:
        return False, f"فشل الحذف: {e}"