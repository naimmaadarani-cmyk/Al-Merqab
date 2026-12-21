# -*- coding: utf-8 -*-
"""
turso_http.py — مزامنة Turso عبر واجهة HTTP الرسمية (/v2/pipeline).

لا تعتمد على أي مكتبة خارجية (urllib + json من المكتبة القياسية)،
فتعمل على أي إصدار Python بما فيه 3.14 على Windows، حيث لا تتوفر عجلة libsql.

الوثيقة: https://docs.turso.tech/sdk/http/reference
"""

import json
import re
import sqlite3
import urllib.error
import urllib.request

TIMEOUT = 25
BATCH_SIZE = 40


def normalize_url(url: str) -> str:
    """libsql:// أو turso:// → https:// المطلوبة من واجهة HTTP."""
    value = (url or "").strip()
    value = re.sub(r"^(libsql|turso)://", "https://", value, flags=re.I)
    return value.rstrip("/")


def _to_hrana(value):
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": str(value)}
    if isinstance(value, (bytes, bytearray)):
        return {"type": "blob", "value": bytes(value).hex()}
    return {"type": "text", "value": str(value)}


def _from_hrana(value):
    if not isinstance(value, dict):
        return value
    kind = value.get("type")
    raw = value.get("value")
    if kind in (None, "null") or raw is None:
        return None
    if kind == "integer":
        try:
            return int(raw)
        except Exception:
            return raw
    if kind == "float":
        try:
            return float(raw)
        except Exception:
            return raw
    if kind == "blob":
        try:
            return bytes.fromhex(str(raw))
        except Exception:
            return raw
    return raw


def _pipeline(base_url, token, requests):
    """إرسال دفعة أوامر واستعادة النتائج؛ يضيف close دائمًا."""
    url = normalize_url(base_url) + "/v2/pipeline"
    if not normalize_url(base_url).startswith("https://"):
        raise RuntimeError("رابط Turso يجب أن يبدأ بـ libsql:// أو turso:// أو https://")
    payload = {"requests": list(requests) + [{"type": "close"}]}
    body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8", "ignore"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(300).decode("utf-8", "ignore")
        if exc.code in (401, 403):
            raise RuntimeError("رمز الوصول غير صالح أو منتهي (401/403)")
        raise RuntimeError(f"HTTP {exc.code}: {detail}")
    except Exception as exc:
        raise RuntimeError(f"تعذّر الوصول إلى السحابة: {exc}")

    results = data.get("results", [])
    for item in results:
        if item.get("type") == "error":
            raise RuntimeError(
                (item.get("error") or {}).get("message", "خطأ من خادم السحابة"))
    return results


def query(sql, args, url, token):
    """تنفيذ SELECT وإرجاع (أسماء الأعمدة, الصفوف)."""
    stmt = {"sql": sql}
    if args:
        stmt["args"] = [_to_hrana(a) for a in args]
    results = _pipeline(url, token, [{"type": "execute", "stmt": stmt}])
    result = results[0]["response"]["result"]
    cols = [c.get("name") for c in result.get("cols", [])]
    rows = [tuple(_from_hrana(v) for v in row)
            for row in result.get("rows", [])]
    return cols, rows


def test(url, token):
    """اختبار اتصال خفيف دون أي تعديل."""
    query("SELECT 1", (), url, token)
    return True


