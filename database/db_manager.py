"""
============================================================
  db_manager.py  (النسخة النهائية - فصل المعالجة عن الرفع)
============================================================
  الميزات الجديدة:
      ✅ وضع تأجيل المزامنة (defer_sync) — للكتابة السريعة محليًا
      ✅ مزامنة يدوية شاملة (commit_sync) — بزر واحد
      ✅ Heartbeat كل 30 عملية لإبقاء اتصال Turso حيًّا
      ✅ force_sync() يُرجع تفاصيل (نجاح، مدة، خطأ)
      ✅ دعم الاستيراد الجماعي (_DISABLE_AUTO_SYNC) كما هو
============================================================
"""

import sqlite3 as std_sqlite3
from pathlib import Path
from contextlib import contextmanager

from . import cloud_config, cloud_adapters

# ============================================================
# 1) إعدادات الاتصال بـ Turso (تُقرأ من cloud_config.json)
# ============================================================
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
LOCAL_DB_FILE = str(Path(__file__).resolve().parent.parent / "local_family.db")

# ✅ متغير عام للاحتفاظ بالاتصال مفتوحاً
_GLOBAL_CONN = None

# ⭐ متغير لإيقاف المزامنة التلقائية أثناء الاستيراد الجماعي
_DISABLE_AUTO_SYNC = False

# ⭐⭐ متغيرات وضع تأجيل المزامنة + heartbeat
_DEFER_SYNC = False          # True = لا sync() تلقائي (وضع المعالجة المحلية)
_OPS_SINCE_HEARTBEAT = 0     # عدّاد العمليات منذ آخر نبض
_HEARTBEAT_EVERY = 30        # كل 30 عملية → SELECT 1

# المزامنة الآن عبر HTTP (turso_http.py) — لا حاجة إلى مكتبة libsql الأصلية
_PENDING_UPLOAD = False      # توجد كتابة محلية لم تُرفع بعد
_SUPPRESS_PENDING = False    # أثناء السحب من السحابة لا نُعلّم رفعًا


def _is_stream_error(exc: Exception) -> bool:
    """أخطاء تحتاج إعادة فتح الاتصال (انقطاع أو تضارب WAL)."""
    msg = str(exc).lower()
    return (
        "stream not found" in msg
        or ("404" in msg and "hrana" in msg)
        or "connection closed" in msg
        or "message completed" in msg
        or "wal conflict" in msg
        or "wal frame insert conflict" in msg
        or "frame insert conflict" in msg
    )


def _close_global_conn():
    """إغلاق الاتصال العام بأمان لإجبار إعادة الاتصال في المرة القادمة."""
    global _GLOBAL_CONN
    if _GLOBAL_CONN is not None:
        try:
            _GLOBAL_CONN.close()
        except Exception:
            pass
        _GLOBAL_CONN = None


def _get_libsql():
    """مُحتفظ بالاسم للتوافق فقط — لم نعد نستخدم libsql إطلاقًا."""
    return None


def cloud_dependency_error() -> str:
    """لا توجد اعتمادية مفقودة بعد الآن (المزامنة عبر HTTP)."""
    return ""


def _is_write_query(query) -> bool:
    first = str(query or "").strip().lstrip("(").split()
    return bool(first) and first[0].upper() in (
        "INSERT", "UPDATE", "DELETE", "REPLACE")


@contextmanager
def _suppress_pending():
    """منع تعليم رفع أثناء سحب البيانات من السحابة."""
    global _SUPPRESS_PENDING
    previous = _SUPPRESS_PENDING
    _SUPPRESS_PENDING = True
    try:
        yield
    finally:
        _SUPPRESS_PENDING = previous


def mark_pending_upload():
    global _PENDING_UPLOAD
    _PENDING_UPLOAD = True


def has_pending_upload() -> bool:
    return bool(_PENDING_UPLOAD and cloud_config.is_cloud_enabled())


