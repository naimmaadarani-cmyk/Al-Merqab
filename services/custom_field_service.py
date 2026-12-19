# -*- coding: utf-8 -*-
"""
============================================================
  custom_field_service.py  (إصلاح تلقائي لمراجع *_old)
============================================================
"""

import json
from typing import Optional
from database.db_manager import db


BASE_COLUMN_CHOICES = [
    ("",                         "📌  في النهاية (بعد كل الأعمدة)"),
    ("id",                       "#"),
    ("first_name",               "الاسم الأول"),
    ("father_name",              "اسم الأب"),
    ("family_name",              "اسم العائلة"),
    ("mother_name",              "اسم الأم"),
    ("registration_number",      "رقم السجل"),
    ("gender",                   "الجنس"),
    ("birth_date",               "الميلاد"),
    ("phone",                    "الهاتف"),
    ("alt_phone",                "هاتف بديل"),
    ("marital_status",           "الحالة الاجتماعية"),
    ("region",                   "المنطقة"),
    ("address",                  "العنوان"),
    ("occupation",               "المهنة"),
    ("workplace",                "مكان العمل"),
    ("work_field",               "مجال العمل"),
    ("education_status",         "الحالة التعليمية"),
    ("school_university",        "المدرسة/الجامعة"),
    ("education_major",          "الاختصاص"),
    ("education_stage",          "المرحلة الدراسية"),
    ("preferred_contact",        "وسيلة التواصل"),
    ("contact_ease",             "سهولة التواصل"),
    ("events_engagement",        "التفاعل"),
    ("invitation_response",      "الاستجابة"),
    ("activities_participation", "المشاركة"),
    ("initiatives_contribution", "المبادرات"),
    ("location_count",           "📍 المواقع"),
    ("group_name",               "👥 المجموعة"),
]

ALLOWED_FIELD_TYPES = ("text", "number", "date", "code", "combo")


