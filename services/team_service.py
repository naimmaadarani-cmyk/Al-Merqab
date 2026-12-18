"""
============================================================
  team_service.py  —  خدمة الفريق العامل والهيكل التنظيمي
  ----------------------------------------------------------
  توفّر هذه الخدمة كل عمليات إدارة:
    * الهياكل التنظيمية (organizational_structures)
    * المناصب الديناميكية (positions)
    * التعيينات (team_assignments)

  المبادئ:
    * Singleton: `team_service = TeamService()`
    * كل الحقول تأتي من قائمة بيضاء (لمنع SQL Injection).
    * منع الحلقات الإدارية إلزامي (A ← B ← A).
    * UNIQUE constraint يمنع تكرار التعيين.
    * CASCADE يحذف التبعيات عند حذف هيكل/منصب/شخص.
    * reports_to_id → SET NULL عند حذف المسؤول.

  الأنماط المتّبعة:
    * db.execute / db.fetch_all / db.fetch_one / db.fetch_value
    * إرجاع dict دائمًا (بفضل row_factory في db_manager).
============================================================
"""

from database.db_manager import db


# ============================================================
# قوائم بيضاء للحقول المسموح بتحديثها (منع SQL Injection)
# ============================================================
STRUCTURE_UPDATABLE_FIELDS = {
    "name", "description", "is_active",
}

POSITION_UPDATABLE_FIELDS = {
    "title", "level", "sort_order", "color", "icon", "is_active",
}

ASSIGNMENT_UPDATABLE_FIELDS = {
    "position_id", "reports_to_id", "start_date",
    "end_date", "is_active", "notes",
}


