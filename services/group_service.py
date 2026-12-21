# -*- coding: utf-8 -*-
"""
============================================================
  group_service.py
  ----------------------------------------------------------
  إدارة المجموعات (للدعوة الجماعية والتعيين الجماعي).
  ----------------------------------------------------------
  قاعدة جديدة:
      ⚠️  كل شخص يمكن أن ينتمي إلى مجموعة واحدة فقط.
      أي محاولة لإضافته لمجموعة أخرى ترفع استثناءً.
============================================================
"""

from typing import Optional
from database.db_manager import db
from services.person_service import person_service


class GroupService:

    # ========================================================
    # 1) الإنشاء
    # ========================================================
    def create(self, name: str, description: str = None,
               responsible_person_id: int = None) -> int:
        name = (name or "").strip()
        if not name:
            raise ValueError("اسم المجموعة مطلوب")
        if self.exists_by_name(name):
            raise ValueError(f"توجد مجموعة بنفس الاسم: {name}")
        if responsible_person_id and not person_service.exists(responsible_person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {responsible_person_id}")

        return db.execute(
            """INSERT INTO groups (name, description, responsible_person_id)
               VALUES (?, ?, ?)""",
            (name, description or None, responsible_person_id),
        )

    # ========================================================
    # 2) التعديل
    # ========================================================
    def update(self, group_id: int, data: dict) -> bool:
        if not self.exists(group_id):
            raise ValueError(f"لا توجد مجموعة بالمعرف {group_id}")

        allowed = {"name", "description", "responsible_person_id"}
        clean = {k: v for k, v in data.items() if k in allowed}
        if not clean:
            return False

        if "name" in clean:
            new_name = (clean["name"] or "").strip()
            if not new_name:
                raise ValueError("اسم المجموعة لا يمكن أن يكون فارغًا")
            existing = db.fetch_one(
                "SELECT id FROM groups WHERE name=? AND id<>?",
                (new_name, group_id),
            )
            if existing:
                raise ValueError(f"توجد مجموعة أخرى بنفس الاسم: {new_name}")
            clean["name"] = new_name

        sets = ", ".join(f"{c}=?" for c in clean.keys())
        db.execute(
            f"UPDATE groups SET {sets} WHERE id=?",
            tuple(clean.values()) + (group_id,),
        )
        return True

    # ========================================================
    # 3) الحذف
    # ========================================================
    def delete(self, group_id: int) -> bool:
        if not self.exists(group_id):
            return False
        db.execute("DELETE FROM groups WHERE id=?", (group_id,))
        return True

    # ========================================================
    # 4) القراءة
    # ========================================================
    def get(self, group_id: int) -> Optional[dict]:
        return db.fetch_one(
            """SELECT g.*, p.full_name AS responsible_name
               FROM groups g
               LEFT JOIN persons p ON p.id = g.responsible_person_id
               WHERE g.id=?""",
            (group_id,),
        )

    def get_by_name(self, name: str) -> Optional[dict]:
        return db.fetch_one(
            "SELECT * FROM groups WHERE name=?", (name.strip(),)
        )

    def list_all(self) -> list:
        return db.fetch_all(
            """SELECT g.*, p.full_name AS responsible_name,
                      (SELECT COUNT(*) FROM group_members
                       WHERE group_id=g.id) AS members_count
               FROM groups g
               LEFT JOIN persons p ON p.id = g.responsible_person_id
               ORDER BY g.name"""
        )

    def exists(self, group_id: int) -> bool:
        return db.fetch_value(
            "SELECT 1 FROM groups WHERE id=?", (group_id,)
        ) is not None

    def exists_by_name(self, name: str) -> bool:
        return db.fetch_value(
            "SELECT 1 FROM groups WHERE name=?", (name.strip(),)
        ) is not None

    def count(self) -> int:
        return db.count("groups")

    # ========================================================
    # 5) الأعضاء (مع قاعدة: مجموعة واحدة لكل شخص)
    # ========================================================
    def add_member(self, group_id: int, person_id: int) -> None:
        """
        إضافة شخص إلى مجموعة.
        ⚠️  يرفع استثناءً إذا كان الشخص في مجموعة أخرى.
        """
        if not self.exists(group_id):
            raise ValueError(f"لا توجد مجموعة بالمعرف {group_id}")
        if not person_service.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")

        # هل هو موجود في نفس المجموعة؟ لا مشكلة (idempotent)
        already_in_this = db.fetch_value(
            """SELECT 1 FROM group_members
               WHERE group_id=? AND person_id=?""",
            (group_id, person_id),
        )
        if already_in_this:
            return

        # ⚠️ هل هو موجود في مجموعة أخرى؟
        other = db.fetch_one(
            """SELECT g.id, g.name FROM group_members gm
               JOIN groups g ON g.id = gm.group_id
               WHERE gm.person_id=? AND gm.group_id<>?
               LIMIT 1""",
            (person_id, group_id),
        )
        if other:
            person = person_service.get(person_id)
            pname = person["full_name"] if person else f"#{person_id}"
            raise ValueError(
                f"⚠️  «{pname}» موجود بالفعل في مجموعة «{other['name']}».\n"
                f"عليك إزالته من تلك المجموعة أولًا."
            )

        db.execute(
            """INSERT OR IGNORE INTO group_members (group_id, person_id)
               VALUES (?, ?)""",
            (group_id, person_id),
        )

    def add_members(self, group_id: int, person_ids: list) -> tuple:
        """
        إضافة دفعة أشخاص. يعيد (نجح, فشل).
        """
        ok, fail = 0, 0
        for pid in person_ids:
            try:
                self.add_member(group_id, pid)
                ok += 1
            except Exception:
                fail += 1
        return ok, fail

    def remove_member(self, group_id: int, person_id: int) -> None:
        db.execute(
            "DELETE FROM group_members WHERE group_id=? AND person_id=?",
            (group_id, person_id),
        )

    def get_members(self, group_id: int) -> list:
        return db.fetch_all(
            """SELECT p.* FROM group_members gm
               JOIN persons p ON p.id = gm.person_id
               WHERE gm.group_id=?
               ORDER BY p.full_name""",
            (group_id,),
        )

    def get_member_ids(self, group_id: int) -> list:
        rows = db.fetch_all(
            "SELECT person_id FROM group_members WHERE group_id=?",
            (group_id,),
        )
        return [r["person_id"] for r in rows]

    def count_members(self, group_id: int) -> int:
        return db.fetch_value(
            "SELECT COUNT(*) FROM group_members WHERE group_id=?",
            (group_id,),
        ) or 0

    def groups_of(self, person_id: int) -> list:
        return db.fetch_all(
            """SELECT g.* FROM group_members gm
               JOIN groups g ON g.id = gm.group_id
               WHERE gm.person_id=?
               ORDER BY g.name""",
            (person_id,),
        )

    def group_of(self, person_id: int) -> Optional[dict]:
        """يعيد المجموعة التي ينتمي إليها الشخص (أو None)."""
        return db.fetch_one(
            """SELECT g.* FROM group_members gm
               JOIN groups g ON g.id = gm.group_id
               WHERE gm.person_id=?
               LIMIT 1""",
            (person_id,),
        )

    # ========================================================
    # 6) أدوات مساعدة للفلترة
    # ========================================================
    def all_member_ids(self) -> set:
        """كل معرفات الأشخاص المنتمين إلى أي مجموعة."""
        rows = db.fetch_all("SELECT DISTINCT person_id FROM group_members")
        return {r["person_id"] for r in rows}

    def persons_not_in_any_group(self) -> list:
        """كل الأشخاص الذين لا ينتمون إلى أي مجموعة."""
        member_ids = self.all_member_ids()
        if not member_ids:
            return person_service.list_all_with_team_marker()
        all_persons = person_service.list_all_with_team_marker()
        return [p for p in all_persons if p["id"] not in member_ids]

    # ========================================================
    # 7) البحث
    # ========================================================
    def search(self, term: str = "", limit: int = 100) -> list:
        if not term:
            return self.list_all()
        like = f"%{term}%"
        return db.fetch_all(
            """SELECT g.*, p.full_name AS responsible_name,
                      (SELECT COUNT(*) FROM group_members
                       WHERE group_id=g.id) AS members_count
               FROM groups g
               LEFT JOIN persons p ON p.id = g.responsible_person_id
               WHERE g.name LIKE ? OR g.description LIKE ?
               ORDER BY g.name
               LIMIT ?""",
            (like, like, limit),
        )

    # ========================================================
    # 8) الإحصاءات
    # ========================================================
    def statistics(self) -> dict:
        stats = {"total_groups": self.count()}

        stats["total_memberships"] = db.fetch_value(
            "SELECT COUNT(*) FROM group_members"
        ) or 0

        stats["persons_without_group"] = db.fetch_value(
            """SELECT COUNT(*) FROM persons p
               WHERE NOT EXISTS (
                   SELECT 1 FROM group_members gm WHERE gm.person_id = p.id
               )"""
        ) or 0

        rows = db.fetch_all(
            """SELECT g.name AS name, COUNT(gm.person_id) AS c
               FROM groups g
               LEFT JOIN group_members gm ON gm.group_id = g.id
               GROUP BY g.id
               ORDER BY c DESC
               LIMIT 10"""
        )
        stats["top_groups_by_size"] = {r["name"]: r["c"] for r in rows}

        avg = db.fetch_value(
            """SELECT AVG(cnt) FROM (
                 SELECT COUNT(*) AS cnt FROM group_members
                 GROUP BY group_id
               )"""
        )
        stats["average_group_size"] = round(avg or 0, 2)

        return stats


# ============================================================
#  كائن جاهز للاستخدام
# ============================================================
group_service = GroupService()