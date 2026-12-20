# -*- coding: utf-8 -*-
"""
============================================================
  relationship_service.py
  ----------------------------------------------------------
  - get_siblings يحسب الإخوة تلقائيًا (Union-Find).
  - add_parent يحدّث father_id/mother_id.
  - get_parents/children/spouses/grandparents/...
  - classify (وصف العلاقة).
  - get_family_tree.
  - 🆕 دوال التقارير المتقدمة (المرحلة 2):
        * get_persons_without_relations
        * get_persons_with_father_only
        * get_persons_with_mother_only
        * get_persons_without_siblings
        * get_couples_without_children
        * get_persons_with_missing_parents
============================================================
"""

from typing import Optional, Dict, List
from database.db_manager import db
from services.person_service import person_service


class RelationshipService:

    def __init__(self):
        self._sibling_map: Optional[Dict[int, List[int]]] = None

    # ========================================================
    #  خريطة الإخوة (Union-Find)
    # ========================================================
    def _invalidate_sibling_cache(self):
        self._sibling_map = None

    def _build_sibling_map(self) -> Dict[int, List[int]]:
        all_persons = db.fetch_all("SELECT id, father_id, mother_id FROM persons")
        if not all_persons:
            return {}

        parent = {p["id"]: p["id"] for p in all_persons}

        def find(x):
            root = x
            while parent[root] != root:
                root = parent[root]
            while parent[x] != root:
                parent[x], x = root, parent[x]
            return root

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        # الأب المشترك
        by_father = {}
        for p in all_persons:
            fid = p["father_id"]
            if fid:
                if fid in by_father:
                    union(p["id"], by_father[fid])
                else:
                    by_father[fid] = p["id"]

        # الأم المشتركة
        by_mother = {}
        for p in all_persons:
            mid = p["mother_id"]
            if mid:
                if mid in by_mother:
                    union(p["id"], by_mother[mid])
                else:
                    by_mother[mid] = p["id"]

        # علاقات sibling المباشرة
        direct = db.fetch_all(
            "SELECT person_id, related_id FROM relationships WHERE rel_type='sibling'"
        )
        for r in direct:
            if r["person_id"] in parent and r["related_id"] in parent:
                union(r["person_id"], r["related_id"])

        groups: Dict[int, List[int]] = {}
        for p in all_persons:
            root = find(p["id"])
            groups.setdefault(root, []).append(p["id"])

        result: Dict[int, List[int]] = {}
        for root, members in groups.items():
            if len(members) <= 1:
                result[members[0]] = []
                continue
            for pid in members:
                result[pid] = [m for m in members if m != pid]

        return result

    def _get_sibling_map(self) -> Dict[int, List[int]]:
        if self._sibling_map is None:
            try:
                self._sibling_map = self._build_sibling_map()
            except Exception as e:
                import traceback
                traceback.print_exc()
                print(f"[relationship_service] فشل بناء خريطة الأخوة: {e}")
                self._sibling_map = {}
        return self._sibling_map

    # ========================================================
    #  الإخوة
    # ========================================================
    def get_siblings(self, pid: int) -> list:
        try:
            sibling_map = self._get_sibling_map()
            sib_ids = sibling_map.get(pid, [])
            if not sib_ids:
                return []
            placeholders = ",".join(["?"] * len(sib_ids))
            return db.fetch_all(
                f"""SELECT * FROM persons
                    WHERE id IN ({placeholders})
                    ORDER BY COALESCE(birth_date, '9999')""",
                tuple(sib_ids),
            )
        except Exception as e:
            print(f"[relationship_service] get_siblings error: {e}")
            return []

    def get_brothers(self, pid: int) -> list:
        return [s for s in self.get_siblings(pid) if s.get("gender") == "male"]

    def get_sisters(self, pid: int) -> list:
        return [s for s in self.get_siblings(pid) if s.get("gender") == "female"]

    # ========================================================
    #  إضافة علاقات مباشرة
    # ========================================================
    def add_parent(self, parent_id: int, child_id: int,
                   confirm: bool = True) -> int:
        self._validate_ids(parent_id, child_id)
        if parent_id == child_id:
            raise ValueError("لا يمكن أن يكون الشخص والد نفسه")
        if self._would_create_cycle(parent_id, child_id):
            raise ValueError("هذه العلاقة تُنشئ دورة في شجرة العائلة")

        parent = person_service.get(parent_id)
        if not parent:
            raise ValueError(f"لا يوجد شخص بالمعرف {parent_id}")

        rel_id = self._add_relation(parent_id, child_id, "parent", confirm)

        if parent.get("gender") == "male":
            db.execute("UPDATE persons SET father_id=? WHERE id=?",
                       (parent_id, child_id))
        elif parent.get("gender") == "female":
            db.execute("UPDATE persons SET mother_id=? WHERE id=?",
                       (parent_id, child_id))
        else:
            db.execute("UPDATE persons SET father_id=? WHERE id=?",
                       (parent_id, child_id))

        self._invalidate_sibling_cache()
        return rel_id

    def add_spouse(self, a_id: int, b_id: int, confirm: bool = True) -> None:
        self._validate_ids(a_id, b_id)
        if a_id == b_id:
            raise ValueError("لا يمكن أن يكون الشخص زوج نفسه")
        self._add_relation(a_id, b_id, "spouse", confirm)
        self._add_relation(b_id, a_id, "spouse", confirm)
        # الزواج يحدّث الحالة الزوجية للطرفين معًا
        db.execute("UPDATE persons SET marital_status='married' WHERE id IN (?,?)",
                   (a_id, b_id))

    def add_sibling(self, a_id: int, b_id: int, confirm: bool = True) -> None:
        self._validate_ids(a_id, b_id)
        if a_id == b_id:
            raise ValueError("لا يمكن أن يكون الشخص أخ نفسه")
        self._add_relation(a_id, b_id, "sibling", confirm)
        self._add_relation(b_id, a_id, "sibling", confirm)
        self._invalidate_sibling_cache()

    def remove_relation(self, person_id: int, related_id: int,
                        rel_type: str) -> bool:
        if rel_type not in ("parent", "spouse", "sibling"):
            raise ValueError("نوع العلاقة غير مدعوم")

        db.execute(
            """DELETE FROM relationships
               WHERE person_id=? AND related_id=? AND rel_type=?""",
            (person_id, related_id, rel_type),
        )

        if rel_type in ("spouse", "sibling"):
            db.execute(
                """DELETE FROM relationships
                   WHERE person_id=? AND related_id=? AND rel_type=?""",
                (related_id, person_id, rel_type),
            )
        elif rel_type == "parent":
            db.execute(
                """UPDATE persons
                   SET father_id = CASE WHEN father_id=? THEN NULL ELSE father_id END,
                       mother_id = CASE WHEN mother_id=? THEN NULL ELSE mother_id END
                   WHERE id=?""",
                (person_id, person_id, related_id),
            )

        self._invalidate_sibling_cache()
        return True

    def _add_relation(self, pid: int, rid: int,
                      rtype: str, confirm: bool) -> int:
        existing = db.fetch_one(
            """SELECT id FROM relationships
               WHERE person_id=? AND related_id=? AND rel_type=?""",
            (pid, rid, rtype),
        )
        if existing:
            return existing["id"]

        return db.execute(
            """INSERT INTO relationships
               (person_id, related_id, rel_type, confirmed)
               VALUES (?, ?, ?, ?)""",
            (pid, rid, rtype, 1 if confirm else 0),
        )

    # ========================================================
    #  قراءة
    # ========================================================
    def get_parents(self, pid: int) -> list:
        return db.fetch_all(
            """SELECT p.*, r.confirmed
               FROM relationships r
               JOIN persons p ON p.id = r.person_id
               WHERE r.related_id=? AND r.rel_type='parent'
               ORDER BY p.gender DESC""",
            (pid,),
        )

    def get_father(self, pid: int):
        return db.fetch_one(
            """SELECT p.* FROM relationships r
               JOIN persons p ON p.id = r.person_id
               WHERE r.related_id=? AND r.rel_type='parent'
                 AND p.gender='male'""",
            (pid,),
        )

    def get_mother(self, pid: int):
        return db.fetch_one(
            """SELECT p.* FROM relationships r
               JOIN persons p ON p.id = r.person_id
               WHERE r.related_id=? AND r.rel_type='parent'
                 AND p.gender='female'""",
            (pid,),
        )

    def get_children(self, pid: int) -> list:
        return db.fetch_all(
            """SELECT p.* FROM relationships r
               JOIN persons p ON p.id = r.related_id
               WHERE r.person_id=? AND r.rel_type='parent'
               ORDER BY p.birth_date""",
            (pid,),
        )

    def get_sons(self, pid: int) -> list:
        return [c for c in self.get_children(pid) if c.get("gender") == "male"]

    def get_daughters(self, pid: int) -> list:
        return [c for c in self.get_children(pid) if c.get("gender") == "female"]

    def get_spouses(self, pid: int) -> list:
        return db.fetch_all(
            """SELECT p.* FROM relationships r
               JOIN persons p ON p.id = r.related_id
               WHERE r.person_id=? AND r.rel_type='spouse'""",
            (pid,),
        )

    # ========================================================
    #  علاقات مستنتجة
    # ========================================================
    def get_grandparents(self, pid: int) -> list:
        out, seen = [], set()
        for parent in self.get_parents(pid):
            for gp in self.get_parents(parent["id"]):
                if gp["id"] not in seen:
                    seen.add(gp["id"]); out.append(gp)
        return out

    def get_grandchildren(self, pid: int) -> list:
        out, seen = [], set()
        for child in self.get_children(pid):
            for gc in self.get_children(child["id"]):
                if gc["id"] not in seen:
                    seen.add(gc["id"]); out.append(gc)
        return out

    def get_uncles_aunts(self, pid: int) -> list:
        out, seen = [], set()
        for parent in self.get_parents(pid):
            for sib in self.get_siblings(parent["id"]):
                if sib["id"] not in seen:
                    seen.add(sib["id"]); out.append(sib)
        return out

    def get_paternal_uncles(self, pid: int) -> list:
        father = self.get_father(pid)
        return self.get_siblings(father["id"]) if father else []

    def get_maternal_uncles(self, pid: int) -> list:
        mother = self.get_mother(pid)
        return self.get_siblings(mother["id"]) if mother else []

    def get_cousins(self, pid: int) -> list:
        out, seen = [], set()
        for uncle in self.get_uncles_aunts(pid):
            for cousin in self.get_children(uncle["id"]):
                if cousin["id"] not in seen:
                    seen.add(cousin["id"]); out.append(cousin)
        return out

    def get_nephews_nieces(self, pid: int) -> list:
        out, seen = [], set()
        for sib in self.get_siblings(pid):
            for child in self.get_children(sib["id"]):
                if child["id"] not in seen:
                    seen.add(child["id"]); out.append(child)
        return out

    def get_in_laws(self, pid: int) -> dict:
        result = {
            "fathers_in_law": [], "mothers_in_law": [],
            "brothers_in_law": [], "sisters_in_law": [],
            "sons_in_law": [], "daughters_in_law": [],
        }
        for spouse in self.get_spouses(pid):
            for parent in self.get_parents(spouse["id"]):
                if parent.get("gender") == "male":
                    result["fathers_in_law"].append(parent)
                else:
                    result["mothers_in_law"].append(parent)
            for sib in self.get_siblings(spouse["id"]):
                if sib.get("gender") == "male":
                    result["brothers_in_law"].append(sib)
                else:
                    result["sisters_in_law"].append(sib)
        for child in self.get_children(pid):
            for sp in self.get_spouses(child["id"]):
                if sp.get("gender") == "male":
                    result["sons_in_law"].append(sp)
                else:
                    result["daughters_in_law"].append(sp)
        return result

    # ========================================================
    #  التصنيف
    # ========================================================
    def classify(self, a_id: int, b_id: int) -> str:
        if a_id == b_id: return "نفس الشخص"
        if self._is_parent(a_id, b_id): return "ابن/ابنة"
        if self._is_parent(b_id, a_id): return "أب/أم"
        if self._is_spouse(a_id, b_id): return "زوج/زوجة"
        if b_id in {s["id"] for s in self.get_siblings(a_id)}:
            return "أخ/أخت"
        if b_id in {g["id"] for g in self.get_grandparents(a_id)}:
            return "جد/جدة"
        if a_id in {g["id"] for g in self.get_grandparents(b_id)}:
            return "حفيد/حفيدة"
        if b_id in {u["id"] for u in self.get_uncles_aunts(a_id)}:
            return "عم/عمة/خال/خالة"
        if a_id in {u["id"] for u in self.get_uncles_aunts(b_id)}:
            return "ابن/ابنة أخ أو أخت"
        if b_id in {c["id"] for c in self.get_cousins(a_id)}:
            return "ابن/ابنة عم أو خال"

        in_laws = self.get_in_laws(a_id)
        all_in_laws = (
            in_laws["fathers_in_law"] + in_laws["mothers_in_law"]
            + in_laws["brothers_in_law"] + in_laws["sisters_in_law"]
        )
        if b_id in {x["id"] for x in all_in_laws}:
            return "قريب بالمصاهرة"
        return "قرابة بعيدة أو غير محددة"

    def _is_parent(self, parent_id: int, child_id: int) -> bool:
        return db.fetch_value(
            """SELECT 1 FROM relationships
               WHERE person_id=? AND related_id=? AND rel_type='parent'""",
            (parent_id, child_id),
        ) is not None

    def _is_spouse(self, a_id: int, b_id: int) -> bool:
        return db.fetch_value(
            """SELECT 1 FROM relationships
               WHERE person_id=? AND related_id=? AND rel_type='spouse'""",
            (a_id, b_id),
        ) is not None

    # ========================================================
    #  شجرة العائلة
    # ========================================================
    def get_family_tree(self, pid: int, max_depth: int = 3) -> dict:
        person = person_service.get(pid)
        if not person:
            return {}
        return {
            "person": person,
            "parents": self._tree_up(pid, max_depth),
            "children": self._tree_down(pid, max_depth),
            "spouses": self.get_spouses(pid),
            "siblings": self.get_siblings(pid),
            "grandparents": self.get_grandparents(pid),
            "grandchildren": self.get_grandchildren(pid),
            "uncles_aunts": self.get_uncles_aunts(pid),
            "cousins": self.get_cousins(pid),
            "nephews_nieces": self.get_nephews_nieces(pid),
            "in_laws": self.get_in_laws(pid),
        }

    def _tree_up(self, pid: int, depth: int) -> list:
        if depth <= 0: return []
        out = []
        for parent in self.get_parents(pid):
            out.append({"person": parent,
                        "parents": self._tree_up(parent["id"], depth - 1)})
        return out

    def _tree_down(self, pid: int, depth: int) -> list:
        if depth <= 0: return []
        out = []
        for child in self.get_children(pid):
            out.append({"person": child,
                        "children": self._tree_down(child["id"], depth - 1)})
        return out

    # ========================================================
    #  اقتراح المدعوين
    # ========================================================
    def suggest_invitees(self, pid: int, event_type: Optional[str] = None) -> list:
        candidates, seen = [], set()

        def add(person, relation, priority="normal"):
            if person["id"] in seen or person["id"] == pid:
                return
            seen.add(person["id"])
            if event_type == "family" and relation in (
                "parent", "child", "sibling", "spouse"):
                priority = "high"
            elif event_type == "youth":
                age = person_service.age_of(person["id"])
                if age is not None and 15 <= age <= 35:
                    priority = "high"
            elif event_type == "educational" and person.get("education_status") in (
                "student", "graduate"):
                priority = "high"
            candidates.append({"person": person, "relation": relation,
                               "priority": priority})

        for s in self.get_spouses(pid): add(s, "spouse", "high")
        for p in self.get_parents(pid): add(p, "parent", "high")
        for c in self.get_children(pid): add(c, "child", "high")
        for s in self.get_siblings(pid): add(s, "sibling", "important")
        for u in self.get_uncles_aunts(pid): add(u, "uncle_aunt")
        for c in self.get_cousins(pid): add(c, "cousin")
        for n in self.get_nephews_nieces(pid): add(n, "nephew_niece")
        for g in self.get_grandparents(pid): add(g, "grandparent")
        for g in self.get_grandchildren(pid): add(g, "grandchild")

        order = {"high": 0, "important": 1, "normal": 2}
        candidates.sort(key=lambda x: order.get(x["priority"], 3))
        return candidates

    # ========================================================
    #  أدوات
    # ========================================================
    @staticmethod
    def _validate_ids(*ids):
        for i in ids:
            if not isinstance(i, int) or i <= 0:
                raise ValueError(f"معرف غير صالح: {i}")

    def _would_create_cycle(self, parent_id: int, child_id: int) -> bool:
        visited, stack = set(), [parent_id]
        while stack:
            current = stack.pop()
            if current in visited: continue
            visited.add(current)
            for p in self.get_parents(current):
                if p["id"] == child_id: return True
                stack.append(p["id"])
        return False

    def statistics(self) -> dict:
        return {
            "total_parent_relations": db.fetch_value(
                "SELECT COUNT(*) FROM relationships WHERE rel_type='parent'"
            ) or 0,
            "total_spouse_relations": db.fetch_value(
                "SELECT COUNT(*) FROM relationships WHERE rel_type='spouse'"
            ) or 0,
            "total_sibling_relations": db.fetch_value(
                "SELECT COUNT(*) FROM relationships WHERE rel_type='sibling'"
            ) or 0,
            "persons_with_children": db.fetch_value(
                "SELECT COUNT(DISTINCT person_id) FROM relationships WHERE rel_type='parent'"
            ) or 0,
            "persons_with_spouse": db.fetch_value(
                "SELECT COUNT(DISTINCT person_id) FROM relationships WHERE rel_type='spouse'"
            ) or 0,
            "unconfirmed_relations": db.fetch_value(
                "SELECT COUNT(*) FROM relationships WHERE confirmed=0"
            ) or 0,
        }

    def get_unconfirmed(self) -> list:
        return db.fetch_all(
            """SELECT r.*, pa.full_name AS person_name,
                      pb.full_name AS related_name
               FROM relationships r
               JOIN persons pa ON pa.id = r.person_id
               JOIN persons pb ON pb.id = r.related_id
               WHERE r.confirmed = 0"""
        )

    def confirm_relation(self, rel_id: int):
        db.execute("UPDATE relationships SET confirmed=1 WHERE id=?", (rel_id,))

    # ========================================================
    #  🆕 دوال التقارير المتقدمة (المرحلة 2)
    # ========================================================

    # ---------- 1) أشخاص بلا أي علاقة مسجّلة ----------
    def get_persons_without_relations(self) -> list:
        """
        الأشخاص الذين لا يوجد لهم أي علاقة في جدول relationships
        (لا والد، لا ابن، لا زوج، لا أخ).
        """
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   WHERE p.id NOT IN (
                       SELECT person_id FROM relationships
                       UNION
                       SELECT related_id FROM relationships
                   )
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[relationship_service] get_persons_without_relations error: {e}")
            return []

    # ---------- 2) أشخاص لهم أب فقط ----------
    def get_persons_with_father_only(self) -> list:
        """
        الأشخاص الذين لهم أب مسجّل (father_id) بلا أم (mother_id).
        """
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   WHERE (p.father_id IS NOT NULL AND p.father_id <> 0)
                     AND (p.mother_id IS NULL OR p.mother_id = 0)
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[relationship_service] get_persons_with_father_only error: {e}")
            return []

    # ---------- 3) أشخاص لهم أم فقط ----------
    def get_persons_with_mother_only(self) -> list:
        """
        الأشخاص الذين لهم أم مسجّلة (mother_id) بلا أب (father_id).
        """
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   WHERE (p.mother_id IS NOT NULL AND p.mother_id <> 0)
                     AND (p.father_id IS NULL OR p.father_id = 0)
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[relationship_service] get_persons_with_mother_only error: {e}")
            return []

    # ---------- 4) أشخاص بلا إخوة ----------
    def get_persons_without_siblings(self) -> list:
        """
        الأشخاص الذين ليس لهم أي إخوة (وفق خريطة Union-Find).
        يُبنى الاعتماد على خريطة الإخوة مرة واحدة (أداء O(N)).
        """
        try:
            sib_map = self._get_sibling_map()
            if not sib_map:
                # لا إخوة لأحد
                return person_service.list_all()

            ids_with_siblings = {
                pid for pid, sibs in sib_map.items() if sibs
            }
            if not ids_with_siblings:
                return person_service.list_all()

            placeholders = ",".join(["?"] * len(ids_with_siblings))
            return db.fetch_all(
                f"""SELECT * FROM persons
                    WHERE id NOT IN ({placeholders})
                    ORDER BY full_name""",
                tuple(ids_with_siblings),
            )
        except Exception as e:
            print(f"[relationship_service] get_persons_without_siblings error: {e}")
            return []

    # ---------- 5) أزواج بلا أبناء ----------
    def get_couples_without_children(self) -> list:
        """
        الأزواج الذين ليس لهم أي أبناء مسجّلين.
        نفحص من هم في علاقة spouse، ولا يوجد لهم أي ابن.
        يُعيد list من dict: {person_id, person_name, spouse_id,
                             spouse_name, spouse_phone}
        """
        try:
            # جلب كل علاقات الزواج
            spouse_rows = db.fetch_all(
                """SELECT r.person_id AS a_id, r.related_id AS b_id
                   FROM relationships r
                   WHERE r.rel_type = 'spouse'"""
            )
            if not spouse_rows:
                return []

            # من هم الآباء؟ (من لهم أبناء)
            parent_ids = {
                r["person_id"] for r in db.fetch_all(
                    "SELECT DISTINCT person_id FROM relationships WHERE rel_type='parent'"
                )
            }

            # جلب بيانات الأشخاص مرة واحدة
            persons_map = {
                p["id"]: p for p in db.fetch_all("SELECT * FROM persons")
            }

            couples = []
            seen_pairs = set()

            for row in spouse_rows:
                a, b = row["a_id"], row["b_id"]
                pair = tuple(sorted((a, b)))
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)

                # إذا كان أي من الزوجين أبًا → ليس "بلا أبناء"
                if a in parent_ids or b in parent_ids:
                    continue

                pa = persons_map.get(a)
                pb = persons_map.get(b)
                if not pa or not pb:
                    continue

                couples.append({
                    "person_id": a,
                    "person_name": pa.get("full_name") or "—",
                    "person_phone": pa.get("phone") or "—",
                    "spouse_id": b,
                    "spouse_name": pb.get("full_name") or "—",
                    "spouse_phone": pb.get("phone") or "—",
                })
            return couples
        except Exception as e:
            print(f"[relationship_service] get_couples_without_children error: {e}")
            return []

    # ---------- 6) آباء/أمهات بأسماء مكتوبة بلا ربط فعلي ----------
    def get_persons_with_missing_parents(self) -> list:
        """
        الأشخاص الذين لديهم:
        - father_name مكتوب لكن father_id = NULL
        - أو mother_name مكتوب لكن mother_id = NULL
        """
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   WHERE (
                        (p.father_name IS NOT NULL AND p.father_name <> ''
                         AND (p.father_id IS NULL OR p.father_id = 0))
                     OR (p.mother_name IS NOT NULL AND p.mother_name <> ''
                         AND (p.mother_id IS NULL OR p.mother_id = 0))
                   )
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[relationship_service] get_persons_with_missing_parents error: {e}")
            return []


# ============================================================
relationship_service = RelationshipService()