def _local_tables(conn):
    return [row[0] for row in conn.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' AND name NOT LIKE 'sqlite_%'")]


def pull_all(local_db_path, url, token):
    """تنزيل بيانات كل الجداول من السحابة إلى قاعدة محلية."""
    conn = sqlite3.connect(local_db_path, timeout=30)
    conn.execute("PRAGMA foreign_keys=OFF")
    try:
        local_tables = _local_tables(conn)
        _, remote_rows = query(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%'", (), url, token)
        remote_names = {row[0] for row in remote_rows}
        shared = [table for table in local_tables if table in remote_names]
        if not shared:
            conn.commit()
            return 0
        # كل الجداول في طلب HTTP واحد بدل طلب لكل جدول (تسريع كبير)
        requests = [
            {"type": "execute", "stmt": {"sql": f'SELECT * FROM "{table}"'}}
            for table in shared
        ]
        results = _pipeline(url, token, requests)
        total = 0
        for table, item in zip(shared, results):
            if item.get("type") != "ok":
                raise RuntimeError(
                    (item.get("error") or {}).get("message", "خطأ في السحابة"))
            result = item["response"]["result"]
            cols = [column.get("name") for column in result.get("cols", [])]
            rows = [tuple(_from_hrana(value) for value in row)
                    for row in result.get("rows", [])]
            if not cols:
                continue
            conn.execute(f'DELETE FROM "{table}"')
            collist = ",".join(f'"{column}"' for column in cols)
            marks = ",".join("?" for _ in cols)
            if rows:
                conn.executemany(
                    f'INSERT INTO "{table}" ({collist}) VALUES ({marks})', rows)
            total += len(rows)
        conn.commit()
        return total
    except Exception:
        conn.rollback()
        raise
    finally:
        try:
            conn.execute("PRAGMA foreign_keys=ON")
        except Exception:
            pass
        conn.close()


# ترتيب الأب قبل الابن لتقليل تعارض المفاتيح الأجنبية
TABLE_ORDER = [
    "users", "persons", "families", "person_family", "relationships",
    "events", "invitations", "contributions", "person_notes", "audit_log",
    "groups", "group_members", "person_roles", "link_progress",
    "person_locations", "custom_fields", "custom_field_definitions",
    "custom_field_values", "organizational_structures", "positions",
    "team_assignments",
]


def push_all(local_db_path, url, token):
    """رفع الصفوف المحلية إلى السحابة مع إيقاف مؤقت لفحص المفاتيح الأجنبية."""
    conn = sqlite3.connect(f"file:{local_db_path}?mode=ro", uri=True, timeout=30)
    total = 0
    try:
        present = set(_local_tables(conn))
        tables = [name for name in TABLE_ORDER if name in present]
        tables += sorted(name for name in present if name not in TABLE_ORDER)
        for table in tables:
            tables_rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
            cols = [d[0] for d in conn.execute(
                f'SELECT * FROM "{table}" LIMIT 1').description]
            if not cols or not tables_rows:
                continue
            collist = ",".join(f'"{c}"' for c in cols)
            marks = ",".join("?" for _ in cols)
            sql = f'INSERT OR REPLACE INTO "{table}" ({collist}) VALUES ({marks})'
            for start in range(0, len(tables_rows), BATCH_SIZE):
                requests = [{
                    "type": "execute",
                    "stmt": {"sql": "PRAGMA foreign_keys=OFF"},
                }]
                for row in tables_rows[start:start + BATCH_SIZE]:
                    requests.append({
                        "type": "execute",
                        "stmt": {"sql": sql,
                                 "args": [_to_hrana(v) for v in row]},
                    })
                try:
                    _pipeline(url, token, requests)
                except Exception as exc:
                    raise RuntimeError(f"تعذّر رفع جدول «{table}»: {exc}") from exc
                total += len(requests) - 1
        return total
    finally:
        conn.close()


def push_schema(url, token) -> dict:
    """إنشاء جداول قاعدة جديدة على السحابة من schema.sql المحلي."""
    from pathlib import Path

    schema_path = Path(__file__).resolve().parent / "schema.sql"
    if not schema_path.exists():
        return {"ok": False, "error": "schema.sql غير موجود", "statements": 0}
    sql_text = schema_path.read_text(encoding="utf-8")
    statements = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") or not stripped:
            continue
        statements.append(line)
    chunks = [chunk.strip() for chunk in "\n".join(statements).split(";")]
    creates = [
        chunk for chunk in chunks
        if chunk.upper().startswith("CREATE TABLE")
    ]
    indexes = [
        chunk for chunk in chunks
        if chunk.upper().startswith("CREATE INDEX")
    ]
    ordered = creates + indexes
    if not ordered:
        return {"ok": False, "error": "لم يُعثر على جداول في schema.sql",
                "statements": 0}
    sent = 0
    try:
        for start in range(0, len(ordered), 20):
            requests = [{
                "type": "execute",
                "stmt": {"sql": "PRAGMA foreign_keys=OFF"},
            }]
            for statement in ordered[start:start + 20]:
                requests.append({
                    "type": "execute",
                    "stmt": {"sql": statement},
                })
            _pipeline(url, token, requests)
            sent += len(requests) - 1
        return {"ok": True, "statements": sent, "error": None}
    except Exception as exc:
        return {"ok": False, "statements": sent, "error": str(exc)}


__all__ = [
    "normalize_url", "query", "test", "pull_all", "push_all", "push_schema",
]
