# -*- coding: utf-8 -*-
"""
cloud_config.py — مصدر إعدادات السحابة (يدعم اتصالات متعددة).
الملف cloud_config.json في جذر المشروع مستبعد من Git.
الافتراضي: لا توجد اتصالات → العمل محلي فقط.
"""

import json
import os
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "cloud_config.json"

DEFAULT_CONNECTION = {
    "id": "", "provider": "local", "enabled": True,
    "url": "", "token": "", "extra": {}, "auto_sync": True,
}

LEGACY_DEFAULTS = {
    "enabled": False, "provider": "local", "url": "", "token": "",
    "extra": {}, "auto_sync": True,
}


def _normalize_connection(raw):
    conn = dict(DEFAULT_CONNECTION)
    if isinstance(raw, dict):
        conn.update(raw)
    if not conn.get("id"):
        conn["id"] = f"{conn.get('provider', 'local')}_{id(raw)}"
    if not isinstance(conn.get("extra"), dict):
        conn["extra"] = {}
    return conn


def load() -> dict:
    data = dict(LEGACY_DEFAULTS)
    data["connections"] = []
    data["active_id"] = ""
    try:
        if CONFIG_PATH.exists():
            raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                if "connections" in raw:
                    data["connections"] = [
                        _normalize_connection(c)
                        for c in raw.get("connections", [])
                        if isinstance(c, dict)
                    ]
                    data["active_id"] = raw.get("active_id", "")
                else:
                    legacy = _normalize_connection(raw)
                    data["connections"] = [legacy]
                    data["active_id"] = legacy["id"]
    except Exception:
        pass

    # متغيرات البيئة تُضاف كاتصال مؤقت إذا وُجدت
    env_url = os.environ.get("TURSO_URL")
    env_token = os.environ.get("TURSO_TOKEN")
    if env_url:
        data["connections"].append(_normalize_connection({
            "id": "env_turso", "provider": "turso", "url": env_url,
            "token": env_token or "", "enabled": True,
        }))
        if not data["active_id"]:
            data["active_id"] = "env_turso"

    # مرآة للتوافق مع الكود القديم (ال اتصال النشط)
    active = get_connection(data, data.get("active_id"))
    if active:
        for key in ("enabled", "provider", "url", "token", "extra",
                    "auto_sync"):
            data[key] = active.get(key, LEGACY_DEFAULTS.get(key))
    return data


def save(data: dict) -> bool:
    try:
        payload = {
            "connections": [
                _normalize_connection(c)
                for c in data.get("connections", [])
                if isinstance(c, dict)
            ],
            "active_id": data.get("active_id", ""),
        }
        CONFIG_PATH.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True
    except Exception as exc:
        print(f"[cloud_config] فشل الحفظ: {exc}")
        return False


def get_connection(data: dict, connection_id: str):
    for conn in data.get("connections", []):
        if conn.get("id") == connection_id:
            return conn
    return None


def enabled_connections(data: dict = None):
    cfg = data or load()
    return [c for c in cfg.get("connections", []) if c.get("enabled")]


def is_cloud_enabled() -> bool:
    return bool(enabled_connections())


__all__ = [
    "CONFIG_PATH", "LEGACY_DEFAULTS", "DEFAULT_CONNECTION",
    "load", "save", "get_connection", "enabled_connections",
    "is_cloud_enabled",
]
