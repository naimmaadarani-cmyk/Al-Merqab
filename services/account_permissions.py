# -*- coding: utf-8 -*-
"""
account_permissions.py — صلاحيات الحسابات المخصّصة محليًا.

تُحفظ الصلاحيات في ملف محلي (لا يُرفع إلى السحابة ولا إلى GitHub):
    account_permissions.json
الشكل:
    {
      "username": {
          "template": "admin" | "editor" | "viewer" | "custom",
          "read_only": false,
          "allowed_pages": ["persons", "families", ...]
      }
    }
إن لم يكن للمستخدم سجل، يُعامل كمدير كامل (توافقًا مع السلوك السابق).
"""

import json
from pathlib import Path

PERMISSIONS_PATH = Path(__file__).resolve().parent.parent / "account_permissions.json"

# مفاتيح الصفحات كما تُستعمل في MainWindow.switch_page()
PAGE_KEYS = [
    ("persons", "👥 الأشخاص"),
    ("families", "🏠 العائلات"),
    ("tree", "🌳 شجرة العائلات"),
    ("family_map3d", "🌐 الخريطة ثلاثية الأبعاد"),
    ("link", "🧲 الربط التلقائي"),
    ("map", "🗺️ خريطة العناوين"),
    ("events", "📅 الفعاليات"),
    ("event_layouts", "📐 تنظيم الفعاليات"),
    ("event_geo_layouts", "🗺️ تنظيم الفعاليات (ج)"),
    ("team", "👥 الفريق العامل"),
    ("roles", "🪪 الأدوار والمهام"),
    ("groups", "🏷️ المجموعات"),
    ("reports", "📋 التقارير"),
    ("charts", "📉 الرسوم البيانية"),
    ("stats", "📊 الإحصاءات"),
    ("cloud_settings", "⚙️ الإعدادات والحسابات"),
]

EXTRA_ACTION_KEYS = [
    "relations", "locate_map", "report_builder", "batch_edit", "custom_fields",
]
ACTION_LABELS = {
    "relations":      "🔗 إدارة العلاقات",
    "locate_map":     "🌐 تحديد موقع",
    "report_builder": "📇 منشئ التقارير",
    "batch_edit":     "✏️ تعديل جماعي",
    "custom_fields":  "🧩 حقول إضافية",
}
PAGE_LABELS = dict(PAGE_KEYS)
PAGE_LABELS.update(ACTION_LABELS)

ALL_PAGES = [key for key, _ in PAGE_KEYS]
ALL_KEYS = ALL_PAGES + EXTRA_ACTION_KEYS
DATA_KEYS = [key for key in ALL_KEYS if key != "cloud_settings"]

# عناصر كل رأس في القائمة الجانبية (صفحات + إجراءاته)
SECTION_GROUPS = [
    ("أعلى القائمة", ["persons", "link"]),
    ("🏠 دليل العائلات", ["families", "tree", "family_map3d"]),
    ("🗺️ الخريطة", ["map", "locate_map"]),
    ("⚙️ إدارة العمليات", [
        "events", "event_layouts", "event_geo_layouts", "team", "roles",
        "groups", "relations", "batch_edit", "custom_fields",
    ]),
    ("📋 التقارير والتحليلات", ["reports", "report_builder", "charts", "stats"]),
    ("⚙️ الإعدادات", ["cloud_settings"]),
]

TEMPLATES = {
    "admin": {
        "label": "🛡️ Admin — صلاحية كاملة",
        "read_only": False,
        "allowed_pages": list(ALL_KEYS),
        "role": "admin",
    },
    "editor": {
        "label": "✏️ محرر — إدخال البيانات",
        "read_only": False,
        "allowed_pages": list(DATA_KEYS),
        "role": "editor",
    },
    "viewer": {
        "label": "👁️ مشاهد — قراءة فقط",
        "read_only": True,
        "allowed_pages": list(DATA_KEYS),
        "role": "viewer",
    },
    "custom": {
        "label": "⚙️ مخصص — اختر الصفحات بنفسك",
        "read_only": False,
        "allowed_pages": list(DATA_KEYS),
        "role": "editor",
    },
}


def _read_all() -> dict:
    try:
        if PERMISSIONS_PATH.exists():
            data = json.loads(
                PERMISSIONS_PATH.read_text(encoding="utf-8") or "{}")
            if isinstance(data, dict):
                return data
    except Exception as exc:
        print(f"[account_permissions] قراءة: {exc}")
    return {}


def _write_all(data: dict) -> bool:
    try:
        PERMISSIONS_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except Exception as exc:
        print(f"[account_permissions] حفظ: {exc}")
        return False


def get_permissions(username: str) -> dict:
    """صلاحيات المستخدم؛ الافتراضي صلاحية كاملة إن لم يُحدَّد له سجل."""
    name = str(username or "").strip()
    record = _read_all().get(name)
    if isinstance(record, dict):
        return {
            "template": record.get("template", "custom"),
            "read_only": bool(record.get("read_only", False)),
            "allowed_pages": list(
                record.get("allowed_pages") or ALL_KEYS),
        }
    return {
        "template": "admin",
        "read_only": False,
        "allowed_pages": list(ALL_KEYS),
    }


def save_permissions(username: str, template: str,
                     read_only: bool, allowed_pages: list) -> bool:
    name = str(username or "").strip()
    if not name:
        return False
    data = _read_all()
    data[name] = {
        "template": template,
        "read_only": bool(read_only),
        "allowed_pages": [p for p in (allowed_pages or []) if p in ALL_KEYS],
    }
    return _write_all(data)


def delete_permissions(username: str) -> bool:
    data = _read_all()
    if data.pop(str(username or "").strip(), None) is None:
        return True
    return _write_all(data)


def is_page_allowed(username: str, page_key: str) -> bool:
    perms = get_permissions(username)
    return page_key in perms["allowed_pages"]


__all__ = [
    "PAGE_KEYS", "PAGE_LABELS", "ACTION_LABELS", "EXTRA_ACTION_KEYS",
    "ALL_PAGES", "ALL_KEYS", "DATA_KEYS", "SECTION_GROUPS", "TEMPLATES",
    "PERMISSIONS_PATH", "get_permissions", "save_permissions",
    "delete_permissions", "is_page_allowed",
]