class TeamService:
    """خدمة إدارة الفريق العامل والهياكل التنظيمية."""

    # ════════════════════════════════════════════════════════
    # 1) الهياكل التنظيمية — CRUD
    # ════════════════════════════════════════════════════════
    def create_structure(self, name: str, description: str = None) -> int:
        """
        ينشئ هيكلًا تنظيميًا جديدًا.
        يُرجع id الهيكل الجديد، أو None عند الفشل.
        """
        if not name or not name.strip():
            raise ValueError("اسم الهيكل مطلوب.")

        try:
            return db.execute(
                "INSERT INTO organizational_structures (name, description) "
                "VALUES (?, ?)",
                (name.strip(), description),
            )
        except Exception as e:
            print(f"[TeamService] فشل إنشاء الهيكل: {e}")
            return None

    def update_structure(self, structure_id: int, data: dict) -> bool:
        """
        يحدّث حقول هيكل موجود (من قائمة بيضاء فقط).
        """
        fields = {k: v for k, v in data.items()
                  if k in STRUCTURE_UPDATABLE_FIELDS}
        if not fields:
            return False

        try:
            set_clause = ", ".join(f"{k} = ?" for k in fields)
            params = tuple(fields.values()) + (structure_id,)
            db.execute(
                f"UPDATE organizational_structures SET {set_clause} WHERE id = ?",
                params,
            )
            return True
        except Exception as e:
            print(f"[TeamService] فشل تحديث الهيكل: {e}")
            return False

    def delete_structure(self, structure_id: int) -> bool:
        """
        يحذف هيكلًا وكل ما يتبعه (مناصب + تعيينات) عبر CASCADE.
        """
        try:
            db.execute(
                "DELETE FROM organizational_structures WHERE id = ?",
                (structure_id,),
            )
            return True
        except Exception as e:
            print(f"[TeamService] فشل حذف الهيكل: {e}")
            return False

    def list_structures(self, only_active: bool = False) -> list:
        """
        يعرض قائمة الهياكل، مع إمكانية تصفية النشطة فقط.
        """
        query = "SELECT * FROM organizational_structures"
        if only_active:
            query += " WHERE is_active = 1"
        query += " ORDER BY name"
        try:
            return db.fetch_all(query)
        except Exception as e:
            print(f"[TeamService] فشل قراءة الهياكل: {e}")
            return []

    def get_structure(self, structure_id: int):
        """يعيد بيانات هيكل واحد أو None."""
        return db.fetch_one(
            "SELECT * FROM organizational_structures WHERE id = ?",
            (structure_id,),
        )

    # ════════════════════════════════════════════════════════
    # 2) المناصب — CRUD
    # ════════════════════════════════════════════════════════
    def create_position(
        self,
        structure_id: int,
        title: str,
        level: int,
        sort_order: int = 0,
        color: str = None,
        icon: str = None,
    ) -> int:
        """
        ينشئ منصبًا جديدًا داخل هيكل معين.
        level: 1 = قمة الهرم، يزيد نزولًا.
        """
        if not title or not title.strip():
            raise ValueError("اسم المنصب مطلوب.")
        if level is None or int(level) < 1:
            raise ValueError("المستوى يجب أن يكون رقمًا موجبًا (1 = القمة).")

        try:
            return db.execute(
                "INSERT INTO positions "
                "(structure_id, title, level, sort_order, color, icon) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (structure_id, title.strip(), int(level),
                 int(sort_order or 0), color, icon),
            )
        except Exception as e:
            print(f"[TeamService] فشل إنشاء المنصب: {e}")
            return None

    def update_position(self, position_id: int, data: dict) -> bool:
        """يحدّث حقول منصب موجود (من قائمة بيضاء فقط)."""
        fields = {k: v for k, v in data.items()
                  if k in POSITION_UPDATABLE_FIELDS}
        if not fields:
            return False

        try:
            set_clause = ", ".join(f"{k} = ?" for k in fields)
            params = tuple(fields.values()) + (position_id,)
            db.execute(
                f"UPDATE positions SET {set_clause} WHERE id = ?",
                params,
            )
            return True
        except Exception as e:
            print(f"[TeamService] فشل تحديث المنصب: {e}")
            return False

    def delete_position(self, position_id: int) -> bool:
        """
        يحذف منصبًا وكل تعييناته (CASCADE).
        """
        try:
            db.execute("DELETE FROM positions WHERE id = ?", (position_id,))
            return True
        except Exception as e:
            print(f"[TeamService] فشل حذف المنصب: {e}")
            return False

    def list_positions(self, structure_id: int,
                       only_active: bool = False) -> list:
        """
        يعرض مناصب هيكل معين مرتبة حسب المستوى ثم الترتيب.
        """
        query = "SELECT * FROM positions WHERE structure_id = ?"
        params = [structure_id]
        if only_active:
            query += " AND is_active = 1"
        query += " ORDER BY level ASC, sort_order ASC, title ASC"
        try:
            return db.fetch_all(query, tuple(params))
        except Exception as e:
            print(f"[TeamService] فشل قراءة المناصب: {e}")
            return []

    def reorder_positions(
        self, structure_id: int, position_ids_ordered: list
    ) -> bool:
        """
        يعيد ترتيب مناصب نفس المستوى حسب قائمة المعرفات المعطاة.
        """
        if not position_ids_ordered:
            return True
        try:
            with db.connect() as conn:
                for idx, pid in enumerate(position_ids_ordered):
                    conn.execute(
                        "UPDATE positions SET sort_order = ? "
                        "WHERE id = ? AND structure_id = ?",
                        (idx, pid, structure_id),
                    )
            return True
        except Exception as e:
            print(f"[TeamService] فشل إعادة ترتيب المناصب: {e}")
            return False

    # ════════════════════════════════════════════════════════
    # 3) التعيينات — CRUD
    # ════════════════════════════════════════════════════════
    def assign(
        self,
        structure_id: int,
        person_id: int,
        position_id: int,
        reports_to_id: int = None,
        start_date: str = None,
        end_date: str = None,
        notes: str = None,
    ) -> int:
        """
        يعيّن شخصًا في منصب داخل هيكل.
        - يتحقق من انتماء المنصب للهيكل.
        - يمنع أن يكون المسؤول المباشر هو التعيين نفسه.
        - يمنع الحلقات الإدارية.
        يُرجع id التعيين، أو None عند الفشل.
        """
        # 1) التحقق من انتماء المنصب للهيكل
        pos = db.fetch_one(
            "SELECT id, structure_id FROM positions WHERE id = ?",
            (position_id,),
        )
        if not pos:
            print("[TeamService] المنصب غير موجود.")
            return None
        if int(pos["structure_id"]) != int(structure_id):
            print("[TeamService] المنصب لا ينتمي إلى هذا الهيكل.")
            return None

        # 2) التحقق من وجود reports_to_id في نفس الهيكل
        if reports_to_id is not None:
            manager = db.fetch_one(
                "SELECT id, structure_id FROM team_assignments WHERE id = ?",
                (reports_to_id,),
            )
            if not manager:
                print("[TeamService] المسؤول المباشر غير موجود.")
                return None
            if int(manager["structure_id"]) != int(structure_id):
                print("[TeamService] المسؤول المباشر من هيكل آخر.")
                return None

        try:
            # 3) الإدراج (UNIQUE constraint سيمنع التكرار)
            new_id = db.execute(
                "INSERT INTO team_assignments "
                "(structure_id, person_id, position_id, reports_to_id, "
                " start_date, end_date, notes) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (structure_id, person_id, position_id, reports_to_id,
                 start_date, end_date, notes),
            )

            # 4) التحقق من عدم وجود حلقة (نادر لكن ممكن مع تسلسل خاطئ)
            if reports_to_id is not None and self.would_create_cycle(
                new_id, reports_to_id
            ):
                # تراجع يدوي
                db.execute(
                    "DELETE FROM team_assignments WHERE id = ?", (new_id,)
                )
                print("[TeamService] تم رفض التعيين: حلقة إدارية.")
                return None

            return new_id
        except Exception as e:
            print(f"[TeamService] فشل التعيين: {e}")
            return None

    def unassign(self, assignment_id: int) -> bool:
        """
        يحذف تعيينًا. الأبناء يصبحون بلا مدير (SET NULL) عبر المخطط.
        """
        try:
            db.execute(
                "DELETE FROM team_assignments WHERE id = ?",
                (assignment_id,),
            )
            return True
        except Exception as e:
            print(f"[TeamService] فشل إلغاء التعيين: {e}")
            return False

    def update_assignment(self, assignment_id: int, data: dict) -> bool:
        """
        يحدّث حقول تعيين موجود (من قائمة بيضاء فقط).
        يتحقق من عدم إنشاء حلقة إذا تم تغيير reports_to_id.
        """
        fields = {k: v for k, v in data.items()
                  if k in ASSIGNMENT_UPDATABLE_FIELDS}
        if not fields:
            return False

        # فحص الحلقة عند تغيير المسؤول المباشر
        if "reports_to_id" in fields:
            new_manager = fields["reports_to_id"]
            if new_manager == assignment_id:
                print("[TeamService] لا يمكن أن يكون التعيين مسؤولاً عن نفسه.")
                return False
            if new_manager is not None and self.would_create_cycle(
                assignment_id, new_manager
            ):
                print("[TeamService] تغيير مرفوض: سيُحدث حلقة إدارية.")
                return False

        try:
            set_clause = ", ".join(f"{k} = ?" for k in fields)
            params = tuple(fields.values()) + (assignment_id,)
            db.execute(
                f"UPDATE team_assignments SET {set_clause} WHERE id = ?",
                params,
            )
            return True
        except Exception as e:
            print(f"[TeamService] فشل تحديث التعيين: {e}")
            return False

    def list_assignments(self, structure_id: int,
                         only_active: bool = False) -> list:
        """
        يعرض كل تعيينات هيكل معين، مع بيانات الشخص والمنصب والمسؤول.
        """
        query = """
            SELECT
                ta.*,
                p.full_name        AS person_name,
                p.phone            AS person_phone,
                pos.title          AS position_title,
                pos.level          AS position_level,
                pos.color          AS position_color,
                pos.icon           AS position_icon,
                mgr.person_id      AS manager_person_id,
                mp.full_name       AS manager_name,
                mpos.title         AS manager_position_title
            FROM team_assignments ta
            JOIN persons p        ON p.id = ta.person_id
            JOIN positions pos    ON pos.id = ta.position_id
            LEFT JOIN team_assignments mgr ON mgr.id = ta.reports_to_id
            LEFT JOIN persons mp  ON mp.id = mgr.person_id
            LEFT JOIN positions mpos ON mpos.id = mgr.position_id
            WHERE ta.structure_id = ?
        """
        params = [structure_id]
        if only_active:
            query += " AND ta.is_active = 1"
        query += " ORDER BY pos.level ASC, pos.sort_order ASC, p.full_name ASC"

        try:
            return db.fetch_all(query, tuple(params))
        except Exception as e:
            print(f"[TeamService] فشل قراءة التعيينات: {e}")
            return []

    def get_assignment(self, assignment_id: int):
        """يعيد بيانات تعيين واحد أو None."""
        return db.fetch_one(
            "SELECT * FROM team_assignments WHERE id = ?",
            (assignment_id,),
        )

    # ════════════════════════════════════════════════════════
    # 4) استعلامات هرمية
    # ════════════════════════════════════════════════════════
    def get_tree(self, structure_id: int) -> list:
        """
        يبني شجرة هرمية (nested list) من التعيينات النشطة.

        البنية:
            [
              { ...assignment..., "children": [ {...}, ... ] },
              ...
            ]
        """
        rows = self.list_assignments(structure_id, only_active=True)
        if not rows:
            return []

        # فهرسة حسب id
        by_id = {}
        for r in rows:
            r["children"] = []
            by_id[r["id"]] = r

        # ربط الأبناء بالآباء
        roots = []
        for r in rows:
            parent = r.get("reports_to_id")
            if parent and parent in by_id:
                by_id[parent]["children"].append(r)
            else:
                roots.append(r)

        # ترتيب الأبناء داخل كل عقدة (المستوى ثم الترتيب)
        def sort_children(node):
            node["children"].sort(
                key=lambda x: (
                    x.get("position_level") or 999,
                    x.get("person_name") or "",
                )
            )
            for ch in node["children"]:
                sort_children(ch)

        for root in roots:
            sort_children(root)

        return roots

    def get_children(self, assignment_id: int) -> list:
        """يعيد التعيينات المباشرة التي تتبع تعيينًا معينًا."""
        return db.fetch_all(
            "SELECT * FROM team_assignments "
            "WHERE reports_to_id = ? AND is_active = 1 "
            "ORDER BY position_id",
            (assignment_id,),
        )

    def get_manager(self, assignment_id: int):
        """يعيد التعيين الأب (المسؤول المباشر) أو None."""
        row = db.fetch_one(
            "SELECT reports_to_id FROM team_assignments WHERE id = ?",
            (assignment_id,),
        )
        if not row or not row["reports_to_id"]:
            return None
        return self.get_assignment(row["reports_to_id"])

    def get_person_positions(self, person_id: int) -> list:
        """
        يعيد كل مناصب شخص معيّن في كل الهياكل (للنافذة الشخصية).
        """
        query = """
            SELECT
                ta.id              AS assignment_id,
                ta.structure_id    AS structure_id,
                ta.position_id     AS position_id,
                ta.reports_to_id   AS reports_to_id,
                ta.start_date      AS start_date,
                ta.end_date        AS end_date,
                ta.is_active       AS is_active,
                os.name            AS structure_name,
                pos.title          AS position_title,
                pos.level          AS position_level,
                pos.color          AS position_color,
                pos.icon           AS position_icon,
                mp.full_name       AS manager_name
            FROM team_assignments ta
            JOIN organizational_structures os ON os.id = ta.structure_id
            JOIN positions pos                ON pos.id = ta.position_id
            LEFT JOIN team_assignments mgr    ON mgr.id = ta.reports_to_id
            LEFT JOIN persons mp              ON mp.id = mgr.person_id
            WHERE ta.person_id = ?
            ORDER BY os.name ASC, pos.level ASC
        """
        try:
            return db.fetch_all(query, (person_id,))
        except Exception as e:
            print(f"[TeamService] فشل قراءة مناصب الشخص: {e}")
            return []

    # ════════════════════════════════════════════════════════
    # 5) أدوات
    # ════════════════════════════════════════════════════════
    def would_create_cycle(
        self, assignment_id: int, new_manager_id: int
    ) -> bool:
        """
        يتحقق إن كان تعيين `assignment_id` سيصبح تابعًا (بشكل مباشر
        أو غير مباشر) لـ `new_manager_id`، مما يُنشئ حلقة.

        الخوارزمية: نصعد من `new_manager_id` عبر reports_to_id،
        فإذا وصلنا إلى `assignment_id` → هناك حلقة.

        التعقيد: O(depth) ≤ O(N).
        """
        if assignment_id is None or new_manager_id is None:
            return False
        if assignment_id == new_manager_id:
            return True

        current = new_manager_id
        visited = set()
        while current is not None:
            if current in visited:
                # حلقة موجودة مسبقًا (بيانات فاسدة)
                return True
            visited.add(current)

            row = db.fetch_one(
                "SELECT reports_to_id FROM team_assignments WHERE id = ?",
                (current,),
            )
            if not row:
                return False
            nxt = row["reports_to_id"]
            if nxt == assignment_id:
                return True
            current = nxt

        return False

    def deactivate_assignment(
        self, assignment_id: int, end_date: str = None
    ) -> bool:
        """
        يُنهي تعيينًا (is_active = 0) مع تسجيل تاريخ الانتهاء.
        """
        try:
            db.execute(
                "UPDATE team_assignments "
                "SET is_active = 0, end_date = COALESCE(?, end_date, "
                "                                       date('now')) "
                "WHERE id = ?",
                (end_date, assignment_id),
            )
            return True
        except Exception as e:
            print(f"[TeamService] فشل إنهاء التعيين: {e}")
            return False

    def statistics(self, structure_id: int = None) -> dict:
        """
        إحصائيات عامة (أو لهيكل معين):
          - structures_count
          - positions_count
          - assignments_count
          - active_assignments
          - people_count (أشخاص فريدون)
        """
        try:
            if structure_id is None:
                return {
                    "structures_count": db.fetch_value(
                        "SELECT COUNT(*) FROM organizational_structures"
                    ) or 0,
                    "positions_count": db.fetch_value(
                        "SELECT COUNT(*) FROM positions"
                    ) or 0,
                    "assignments_count": db.fetch_value(
                        "SELECT COUNT(*) FROM team_assignments"
                    ) or 0,
                    "active_assignments": db.fetch_value(
                        "SELECT COUNT(*) FROM team_assignments "
                        "WHERE is_active = 1"
                    ) or 0,
                    "people_count": db.fetch_value(
                        "SELECT COUNT(DISTINCT person_id) "
                        "FROM team_assignments"
                    ) or 0,
                }
            else:
                return {
                    "structure_id": structure_id,
                    "positions_count": db.fetch_value(
                        "SELECT COUNT(*) FROM positions WHERE structure_id = ?",
                        (structure_id,),
                    ) or 0,
                    "assignments_count": db.fetch_value(
                        "SELECT COUNT(*) FROM team_assignments "
                        "WHERE structure_id = ?",
                        (structure_id,),
                    ) or 0,
                    "active_assignments": db.fetch_value(
                        "SELECT COUNT(*) FROM team_assignments "
                        "WHERE structure_id = ? AND is_active = 1",
                        (structure_id,),
                    ) or 0,
                    "people_count": db.fetch_value(
                        "SELECT COUNT(DISTINCT person_id) "
                        "FROM team_assignments WHERE structure_id = ?",
                        (structure_id,),
                    ) or 0,
                }
        except Exception as e:
            print(f"[TeamService] فشل قراءة الإحصائيات: {e}")
            return {}


# ============================================================
# Singleton
# ============================================================
team_service = TeamService()