# -*- coding: utf-8 -*-
"""
============================================================
  family_service.py
  ----------------------------------------------------------
  خدمات إدارة العائلات:
      - إنشاء / تعديل / حذف عائلة
      - ⭐ أرقام السجل مشتقة تلقائيًا من أعضاء العائلة
      - ربط الأشخاص بالعائلات (M:N)
      - عرض أفراد عائلة معينة
      - عرض عائلات شخص معين
      - ⭐ عرض أعضاء عائلة حسب رقم سجل معيّن
      - ⭐ إحصاء عدد الأعضاء لكل رقم سجل
      - اكتشاف الروابط بين العائلات عبر الزواج
      - إحصاءات العائلات
  ----------------------------------------------------------
  ملاحظات مهمة:
      * كل الأعضاء بدور "member" — لا توجد أدوار خاصة.
      * عند حذف عائلة، لا يُحذف الأشخاص، فقط تُحذف روابطهم.
      * عند حذف شخص، تُحذف روابطه مع العائلات تلقائيًا (CASCADE).
      * ⭐ رقم السجل يُشتق من أعضاء العائلة (قد يكون لها عدة أرقام).
  ----------------------------------------------------------
  🆕 (2025-XX) الحذف الشامل (النسخة النهائية):
      * delete() : يحذف العائلة من كل الجداول المرتبطة أولاً
        (person_family, family_relations, family_contacts,
         family_notes, family_events, family_tags, ...)
        ثم من جدول families.
      * يتجاهل بصمت الجداول والأعمدة غير الموجودة
        (لا رسائل مزعجة في الـ log).
      * يمنع FOREIGN KEY constraint errors.
  ----------------------------------------------------------
  يعتمد على:
      - database/db_manager.py
      - services/person_service.py
      - services/relationship_service.py
============================================================
"""

from typing import Optional
from database.db_manager import db
from services.person_service import person_service
from services.relationship_service import relationship_service


