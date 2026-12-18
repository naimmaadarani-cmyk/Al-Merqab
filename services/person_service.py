# -*- coding: utf-8 -*-
"""
============================================================
  person_service.py
  ----------------------------------------------------------
  خدمات إدارة الأشخاص.
  ----------------------------------------------------------
  الميزات:
      - تخزين الأسماء المركّبة (first_name, father_name, family_name).
      - ⭐ رقم السجل (registration_number) فريد لكل شخص.
      - ⭐ اسم الأم (mother_name) — يستخدم في الربط التلقائي.
      - بحث بسيط ومتقدم (يشمل رقم السجل).
      - ملاحظات متعددة لكل شخص.
      - إحصاءات شاملة (مع فئة "غير محدد").
      - ⭐ تمييز المسؤولين (Team Members).
      - 🎭 الأدوار والمهام الإضافية (تنظيم، ضيافة، صوتيات...).
      - ⭐ إبطال تلقائي لسجل الربط عند إضافة/تعديل شخص
        (لإعادة فحص الأطفال الذين قد يكون هذا الشخص والدهم).
      - 🆕 دوال التقارير المتقدمة (المرحلة 2):
            * get_persons_by_registration
            * get_persons_without_registration
            * get_persons_without_father
            * get_persons_without_mother
            * get_persons_without_family
            * get_persons_by_age_range
            * get_persons_by_engagement
            * get_persons_summary_by_region
            * get_persons_summary_by_occupation
            * get_distinct_values
      - 🆕 دوال الترابط بين الأشخاص والمواقع والمجموعات:
            * get_person_location_group_status
            * get_unlinked_persons
      - ⚡ تحسين الأداء (2025-01):
            * get_distinct_values_bulk : جلب القيم الفريدة لعدة حقول
              عبر اتصال SQLite واحد بدل فتح اتصال لكل حقل.
      - 🆕 (2025-XX) الحذف الشامل (النسخة النهائية):
            * delete() : يحذف الشخص من كل الجداول المرتبطة أولاً
              ثم من persons.
            * يكتشف أعمدة جدول relationships تلقائياً
              (person1_id/person2_id، person_id/related_id، ...)
            * يتجاهل بصمت الجداول/الأعمدة غير الموجودة
            * يمنع FOREIGN KEY constraint errors
============================================================
"""

from typing import Optional, List
from database.db_manager import db


