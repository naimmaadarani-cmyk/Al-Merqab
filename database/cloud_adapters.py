# -*- coding: utf-8 -*-
"""
cloud_adapters.py — سجل مزوّدي السحابة المدعومين في صفحة الإعدادات.
كل مزوّد يعرّف حقوله وطريقة اختبار اتصاله. لا تُطبع أي بيانات سرية.
قاعدة بيانات التطبيق محلية دائمًا؛ Turso/libSQL هو الوحيد الذي
يُستخدم كاتصال مباشر، وبقية المزوّدين تُدار مزامنتهم خارجيًا أو
عبر واجهتهم الخاصة.
"""

import json
import shutil
import urllib.error
import urllib.request

PROVIDERS = [
    {"id": "local", "label": "💻 محلي فقط (بلا سحابة)", "fields": []},
    {"id": "turso", "label": "Turso (libSQL)",
     "fields": ["url", "token"]},
    {"id": "supabase", "label": "Supabase",
     "fields": ["url", "token", "db_url"]},
    {"id": "cloudflare_d1", "label": "Cloudflare D1",
     "fields": ["account", "database", "token"]},
    {"id": "pocketbase", "label": "PocketBase",
     "fields": ["url", "email", "password"]},
    {"id": "litestream", "label": "Litestream",
     "fields": ["bucket", "endpoint", "access_key", "secret_key"]},
    {"id": "rqlite", "label": "rqlite",
     "fields": ["host", "port", "username"]},
    {"id": "dqlite", "label": "dqlite",
     "fields": ["host", "port"]},
    {"id": "cr-sqlite", "label": "cr-sqlite", "fields": []},
    {"id": "replic-sqlite", "label": "replic-sqlite",
     "fields": ["peer_id", "peers"]},
    {"id": "dual_databases_manager", "label": "DualDatabasesManager",
     "fields": ["url", "token"]},
    {"id": "socketdb", "label": "SoketDB",
     "fields": ["token", "provider_kind"]},
    {"id": "cognexdb", "label": "CognexDB",
     "fields": ["token", "url"]},
    {"id": "bunny_database", "label": "Bunny Database",
     "fields": ["url", "token"]},
    {"id": "custom_server", "label": "🖥️ سيرفر خاص بنا",
     "fields": ["url", "token"]},
]

FIELD_LABELS = {
    "url": "الرابط (URL)",
    "db_url": "رابط قاعدة PostgreSQL (SUPABASE_DB_URL)",
    "token": "رمز الوصول / المفتاح",
    "account": "معرّف الحساب (CF_ACCOUNT_ID)",
    "database": "معرّف قاعدة البيانات (database_id)",
    "email": "بريد admin (POCKETBASE_ADMIN_EMAIL)",
    "password": "كلمة مرور admin",
    "bucket": "اسم الـ Bucket (LITESTREAM_BUCKET)",
    "endpoint": "نقطة التخزين (LITESTREAM_ENDPOINT)",
    "access_key": "معرّف الوصول (ACCESS_KEY_ID)",
    "secret_key": "المفتاح السري (SECRET_ACCESS_KEY)",
    "host": "عنوان السيرفر (host)",
    "port": "المنفذ (port)",
    "username": "المستخدم:كلمة المرور (اختياري)",
    "peer_id": "معرّف النظير (peerId)",
    "peers": "قائمة الأقران (peers)",
    "provider_kind": "مزوّد التخزين (HuggingFace/Drive/Dropbox/S3)",
}

# حقول اختيارية لا تمنع الحفظ إن تركت فارغة
OPTIONAL_FIELDS = {"username", "peers"}

PROVIDER_BY_ID = {p["id"]: p for p in PROVIDERS}