class FamilyService:
    """
    كل عمليات إدارة العائلات.
    يُستخدم عبر الكائن الجاهز في نهاية الملف: family_service
    """

    # الأدوار المسموح بها (للتوافق فقط — الدور الفعلي دائمًا "member")
    ALLOWED_ROLES = {
        "head",
        "member",
        "spouse",
        "child",
        "parent",
        "grandparent",
        "other",
    }

    # ========================================================
    # 1) الإنشاء والتعديل
    # ========================================================
    def create(self, name: str, description: str = "",
               origin_region: str = "",
               registration_number: str = None) -> int:
        """
        إنشاء عائلة جديدة.
        - name إلزامي وفريد.
        - registration_number اختياري (لا يُفرض تفرده — الرقم الحقيقي
          مشتق من الأعضاء).
        - يعيد id العائلة الجديدة.
        """
        if not name or not name.strip():
            raise ValueError("اسم العائلة مطلوب")

        name = name.strip()
        reg = (registration_number or "").strip() or None

        if self.exists_by_name(name):
            raise ValueError(f"توجد عائلة بنفس الاسم: {name}")

        return db.execute(
            """INSERT INTO families
               (name, description, origin_region, registration_number)
               VALUES (?, ?, ?, ?)""",
            (name, description or None, origin_region or None, reg),
        )

    def update(self, family_id: int, data: dict) -> bool:
        """
        تحديث بيانات عائلة.
        الحقول المسموح بها:
            name, description, origin_region, registration_number
        """
        if not self.exists(family_id):
            raise ValueError(f"لا توجد عائلة بالمعرف {family_id}")

        allowed = {"name", "description", "origin_region",
                   "registration_number"}
        clean = {k: v for k, v in data.items() if k in allowed}
        if not clean:
            return False

        # التحقق من الاسم
        if "name" in clean:
            new_name = (clean["name"] or "").strip()
            if not new_name:
                raise ValueError("اسم العائلة لا يمكن أن يكون فارغًا")
            existing = db.fetch_one(
                "SELECT id FROM families WHERE name=? AND id<>?",
                (new_name, family_id),
            )
            if existing:
                raise ValueError(f"توجد عائلة أخرى بنفس الاسم: {new_name}")
            clean["name"] = new_name

        # ⭐ رقم السجل: نسمح بأي نص، بدون فرض تفرد
        if "registration_number" in clean:
            clean["registration_number"] = (
                clean["registration_number"] or ""
            ).strip() or None

        sets = ", ".join(f"{col}=?" for col in clean.keys())
        values = tuple(clean.values()) + (family_id,)
        db.execute(f"UPDATE families SET {sets} WHERE id=?", values)
        return True

    # ========================================================
    # 2) الحذف الشامل (النسخة النهائية — صامتة تجاه الجداول الناقصة)
    # ========================================================
    def delete(self, family_id: int) -> bool:
        """
        حذف عائلة نهائياً.

        ⚠️ لا يحذف الأشخاص — فقط يفصلهم (person_family + family_id).

        مميزات النسخة النهائية:
        - يتجاهل بصمت الجداول والأعمدة غير الموجودة
          (لا رسائل مزعجة في الـ log)
        - يمنع FOREIGN KEY constraint errors
        - يحذف العائلة أخيراً
        """
        if not family_id:
            return False
        if not self.exists(family_id):
            return False

        def _silent_execute(sql, params, desc=""):
            """
            ينفّذ SQL ويتجاهل بصمت أخطاء
            'no such table' و'no such column'.
            يعيد True إن نجح، False إن فشل/تخطى.
            """
            try:
                db.execute(sql, params)
                return True
            except Exception as e:
                msg = str(e).lower()
                if ("no such table" in msg
                        or "no such column" in msg
                        or "unknown column" in msg):
                    return False  # متوقع — نتجاهل بصمت
                # خطأ غير متوقع — نطبع فقط
                print(f"[family_service.delete] {desc}: {e}")
                return False

        # --------------------------------------------
        # (1) فصل الأعضاء من العائلة (إن وُجد family_id)
        # --------------------------------------------
        _silent_execute(
            "UPDATE persons SET family_id=NULL WHERE family_id=?",
            (family_id,), "فصل الأعضاء (family_id)"
        )

        # --------------------------------------------
        # (2) روابط الأعضاء (الجدول الأساسي — موجود دائماً)
        # --------------------------------------------
        _silent_execute(
            "DELETE FROM person_family WHERE family_id=?",
            (family_id,), "روابط الأعضاء"
        )

        # --------------------------------------------
        # (3) الروابط بين العائلات
        # --------------------------------------------
        _silent_execute(
            "DELETE FROM family_relations "
            "WHERE family1_id=? OR family2_id=?",
            (family_id, family_id), "علاقات العائلات"
        )

        # --------------------------------------------
        # (4) جهات الاتصال
        # --------------------------------------------
        _silent_execute(
            "DELETE FROM family_contacts WHERE family_id=?",
            (family_id,), "جهات الاتصال"
        )

        # --------------------------------------------
        # (5) ملاحظات العائلة
        # --------------------------------------------
        _silent_execute(
            "DELETE FROM family_notes WHERE family_id=?",
            (family_id,), "ملاحظات العائلة"
        )

        # --------------------------------------------
        # (6) أحداث العائلة
        # --------------------------------------------
        _silent_execute(
            "DELETE FROM family_events WHERE family_id=?",
            (family_id,), "أحداث العائلة"
        )

        # --------------------------------------------
        # (7) وسوم/تصنيفات العائلة
        # --------------------------------------------
        _silent_execute(
            "DELETE FROM family_tags WHERE family_id=?",
            (family_id,), "وسوم العائلة"
        )

        # --------------------------------------------
        # (8) أرقام سجل مخصصة (إن وُجد جدول)
        # --------------------------------------------
        _silent_execute(
            "DELETE FROM family_registration_numbers WHERE family_id=?",
            (family_id,), "أرقام سجل العائلة"
        )

        # --------------------------------------------
        # (9) أخيراً — حذف العائلة نفسها
        # --------------------------------------------
        try:
            db.execute(
                "DELETE FROM families WHERE id=?", (family_id,)
            )
        except Exception as e:
            print(f"[family_service.delete] حذف العائلة: {e}")
            raise

        return True

    # ========================================================
    # 3) القراءة الأساسية
    # ========================================================
    def get(self, family_id: int) -> Optional[dict]:
        """يعيد بيانات عائلة واحدة أو None."""
        return db.fetch_one(
            "SELECT * FROM families WHERE id=?", (family_id,)
        )

    def get_by_name(self, name: str) -> Optional[dict]:
        """البحث عن عائلة باسمها الكامل."""
        return db.fetch_one(
            "SELECT * FROM families WHERE name=?", (name.strip(),)
        )

    def get_by_registration_number(self, reg: str) -> Optional[dict]:
        """
        ⭐ البحث عن عائلة برقم سجل أي من أعضائها.
        (الرقم الآن مشتق من الأعضاء، وليس من جدول families)
        """
        if not reg:
            return None
        reg = reg.strip()
        return db.fetch_one(
            """SELECT f.* FROM families f
               WHERE f.registration_number = ?
                  OR EXISTS (
                      SELECT 1 FROM person_family pf
                      JOIN persons p ON p.id = pf.person_id
                      WHERE pf.family_id = f.id
                        AND p.registration_number = ?
                  )
               LIMIT 1""",
            (reg, reg),
        )

    def list_all(self) -> list:
        """كل العائلات مرتبة بالاسم."""
        return db.fetch_all("SELECT * FROM families ORDER BY name")

    def exists(self, family_id: int) -> bool:
        """هل توجد عائلة بهذا المعرف؟"""
        return db.fetch_value(
            "SELECT 1 FROM families WHERE id=?", (family_id,)
        ) is not None

    def exists_by_name(self, name: str) -> bool:
        """هل توجد عائلة بهذا الاسم؟"""
        return db.fetch_value(
            "SELECT 1 FROM families WHERE name=?", (name.strip(),)
        ) is not None

    def exists_by_registration_number(self, reg: str) -> bool:
        """
        ⭐ هل يوجد عضو في أي عائلة له رقم السجل هذا؟
        (بحث عبر الأعضاء + عبر جدول families للتوافق)
        """
        if not reg:
            return False
        reg = reg.strip()
        row = db.fetch_one(
            """SELECT 1 FROM persons
               WHERE registration_number = ?
               LIMIT 1""",
            (reg,),
        )
        if row:
            return True
        row = db.fetch_one(
            "SELECT 1 FROM families WHERE registration_number = ? LIMIT 1",
            (reg,),
        )
        return row is not None

    def count(self) -> int:
        """عدد العائلات الإجمالي."""
        return db.count("families")

    # ========================================================
    # ⭐ أرقام السجل الفعلية للعائلة (مشتقة من أعضاء العائلة)
    # ========================================================
    def get_registration_numbers(self, family_id: int) -> list:
        """
        يعيد قائمة كل أرقام سجل أعضاء العائلة (من جدول persons).
        العائلة الواحدة قد يكون لها عدة أرقام سجل.
        """
        try:
            rows = db.fetch_all(
                """SELECT DISTINCT p.registration_number AS rn
                   FROM person_family pf
                   JOIN persons p ON p.id = pf.person_id
                   WHERE pf.family_id = ?
                     AND p.registration_number IS NOT NULL
                     AND p.registration_number <> ''
                   ORDER BY p.registration_number""",
                (family_id,),
            )
            return [r["rn"] for r in rows]
        except Exception as e:
            print(f"[family_service] get_registration_numbers: {e}")
            return []

    def get_registration_numbers_text(self, family_id: int,
                                      max_show: int = 3) -> str:
        """
        نص مختصر لعرضه في الجدول:
          - لا يوجد: "—"
          - أقل من max_show: يعرضها كلها
          - أكثر: يعرض الأولى + (+N)
        """
        nums = self.get_registration_numbers(family_id)
        return self._format_numbers(nums, max_show=max_show)

    def get_all_registration_numbers(self) -> dict:
        """
        يعيد قاموس {family_id: [أرقام]} لكل العائلات دفعة واحدة.
        (أسرع من استدعاء الدالة لكل عائلة على حدة)
        """
        try:
            rows = db.fetch_all(
                """SELECT pf.family_id AS fid,
                          p.registration_number AS rn
                   FROM person_family pf
                   JOIN persons p ON p.id = pf.person_id
                   WHERE p.registration_number IS NOT NULL
                     AND p.registration_number <> ''
                   ORDER BY pf.family_id, p.registration_number"""
            )
            result = {}
            for r in rows:
                fid = r["fid"]
                result.setdefault(fid, [])
                if r["rn"] not in result[fid]:
                    result[fid].append(r["rn"])
            return result
        except Exception as e:
            print(f"[family_service] get_all_registration_numbers: {e}")
            return {}

    @staticmethod
    def _format_numbers(nums: list, max_show: int = 3) -> str:
        """تنسيق نصي مختصر لقائمة أرقام."""
        if not nums:
            return "—"
        if len(nums) <= max_show:
            return "، ".join(nums)
        return "، ".join(nums[:max_show]) + f"  (+{len(nums) - max_show})"

    def has_any_registration(self, family_id: int) -> bool:
        """هل لعائلة ما رقم سجل واحد على الأقل من أعضائها؟"""
        return len(self.get_registration_numbers(family_id)) > 0

    # ========================================================
    # ⭐⭐ دوال عرض الأعضاء حسب رقم السجل
    # ========================================================
    def get_members_by_reg(self, family_id: int,
                           reg_number: str) -> list:
        """
        يعيد قائمة أعضاء عائلة معيّنين لهم رقم السجل هذا.

        - إذا كان reg_number فارغًا/None أو "—":
          يعيد الأعضاء بدون رقم سجل.
        - إذا كان reg_number معطى:
          يعيد الأعضاء الذين يساوي رقم سجلهم هذه القيمة.

        مرتّبون أبجديًا حسب الاسم الكامل.
        """
        try:
            if reg_number in (None, "", "—"):
                rows = db.fetch_all(
                    """SELECT p.* FROM person_family pf
                       JOIN persons p ON p.id = pf.person_id
                       WHERE pf.family_id = ?
                         AND (p.registration_number IS NULL
                              OR p.registration_number = '')
                       ORDER BY p.full_name""",
                    (family_id,),
                )
            else:
                rows = db.fetch_all(
                    """SELECT p.* FROM person_family pf
                       JOIN persons p ON p.id = pf.person_id
                       WHERE pf.family_id = ?
                         AND p.registration_number = ?
                       ORDER BY p.full_name""",
                    (family_id, str(reg_number).strip()),
                )
            return rows
        except Exception as e:
            print(f"[family_service] get_members_by_reg: {e}")
            return []

    def get_counts_by_reg(self, family_id: int) -> dict:
        """
        يعيد قاموس {رقم_السجل: عدد_الأعضاء} لعائلة معيّنة.
        الأعضاء بدون رقم سجل يوضعون تحت المفتاح "—".
        """
        try:
            rows = db.fetch_all(
                """SELECT
                       COALESCE(NULLIF(p.registration_number, ''), '—') AS rn,
                       COUNT(*) AS c
                   FROM person_family pf
                   JOIN persons p ON p.id = pf.person_id
                   WHERE pf.family_id = ?
                   GROUP BY rn""",
                (family_id,),
            )
            return {r["rn"]: r["c"] for r in rows}
        except Exception as e:
            print(f"[family_service] get_counts_by_reg: {e}")
            return {}

    # ========================================================
    # 4) البحث
    # ========================================================
    def search(self, term: str = "", origin_region: str = "",
               limit: int = 100) -> list:
        """
        بحث في العائلات بالاسم أو الوصف أو المنطقة،
        أو بأرقام سجل أعضائها.
        """
        clauses, params = [], []

        if term:
            like = f"%{term}%"
            clauses.append(
                "(f.name LIKE ? OR f.description LIKE ? "
                "OR f.origin_region LIKE ? "
                "OR EXISTS ("
                "   SELECT 1 FROM person_family pf "
                "   JOIN persons p ON p.id = pf.person_id "
                "   WHERE pf.family_id = f.id "
                "     AND p.registration_number LIKE ?"
                "))"
            )
            params.extend([like, like, like, like])

        if origin_region:
            clauses.append("f.origin_region LIKE ?")
            params.append(f"%{origin_region}%")

        sql = "SELECT f.* FROM families f"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY f.name LIMIT ?"
        params.append(limit)

        return db.fetch_all(sql, tuple(params))

    # ========================================================
    # 5) ربط الأشخاص بالعائلات (كل الأعضاء بدور "member")
    # ========================================================
    def add_member(self, family_id: int, person_id: int,
                   role: str = "member") -> None:
        """
        إضافة شخص لعائلة.
        - الدور دائمًا "member" — لا توجد أدوار خاصة.
        - إذا كان الشخص موجودًا مسبقًا، يُحدَّث دوره إلى "member".
        """
        if not self.exists(family_id):
            raise ValueError(f"لا توجد عائلة بالمعرف {family_id}")
        if not person_service.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")

        db.execute(
            """INSERT OR REPLACE INTO person_family
               (person_id, family_id, role)
               VALUES (?, ?, ?)""",
            (person_id, family_id, "member"),
        )

    def remove_member(self, family_id: int, person_id: int) -> bool:
        """إزالة شخص من عائلة (دون حذفه من النظام)."""
        db.execute(
            """DELETE FROM person_family
               WHERE family_id=? AND person_id=?""",
            (family_id, person_id),
        )
        return True

    def set_member_role(self, family_id: int, person_id: int,
                        role: str) -> bool:
        """
        (مُبقاة للتوافق) — يفرض الدور "member" بغض النظر عن القيمة.
        """
        existing = db.fetch_one(
            """SELECT 1 FROM person_family
               WHERE family_id=? AND person_id=?""",
            (family_id, person_id),
        )
        if not existing:
            raise ValueError("الشخص ليس عضوًا في هذه العائلة")

        db.execute(
            """UPDATE person_family SET role='member'
               WHERE family_id=? AND person_id=?""",
            (family_id, person_id),
        )
        return True

    # ========================================================
    # 6) عرض الأعضاء
    # ========================================================
    def get_members(self, family_id: int,
                    role: Optional[str] = None) -> list:
        """
        كل أعضاء عائلة، أو أعضاء بدور معين.
        كل عنصر يحوي كل حقول الشخص + role.
        """
        sql = """
            SELECT p.*, pf.role, pf.joined_at
            FROM person_family pf
            JOIN persons p ON p.id = pf.person_id
            WHERE pf.family_id = ?
        """
        params = [family_id]

        if role:
            sql += " AND pf.role = ?"
            params.append(role)

        sql += " ORDER BY p.full_name"
        return db.fetch_all(sql, tuple(params))

    def count_members(self, family_id: int) -> int:
        """عدد أعضاء عائلة معينة."""
        return db.fetch_value(
            "SELECT COUNT(*) FROM person_family WHERE family_id=?",
            (family_id,),
        ) or 0

    def families_of(self, person_id: int) -> list:
        """كل العائلات التي ينتمي إليها شخص."""
        return db.fetch_all(
            """SELECT f.*, pf.role, pf.joined_at
               FROM person_family pf
               JOIN families f ON f.id = pf.family_id
               WHERE pf.person_id = ?
               ORDER BY f.name""",
            (person_id,),
        )

    def get_head(self, family_id: int) -> Optional[dict]:
        """
        (مُبقاة للتوافق) — يعيد أول عضو في العائلة.
        لا يوجد مفهوم «رب العائلة» بعد الآن.
        """
        return db.fetch_one(
            """SELECT p.* FROM person_family pf
               JOIN persons p ON p.id = pf.person_id
               WHERE pf.family_id=?
               ORDER BY pf.joined_at, p.id
               LIMIT 1""",
            (family_id,),
        )

    # ========================================================
    # 7) العلاقات بين العائلات
    # ========================================================
    def get_related_families(self, family_id: int) -> list:
        """
        العائلات المرتبطة بعائلة معينة عبر الزواج.
        """
        result = {}
        members = self.get_members(family_id)
        member_ids = {m["id"] for m in members}

        for member in members:
            for spouse in relationship_service.get_spouses(member["id"]):
                if spouse["id"] in member_ids:
                    continue

                spouse_families = self.families_of(spouse["id"])
                for fam in spouse_families:
                    if fam["id"] == family_id:
                        continue
                    if fam["id"] not in result:
                        result[fam["id"]] = {
                            "family": fam,
                            "linked_via": [],
                        }
                    result[fam["id"]]["linked_via"].append({
                        "member": member["full_name"],
                        "spouse": spouse["full_name"],
                    })

        return list(result.values())

    def get_all_relatives(self, family_id: int,
                          include_in_laws: bool = True) -> list:
        """
        كل الأقارب المرتبطين بأعضاء عائلة
        (بما فيهم أزواج/زوجات وأقاربهم).
        """
        seen = set()
        out = []

        members = self.get_members(family_id)
        for member in members:
            seen.add(member["id"])
            out.append(member)

        # إضافة الأزواج
        for member in list(members):
            for spouse in relationship_service.get_spouses(member["id"]):
                if spouse["id"] not in seen:
                    seen.add(spouse["id"])
                    out.append(spouse)

        # إضافة الأقارب بالمصاهرة
        if include_in_laws:
            for member in list(members):
                in_laws = relationship_service.get_in_laws(member["id"])
                for key in in_laws:
                    for person in in_laws[key]:
                        if person["id"] not in seen:
                            seen.add(person["id"])
                            out.append(person)

        return out

    # ========================================================
    # 8) الإحصاءات
    # ========================================================
    def statistics(self) -> dict:
        """إحصاءات عامة عن العائلات."""
        stats = {
            "total_families": self.count(),
        }

        # ⭐ عدد العائلات التي لها رقم سجل واحد على الأقل من أعضائها
        stats["families_with_registration"] = db.fetch_value(
            """SELECT COUNT(DISTINCT pf.family_id)
               FROM person_family pf
               JOIN persons p ON p.id = pf.person_id
               WHERE p.registration_number IS NOT NULL
                 AND p.registration_number <> ''"""
        ) or 0

        # عدد العائلات بدون رقم سجل
        stats["families_without_registration"] = (
            stats["total_families"] - stats["families_with_registration"]
        )

        # أعلى 10 عائلات حسب عدد الأعضاء
        rows = db.fetch_all(
            """SELECT f.name AS name, COUNT(pf.person_id) AS c
               FROM families f
               LEFT JOIN person_family pf ON pf.family_id = f.id
               GROUP BY f.id
               ORDER BY c DESC
               LIMIT 10"""
        )
        stats["top_families_by_size"] = {r["name"]: r["c"] for r in rows}

        # متوسط حجم العائلة
        avg = db.fetch_value(
            """SELECT AVG(cnt) FROM (
                 SELECT COUNT(*) AS cnt FROM person_family
                 GROUP BY family_id
               )"""
        )
        stats["average_family_size"] = round(avg or 0, 2)

        # أشخاص بلا عائلة
        stats["persons_without_family"] = db.fetch_value(
            """SELECT COUNT(*) FROM persons p
               WHERE NOT EXISTS (
                   SELECT 1 FROM person_family pf WHERE pf.person_id = p.id
               )"""
        ) or 0

        # عائلات بلا أعضاء
        stats["empty_families"] = db.fetch_value(
            """SELECT COUNT(*) FROM families f
               WHERE NOT EXISTS (
                   SELECT 1 FROM person_family pf WHERE pf.family_id = f.id
               )"""
        ) or 0

        return stats

    # ========================================================
    # 9) أدوات مساعدة
    # ========================================================
    def build_family_profile(self, family_id: int) -> dict:
        """ملف كامل لعائلة: بياناتها + أعضاؤها + عائلات مرتبطة."""
        family = self.get(family_id)
        if not family:
            return {}

        members = self.get_members(family_id)
        related = self.get_related_families(family_id)
        reg_nums = self.get_registration_numbers(family_id)
        counts_by_reg = self.get_counts_by_reg(family_id)

        return {
            "family": family,
            "members": members,
            "members_count": len(members),
            "registration_numbers": reg_nums,
            "counts_by_reg": counts_by_reg,
            "related_families": related,
            "related_families_count": len(related),
        }

    def auto_assign_basic_family(self, person_id: int) -> Optional[int]:
        """
        ربط تلقائي مبسّط:
        - إذا كان للشخص أب، نضع الشخص في عائلة أبيه.
        - إذا لم تكن العائلة موجودة، تُنشأ تلقائيًا.
        - كل الأعضاء بدور "member".
        """
        person = person_service.get(person_id)
        if not person:
            return None

        father = relationship_service.get_father(person_id)
        if not father:
            return None

        # هل للأب عائلة؟
        father_families = self.families_of(father["id"])
        if father_families:
            fam_id = father_families[0]["id"]
            self.add_member(fam_id, person_id)
            return fam_id

        # إنشاء عائلة جديدة باسم عائلة الأب
        fam_name = f"عائلة {father['full_name'].split()[0]}"
        if self.exists_by_name(fam_name):
            fam_id = self.get_by_name(fam_name)["id"]
        else:
            fam_id = self.create(fam_name, description="عائلة منشأة تلقائيًا")

        self.add_member(fam_id, father["id"])
        self.add_member(fam_id, person_id)
        return fam_id


# ============================================================
# 10) كائن واحد جاهز للاستخدام
# ============================================================
family_service = FamilyService()