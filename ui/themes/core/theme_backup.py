# -*- coding: utf-8 -*-
"""
============================================================
  theme_backup.py
------------------------------------------------------------
  مسؤول عن إدارة النسخ الاحتياطية للثيمات:
    1. إنشاء نسخة احتياطية يدوية.
    2. سرد جميع النسخ الاحتياطية المتاحة.
    3. استعادة نسخة احتياطية (تراجع عن خطأ).
    4. حذف نسخة احتياطية معينة.
    5. تنظيف النسخ القديمة (الاحتفاظ بآخر 10 نسخ مثلاً).
============================================================
"""

import os
import json
import shutil
from pathlib import Path
from datetime import datetime

# استيراد المدقق للتأكد من أن النسخة الاحتياطية سليمة قبل الاستعادة
from .theme_validator import validate_theme

# المسارات الأساسية
THEMES_ROOT = Path(__file__).resolve().parent.parent
BACKUP_DIR = THEMES_ROOT / "backups"
CUSTOM_DIR = THEMES_ROOT / "custom"
BUILT_IN_DIR = THEMES_ROOT / "built_in"


def _ensure_dirs():
    """التأكد من وجود مجلد النسخ الاحتياطية."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def create_backup(theme_id: str, source_folder: str = "custom") -> tuple[bool, str]:
    """
    إنشاء نسخة احتياطية يدوية لثيم معين.
    
    المعاملات:
        theme_id: معرف الثيم.
        source_folder: المجلد الذي يحتوي على الثيم ("custom" أو "built_in").
    """
    _ensure_dirs()
    
    source_dir = CUSTOM_DIR if source_folder == "custom" else BUILT_IN_DIR
    source_file = source_dir / f"{theme_id}.json"
    
    if not source_file.exists():
        return False, f"ملف الثيم '{theme_id}' غير موجود في {source_folder}."
        
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = BACKUP_DIR / f"{theme_id}_{timestamp}.json"
    
    try:
        shutil.copy2(source_file, backup_file)
        return True, f"✅ تم إنشاء نسخة احتياطية: {backup_file.name}"
    except Exception as e:
        return False, f"فشل إنشاء النسخة الاحتياطية: {e}"


def list_backups(theme_id: str = None) -> list[dict]:
    """
    سرد جميع النسخ الاحتياطية المتاحة.
    إذا تم تمرير theme_id، يتم تصفية النتائج لهذا الثيم فقط.
    """
    _ensure_dirs()
    backups = []
    
    for file_path in BACKUP_DIR.glob("*.json"):
        filename = file_path.name
        try:
            # اسم الملف متوقع أن يكون: theme_id_YYYYMMDD_HHMMSS.json
            parts = filename.replace(".json", "").rsplit("_", 2)
            if len(parts) >= 3:
                b_theme_id = parts[0]
                b_date = f"{parts[1]} {parts[2]}"
                
                if theme_id is None or b_theme_id == theme_id:
                    # قراءة اسم الثيم من الملف إذا أمكن
                    theme_name = b_theme_id
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            theme_name = data.get("name", b_theme_id)
                    except Exception:
                        pass
                        
                    backups.append({
                        "filename": filename,
                        "path": str(file_path),
                        "theme_id": b_theme_id,
                        "theme_name": theme_name,
                        "date": b_date,
                        "size_bytes": file_path.stat().st_size
                    })
        except Exception:
            continue
            
    # ترتيب تنازلي حسب التاريخ (الأحدث أولاً)
    backups.sort(key=lambda x: x["date"], reverse=True)
    return backups


def restore_backup(backup_filename: str) -> tuple[bool, str]:
    """
    استعادة نسخة احتياطية (يتم استعادتها إلى مجلد custom).
    """
    _ensure_dirs()
    backup_file = BACKUP_DIR / backup_filename
    
    if not backup_file.exists():
        return False, "ملف النسخة الاحتياطية غير موجود."
        
    try:
        # 1. قراءة الملف والتحقق من صحته
        with open(backup_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        is_valid, errors = validate_theme(data)
        if not is_valid:
            error_msg = "النسخة الاحتياطية تالفة أو غير صالحة:\n" + "\n".join(errors)
            return False, error_msg
            
        theme_id = data.get("theme_id")
        if not theme_id:
            return False, "معرف الثيم غير موجود في النسخة الاحتياطية."
            
        # 2. أخذ نسخة احتياطية من الوضع الحالي قبل الاستعادة (اختياري)
        current_file = CUSTOM_DIR / f"{theme_id}.json"
        if current_file.exists():
            create_backup(theme_id, "custom")
            
        # 3. الاستعادة
        target_file = CUSTOM_DIR / f"{theme_id}.json"
        shutil.copy2(backup_file, target_file)
        
        return True, f"✅ تم استعادة الثيم '{theme_id}' بنجاح."
        
    except Exception as e:
        return False, f"فشل استعادة النسخة الاحتياطية: {e}"


def delete_backup(backup_filename: str) -> tuple[bool, str]:
    """حذف نسخة احتياطية معينة."""
    backup_file = BACKUP_DIR / backup_filename
    if not backup_file.exists():
        return False, "الملف غير موجود."
        
    try:
        backup_file.unlink()
        return True, f"✅ تم حذف النسخة الاحتياطية: {backup_filename}"
    except Exception as e:
        return False, f"فشل الحذف: {e}"


def cleanup_old_backups(max_backups_per_theme: int = 10) -> int:
    """
    تنظيف النسخ القديمة: الاحتفاظ بآخر (max) نسخة لكل ثيم، وحذف الباقي.
    يعيد عدد الملفات التي تم حذفها.
    """
    all_backups = list_backups()
    theme_groups = {}
    
    # تجميع النسخ حسب معرف الثيم
    for b in all_backups:
        tid = b["theme_id"]
        theme_groups.setdefault(tid, []).append(b)
        
    deleted_count = 0
    for tid, backups in theme_groups.items():
        # بما أنها مرتبة تنازلياً (الأحدث أولاً)، نحذف ما بعد الفهرس max
        if len(backups) > max_backups_per_theme:
            to_delete = backups[max_backups_per_theme:]
            for b in to_delete:
                success, _ = delete_backup(b["filename"])
                if success:
                    deleted_count += 1
                    
    return deleted_count