class CustomFieldService:

    FIELD_TYPES = [
        ("نص",     "text"),
        ("أرقام",  "number"),
        ("تاريخ",  "date"),
        ("ترميز",  "code"),
    ]

    def __init__(self):
        # 🩹 حالة الإصلاح
        self._repair_attempted = False
        self._repair_succeeded = False

    # ========================================================
    #  🩹 إصلاح الإشارات اليتيمة إلى *_old
    # ========================================================
    def _detect_old_references(self) -> list:
        """يُرجع قائمة كائنات sqlite_master التي تشير إلى *_old."""
        try:
            rows = db.fetch_all(
                """SELECT type, name, sql
                   FROM sqlite_master
                   WHERE type IN ('table', 'trigger', 'index', 'view')
                     AND (
                         sql LIKE '%custom_field_definitions_old%'
                      OR sql LIKE '%custom_field_values_old%'
                      OR sql LIKE '%persons_old%'
                     )"""
            )
            return rows or []
        except Exception as e:
            print(f"[cf detect_old] {e}")
            return []

    def _drop_orphan_triggers_and_indexes(self) -> int:
        """يحذف triggers/indexes تشير إلى *_old."""
        dropped = 0
        try:
            rows = db.fetch_all(
                """SELECT type, name FROM sqlite_master
                   WHERE type IN ('trigger', 'index')
                     AND (
                         sql LIKE '%custom_field_definitions_old%'
                      OR sql LIKE '%custom_field_values_old%'
                     )"""
            )
            for r in rows or []:
                try:
                    if r["type"] == "trigger":
                        db.execute(f'DROP TRIGGER IF EXISTS "{r["name"]}"')
                    else:
                        db.execute(f'DROP INDEX IF EXISTS "{r["name"]}"')
                    dropped += 1
                    print(f"[cf repair] dropped {r['type']}: {r['name']}")
                except Exception as e:
                    print(f"[cf repair] drop {r['name']}: {e}")
        except Exception as e:
            print(f"[cf drop triggers] {e}")
        return dropped

    def _rebuild_table(self, table_name: str) -> bool:
        """
        يعيد بناء جدول بحذف أي FK يشير إلى *_old
        مع الحفاظ على كل الأعمدة والبيانات.
        """
        try:
            cols = db.fetch_all(f'PRAGMA table_info("{table_name}")')
            if not cols:
                return False

            col_defs = []
            pk_cols = []
            for c in cols:
                name = c["name"]
                ctype = c["type"] or "TEXT"
                notnull = " NOT NULL" if c.get("notnull") else ""
                default = ""
                if c.get("dflt_value") is not None:
                    default = f" DEFAULT {c['dflt_value']}"
                col_defs.append(f'"{name}" {ctype}{notnull}{default}')
                if c.get("pk"):
                    pk_cols.append(f'"{name}"')

            cols_sql = ",\n    ".join(col_defs)
            if pk_cols:
                cols_sql += f',\n    PRIMARY KEY ({", ".join(pk_cols)})'

            # ✅ نُعيد البناء بدون FKs — الواجهة تُنفّذ التحقق بنفسها.
            tmp = f"{table_name}_rebuilt_tmp"

            db.execute(f'DROP TABLE IF EXISTS "{tmp}"')
            db.execute(f'CREATE TABLE "{tmp}" (\n    {cols_sql}\n)')
            db.execute(f'INSERT INTO "{tmp}" SELECT * FROM "{table_name}"')
            db.execute(f'DROP TABLE "{table_name}"')
            db.execute(f'ALTER TABLE "{tmp}" RENAME TO "{table_name}"')

            print(f"[cf repair] ✅ rebuilt table: {table_name}")
            return True
        except Exception as e:
            print(f"[cf repair] rebuild {table_name}: {e}")
            return False

    def repair_old_references(self, force: bool = False) -> bool:
        """
        🩹 يصلح كل الإشارات اليتيمة إلى *_old.
        يُنادى تلقائيًا عند فشل set_value، أو يدويًا من الخارج.
        """
        if self._repair_attempted and not force:
            return self._repair_succeeded

        self._repair_attempted = True
        self._repair_succeeded = False

        print("[cf repair] 🔍 فحص sqlite_master لمراجع *_old ...")
        refs = self._detect_old_references()
        if not refs:
            print("[cf repair] ✅ لا توجد مراجع يتيمة.")
            self._repair_succeeded = True
            return True

        for r in refs:
            print(f"[cf repair] ⚠️ {r['type']}: {r['name']}")

        # 1) حذف triggers/indexes
        self._drop_orphan_triggers_and_indexes()

        # 2) إعادة بناء الجداول المصابة
        tables_to_rebuild = {
            r["name"] for r in refs if r["type"] == "table"
        }
        # نضمن أن الجدول الأساسي يُعاد بناؤه إن كان هو المصدر
        for tname in ("custom_field_values", "custom_field_definitions"):
            if any(tname in (r.get("sql") or "")
                   for r in refs if r["type"] == "table"):
                tables_to_rebuild.add(tname)

        for tname in tables_to_rebuild:
            self._rebuild_table(tname)

        # 3) فحص نهائي
        remaining = self._detect_old_references()
        if remaining:
            print(f"[cf repair] ⚠️ ما زالت هناك {len(remaining)} إشارة.")
            return False

        print("[cf repair] ✅ تم الإصلاح بنجاح.")
        self._repair_succeeded = True
        return True

    # ========================================================
    #  التعريفات
    # ========================================================
    def list_definitions(self, only_active: bool = False) -> list:
        sql = "SELECT * FROM custom_field_definitions"
        if only_active:
            sql += " WHERE is_active=1"
        sql += " ORDER BY insert_after, sort_order, id"
        rows = db.fetch_all(sql)
        for r in rows:
            r["options_list"] = self._parse_options(r.get("options"))
        return rows

    def get_definition(self, field_id: int) -> Optional[dict]:
        r = db.fetch_one(
            "SELECT * FROM custom_field_definitions WHERE id=?",
            (field_id,)
        )
        if r:
            r["options_list"] = self._parse_options(r.get("options"))
        return r

    def _generate_key(self) -> str:
        i = 1
        while True:
            key = f"cf_{i}"
            if not db.fetch_value(
                "SELECT 1 FROM custom_field_definitions WHERE field_key=?",
                (key,)
            ):
                return key
            i += 1

    def _next_sort_order(self, insert_after: str) -> int:
        try:
            row = db.fetch_one(
                """SELECT COALESCE(MAX(sort_order), -1) AS mx
                   FROM custom_field_definitions
                   WHERE COALESCE(insert_after, '') = ?""",
                (insert_after or "",),
            )
            if row and row.get("mx") is not None:
                return int(row["mx"]) + 1
        except Exception as e:
            print(f"[custom_field_service] _next_sort_order: {e}")
        return 0

    def create_definition(self, field_label, field_type="text",
                          insert_after="", options=None, sort_order=None,
                          field_key=None) -> int:
        field_label = (field_label or "").strip()
        if not field_label:
            raise ValueError("التسمية مطلوبة")
        if field_type not in ALLOWED_FIELD_TYPES:
            raise ValueError(f"نوع الحقل غير مدعوم: {field_type}")

        field_key = str(field_key or "").strip().lower()
        if not field_key:
            field_key = self._generate_key()
        else:
            if db.fetch_value(
                    "SELECT 1 FROM custom_field_definitions WHERE field_key=?",
                    (field_key,)):
                raise ValueError(f"المفتاح «{field_key}» مستخدم لعمود آخر")
        insert_after = (insert_after or "").strip()
        if sort_order is None:
            sort_order = self._next_sort_order(insert_after)

        options_json = None
        if field_type == "code":
            options_json = json.dumps(options or [], ensure_ascii=False)

        return db.execute(
            """INSERT INTO custom_field_definitions
               (field_key, field_label, field_type, options,
                insert_after, is_active, sort_order)
               VALUES (?, ?, ?, ?, ?, 1, ?)""",
            (field_key, field_label, field_type,
             options_json, insert_after, sort_order),
        )

    def update_definition(self, field_id: int, data: dict) -> bool:
        allowed = {"field_key", "field_label", "field_type", "options",
                   "insert_after", "is_active", "sort_order"}
        clean = {k: v for k, v in data.items() if k in allowed}
        if not clean:
            return False
        definition = self.get_definition(field_id)
        core = self._is_core_field(definition)
        if core and "is_active" in clean and not clean["is_active"]:
            print("[custom_field_service] لا يمكن تعطيل حقل «النفوذ» الأساسي")
            return False
        if "field_key" in clean:
            clean["field_key"] = str(clean["field_key"] or "").strip().lower()
            if not clean["field_key"]:
                raise ValueError("المفتاح مطلوب")
            used = db.fetch_value(
                """SELECT 1 FROM custom_field_definitions
                   WHERE field_key=? AND id<>?""",
                (clean["field_key"], field_id))
            if used:
                raise ValueError(
                    f"المفتاح «{clean['field_key']}» مستخدم لعمود آخر")
        if "field_type" in clean and clean["field_type"] not in ALLOWED_FIELD_TYPES:
            raise ValueError(f"نوع الحقل غير مدعوم: {clean['field_type']}")
        if "options" in clean and isinstance(clean["options"], list):
            clean["options"] = json.dumps(clean["options"], ensure_ascii=False)
        if "insert_after" in clean and "sort_order" not in clean:
            new_pos = (clean["insert_after"] or "").strip()
            clean["insert_after"] = new_pos
            clean["sort_order"] = self._next_sort_order(new_pos)
        if "insert_after" in clean:
            clean["insert_after"] = (clean["insert_after"] or "").strip()
        sets = ", ".join(f"{c}=?" for c in clean.keys())
        db.execute(
            f"UPDATE custom_field_definitions SET {sets} WHERE id=?",
            tuple(clean.values()) + (field_id,),
        )
        return True

    @staticmethod
    def _is_core_field(definition) -> bool:
        if not definition:
            return False
        return (definition.get("field_label") == "النفوذ"
                or definition.get("field_key") == "cf_2")

    def delete_definition(self, field_id: int) -> bool:
        if self._is_core_field(self.get_definition(field_id)):
            print("[custom_field_service] لا يمكن حذف حقل «النفوذ» الأساسي")
            return False
        try:
            db.execute("DELETE FROM custom_field_values WHERE field_id=?",
                       (field_id,))
        except Exception as e:
            print(f"[custom_field_service] delete values #{field_id}: {e}")
        db.execute("DELETE FROM custom_field_definitions WHERE id=?",
                   (field_id,))
        return True

    # ========================================================
    #  القيم
    # ========================================================
    def get_values_for_person(self, person_id: int) -> dict:
        rows = db.fetch_all(
            "SELECT field_id, value FROM custom_field_values WHERE person_id=?",
            (person_id,)
        )
        return {r["field_id"]: r["value"] for r in rows}

    def get_all_values_map(self) -> dict:
        try:
            valid_ids = {
                r["id"] for r in db.fetch_all(
                    "SELECT id FROM custom_field_definitions"
                )
            }
        except Exception:
            valid_ids = None

        rows = db.fetch_all(
            "SELECT person_id, field_id, value FROM custom_field_values"
        )
        result = {}
        for r in rows:
            if valid_ids is not None and r["field_id"] not in valid_ids:
                continue
            result.setdefault(r["person_id"], {})[r["field_id"]] = r["value"]
        return result

    def _assert_person_exists(self, person_id: int) -> bool:
        try:
            return bool(db.fetch_value(
                "SELECT 1 FROM persons WHERE id=?", (person_id,)
            ))
        except Exception as e:
            print(f"[custom_field_service] _assert_person_exists: {e}")
            return True

    def _assert_field_exists(self, field_id: int) -> bool:
        return bool(db.fetch_value(
            "SELECT 1 FROM custom_field_definitions WHERE id=?", (field_id,)
        ))

    # --------------------------------------------------------
    def set_value(self, person_id: int, field_id: int, value) -> bool:
        """
        يحفظ قيمة حقل واحد.
        🩹 إذا فشل بسبب مرجع *_old → يصلح schema تلقائيًا ويعيد المحاولة.
        """
        if not self._assert_field_exists(field_id):
            raise ValueError(
                f"الحقل #{field_id} غير موجود في التعريفات — "
                f"لا يمكن الحفظ (ربما حُذف التعريف)."
            )
        if not self._assert_person_exists(person_id):
            raise ValueError(
                f"الشخص #{person_id} غير موجود في قاعدة البيانات."
            )

        if value is None or (isinstance(value, str) and not value.strip()):
            db.execute(
                "DELETE FROM custom_field_values "
                "WHERE person_id=? AND field_id=?",
                (person_id, field_id),
            )
            return True

        try:
            self._do_insert_value(person_id, field_id, value)
            return True
        except Exception as e:
            err_text = str(e)
            # 🩹 اكتشاف خطأ *_old → إصلاح تلقائي + إعادة محاولة
            if "_old" in err_text and not self._repair_attempted:
                print(f"[cf] ⚠️ اكتشفنا مرجع *_old: {err_text}")
                print("[cf] 🩹 جارٍ محاولة الإصلاح التلقائي ...")
                if self.repair_old_references(force=True):
                    try:
                        self._do_insert_value(person_id, field_id, value)
                        print("[cf] ✅ نجح الحفظ بعد الإصلاح.")
                        return True
                    except Exception as e2:
                        raise RuntimeError(
                            f"فشل الحفظ حتى بعد الإصلاح: {e2}"
                        ) from e2
            raise RuntimeError(
                f"فشل حفظ القيمة للشخص #{person_id} / الحقل #{field_id}: {e}"
            ) from e

    def _do_insert_value(self, person_id: int, field_id: int, value):
        """INSERT داخلي بدون أي منطق إصلاح."""
        db.execute(
            """INSERT OR REPLACE INTO custom_field_values
               (person_id, field_id, value, updated_at)
               VALUES (?, ?, ?, CURRENT_TIMESTAMP)""",
            (person_id, field_id, str(value)),
        )

    def set_values(self, person_id: int, values: dict) -> int:
        if not values:
            return 0
        saved = 0
        errors = []
        for fid, val in values.items():
            try:
                self.set_value(person_id, fid, val)
                saved += 1
            except Exception as e:
                errors.append(f"#{fid}: {e}")
                print(f"[cf set_values({person_id}, #{fid})] {e}")
        if errors and saved == 0:
            raise RuntimeError(
                "فشل حفظ كل القيم:\n" + "\n".join(errors[:5])
            )
        return saved

    # ========================================================
    #  القيم الفريدة
    # ========================================================
    def get_distinct_values(self, field_id: int) -> list:
        if not self._assert_field_exists(field_id):
            return []
        try:
            rows = db.fetch_all(
                """SELECT DISTINCT value FROM custom_field_values
                   WHERE field_id=?
                     AND value IS NOT NULL
                     AND value <> ''
                   ORDER BY value""",
                (field_id,)
            )
            return [r["value"] for r in rows]
        except Exception as e:
            print(f"[custom_field_service] get_distinct_values: {e}")
            return []

    # ========================================================
    #  نوع «الترميز»
    # ========================================================
    def get_code_meaning(self, field_id: int, code: str) -> Optional[str]:
        if not code:
            return None
        d = self.get_definition(field_id)
        if not d or d.get("field_type") != "code":
            return None
        for item in d.get("options_list", []):
            if isinstance(item, dict) and item.get("code") == code:
                return item.get("meaning")
        return None

    def get_all_codes_for_field(self, field_id: int) -> list:
        d = self.get_definition(field_id)
        if not d or d.get("field_type") != "code":
            return []
        return [x for x in d.get("options_list", [])
                if isinstance(x, dict)]

    def count_definitions(self, only_active: bool = True) -> int:
        try:
            if only_active:
                return db.fetch_value(
                    "SELECT COUNT(*) FROM custom_field_definitions "
                    "WHERE is_active=1"
                ) or 0
            return db.fetch_value(
                "SELECT COUNT(*) FROM custom_field_definitions"
            ) or 0
        except Exception:
            return 0

    # ========================================================
    #  أدوات داخلية
    # ========================================================
    @staticmethod
    def _parse_options(raw) -> list:
        if not raw:
            return []
        try:
            data = json.loads(raw)
            return data if isinstance(data, list) else []
        except Exception:
            return [x.strip() for x in str(raw).split(",") if x.strip()]


custom_field_service = CustomFieldService()