def upload_now() -> dict:
    """رفع التغييرات المعلّقة إلى Turso عبر HTTP."""
    global _PENDING_UPLOAD
    if not cloud_config.is_cloud_enabled():
        return {"ok": False, "error": "السحابة غير مفعّلة"}
    cfg = cloud_config.load()
    active = cloud_config.get_connection(cfg, cfg.get("active_id"))
    if not active or active.get("provider") != "turso":
        return {"ok": False, "error": "لا يوجد اتصال Turso مفعّل"}
    try:
        from . import turso_http
        schema = turso_http.push_schema(
            active.get("url", ""), active.get("token", ""))
        if not schema.get("ok"):
            return {"ok": False, "error": schema.get("error")}
        turso_http.push_all(
            LOCAL_DB_FILE, active.get("url", ""), active.get("token", ""))
        _PENDING_UPLOAD = False
        return {"ok": True, "error": None}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _sync_if_possible(conn):
    """مزامنة آمنة عندما تكون السحابة مفعّلة والاتصال يدعم sync()."""
    if not (cloud_config.is_cloud_enabled()
            and hasattr(conn, "sync")
            and not _DISABLE_AUTO_SYNC
            and not _DEFER_SYNC):
        return
    try:
        conn.sync()
    except Exception as exc:
        if _is_stream_error(exc):
            _close_global_conn()


def reload_config():
    """تطبيق إعدادات السحابة فورًا بعد حفظها من صفحة الإعدادات."""
    _close_global_conn()