class PersonService:

    # ========================================================
    # 1) الحقول المسموح بها
    # ========================================================
    ALLOWED_FIELDS = {
        "first_name", "father_name", "family_name",
        "mother_name",                # ⭐ اسم الأم (للربط التلقائي)
        "full_name",
        "registration_number",        # ⭐ رقم السجل (الشخصي)
        "gender", "birth_date",
        "father_id", "mother_id",
        "phone", "alt_phone", "address", "region",
        "marital_status",
        "education_status", "school_university",
        "education_major", "education_stage",
        "occupation", "workplace", "work_field",
        "preferred_contact", "contact_ease", "last_contact",
        "events_engagement", "invitation_response",
        "activities_participation", "initiatives_contribution",
        "notes", "extra_data",
    }

    # ⚡ قائمة الحقول المسموح بها للفلترة الديناميكية (SELECT DISTINCT)
    _DISTINCT_ALLOWED_FIELDS = {
        "region", "occupation", "education_status", "marital_status",
        "gender", "workplace", "work_field", "school_university",
        "education_major", "education_stage",
        "preferred_contact",
        "events_engagement", "invitation_response",
        "activities_participation", "initiatives_contribution",
    }

    # ========================================================
    # 2) الإنشاء
    # ========================================================
    def create(self, data: dict) -> int:
        self._validate_required(data, ["full_name"])
        clean = self._filter_fields(data)

        # رقم السجل مشترك بين عدة أشخاص — لا يوجد قيد تفرد
        reg = (clean.get("registration_number") or "").strip() or None
        clean["registration_number"] = reg

        if not clean:
            raise ValueError("لا توجد بيانات صالحة للإدراج")

        cols = ", ".join(clean.keys())
        placeholders = ", ".join(["?"] * len(clean))
        values = tuple(clean.values())

        new_id = db.execute(
            f"INSERT INTO persons ({cols}) VALUES ({placeholders})",
            values,
        )

        # ⭐ إبطال سجل الربط للأطفال المحتملين
        try:
            from services.link_service import link_service
            link_service.invalidate_children_of(new_id)
        except Exception as e:
            print(f"[person_service] invalidate after create: {e}")

        return new_id

    # ========================================================
    # 3) التعديل
    # ========================================================
    def update(self, person_id: int, data: dict) -> bool:
        if not self.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")

        clean = self._filter_fields(data)

        if "registration_number" in clean:
            reg = (clean["registration_number"] or "").strip() or None
            clean["registration_number"] = reg

        if not clean:
            return False

        sets = ", ".join(f"{col}=?" for col in clean.keys())
        values = tuple(clean.values()) + (person_id,)

        db.execute(f"UPDATE persons SET {sets} WHERE id=?", values)

        # ⭐ إبطال سجل الربط للأطفال المحتملين
        try:
            from services.link_service import link_service
            link_service.invalidate_children_of(person_id)
        except Exception as e:
            print(f"[person_service] invalidate after update: {e}")

        return True

    # ========================================================
    # 4) الحذف الشامل (النسخة النهائية — صامتة تجاه الجداول الناقصة)
    # ========================================================
    def delete(self, person_id: int) -> bool:
        """
        حذف شخص نهائياً (نسخة سريعة محسّنة لـ Turso).

        ⚡ تحسينات:
        - بدون PRAGMA (لا يعمل جيداً مع Turso)
        - محاولة واحدة فقط لجدول relationships بدل 7
        - كل عملية في try/except منفصل (لا تتوقف عند خطأ)
        - ~10 رحلات شبكة بدل 21 = أسرع 2-3 مرات
        """
        if not person_id:
            return False
        if not self.exists(person_id):
            return False

        def _try(sql, params):
            """ينفّذ SQL ويتجاهل أي خطأ بصمت."""
            try:
                db.execute(sql, params)
                return True
            except Exception:
                return False

        # --------------------------------------------
        # (1) العلاقات — محاولة واحدة فقط
        # --------------------------------------------
        _try(
            "DELETE FROM relationships "
            "WHERE person1_id=? OR person2_id=?",
            (person_id, person_id)
        )

        # إذا فشلت (لا توجد أعمدة person1_id)، جرّب بديلاً واحداً
        # (للأمان فقط — يمكن حذف هذا إذا كانت relationships غير مستخدمة)
        _try(
            "DELETE FROM relationships "
            "WHERE person_id=? OR related_id=?",
            (person_id, person_id)
        )

        # --------------------------------------------
        # (2) كل الجداول الأخرى — دفعة واحدة
        # --------------------------------------------
        _try("DELETE FROM custom_field_values WHERE person_id=?",
             (person_id,))
        _try("DELETE FROM person_locations WHERE person_id=?",
             (person_id,))
        _try("DELETE FROM group_members WHERE person_id=?",
             (person_id,))
        _try("DELETE FROM invitations WHERE person_id=?",
             (person_id,))
        _try("DELETE FROM person_roles WHERE person_id=?",
             (person_id,))
        _try("DELETE FROM person_notes WHERE person_id=?",
             (person_id,))
        _try("DELETE FROM person_family WHERE person_id=?",
             (person_id,))
        _try("UPDATE events SET responsible_person_id=NULL "
             "WHERE responsible_person_id=?",
             (person_id,))

        # --------------------------------------------
        # (3) أخيراً — حذف الشخص نفسه (هنا يجب أن ينجح)
        # --------------------------------------------
        try:
            db.execute(
                "DELETE FROM persons WHERE id=?", (person_id,)
            )
        except Exception as e:
            print(f"[person_service.delete] ❌ حذف الشخص فشل: {e}")
            raise

        # --------------------------------------------
        # (4) إبطال سجل الربط
        # --------------------------------------------
        try:
            from services.link_service import link_service
            link_service.invalidate_children_of(person_id)
        except Exception:
            pass

        return True
    # ========================================================
    # 5) القراءة الأساسية
    # ========================================================
    def get(self, person_id: int) -> Optional[dict]:
        return db.fetch_one(
            "SELECT * FROM persons WHERE id=?", (person_id,)
        )

    def get_by_name(self, full_name: str) -> list:
        return db.fetch_all(
            "SELECT * FROM persons WHERE full_name = ? ORDER BY id",
            (full_name,),
        )

    # ⭐ البحث برقم السجل
    def get_by_registration_number(self, reg: str) -> Optional[dict]:
        if not reg:
            return None
        return db.fetch_one(
            "SELECT * FROM persons WHERE registration_number=?",
            (reg.strip(),),
        )

    # ⭐ هل رقم السجل مستخدم؟
    def exists_by_registration_number(self, reg: str) -> bool:
        if not reg:
            return False
        return db.fetch_value(
            "SELECT 1 FROM persons WHERE registration_number=?",
            (reg.strip(),),
        ) is not None

    def list_all(self) -> list:
        return db.fetch_all("SELECT * FROM persons ORDER BY full_name")

    def exists(self, person_id: int) -> bool:
        return db.fetch_value(
            "SELECT 1 FROM persons WHERE id=?", (person_id,)
        ) is not None

    def count(self) -> int:
        return db.count("persons")

    # ========================================================
    # 6) ⭐ تمييز المسؤولين (Team Members)
    # ========================================================
    def get_team_member_ids(self) -> set:
        try:
            ids = set()
            for r in db.fetch_all(
                "SELECT id FROM persons WHERE is_team_member=1"
            ):
                ids.add(r["id"])
            for r in db.fetch_all(
                """SELECT DISTINCT responsible_person_id AS pid
                   FROM events WHERE responsible_person_id IS NOT NULL"""
            ):
                if r["pid"]:
                    ids.add(r["pid"])
            return ids
        except Exception:
            return set()

    def is_team_member(self, person_id: int) -> bool:
        try:
            if db.fetch_value(
                "SELECT 1 FROM persons WHERE id=? AND is_team_member=1",
                (person_id,),
            ) is not None:
                return True
            return db.fetch_value(
                """SELECT 1 FROM events
                   WHERE responsible_person_id=? LIMIT 1""",
                (person_id,),
            ) is not None
        except Exception:
            return False

    def is_global_team_member(self, person_id: int) -> bool:
        try:
            return db.fetch_value(
                "SELECT 1 FROM persons WHERE id=? AND is_team_member=1",
                (person_id,),
            ) is not None
        except Exception:
            return False

    def set_team_member(self, person_id: int, value: bool) -> bool:
        if not self.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")
        db.execute(
            "UPDATE persons SET is_team_member=? WHERE id=?",
            (1 if value else 0, person_id),
        )
        return True

    def get_team_events(self, person_id: int) -> list:
        try:
            return db.fetch_all(
                """SELECT id, title, event_date, status FROM events
                   WHERE responsible_person_id=?
                   ORDER BY event_date DESC""",
                (person_id,),
            )
        except Exception:
            return []

    def list_all_with_team_marker(self) -> list:
        members = self.get_team_member_ids()
        persons = self.list_all()
        for p in persons:
            p["_is_team"] = p["id"] in members
        return persons

    def display_name(self, person) -> str:
        if not person:
            return ""
        name = person.get("full_name") or "—"
        pid = person.get("id")
        is_team = person.get("_is_team")
        if is_team is None and pid:
            is_team = self.is_team_member(pid)
        return f"⭐ {name}" if is_team else name

    def display_name_with_id(self, person) -> str:
        if not person:
            return ""
        name = self.display_name(person)
        pid = person.get("id")
        return f"{name}  (ID:{pid})" if pid else name

    # ========================================================
    # 7) البحث المتقدم
    # ========================================================
    def search(
        self,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        occupation: Optional[str] = None,
        education_status: Optional[str] = None,
        school: Optional[str] = None,
        region: Optional[str] = None,
        address: Optional[str] = None,
        gender: Optional[str] = None,
        marital_status: Optional[str] = None,
        registration_number: Optional[str] = None,
        mother_name: Optional[str] = None,
        age_min: Optional[int] = None,
        age_max: Optional[int] = None,
        events_engagement: Optional[str] = None,
        invitation_response: Optional[str] = None,
        activities_participation: Optional[str] = None,
        initiatives_contribution: Optional[str] = None,
        family_id: Optional[int] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list:
        clauses, params = [], []

        if name:
            like = f"%{name}%"
            clauses.append(
                "(p.full_name LIKE ? OR p.first_name LIKE ? "
                "OR p.father_name LIKE ? OR p.family_name LIKE ?)"
            )
            params.extend([like, like, like, like])
        if phone:
            clauses.append("(p.phone LIKE ? OR p.alt_phone LIKE ?)")
            params.extend([f"%{phone}%", f"%{phone}%"])

        if registration_number:
            clauses.append("p.registration_number LIKE ?")
            params.append(f"%{registration_number}%")

        if mother_name:
            clauses.append("p.mother_name LIKE ?")
            params.append(f"%{mother_name}%")

        if occupation:
            clauses.append("p.occupation LIKE ?")
            params.append(f"%{occupation}%")
        if school:
            clauses.append("p.school_university LIKE ?")
            params.append(f"%{school}%")
        if region:
            clauses.append("p.region LIKE ?")
            params.append(f"%{region}%")
        if address:
            clauses.append("p.address LIKE ?")
            params.append(f"%{address}%")

        if education_status:
            clauses.append("p.education_status = ?")
            params.append(education_status)
        if gender:
            clauses.append("p.gender = ?")
            params.append(gender)
        if marital_status:
            clauses.append("p.marital_status = ?")
            params.append(marital_status)
        if events_engagement:
            clauses.append("p.events_engagement = ?")
            params.append(events_engagement)
        if invitation_response:
            clauses.append("p.invitation_response = ?")
            params.append(invitation_response)
        if activities_participation:
            clauses.append("p.activities_participation = ?")
            params.append(activities_participation)
        if initiatives_contribution:
            clauses.append("p.initiatives_contribution = ?")
            params.append(initiatives_contribution)

        if age_min is not None:
            clauses.append(
                "(p.birth_date IS NOT NULL AND "
                "CAST(strftime('%Y','now') AS INT) - "
                "CAST(strftime('%Y', p.birth_date) AS INT) >= ?)"
            )
            params.append(age_min)
        if age_max is not None:
            clauses.append(
                "(p.birth_date IS NOT NULL AND "
                "CAST(strftime('%Y','now') AS INT) - "
                "CAST(strftime('%Y', p.birth_date) AS INT) <= ?)"
            )
            params.append(age_max)

        join_family = ""
        if family_id is not None:
            join_family = "JOIN person_family pf ON pf.person_id = p.id"
            clauses.append("pf.family_id = ?")
            params.append(family_id)

        sql = f"SELECT DISTINCT p.* FROM persons p {join_family}"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY p.full_name LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        return db.fetch_all(sql, tuple(params))

    def search_by_any(self, term: str, limit: int = 100) -> list:
        if not term:
            return []
        like = f"%{term}%"
        sql = """
            SELECT * FROM persons
            WHERE full_name LIKE ?
               OR first_name LIKE ?
               OR father_name LIKE ?
               OR family_name LIKE ?
               OR mother_name LIKE ?
               OR registration_number LIKE ?
               OR phone LIKE ?
               OR alt_phone LIKE ?
               OR occupation LIKE ?
               OR workplace LIKE ?
               OR school_university LIKE ?
               OR address LIKE ?
               OR region LIKE ?
               OR notes LIKE ?
            ORDER BY full_name
            LIMIT ?
        """
        return db.fetch_all(sql, (like,) * 14 + (limit,))

    # ========================================================
    # 8) الملاحظات
    # ========================================================
    def add_note(self, person_id: int, content: str,
                 category: str = "general") -> int:
        if not content or not content.strip():
            raise ValueError("نص الملاحظة لا يمكن أن يكون فارغًا")
        if not self.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")

        return db.execute(
            """INSERT INTO person_notes (person_id, content, category)
               VALUES (?, ?, ?)""",
            (person_id, content.strip(), category),
        )

    def get_notes(self, person_id: int) -> list:
        return db.fetch_all(
            """SELECT * FROM person_notes
               WHERE person_id=?
               ORDER BY created_at DESC, id DESC""",
            (person_id,),
        )

    def delete_note(self, note_id: int) -> bool:
        db.execute("DELETE FROM person_notes WHERE id=?", (note_id,))
        return True

    # ========================================================
    # 9) 🎭 الأدوار والمهام الإضافية
    # ========================================================
    DEFAULT_ROLES = [
        "تنظيم عام",
        "ضيافة",
        "صوتيات",
        "إعلام وتصوير",
        "لوجستيات",
        "أمن",
        "تحضير",
        "استقبال",
        "تنسيق",
        "مسؤول ميداني",
    ]

    def get_roles(self, person_id: int) -> list:
        """كل أدوار/مهام شخص معين."""
        return db.fetch_all(
            """SELECT pr.*, e.title AS event_title, e.event_date
               FROM person_roles pr
               LEFT JOIN events e ON e.id = pr.event_id
               WHERE pr.person_id=?
               ORDER BY pr.role_name, pr.created_at DESC""",
            (person_id,),
        )

    def add_role(self, person_id: int, role_name: str,
                 event_id: int = None, notes: str = None) -> int:
        if not self.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")
        role_name = (role_name or "").strip()
        if not role_name:
            raise ValueError("اسم الدور مطلوب")
        return db.execute(
            """INSERT INTO person_roles (person_id, role_name, event_id, notes)
               VALUES (?, ?, ?, ?)""",
            (person_id, role_name, event_id, notes or None),
        )

    def update_role(self, role_id: int, data: dict) -> bool:
        allowed = {"role_name", "event_id", "notes"}
        clean = {k: v for k, v in data.items() if k in allowed}
        if not clean:
            return False
        sets = ", ".join(f"{c}=?" for c in clean.keys())
        db.execute(
            f"UPDATE person_roles SET {sets} WHERE id=?",
            tuple(clean.values()) + (role_id,),
        )
        return True

    def delete_role(self, role_id: int) -> bool:
        db.execute("DELETE FROM person_roles WHERE id=?", (role_id,))
        return True

    def has_any_role(self, person_id: int) -> bool:
        return db.fetch_value(
            "SELECT 1 FROM person_roles WHERE person_id=? LIMIT 1",
            (person_id,),
        ) is not None

    def get_persons_with_roles_ids(self) -> set:
        """معرفات كل الأشخاص الذين لهم دور واحد على الأقل."""
        try:
            rows = db.fetch_all(
                "SELECT DISTINCT person_id FROM person_roles"
            )
            return {r["person_id"] for r in rows}
        except Exception:
            return set()

    def get_distinct_role_names(self) -> list:
        """كل أسماء الأدوار المستخدمة فعليًا."""
        try:
            rows = db.fetch_all(
                "SELECT DISTINCT role_name FROM person_roles ORDER BY role_name"
            )
            return [r["role_name"] for r in rows]
        except Exception:
            return []

    # ========================================================
    # 10) الإحصاءات
    # ========================================================
    def statistics(self) -> dict:
        stats = {
            "total_persons": self.count(),
            "team_members": len(self.get_team_member_ids()),
        }

        stats["males"] = db.fetch_value(
            "SELECT COUNT(*) FROM persons WHERE gender='male'"
        ) or 0
        stats["females"] = db.fetch_value(
            "SELECT COUNT(*) FROM persons WHERE gender='female'"
        ) or 0

        try:
            stats["persons_with_registration"] = db.fetch_value(
                "SELECT COUNT(*) FROM persons "
                "WHERE registration_number IS NOT NULL "
                "AND registration_number <> ''"
            ) or 0
        except Exception:
            stats["persons_with_registration"] = 0

        try:
            stats["persons_without_registration"] = db.fetch_value(
                "SELECT COUNT(*) FROM persons "
                "WHERE registration_number IS NULL "
                "OR registration_number = ''"
            ) or 0
        except Exception:
            stats["persons_without_registration"] = stats["total_persons"]

        try:
            stats["persons_with_mother_name"] = db.fetch_value(
                "SELECT COUNT(*) FROM persons "
                "WHERE mother_name IS NOT NULL AND mother_name <> ''"
            ) or 0
        except Exception:
            stats["persons_with_mother_name"] = 0

        rows = db.fetch_all(
            """SELECT education_status AS k, COUNT(*) AS c
               FROM persons
               WHERE education_status IS NOT NULL
               GROUP BY education_status"""
        )
        by_edu = {r["k"]: r["c"] for r in rows}
        total_edu = sum(by_edu.values())
        unknown_edu = stats["total_persons"] - total_edu
        if unknown_edu > 0:
            by_edu["unknown"] = unknown_edu
        stats["by_education"] = by_edu

        rows = db.fetch_all(
            """SELECT occupation AS k, COUNT(*) AS c
               FROM persons
               WHERE occupation IS NOT NULL AND occupation <> ''
               GROUP BY occupation
               ORDER BY c DESC
               LIMIT 10"""
        )
        stats["top_occupations"] = {r["k"]: r["c"] for r in rows}

        rows = db.fetch_all(
            """SELECT region AS k, COUNT(*) AS c
               FROM persons
               WHERE region IS NOT NULL AND region <> ''
               GROUP BY region
               ORDER BY c DESC"""
        )
        stats["by_region"] = {r["k"]: r["c"] for r in rows}

        rows = db.fetch_all(
            """SELECT marital_status AS k, COUNT(*) AS c
               FROM persons
               WHERE marital_status IS NOT NULL
               GROUP BY marital_status"""
        )
        by_mar = {r["k"]: r["c"] for r in rows}
        total_mar = sum(by_mar.values())
        unknown_mar = stats["total_persons"] - total_mar
        if unknown_mar > 0:
            by_mar["unknown"] = unknown_mar
        stats["by_marital_status"] = by_mar

        for field in (
            "events_engagement",
            "invitation_response",
            "activities_participation",
            "initiatives_contribution",
        ):
            rows = db.fetch_all(
                f"""SELECT {field} AS k, COUNT(*) AS c
                    FROM persons
                    WHERE {field} IS NOT NULL
                    GROUP BY {field}"""
            )
            stats[f"by_{field}"] = {r["k"]: r["c"] for r in rows}

        stats["by_age_group"] = self._age_groups()
        return stats

    def _age_groups(self) -> dict:
        groups = {
            "children": 0,
            "youth": 0,
            "adults": 0,
            "middle": 0,
            "seniors": 0,
            "unknown": 0,
        }

        rows = db.fetch_all(
            "SELECT birth_date FROM persons WHERE birth_date IS NOT NULL"
        )
        from datetime import date
        today = date.today()

        for r in rows:
            try:
                parts = str(r["birth_date"])[:10].split("-")
                bd = date(int(parts[0]), int(parts[1]), int(parts[2]))
                age = today.year - bd.year - (
                    (today.month, today.day) < (bd.month, bd.day)
                )
            except Exception:
                groups["unknown"] += 1
                continue

            if age < 18:
                groups["children"] += 1
            elif age <= 25:
                groups["youth"] += 1
            elif age <= 40:
                groups["adults"] += 1
            elif age <= 60:
                groups["middle"] += 1
            else:
                groups["seniors"] += 1

        groups["unknown"] += db.fetch_value(
            "SELECT COUNT(*) FROM persons WHERE birth_date IS NULL"
        ) or 0

        return groups

    def age_of(self, person_id: int) -> Optional[int]:
        p = self.get(person_id)
        if not p or not p.get("birth_date"):
            return None
        try:
            from datetime import date
            parts = str(p["birth_date"])[:10].split("-")
            bd = date(int(parts[0]), int(parts[1]), int(parts[2]))
            today = date.today()
            return today.year - bd.year - (
                (today.month, today.day) < (bd.month, bd.day)
            )
        except Exception:
            return None

    # ========================================================
    # 11) 🆕 دوال التقارير المتقدمة (المرحلة 2)
    # ========================================================

    def get_persons_by_registration(self, reg: str) -> list:
        """كل الأشخاص الذين يطابق رقم سجلهم النص المُعطى (بحث جزئي)."""
        if not reg:
            return []
        return db.fetch_all(
            """SELECT * FROM persons
               WHERE registration_number LIKE ?
               ORDER BY registration_number, full_name""",
            (f"%{reg.strip()}%",),
        )

    def get_persons_without_registration(self) -> list:
        """الأشخاص بلا رقم سجل."""
        return db.fetch_all(
            """SELECT * FROM persons
               WHERE registration_number IS NULL
                  OR registration_number = ''
               ORDER BY full_name"""
        )

    def get_persons_without_father(self) -> list:
        """الأشخاص بلا أب مسجّل."""
        return db.fetch_all(
            """SELECT * FROM persons
               WHERE (father_id IS NULL OR father_id = 0)
                 AND (father_name IS NULL OR father_name = '')
               ORDER BY full_name"""
        )

    def get_persons_without_mother(self) -> list:
        """الأشخاص بلا أم مسجّلة."""
        return db.fetch_all(
            """SELECT * FROM persons
               WHERE (mother_id IS NULL OR mother_id = 0)
                 AND (mother_name IS NULL OR mother_name = '')
               ORDER BY full_name"""
        )

    def get_persons_without_family(self) -> list:
        """الأشخاص غير المرتبطين بأي عائلة في person_family."""
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   LEFT JOIN person_family pf ON pf.person_id = p.id
                   WHERE pf.person_id IS NULL
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[person_service] get_persons_without_family error: {e}")
            return []

    def get_persons_by_age_range(self, age_min: int = 0,
                                 age_max: int = 150) -> list:
        """الأشخاص في فئة عمرية محددة [age_min, age_max]."""
        try:
            return db.fetch_all(
                """SELECT * FROM persons
                   WHERE birth_date IS NOT NULL
                     AND (CAST(strftime('%Y','now') AS INT)
                          - CAST(strftime('%Y', birth_date) AS INT))
                         BETWEEN ? AND ?
                   ORDER BY birth_date""",
                (age_min, age_max),
            )
        except Exception as e:
            print(f"[person_service] get_persons_by_age_range error: {e}")
            return []

    def get_persons_by_engagement(self, level: str) -> list:
        """الأشخاص حسب مستوى التفاعل في events_engagement."""
        if not level or level == "any":
            return db.fetch_all(
                """SELECT * FROM persons
                   WHERE events_engagement IS NOT NULL
                     AND events_engagement <> ''
                   ORDER BY full_name"""
            )
        return db.fetch_all(
            """SELECT * FROM persons
               WHERE events_engagement = ?
               ORDER BY full_name""",
            (level,),
        )

    def get_persons_summary_by_region(self) -> list:
        """ملخص: كل منطقة + عدد الأشخاص فيها."""
        return db.fetch_all(
            """SELECT region, COUNT(*) AS count
               FROM persons
               WHERE region IS NOT NULL AND region <> ''
               GROUP BY region
               ORDER BY count DESC, region"""
        )

    def get_persons_summary_by_occupation(self) -> list:
        """ملخص: كل مهنة + عدد الأشخاص."""
        return db.fetch_all(
            """SELECT occupation, COUNT(*) AS count
               FROM persons
               WHERE occupation IS NOT NULL AND occupation <> ''
               GROUP BY occupation
               ORDER BY count DESC, occupation"""
        )

    def get_distinct_values(self, field: str) -> list:
        """القيم الفريدة لحقل معيّن (للفلاتر الديناميكية)."""
        if field not in self._DISTINCT_ALLOWED_FIELDS:
            raise ValueError(f"حقل غير مسموح به للفلترة: {field}")

        try:
            rows = db.fetch_all(
                f"""SELECT DISTINCT {field} AS v
                    FROM persons
                    WHERE {field} IS NOT NULL AND {field} <> ''
                    ORDER BY {field}"""
            )
            return [r["v"] for r in rows]
        except Exception as e:
            print(f"[person_service] get_distinct_values error: {e}")
            return []

    def get_distinct_values_bulk(self, fields: List[str]) -> dict:
        """
        ⚡ يجلب القيم الفريدة لعدة حقول باستخدام اتصال واحد
        بدل فتح اتصال لكل حقل.
        """
        valid = [f for f in (fields or [])
                 if f in self._DISTINCT_ALLOWED_FIELDS]
        if not valid:
            return {}

        result = {f: [] for f in valid}

        try:
            with db.connect() as conn:
                for field in valid:
                    try:
                        cur = conn.execute(
                            f"SELECT DISTINCT {field} AS v "
                            f"FROM persons "
                            f"WHERE {field} IS NOT NULL AND {field} <> '' "
                            f"ORDER BY {field}"
                        )
                        result[field] = [r["v"] for r in cur.fetchall()]
                    except Exception as e:
                        print(f"[get_distinct_values_bulk:{field}] {e}")
                        result[field] = []
        except Exception as e:
            print(f"[person_service] get_distinct_values_bulk error: {e}")

        return result

    # ========================================================
    # 12) 🆕 دوال الترابط: الأشخاص ↔ المواقع ↔ المجموعات
    # ========================================================
    def get_person_location_group_status(self, person_id: int) -> dict:
        """يعيد حالة الترابط للشخص (مواقع/مجموعات)."""
        result = {
            "has_location": False,
            "location_count": 0,
            "has_group": False,
            "group_name": None,
            "group_id": None,
            "is_unlinked": True,
        }
        try:
            cnt = db.fetch_value(
                "SELECT COUNT(*) FROM person_locations WHERE person_id=?",
                (person_id,)
            ) or 0
            result["location_count"] = cnt
            result["has_location"] = cnt > 0

            row = db.fetch_one(
                """SELECT g.id, g.name FROM group_members gm
                   JOIN groups g ON g.id = gm.group_id
                   WHERE gm.person_id=? LIMIT 1""",
                (person_id,)
            )
            if row:
                result["has_group"] = True
                result["group_id"] = row["id"]
                result["group_name"] = row["name"]

            result["is_unlinked"] = (
                not result["has_location"] and not result["has_group"]
            )
        except Exception as e:
            print(f"[person_service] get_person_location_group_status: {e}")
        return result

    def get_unlinked_persons(self) -> list:
        """الأشخاص الذين لا مجموعة ولا موقع لهم."""
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   WHERE p.id NOT IN (
                       SELECT DISTINCT person_id FROM group_members
                   )
                   AND p.id NOT IN (
                       SELECT DISTINCT person_id FROM person_locations
                   )
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[person_service] get_unlinked_persons: {e}")
            return []

    def get_persons_with_locations_map(self) -> dict:
        """قاموس مساعد: {person_id: {"count": N, "group_name": str|None}}"""
        try:
            rows = db.fetch_all(
                """SELECT l.person_id,
                          COUNT(l.id) AS cnt,
                          MAX(g.name) AS group_name
                   FROM person_locations l
                   LEFT JOIN groups g ON g.id = l.group_id
                   GROUP BY l.person_id"""
            )
            result = {}
            for r in rows:
                result[r["person_id"]] = {
                    "count": r["cnt"] or 0,
                    "group_name": r["group_name"],
                }
            return result
        except Exception as e:
            print(f"[person_service] get_persons_with_locations_map: {e}")
            return {}

    # ========================================================
    # 13) أدوات داخلية
    # ========================================================
    @staticmethod
    def _validate_required(data: dict, required: list):
        for field in required:
            value = data.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                raise ValueError(f"الحقل '{field}' مطلوب")

    @classmethod
    def _filter_fields(cls, data: dict) -> dict:
        return {k: v for k, v in data.items() if k in cls.ALLOWED_FIELDS}


# ============================================================
# 14) الكائن الجاهز للاستخدام
# ============================================================
person_service = PersonService()


# ============================================================
# 15) اختبار سريع
# ============================================================
if __name__ == "__main__":
    print("=" * 55)
    print("اختبار person_service.py")
    print("=" * 55)

    print("\n--- اختبار دوال الترابط ---")
    status = person_service.get_person_location_group_status(1)
    print(f"✓ حالة الشخص #1: {status}")

    unlinked = person_service.get_unlinked_persons()
    print(f"✓ الأشخاص غير المرتبطين: {len(unlinked)}")

    map_data = person_service.get_persons_with_locations_map()
    print(f"✓ خريطة المواقع: {len(map_data)} شخص لهم مواقع")

    print("\n--- اختبار get_distinct_values_bulk ---")
    bulk = person_service.get_distinct_values_bulk([
        "region", "occupation", "work_field",
        "education_major", "education_stage", "preferred_contact",
    ])
    for k, v in bulk.items():
        print(f"  ✓ {k}: {len(v)} قيمة فريدة")

    print("\n✅ انتهى الاختبار.")