def _http_get(url, headers=None, timeout=6):
    request = urllib.request.Request(url, headers=headers or {}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return True, response.read(512).decode("utf-8", "ignore")
    except urllib.error.HTTPError as exc:
        # استجابة HTTP تعني أن الخادم موجود حتى لو كانت حالة الخطأ
        return True, exc.reason
    except Exception as exc:
        return False, str(exc)


def test(provider_id: str, config: dict) -> dict:
    """اختبار الاتصال بالمزوّد المختار دون تسريب البيانات."""
    provider = PROVIDER_BY_ID.get(provider_id)
    if provider is None:
        return {"ok": False, "error": "مزوّد غير معروف"}
    if provider_id == "local":
        return {"ok": False, "error": "الوضع المحلي لا يحتاج اختبار اتصال"}

    url = (config.get("url") or "").strip()
    token = (config.get("token") or "").strip()
    extra = config.get("extra") or {}

    if provider_id == "turso":
        if not url or not token:
            return {"ok": False, "error": "أدخل الرابط والرمز"}
        # فحص HTTP خفيف بدل libsql محلي: يتجنب إنشاء ملفات metadata
        host = url.replace("libsql://", "https://", 1)
        host = host.replace("turso://", "https://", 1).rstrip("/")
        headers = {"Authorization": f"Bearer {token}"}
        ok, detail = _http_get(host + "/health", headers)
        if not ok:
            ok, detail = _http_get(host, headers)
        return {"ok": ok, "error": None if ok else detail}

    if provider_id == "supabase":
        if not url or not token:
            return {"ok": False, "error": "أدخل رابط Supabase والمفتاح"}
        headers = {"apikey": token, "Authorization": f"Bearer {token}"}
        ok, detail = _http_get(url.rstrip("/") + "/rest/v1/", headers)
        return {"ok": ok, "error": None if ok else detail}

    if provider_id == "cloudflare_d1":
        account, database = extra.get("account"), extra.get("database")
        if not (account and database and token):
            return {"ok": False,
                    "error": "أدخل Account ID وDatabase ID والرمز"}
        endpoint = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{account}/d1/database/{database}"
        )
        ok, detail = _http_get(
            endpoint, {"Authorization": f"Bearer {token}"})
        return {"ok": ok, "error": None if ok else detail}

    if provider_id == "pocketbase":
        if not url:
            return {"ok": False, "error": "أدخل رابط PocketBase"}
        ok, detail = _http_get(url.rstrip("/") + "/api/health")
        return {"ok": ok, "error": None if ok else detail}

    if provider_id == "litestream":
        required = ("bucket", "endpoint", "access_key", "secret_key")
        missing = [k for k in required if not str(extra.get(k, "")).strip()]
        if missing:
            return {
                "ok": False,
                "error": "أدخل: " + "، ".join(FIELD_LABELS[k] for k in missing),
            }
        if shutil.which("litestream"):
            return {"ok": True, "error": None}
        return {"ok": True,
                "error": "الإعدادات مكتملة — أداة litestream غير مثبتة محليًا"}

    if provider_id in ("rqlite", "dqlite"):
        host = str(extra.get("host", "")).strip()
        port = str(extra.get("port", "")).strip()
        if not port:
            port = "4001" if provider_id == "rqlite" else "9000"
        if not host:
            return {"ok": False, "error": "أدخل عنوان السيرفر (host)"}
        ok, detail = _http_get(f"http://{host}:{port}/status")
        return {"ok": ok, "error": None if ok else detail}

    if provider_id == "cr-sqlite":
        import sqlite3
        if hasattr(sqlite3.Connection, "enable_load_extension"):
            return {"ok": True, "error": None}
        return {"ok": False,
                "error": "إصدار SQLite لا يدعم تحميل الإضافات"}

    if provider_id == "replic-sqlite":
        if not str(extra.get("peer_id", "")).strip():
            return {"ok": False, "error": "أدخل معرّف النظير (peerId)"}
        return {"ok": True,
                "error": "معرّف النظير محفوظ — الاتصال يُدار عبر الوحدة البرمجية"}

    if provider_id == "socketdb":
        if not token:
            return {"ok": False, "error": "أدخل مفتاح API لمزوّد التخزين"}
        return {"ok": True,
                "error": "المفتاح محفوظ — الاتصال يتم عبر مزوّد التخزين"}

    if provider_id == "cognexdb":
        if not token:
            return {"ok": False, "error": "أدخل COGNEX_API_KEY"}
        if not url:
            return {"ok": True,
                    "error": "المفتاح محفوظ — أضف عنوان الواجهة لاختبار الاتصال"}

    # المزوّدون العامون/الخاصون: فحص صحي بسيط عبر HTTP
    if not url:
        return {"ok": False, "error": "أدخل رابط السيرفر"}
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    ok, detail = _http_get(url.rstrip("/") + "/health", headers)
    if not ok:
        ok, detail = _http_get(url, headers)
    return {"ok": ok, "error": None if ok else detail}