def backup_local_db() -> str:
    """نسخة احتياطية مؤرخة من قاعدة البيانات المحلية."""
    import shutil
    from datetime import datetime

    _close_global_conn()
    base = Path(LOCAL_DB_FILE)
    backup = base.parent / (
        "local_family_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".db")
    if base.exists():
        shutil.copy2(base, backup)
    return str(backup)


def reset_local_replica() -> dict:
    """أرشفة القاعدة الحالية وإنشاء نسخة محلية جديدة من السحابة النشطة."""
    backup = backup_local_db()
    for suffix in ("", "-wal", "-shm", "-info"):
        target = Path(str(LOCAL_DB_FILE) + suffix)
        try:
            target.unlink()
        except FileNotFoundError:
            pass
    db._init_schema()
    result = initial_sync()
    # السحب يُفرغ جدول users، لذا نضمن admin بعده لا قبله
    from services.user_service import user_service
    user_service.ensure_default_admin()
    result["backup"] = backup
    return result


def initial_sync() -> dict:
    """
    سحب أولي من السحابة عند التشغيل أو بعد حفظ الإعدادات.
    يضمن ظهور بيانات السحابة قبل أول عرض/تسجيل دخول بدل انتظار أول عملية SQL.
    """
    cfg = cloud_config.load()
    active = cloud_config.get_connection(cfg, cfg.get("active_id"))
    if not active or not active.get("enabled"):
        return {"ok": False, "skipped": True, "error": None}
    if not active.get("auto_sync", True):
        return {"ok": False, "skipped": True, "error": None}
    if active.get("provider") != "turso":
        return {"ok": False, "skipped": True, "error": None}

    try:
        from . import turso_http
        schema = turso_http.push_schema(
            active.get("url", ""), active.get("token", ""))
        if not schema.get("ok"):
            return {"ok": False, "skipped": False, "error": schema.get("error")}
        with _suppress_pending():
            count = turso_http.pull_all(
                LOCAL_DB_FILE, active.get("url", ""), active.get("token", ""))
        return {"ok": True, "skipped": False, "error": None, "rows": count}
    except Exception as exc:
        return {"ok": False, "skipped": False, "error": str(exc)}


def rebuild_local_replica() -> dict:
    """
    إعادة بناء النسخة المحلية من السحابة:
    نسخ احتياطي然后 حذف ملفات النسخة حتى تُسحب من جديد عند الاتصال التالي.
    """
    import shutil
    from datetime import datetime

    _close_global_conn()
    base = Path(LOCAL_DB_FILE)
    backup_dir = base.parent / (
        "db_replica_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    try:
        backup_dir.mkdir(parents=True, exist_ok=True)
        for suffix in ("", "-wal", "-shm", "-info"):
            source = Path(str(base) + suffix)
            if source.exists():
                shutil.copy2(source, backup_dir / source.name)
        for suffix in ("", "-wal", "-shm", "-info"):
            source = Path(str(base) + suffix)
            if source.exists():
                source.unlink()
        return {"ok": True, "backup": str(backup_dir)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def test_cloud_connection(config: dict = None) -> dict:
    """اختبار الاتصال بالسحابة دون كتابة أو مزامنة، دون طباعة الرمز."""
    cfg = config or cloud_config.load()
    if not cfg.get("enabled"):
        return {"ok": False, "error": "السحابة غير مفعّلة"}
    if cfg.get("provider") == "turso":
        try:
            from . import turso_http
            turso_http.test(cfg.get("url", ""), cfg.get("token", ""))
            return {"ok": True, "error": None}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
    return cloud_adapters.test(cfg.get("provider", "local"), cfg)


# ============================================================
#  ⭐⭐ Heartbeat — يُبقي اتصال Turso حيًّا في وضع التأجيل
# ============================================================
def _heartbeat_if_needed(conn):
    """
    يُرسل SELECT 1 كل 30 عملية (فقط في وضع _DEFER_SYNC).
    الهدف: منع Turso من إغلاق الاتصال الخامل بعد ~30-60 ثانية.
    """
    global _OPS_SINCE_HEARTBEAT
    if not _DEFER_SYNC or not hasattr(conn, "sync"):
        return
    _OPS_SINCE_HEARTBEAT += 1
    if _OPS_SINCE_HEARTBEAT >= _HEARTBEAT_EVERY:
        try:
            conn.execute("SELECT 1")
        except Exception:
            # فشل النبض — سنتجاهله، commit_sync() سيعالج الاتصال لاحقًا
            pass
        finally:
            _OPS_SINCE_HEARTBEAT = 0


# ============================================================
#  ⭐⭐ دوال التحكم في وضع التأجيل (تُستدعى من link_service و link_window)
# ============================================================
def defer_sync():
    """
    تفعيل وضع تأجيل المزامنة.
    من هذه اللحظة، لن يستدعي execute/executemany أي conn.sync().
    الكتابة تصبح محلية 100% → سرعة فائقة.
    """
    global _DEFER_SYNC, _OPS_SINCE_HEARTBEAT
    _DEFER_SYNC = True
    _OPS_SINCE_HEARTBEAT = 0
    print("[db] 📴 وضع تأجيل المزامنة مُفعّل — الكتابة محلية فقط")


def is_deferred() -> bool:
    """هل نحن حاليًا في وضع تأجيل المزامنة؟"""
    return _DEFER_SYNC


def sync_all() -> dict:
    """مزامنة كل الاتصالات المفعّلة (سحابات/سيرفرات متعددة)."""
    import time
    start = time.time()
    cfg = cloud_config.load()
    connections = cloud_config.enabled_connections(cfg)
    if not connections:
        return {
            "ok": False, "duration": 0.0,
            "error": "لا توجد اتصالات مفعّلة — افتح ⚙️ إعدادات السحابة",
            "results": [],
        }

    results, all_ok = [], True
    active_id = cfg.get("active_id")
    for conn in connections:
        provider = conn.get("provider")
        label = cloud_adapters.PROVIDER_BY_ID.get(
            provider, {}).get("label", provider)
        if provider == "turso":
            try:
                from . import turso_http
                turso_http.push_all(
                    LOCAL_DB_FILE, conn.get("url", ""), conn.get("token", ""))
                with _suppress_pending():
                    turso_http.pull_all(
                        LOCAL_DB_FILE, conn.get("url", ""), conn.get("token", ""))
                outcome = {"ok": True, "error": None}
            except Exception as exc:
                outcome = {"ok": False, "error": str(exc)}
        else:
            outcome = cloud_adapters.sync(provider, conn, LOCAL_DB_FILE)
        results.append({
            "label": label,
            "ok": bool(outcome.get("ok")),
            "error": outcome.get("error"),
        })
        if not outcome.get("ok"):
            all_ok = False

    errors = "; ".join(
        f"{r['label']}: {r['error']}" for r in results if not r["ok"])
    return {
        "ok": all_ok,
        "duration": round(time.time() - start, 2),
        "error": errors or None,
        "results": results,
    }


def commit_sync() -> dict:
    """
    إنهاء وضع التأجيل + مزامنة شاملة لكل الاتصالات المفعّلة.
    تُستدعى من زر «☁️ رفع النتائج إلى السحابة».

    Returns:
        dict: {
            "ok": bool,
            "duration": float (بالثواني),
            "error": str | None,
        }
    """
    global _DEFER_SYNC, _OPS_SINCE_HEARTBEAT

    import time
    start = time.time()

    # ① إلغاء وضع التأجيل أولًا (حتى لو فشلت المزامنة)
    _DEFER_SYNC = False
    _OPS_SINCE_HEARTBEAT = 0

    # ② تنظيف الاتصال (قد يكون ميتًا بعد فترة تأجيل طويلة)
    _close_global_conn()

    # ③ مزامنة شاملة لكل الاتصالات المفعّلة
    try:
        result = sync_all()
    except Exception as e:
        return {
            "ok": False,
            "duration": round(time.time() - start, 2),
            "error": str(e),
        }

    duration = round(time.time() - start, 2)
    if result and result.get("ok"):
        print(f"[db] ✅ تمت المزامنة الشاملة في {duration} ثانية")
        return {
            "ok": True,
            "duration": duration,
            "error": None,
        }
    else:
        err = (result or {}).get("error") or "فشل غير معروف في المزامنة"
        print(f"[db] ❌ فشل الرفع بعد {duration} ثانية: {err}")
        return {
            "ok": False,
            "duration": duration,
            "error": err,
        }


# ============================================================
# 2) الفئة الرئيسية
# ============================================================
class DatabaseManager:

    def __init__(self):
        self.db_path = LOCAL_DB_FILE
        self._init_schema()
        self._migrate_persons_registration_not_unique()
        # مزامنة أولية عند بدء التشغيل (فقط إن كانت السحابة مفعّلة)
        if _GLOBAL_CONN:
            _sync_if_possible(_GLOBAL_CONN)

    def _init_schema(self):
        if not SCHEMA_PATH.exists():
            raise FileNotFoundError(f"لم يتم العثور على ملف المخطط:\n{SCHEMA_PATH}")

        is_initialized = False
        try:
            with self.connect() as conn:
                conn.execute("SELECT 1 FROM users LIMIT 1")
                is_initialized = True
        except Exception:
            pass

        if not is_initialized:
            print("[db_manager] ⏳ جارٍ إنشاء الجداول لأول مرة...")
            schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
            with self.connect() as conn:
                for statement in schema_sql.split(";"):
                    if statement.strip():
                        try:
                            conn.execute(statement)
                        except Exception:
                            pass

            self._migrate_sibling_support()
            self._migrate_family_roles()
            self._migrate_name_columns()
            self._migrate_event_responsible()
            self._migrate_team_member_flag()
            self._migrate_groups()
            self._migrate_person_roles()
            self._migrate_family_registration_number()
            self._migrate_person_registration_number()
            self._migrate_link_fields()
            self._migrate_person_locations()
            self._migrate_location_extras()
            self._migrate_custom_fields()
            self._migrate_custom_fields_insert_after()
            self._migrate_team_structures()
            print("[db_manager] ✅ تم إنشاء الجداول بنجاح!")

    # دوال الترقية...
    def _migrate_sibling_support(self):
        try:
            with self.connect() as conn:
                row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='relationships'").fetchone()
                if not row: return
                sql = row["sql"] if hasattr(row, "keys") else row[0]
                if "'sibling'" in (sql or ""): return
                conn.execute("ALTER TABLE relationships RENAME TO relationships_old")
                conn.execute("""CREATE TABLE relationships (id INTEGER PRIMARY KEY AUTOINCREMENT, person_id INTEGER NOT NULL, related_id INTEGER NOT NULL, rel_type TEXT NOT NULL CHECK(rel_type IN ('parent','spouse','sibling')), confirmed INTEGER NOT NULL DEFAULT 1, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(person_id, related_id, rel_type), CHECK (person_id <> related_id), FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE, FOREIGN KEY (related_id) REFERENCES persons(id) ON DELETE CASCADE)""")
                conn.execute("INSERT INTO relationships (id, person_id, related_id, rel_type, confirmed, notes, created_at) SELECT id, person_id, related_id, rel_type, confirmed, notes, created_at FROM relationships_old")
                conn.execute("DROP TABLE relationships_old")
        except Exception: pass

    def _migrate_family_roles(self):
        try:
            with self.connect() as conn:
                conn.execute("UPDATE person_family SET role='member' WHERE role='head'")
        except Exception: pass

    def _migrate_name_columns(self):
        try:
            with self.connect() as conn:
                for col in ("first_name", "father_name", "family_name"):
                    if not self.column_exists(conn, "persons", col):
                        conn.execute(f"ALTER TABLE persons ADD COLUMN {col} TEXT")
        except Exception: pass

    def _migrate_event_responsible(self):
        try:
            with self.connect() as conn:
                if not self.column_exists(conn, "events", "responsible_person_id"):
                    conn.execute("ALTER TABLE events ADD COLUMN responsible_person_id INTEGER REFERENCES persons(id) ON DELETE SET NULL")
        except Exception: pass

    def _migrate_team_member_flag(self):
        try:
            with self.connect() as conn:
                if not self.column_exists(conn, "persons", "is_team_member"):
                    conn.execute("ALTER TABLE persons ADD COLUMN is_team_member INTEGER NOT NULL DEFAULT 0")
        except Exception: pass

    def _migrate_groups(self):
        try:
            with self.connect() as conn:
                conn.execute("CREATE TABLE IF NOT EXISTS groups (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, description TEXT, responsible_person_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (responsible_person_id) REFERENCES persons(id) ON DELETE SET NULL)")
                conn.execute("CREATE TABLE IF NOT EXISTS group_members (group_id INTEGER NOT NULL, person_id INTEGER NOT NULL, added_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (group_id, person_id), FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE, FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE)")
        except Exception: pass

    def _migrate_person_roles(self):
        try:
            with self.connect() as conn:
                conn.execute("CREATE TABLE IF NOT EXISTS person_roles (id INTEGER PRIMARY KEY AUTOINCREMENT, person_id INTEGER NOT NULL, role_name TEXT NOT NULL, event_id INTEGER, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE, FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE)")
        except Exception: pass

    def _migrate_family_registration_number(self):
        try:
            with self.connect() as conn:
                if not self.column_exists(conn, "families", "registration_number"):
                    conn.execute("ALTER TABLE families ADD COLUMN registration_number TEXT")
        except Exception: pass

    def _migrate_person_registration_number(self):
        try:
            with self.connect() as conn:
                if not self.column_exists(conn, "persons", "registration_number"):
                    conn.execute("ALTER TABLE persons ADD COLUMN registration_number TEXT")
        except Exception: pass

    def _normalize_registration_suffixes(self):
        """معرّض قديم — أُصلحت البيانات مباشرة على السحابة؛ لا يفعل شيئاً الآن."""
        return

    def _migrate_persons_registration_not_unique(self):
        """رقم السجل ليس فريداً: إزالة قيد UNIQUE من جدول persons الحالي."""
        import re
        try:
            with self.connect() as conn:
                row = conn.execute(
                    "SELECT sql FROM sqlite_master "
                    "WHERE type='table' AND name='persons'").fetchone()
                sql = row["sql"] if hasattr(row, "keys") else (row[0] if row else None)
                if not sql:
                    return
                match = re.search(
                    r"registration_number\s+TEXT\s+UNIQUE\s*,?",
                    sql, re.IGNORECASE)
                if not match:
                    return
                print("[db_manager] إزالة قيد UNIQUE عن persons.registration_number...")
                extras = conn.execute(
                    "SELECT sql FROM sqlite_master "
                    "WHERE tbl_name='persons' AND type<>'table' "
                    "AND sql IS NOT NULL").fetchall()
                new_sql = sql[:match.start()] + \
                    "registration_number TEXT," + sql[match.end():]
                new_sql = new_sql.replace(
                    "CREATE TABLE persons", "CREATE TABLE persons_new", 1)

                cols = conn.execute("PRAGMA table_info(persons)").fetchall()
                names = ", ".join(
                    c["name"] if hasattr(c, "keys") else c[1] for c in cols)
                conn.execute("PRAGMA foreign_keys = OFF")
                conn.execute(new_sql)
                conn.execute(
                    f"INSERT INTO persons_new ({names}) "
                    f"SELECT {names} FROM persons")
                conn.execute("DROP TABLE persons")
                conn.execute("ALTER TABLE persons_new RENAME TO persons")
                for extra in extras:
                    stmt = extra["sql"] if hasattr(extra, "keys") else extra[0]
                    try:
                        conn.execute(stmt)
                    except Exception:
                        pass
                conn.execute("PRAGMA foreign_keys = ON")
        except Exception as e:
            print(f"[db_manager] reg-unique migration: {e}")

    def _migrate_link_fields(self):
        try:
            with self.connect() as conn:
                if not self.column_exists(conn, "persons", "mother_name"):
                    conn.execute("ALTER TABLE persons ADD COLUMN mother_name TEXT")
                conn.execute("CREATE TABLE IF NOT EXISTS link_progress (person_id INTEGER PRIMARY KEY, status TEXT DEFAULT 'done', father_id INTEGER, mother_id INTEGER, confidence INTEGER DEFAULT 0, processed_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE)")
        except Exception: pass

    def _migrate_person_locations(self):
        try:
            with self.connect() as conn:
                conn.execute("CREATE TABLE IF NOT EXISTS person_locations (id INTEGER PRIMARY KEY AUTOINCREMENT, person_id INTEGER NOT NULL, label TEXT, address TEXT NOT NULL, latitude REAL, longitude REAL, color TEXT DEFAULT '#2563EB', group_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE, FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE SET NULL)")
        except Exception: pass

    def _migrate_location_extras(self):
        try:
            with self.connect() as conn:
                if not self.column_exists(conn, "person_locations", "color"):
                    conn.execute("ALTER TABLE person_locations ADD COLUMN color TEXT DEFAULT '#2563EB'")
                if not self.column_exists(conn, "person_locations", "group_id"):
                    conn.execute("ALTER TABLE person_locations ADD COLUMN group_id INTEGER REFERENCES groups(id) ON DELETE SET NULL")
        except Exception: pass

    def _migrate_custom_fields(self):
        try:
            with self.connect() as conn:
                conn.execute("CREATE TABLE IF NOT EXISTS custom_field_definitions (id INTEGER PRIMARY KEY AUTOINCREMENT, field_key TEXT NOT NULL UNIQUE, field_label TEXT NOT NULL, field_type TEXT NOT NULL DEFAULT 'text' CHECK(field_type IN ('text','number','date','code','combo')), options TEXT, insert_after TEXT DEFAULT '', is_active INTEGER NOT NULL DEFAULT 1, sort_order INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
                conn.execute("CREATE TABLE IF NOT EXISTS custom_field_values (person_id INTEGER NOT NULL, field_id INTEGER NOT NULL, value TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (person_id, field_id), FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE, FOREIGN KEY (field_id) REFERENCES custom_field_definitions(id) ON DELETE CASCADE)")
        except Exception: pass

    def _migrate_custom_fields_insert_after(self):
        try:
            with self.connect() as conn:
                if not self.column_exists(conn, "custom_field_definitions", "insert_after"):
                    conn.execute("ALTER TABLE custom_field_definitions ADD COLUMN insert_after TEXT DEFAULT ''")
        except Exception: pass

    def _migrate_team_structures(self):
        try:
            with self.connect() as conn:
                conn.execute("CREATE TABLE IF NOT EXISTS organizational_structures (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, description TEXT, is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
                conn.execute("CREATE TABLE IF NOT EXISTS positions (id INTEGER PRIMARY KEY AUTOINCREMENT, structure_id INTEGER NOT NULL, title TEXT NOT NULL, level INTEGER NOT NULL, sort_order INTEGER DEFAULT 0, color TEXT, icon TEXT, is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(structure_id, title), FOREIGN KEY (structure_id) REFERENCES organizational_structures(id) ON DELETE CASCADE)")
                conn.execute("CREATE TABLE IF NOT EXISTS team_assignments (id INTEGER PRIMARY KEY AUTOINCREMENT, structure_id INTEGER NOT NULL, person_id INTEGER NOT NULL, position_id INTEGER NOT NULL, reports_to_id INTEGER, start_date TEXT, end_date TEXT, is_active INTEGER NOT NULL DEFAULT 1, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(structure_id, person_id, position_id), FOREIGN KEY (structure_id) REFERENCES organizational_structures(id) ON DELETE CASCADE, FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE, FOREIGN KEY (position_id) REFERENCES positions(id) ON DELETE CASCADE, FOREIGN KEY (reports_to_id) REFERENCES team_assignments(id) ON DELETE SET NULL)")
        except Exception: pass

    # --------------------------------------------------------
    # 2.2) إدارة الاتصال (اتصال مستمر + إعادة محاولة تلقائية)
    # --------------------------------------------------------
    @contextmanager
    def connect(self):
        global _GLOBAL_CONN

        def _create_conn():
            cfg = cloud_config.load()
            # قاعدة البيانات محلية دائمًا؛ المزامنة مع Turso تتم عبر HTTP
            conn = std_sqlite3.connect(LOCAL_DB_FILE, timeout=30)
            conn.row_factory = std_sqlite3.Row
            try:
                conn.execute("PRAGMA foreign_keys = ON")
            except Exception:
                pass
            return conn

        if _GLOBAL_CONN is None:
            _GLOBAL_CONN = _create_conn()
        conn = _GLOBAL_CONN
        try:
            yield conn
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise

    # --------------------------------------------------------
    # 2.3) عمليات SQL الأساسية
    # --------------------------------------------------------
    def execute(self, query: str, params: tuple = ()) -> int:
        for attempt in range(2):
            try:
                with self.connect() as conn:
                    cur = conn.execute(query, params)
                    res = cur.lastrowid
                    if not _SUPPRESS_PENDING and _is_write_query(query):
                        mark_pending_upload()
                    if not _DISABLE_AUTO_SYNC and not _DEFER_SYNC:
                        _sync_if_possible(conn)
                    else:
                        _heartbeat_if_needed(conn)
                    return res
            except Exception as e:
                if _is_stream_error(e) and attempt == 0:
                    _close_global_conn()
                    continue
                raise

    def executemany(self, query: str, params_list: list) -> int:
        for attempt in range(2):
            try:
                with self.connect() as conn:
                    cur = conn.executemany(query, params_list)
                    res = cur.rowcount
                    if not _SUPPRESS_PENDING and _is_write_query(query):
                        mark_pending_upload()
                    if not _DISABLE_AUTO_SYNC and not _DEFER_SYNC:
                        _sync_if_possible(conn)
                    else:
                        _heartbeat_if_needed(conn)
                    return res
            except Exception as e:
                if _is_stream_error(e) and attempt == 0:
                    _close_global_conn()
                    continue
                raise

    def force_sync(self) -> dict:
        """
        مزامنة يدوية شاملة مع السحابة.
        تُستدعى من commit_sync() بعد انتهاء وضع التأجيل.

        Returns:
            dict: {"ok": bool, "duration": float, "error": str|None}
        """
        import time
        start = time.time()
        error_msg = None

        if not cloud_config.is_cloud_enabled():
            return {
                "ok": False, "duration": 0.0,
                "error": "السحابة غير مفعّلة — افتح ⚙️ إعدادات السحابة",
            }
        cfg = cloud_config.load()
        if cfg.get("provider") != "turso":
            notice = cloud_adapters.sync_notice(cfg.get("provider"))
            return {"ok": False, "duration": 0.0, "error": notice["error"]}

        try:
            from . import turso_http
            turso_http.push_all(
                LOCAL_DB_FILE, cfg.get("url", ""), cfg.get("token", ""))
            with _suppress_pending():
                turso_http.pull_all(
                    LOCAL_DB_FILE, cfg.get("url", ""), cfg.get("token", ""))
        except Exception as e:
            error_msg = str(e)

        duration = round(time.time() - start, 2)
        if error_msg:
            return {"ok": False, "duration": duration, "error": error_msg}
        return {"ok": True, "duration": duration, "error": None}

    def fetch_all(self, query: str, params: tuple = ()) -> list:
        for attempt in range(2):
            try:
                with self.connect() as conn:
                    cur = conn.execute(query, params)
                    rows = cur.fetchall()
                    if not rows: return []
                    if hasattr(rows[0], "keys"): return [dict(r) for r in rows]
                    cols = [col[0] for col in cur.description]
                    return [dict(zip(cols, row)) for row in rows]
            except Exception as e:
                if _is_stream_error(e) and attempt == 0:
                    _close_global_conn()
                    continue
                raise

    def fetch_one(self, query: str, params: tuple = ()):
        for attempt in range(2):
            try:
                with self.connect() as conn:
                    cur = conn.execute(query, params)
                    row = cur.fetchone()
                    if not row: return None
                    if hasattr(row, "keys"): return dict(row)
                    cols = [col[0] for col in cur.description]
                    return dict(zip(cols, row))
            except Exception as e:
                if _is_stream_error(e) and attempt == 0:
                    _close_global_conn()
                    continue
                raise

    def fetch_value(self, query: str, params: tuple = ()):
        for attempt in range(2):
            try:
                with self.connect() as conn:
                    row = conn.execute(query, params).fetchone()
                    return row[0] if row else None
            except Exception as e:
                if _is_stream_error(e) and attempt == 0:
                    _close_global_conn()
                    continue
                raise

    # --------------------------------------------------------
    # 2.4) أدوات مساعدة
    # --------------------------------------------------------
    def table_exists(self, table_name: str) -> bool:
        row = self.fetch_one("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
        return row is not None

    def column_exists(self, conn, table_name: str, column_name: str) -> bool:
        try:
            cur = conn.execute(f"PRAGMA table_info({table_name})")
            cols = [r[1] if not hasattr(r, "keys") else r["name"] for r in cur.fetchall()]
            return column_name in cols
        except Exception:
            return False

    def count(self, table_name: str) -> int:
        if not self.table_exists(table_name): return 0
        return self.fetch_value(f"SELECT COUNT(*) FROM {table_name}") or 0

    def backup(self, backup_path: str): pass

    def drop_all(self):
        with self.connect() as conn:
            tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            for t in tables:
                name = t["name"] if hasattr(t, "keys") else t[0]
                conn.execute(f"DROP TABLE IF EXISTS {name}")

    def rows(self, query: str, params: tuple = ()) -> list:
        return self.fetch_all(query, params)


# ============================================================
# 3) الكائن الجاهز للاستخدام
# ============================================================
db = DatabaseManager()