def _snapshot(local_db_path):
    """نسخة JSON من جداول قاعدة البيانات المحلية للإرسال."""
    import sqlite3
    conn = sqlite3.connect(
        "file:" + str(local_db_path) + "?mode=ro", uri=True)
    try:
        conn.row_factory = sqlite3.Row
        tables = [
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        ]
        data = {}
        for table in tables:
            try:
                rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
                data[table] = [dict(row) for row in rows]
            except Exception:
                pass
        return data
    finally:
        conn.close()


def _post_json(url, token, payload, headers_extra=None):
    import json
    body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if headers_extra:
        headers.update(headers_extra)
    request = urllib.request.Request(
        url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return True, response.read(200).decode("utf-8", "ignore")
    except urllib.error.HTTPError as exc:
        return True, str(exc.reason)
    except Exception as exc:
        return False, str(exc)


# مزوّدون يمكنهم استقبال نسخة JSON عبر HTTP
HTTP_SYNC_ENDPOINTS = {
    "custom_server": "/sync",
    "dual_databases_manager": "/sync",
    "socketdb": "/sync",
    "cognexdb": "/sync",
    "bunny_database": "/sync",
    "supabase": "/rest/v1/family_sync",
    "pocketbase": "/api/collections/family_sync/records",
}

EXTERNAL_SYNC = {
    "litestream": "تُدار النسخ الاحتياطي عبرLitestream خارج التطبيق",
    "cr-sqlite": "تُدار المزامنة عبر إضافة cr-sqlite خارج التطبيق",
    "replic-sqlite": "تُدار المزامنة عبر replic-sqlite خارج التطبيق",
    "cloudflare_d1": "تُدار مزامنة D1 عبر واجهة Cloudflare أو API خاص",
    "rqlite": "تُدار مزامنة rqlite عبر واجهة rqlite",
    "dqlite": "تُدار مزامنة dqlite عبر واجهة dqlite",
    "turso": "تُدار مزامنة Turso عبر واجهة HTTP (/v2/pipeline)",
    "local": "الوضع المحلي لا يحتاج مزامنة",
}


def sync(provider_id: str, config: dict, local_db_path: str) -> dict:
    """مزامنة اتصال واحد. Turso يُدار في db_manager، والباقي عبر HTTP."""
    if provider_id in EXTERNAL_SYNC:
        return {"ok": False, "error": EXTERNAL_SYNC[provider_id]}
    url = (config.get("url") or "").strip()
    if not url:
        return {"ok": False, "error": "أدخل رابط المزوّد"}
    suffix = HTTP_SYNC_ENDPOINTS.get(provider_id, "/sync")
    endpoint = url.rstrip("/") + suffix
    headers_extra = None
    if provider_id == "supabase" and config.get("token"):
        headers_extra = {"apikey": config["token"]}
    ok, detail = _post_json(
        endpoint, config.get("token", ""),
        _snapshot(local_db_path), headers_extra)
    return {"ok": ok, "error": None if ok else detail}


def sync_notice(provider_id: str) -> dict:
    """رسالة زر المزامنة للمزوّدين غير المباشرين."""
    name = PROVIDER_BY_ID.get(provider_id, {}).get("label", provider_id)
    return {
        "ok": False,
        "error": f"{name}: المزامنة تُدار خارج التطبيق أو عبر واجهة المزوّد",
    }


__all__ = [
    "PROVIDERS", "PROVIDER_BY_ID", "FIELD_LABELS", "test", "sync",
    "sync_notice",
]
