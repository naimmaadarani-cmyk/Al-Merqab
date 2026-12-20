# -*- coding: utf-8 -*-
"""
============================================================
  link_service.py  (نسخة محسّنة — فصل المعالجة عن الرفع)
  ----------------------------------------------------------
  تحسينات الأداء:
      ⚡ فهرس first_name    → إيجاد المرشحين المحتملين مباشرة
      ⚡ فهرس family_name   → للتحقق السريع
      ⚡ فهرس reg_number    → للتحقق السريع من رقم السجل
      ⚡ cache للأعمار       → تجنّب استعلامات DB المتكررة
      ⚡ defer_sync()       → كتابة محلية 100% أثناء المعالجة
      ⚡ executemany       → حفظ كل النتائج دفعة واحدة

  ⭐ تعديل 1 — مطابقة رقم السجل الجزئية
  ⭐ تعديل 2 — حجم الدفعة (100% من المتبقي)
  ⭐ تعديل 3 — ربط الأخوة والأمهات تلقائيًا
  ⭐⭐ تعديل 4 — فصل المعالجة عن الرفع:
      • process_batch() يستدعي defer_sync() في البداية
      • كل الكتابات تُجمَّع في mark_batch / link_batch
      • حفظ دفعة واحدة (executemany) في النهاية
      • لا يستدعي commit_sync() — يُترك للمستخدم
      • auto_link_relatives() بنفس النمط

  قواعد صارمة:
      للأب: ① first_name ② family_name ③ age_diff≥13 ④ reg_number(بادئة)
      للأم: ① first_name ② age_diff≥13 ③ reg_number(بادئة)
============================================================
"""

from typing import List, Optional, Tuple, Callable
from database.db_manager import db
from services.person_service import person_service
from services.relationship_service import relationship_service


# ════════════════════════════════════════════════════════════
#  ثوابت
# ════════════════════════════════════════════════════════════
MIN_AGE_DIFF = 13
STRONG_AGE_DIFF = 18
DEFAULT_BATCH_PERCENT = 100
MAX_BATCH_SIZE = 5000

# فواصل محتملة داخل رقم السجل
REG_SEPARATORS = ("-", "/", "\\", ".", " ")


class LinkService:

    def __init__(self):
        self._person_cache = {}
        self._first_name_index = {}
        self._family_index = {}
        self._reg_index = {}
        self._reg_prefix_index = {}
        self._age_cache = {}

    # ========================================================
    #  1) التقدم
    # ========================================================
    def is_processed(self, person_id: int) -> bool:
        return db.fetch_value(
            "SELECT 1 FROM link_progress WHERE person_id=?",
            (person_id,),
        ) is not None

    def mark_processed(self, person_id: int,
                       status: str = "done",
                       father_id: int = None,
                       mother_id: int = None,
                       confidence: int = 0):
        db.execute(
            """INSERT OR REPLACE INTO link_progress
               (person_id, status, father_id, mother_id, confidence,
                processed_at)
               VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (person_id, status, father_id, mother_id, confidence),
        )

    # ⭐⭐ جديد: حفظ دفعة كاملة من link_progress
    def mark_processed_bulk(self, items: list):
        """
        items: list of (person_id, status, father_id, mother_id, confidence)
        يحفظ كل السجلات دفعة واحدة عبر executemany (سريع جدًا محليًا).
        """
        if not items:
            return
        db.executemany(
            """INSERT OR REPLACE INTO link_progress
               (person_id, status, father_id, mother_id, confidence,
                processed_at)
               VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            items,
        )

    def reset_progress(self):
        db.execute("DELETE FROM link_progress")

    def get_processed_ids(self) -> set:
        rows = db.fetch_all("SELECT person_id FROM link_progress")
        return {r["person_id"] for r in rows}

    def progress_stats(self) -> dict:
        try:
            total = db.fetch_value(
                """SELECT COUNT(*) FROM persons
                   WHERE (father_name IS NOT NULL AND father_name <> '')
                      OR (mother_name IS NOT NULL AND mother_name <> '')"""
            ) or 0
            done = db.fetch_value("SELECT COUNT(*) FROM link_progress") or 0
            linked = db.fetch_value(
                "SELECT COUNT(*) FROM link_progress WHERE status='linked'"
            ) or 0
            skipped = db.fetch_value(
                "SELECT COUNT(*) FROM link_progress WHERE status='skipped'"
            ) or 0
            return {
                "total": total, "done": done, "linked": linked,
                "skipped": skipped, "remaining": max(0, total - done),
            }
        except Exception as e:
            print(f"[link_service] progress_stats: {e}")
            return {"total": 0, "done": 0, "linked": 0,
                    "skipped": 0, "remaining": 0}

    # ========================================================
    #  ⭐ عدد المتبقين + حجم الدفعة
    # ========================================================
    def get_pending_count(self) -> int:
        """عدد الأشخاص المؤهلين غير المعالَجين."""
        return db.fetch_value(
            """SELECT COUNT(*) FROM persons p
               WHERE p.id NOT IN (SELECT person_id FROM link_progress)
                 AND (
                       (p.father_name IS NOT NULL AND p.father_name <> '')
                    OR (p.mother_name IS NOT NULL AND p.mother_name <> '')
                 )"""
        ) or 0

    def compute_batch_size(self,
                           percent: int = DEFAULT_BATCH_PERCENT,
                           max_size: int = MAX_BATCH_SIZE) -> int:
        """
        حجم الدفعة = percent% من المتبقين الحاليين.
        مع percent=100: يعالج الكل دفعة واحدة.
        """
        total = self.get_pending_count()
        if total == 0:
            return 0
        size = int(total * percent / 100)
        if size < 1:
            size = 1
        size = min(max_size, size)
        size = min(size, total)
        return size

    # ========================================================
    #  ⭐ إبطال نتائج الأطفال عند إضافة/تعديل شخص
    # ========================================================
    def invalidate_children_of(self, person_id: int) -> int:
        """
        عند إضافة/تعديل شخص، نحذف link_progress لكل الأطفال
        الذين قد يكون هذا الشخص والدهم/والدتهم.
        يعيد عدد الصفوف المحذوفة.
        """
        person = person_service.get(person_id)
        if not person:
            return 0

        first = self._clean(person.get("first_name"))
        if not first:
            full = self._clean(person.get("full_name"))
            if full:
                tokens = full.split()
                first = tokens[0] if tokens else ""

        if not first:
            return 0

        deleted = 0

        # ─── الحالة 1: شخص ذكر → قد يكون أبًا ───
        if person.get("gender") == "male":
            rows = db.fetch_all(
                """SELECT lp.person_id FROM link_progress lp
                   JOIN persons c ON c.id = lp.person_id
                   WHERE lp.status = 'skipped'
                     AND c.father_name = ?""",
                (first,),
            )
            for r in rows:
                try:
                    db.execute(
                        "DELETE FROM link_progress WHERE person_id=?",
                        (r["person_id"],),
                    )
                    deleted += 1
                except Exception:
                    pass

        # ─── الحالة 2: شخص أنثى → قد تكون أمًا ───
        if person.get("gender") == "female":
            rows = db.fetch_all(
                """SELECT lp.person_id FROM link_progress lp
                   JOIN persons c ON c.id = lp.person_id
                   WHERE lp.status = 'skipped'
                     AND c.mother_name = ?""",
                (first,),
            )
            for r in rows:
                try:
                    db.execute(
                        "DELETE FROM link_progress WHERE person_id=?",
                        (r["person_id"],),
                    )
                    deleted += 1
                except Exception:
                    pass

        return deleted

    def invalidate_all_skipped(self) -> int:
        """
        يدويًا: احذف كل السجلات التي حالتها 'skipped'
        لإعادة فحصها في الدفعة القادمة.
        """
        count = db.fetch_value(
            "SELECT COUNT(*) FROM link_progress WHERE status='skipped'"
        ) or 0
        db.execute("DELETE FROM link_progress WHERE status='skipped'")
        return count

    # ========================================================
    #  ⚡ بناء الفهارس (المفتاح للأداء)
    # ========================================================
    def build_indexes(self):
        persons = db.fetch_all("SELECT * FROM persons")

        self._person_cache = {p["id"]: p for p in persons}
        self._first_name_index = {}
        self._family_index = {}
        self._reg_index = {}
        self._reg_prefix_index = {}
        self._age_cache = {}

        for p in persons:
            first = self._clean(p.get("first_name"))
            if not first:
                full = self._clean(p.get("full_name"))
                if full:
                    tokens = full.split()
                    if tokens:
                        first = tokens[0]
            if first:
                self._first_name_index.setdefault(first, []).append(p)

            fam = self._clean(p.get("family_name"))
            if fam:
                self._family_index.setdefault(fam, []).append(p)

            reg = self._clean(p.get("registration_number"))
            if reg:
                self._reg_index.setdefault(reg, []).append(p)

                # ⭐ فهرس البادئة
                prefix = self._reg_prefix(reg)
                if prefix:
                    self._reg_prefix_index.setdefault(prefix, []).append(p)

        print(f"[link_service] ✅ فهارس: "
              f"{len(persons)} شخص, "
              f"{len(self._first_name_index)} اسم أول, "
              f"{len(self._family_index)} عائلة, "
              f"{len(self._reg_prefix_index)} بادئة رقم سجل")

    def _get_age(self, person_id: int) -> Optional[int]:
        if person_id not in self._age_cache:
            self._age_cache[person_id] = person_service.age_of(person_id)
        return self._age_cache[person_id]

    # ========================================================
    #  أدوات مساعدة
    # ========================================================
    @staticmethod
    def _clean(s) -> str:
        if not s:
            return ""
        return str(s).strip()

    @staticmethod
    def _reg_prefix(reg: str) -> str:
        """
        يستخرج بادئة رقم السجل = رقم العائلة (الجزء قبل الفاصل).
        """
        reg = LinkService._clean(reg)
        if not reg:
            return ""
        for sep in REG_SEPARATORS:
            if sep in reg:
                prefix = reg.split(sep, 1)[0].strip()
                if prefix:
                    return prefix
        return reg

    def _name_equals(self, person: dict, name: str) -> bool:
        if not person:
            return False
        name = self._clean(name)
        if not name:
            return False
        first = self._clean(person.get("first_name"))
        if first:
            return first == name
        full = self._clean(person.get("full_name"))
        if full:
            tokens = full.split()
            return bool(tokens) and tokens[0] == name
        return False

    # ========================================================
    #  ⭐ مقارنة رقم السجل (مطابقة كاملة أو بادئة)
    # ========================================================
    def _registration_verdict(self, a: dict, b: dict) -> str:
        """
        يقارن رقمي سجل لشخصين.
        """
        ra = self._clean(a.get("registration_number"))
        rb = self._clean(b.get("registration_number"))

        if not ra or not rb:
            return "unknown"

        # مطابقة كاملة
        if ra == rb:
            return "match"

        # مقارنة البادئة (رقم العائلة)
        pa = self._reg_prefix(ra)
        pb = self._reg_prefix(rb)

        if not pa or not pb:
            return "unknown"

        if pa != pb:
            return "mismatch"

        # نفس العائلة، رقم فرد مختلف
        return "same_family"

    def _family_equals(self, a: dict, b: dict) -> bool:
        fa = self._clean(a.get("family_name"))
        fb = self._clean(b.get("family_name"))
        if not fa or not fb:
            return False
        return fa == fb

    # ========================================================
    #  ⚡ مرشحو الأب
    # ========================================================
    def find_father_candidates_fast(self, person: dict) -> List[dict]:
        father_name = self._clean(person.get("father_name"))
        if not father_name:
            return []

        candidates = self._first_name_index.get(father_name, [])
        if not candidates:
            return []

        child_id = person["id"]
        child_age = self._get_age(child_id)
        family_name = self._clean(person.get("family_name"))
        child_reg = self._clean(person.get("registration_number"))

        results = []
        for c in candidates:
            if c["id"] == child_id:
                continue
            if c.get("gender") != "male":
                continue

            reg_verdict = self._registration_verdict(person, c)
            if reg_verdict == "mismatch":
                continue

            if family_name:
                c_family = self._clean(c.get("family_name"))
                if not c_family or c_family != family_name:
                    continue

            c_age = self._get_age(c["id"])
            if child_age is None or c_age is None:
                continue
            age_diff = c_age - child_age
            if age_diff < MIN_AGE_DIFF:
                continue

            score = 40
            reasons = ["اسم الأب = الاسم الأول للمرشح"]

            if family_name:
                reasons.append(f"نفس اسم العائلة ({family_name})")

            if age_diff >= STRONG_AGE_DIFF:
                score += 30
                reasons.append(f"الأب أكبر بـ {age_diff} سنة (ممتاز)")
            else:
                score += 20
                reasons.append(f"الأب أكبر بـ {age_diff} سنة")

            c_reg = self._clean(c.get("registration_number"))
            if reg_verdict == "match":
                score += 35
                reasons.append(f"رقم السجل مطابق تمامًا ({c_reg})")
            elif reg_verdict == "same_family":
                score += 25
                pa = self._reg_prefix(child_reg)
                if child_reg and c_reg and child_reg != c_reg:
                    reasons.append(
                        f"نفس عائلة رقم السجل ({child_reg} ↔ {c_reg})"
                    )
                else:
                    reasons.append(f"نفس عائلة رقم السجل (بادئة {pa})")

            results.append({
                "person": c,
                "score": min(score, 100),
                "reasons": reasons,
                "age_diff": age_diff,
                "reg_verdict": reg_verdict,
                "same_family": (reg_verdict == "same_family"),
            })

        results.sort(key=lambda x: -x["score"])
        return results

    # ========================================================
    #  ⚡ مرشحات الأم
    # ========================================================
    def find_mother_candidates_fast(self, person: dict,
                                    father_candidate: dict = None) -> List[dict]:
        mother_name = self._clean(person.get("mother_name"))
        if not mother_name:
            return []

        candidates = self._first_name_index.get(mother_name, [])
        if not candidates:
            return []

        child_id = person["id"]
        child_age = self._get_age(child_id)
        child_reg = self._clean(person.get("registration_number"))
        results = []

        father_spouse_ids = set()
        if father_candidate:
            try:
                spouses = relationship_service.get_spouses(
                    father_candidate["person"]["id"]
                )
                father_spouse_ids = {s["id"] for s in spouses}
            except Exception:
                father_spouse_ids = set()

        for c in candidates:
            if c["id"] == child_id:
                continue
            if c.get("gender") != "female":
                continue

            reg_verdict = self._registration_verdict(person, c)
            if reg_verdict == "mismatch":
                continue

            c_age = self._get_age(c["id"])
            if child_age is None or c_age is None:
                continue
            age_diff = c_age - child_age
            if age_diff < MIN_AGE_DIFF:
                continue

            is_spouse = c["id"] in father_spouse_ids
            c_reg = self._clean(c.get("registration_number"))

            if is_spouse:
                score = 70
                reasons = [
                    "زوجة الأب المحتمل",
                    "اسم الأم = الاسم الأول للمرشحة",
                    f"أكبر بـ {age_diff} سنة",
                ]
                if reg_verdict == "match":
                    score += 30
                    reasons.append(f"رقم السجل مطابق تمامًا ({c_reg})")
                elif reg_verdict == "same_family":
                    score += 25
                    pa = self._reg_prefix(child_reg)
                    if child_reg and c_reg and child_reg != c_reg:
                        reasons.append(
                            f"نفس عائلة رقم السجل ({child_reg} ↔ {c_reg})"
                        )
                    else:
                        reasons.append(f"نفس عائلة رقم السجل (بادئة {pa})")
            else:
                score = 40
                reasons = [
                    "اسم الأم = الاسم الأول للمرشحة",
                    f"أكبر بـ {age_diff} سنة",
                ]
                if age_diff >= STRONG_AGE_DIFF:
                    score += 20
                    reasons.append("فرق عمر ممتاز")

                if self._family_equals(person, c):
                    score += 10
                    reasons.append(
                        f"تشترك في اسم العائلة ({person.get('family_name')})"
                    )

                if reg_verdict == "match":
                    score += 35
                    reasons.append(f"رقم السجل مطابق تمامًا ({c_reg})")
                elif reg_verdict == "same_family":
                    score += 25
                    pa = self._reg_prefix(child_reg)
                    if child_reg and c_reg and child_reg != c_reg:
                        reasons.append(
                            f"نفس عائلة رقم السجل ({child_reg} ↔ {c_reg})"
                        )
                    else:
                        reasons.append(f"نفس عائلة رقم السجل (بادئة {pa})")

            results.append({
                "person": c,
                "score": min(score, 100),
                "reasons": reasons,
                "age_diff": age_diff,
                "from_spouse": is_spouse,
                "reg_verdict": reg_verdict,
                "same_family": (reg_verdict == "same_family"),
            })

        results.sort(key=lambda x: -x["score"])
        return results

    # ========================================================
    #  تحليل كامل (سريع)
    # ========================================================
    def analyze_person_fast(self, person: dict) -> dict:
        father_cands = self.find_father_candidates_fast(person)
        best_father = father_cands[0] if father_cands else None

        mother_cands = self.find_mother_candidates_fast(person, best_father)
        best_mother = mother_cands[0] if mother_cands else None

        confidence = self._compute_confidence(person, best_father, best_mother)

        return {
            "person": person,
            "father_candidate": best_father,
            "mother_candidate": best_mother,
            "father_candidates": father_cands,
            "mother_candidates": mother_cands,
            "confidence": confidence,
        }

    @staticmethod
    def _compute_confidence(person, father, mother) -> int:
        f_ok = father is not None
        m_ok = mother is not None
        if f_ok and m_ok:
            return 100
        if f_ok:
            return min(85, father["score"])
        if m_ok:
            return min(50, mother["score"])
        return 0

    # ========================================================
    #  ⭐⭐ حفظ دفعة العلاقات (INSERT OR IGNORE)
    # ========================================================
    def _apply_links_bulk(self, links: list):
        """
        links: list of (parent_id, child_id)
        يُدخل كل العلاقات دفعة واحدة عبر executemany.
        """
        if not links:
            return
        db.executemany(
            """INSERT OR IGNORE INTO relationships
               (person_id, related_id, rel_type, confirmed)
               VALUES (?, ?, 'parent', 1)""",
            links,
        )

    # ========================================================
    #  ⭐⭐ حفظ تحديثات الأب/الأم في persons دفعة واحدة
    # ========================================================
    def _apply_person_parents_bulk(self,
                                    father_updates: list,
                                    mother_updates: list):
        """
        father_updates: list of (father_id, child_id)
        mother_updates: list of (mother_id, child_id)
        يُحدّث persons.father_id / mother_id دفعة واحدة.
        (ضروري ليبقى auto_link_relatives يعمل بعد وضع التأجيل)
        """
        if father_updates:
            db.executemany(
                "UPDATE persons SET father_id=? WHERE id=?",
                father_updates,
            )
        if mother_updates:
            db.executemany(
                "UPDATE persons SET mother_id=? WHERE id=?",
                mother_updates,
            )

    # ========================================================
    #  ⚡ معالجة دفعة (100% — مع وضع تأجيل المزامنة)
    # ========================================================
    def process_batch(self,
                      batch_size: int = None,
                      percent: int = DEFAULT_BATCH_PERCENT,
                      progress_callback: Callable = None) -> dict:
        """
        يعالج دفعة كاملة مع فصل المعالجة عن الرفع:

          ① defer_sync() في البداية → لا شبكة، لا انتظار
          ② حلقة تحليل — كل شيء يُجمع في الذاكرة
          ③ حفظ دفعة واحدة في النهاية (executemany)
          ④ لا commit_sync() — يتركها المستخدم لزر «☁️ رفع»

        progress_callback(index, state, stats):
            index: رقم التكرار الحالي (0-based)
            state: 'linked' | 'pending' | 'skipped' | 'error'
            stats: dict {auto_linked, skipped, pending}
        """
        # ⭐ حساب الحجم تلقائيًا
        if batch_size is None:
            batch_size = self.compute_batch_size(percent)
            if batch_size == 0:
                return {"total": 0, "auto_linked": 0,
                        "skipped": 0, "pending": []}

        # ⚡ بناء الفهارس مرة واحدة
        from services import upload_control
        upload_control.clear_stop()
        self.build_indexes()

        remaining = db.fetch_all(
            """SELECT * FROM persons p
               WHERE p.id NOT IN (SELECT person_id FROM link_progress)
                 AND (
                       (p.father_name IS NOT NULL AND p.father_name <> '')
                    OR (p.mother_name IS NOT NULL AND p.mother_name <> '')
                 )
               ORDER BY p.id
               LIMIT ?""",
            (batch_size,),
        )

        total = len(remaining)
        if total == 0:
            return {
                "total": 0, "auto_linked": 0,
                "skipped": 0, "pending": [],
            }

        # ⭐⭐ تفعيل وضع تأجيل المزامنة (الكتابة محلية 100%)
        from database.db_manager import defer_sync
        defer_sync()

        pending = []
        auto_linked = 0
        skipped = 0

        # قوائم الدفعات (تُجمع في الذاكرة ثم تُحفظ دفعة واحدة)
        mark_batch = []            # (person_id, status, fid, mid, confidence)
        link_batch = []            # (parent_id, child_id)
        father_updates = []        # (father_id, child_id)
        mother_updates = []        # (mother_id, child_id)

        try:
            # ─── ① حلقة التحليل (لا كتابة — فقط جمع) ───
            for i, person in enumerate(remaining):
                if upload_control.stop_requested():
                    print(f"[process_batch] ⏹ توقف بعد الصف {i} — لم يُبدأ الصف {i + 1}")
                    break
                try:
                    res = self.analyze_person_fast(person)
                except Exception as e:
                    print(f"[process_batch] analyze fail "
                          f"{person.get('id')}: {e}")
                    mark_batch.append(
                        (person["id"], "skipped", None, None, 0)
                    )
                    skipped += 1
                    if progress_callback:
                        progress_callback(i, "skipped", {
                            "auto_linked": auto_linked,
                            "skipped": skipped,
                            "pending": len(pending),
                        })
                    continue

                confidence = res["confidence"]

                if confidence == 0:
                    mark_batch.append(
                        (person["id"], "skipped", None, None, 0)
                    )
                    skipped += 1
                    state = "skipped"

                elif confidence == 100:
                    fid = (res["father_candidate"]["person"]["id"]
                           if res["father_candidate"] else None)
                    mid = (res["mother_candidate"]["person"]["id"]
                           if res["mother_candidate"] else None)

                    mark_batch.append(
                        (person["id"], "linked", fid, mid, 100)
                    )
                    if fid:
                        link_batch.append((fid, person["id"]))
                        father_updates.append((fid, person["id"]))
                    if mid:
                        link_batch.append((mid, person["id"]))
                        mother_updates.append((mid, person["id"]))

                    auto_linked += 1
                    state = "linked"

                else:
                    res["_status"] = "pending"
                    pending.append(res)
                    mark_batch.append(
                        (person["id"], "pending", None, None, confidence)
                    )
                    state = "pending"

                if progress_callback:
                    progress_callback(i, state, {
                        "auto_linked": auto_linked,
                        "skipped": skipped,
                        "pending": len(pending),
                    })

            # ─── ② حفظ كل شيء دفعة واحدة (محلي فقط — سريع جدًا) ───
            self._apply_person_parents_bulk(father_updates, mother_updates)
            self._apply_links_bulk(link_batch)
            self.mark_processed_bulk(mark_batch)

            print(f"[process_batch] ✅ حُفظت الدفعة محليًا "
                  f"(ربط: {auto_linked}، متجاوز: {skipped}، "
                  f"معلّق: {len(pending)})")

        except Exception as e:
            print(f"[process_batch] ❌ فشل حفظ الدفعة: {e}")
            raise

        # ⚠️ لا commit_sync() هنا — يُترك لزر «☁️ رفع النتائج»
        return {
            "total": total,
            "auto_linked": auto_linked,
            "skipped": skipped,
            "pending": pending,
        }

    # ========================================================
    #  تنفيذ الربط (للعمليات الفردية اليدوية)
    # ========================================================
    def apply_link(self, child_id: int,
                   father_id: Optional[int] = None,
                   mother_id: Optional[int] = None) -> Tuple[bool, str]:
        try:
            if father_id:
                relationship_service.add_parent(father_id, child_id)
            if mother_id:
                relationship_service.add_parent(mother_id, child_id)
            return True, "تم الربط بنجاح"
        except Exception as e:
            return False, str(e)

    def unlink(self, child_id: int,
               father_id: Optional[int] = None,
               mother_id: Optional[int] = None):
        try:
            if father_id:
                relationship_service.remove_relation(father_id, child_id, "parent")
            if mother_id:
                relationship_service.remove_relation(mother_id, child_id, "parent")
        except Exception as e:
            print(f"[link_service] unlink: {e}")

    # ========================================================
    #  ⭐ ربط الأخوة والأمهات تلقائيًا (مع دفعات)
    # ========================================================
    def auto_link_relatives(self) -> dict:
        """
        بعد تأكيد روابط الأب/الأم، تقوم هذه الدالة بـ:
          ① تجميع الأشقاء حسب الأب المشترك (father_id).
          ② نشر اسم الأم (mother_name) بين الأشقاء إذا:
             - كان هناك اسم أم واحد فقط معروف، والبقية بدون.
             - لا يُنشر إذا كانت هناك أسماء أمهات متعددة
               → الأب تزوج أكثر من مرة.
          ③ إحصاء الأجداد والأحفاد (تقديري).

        ⚡ يستخدم defer_sync() + executemany لتسريع التحديثات.
        ⚠️ لا يستدعي commit_sync() — يُترك للمستخدم.
        """
        try:
            persons = db.fetch_all(
                """SELECT id, full_name, father_id, mother_id,
                          mother_name, gender
                   FROM persons"""
            )
        except Exception as e:
            print(f"[auto_link_relatives] read fail: {e}")
            return {"error": str(e)}

        by_id = {p["id"]: p for p in persons}

        # ─── تجميع الأشقاء حسب الأب ───
        by_father = {}
        for p in persons:
            fid = p.get("father_id")
            if fid:
                by_father.setdefault(fid, []).append(p)

        stats = {
            "sibling_groups": 0,
            "mothers_propagated": 0,
            "persons_updated": 0,
            "fathers_with_multiple_wives": 0,
            "details_propagated": [],
            "details_multi_wives": [],
            "grandparents_pairs": 0,
            "grandchildren_pairs": 0,
        }

        # ⭐⭐ تفعيل وضع تأجيل المزامنة (تحديثات محلية فقط)
        from database.db_manager import defer_sync
        defer_sync()

        # قائمة تحديثات mother_name (تُحفظ دفعة واحدة)
        updates_batch = []   # (mother_name, person_id)

        try:
            for father_id, siblings in by_father.items():
                if len(siblings) < 2:
                    continue

                stats["sibling_groups"] += 1

                # جمع الأسماء الموجودة
                known_names = set()
                without_name = []
                for s in siblings:
                    mn = (s.get("mother_name") or "").strip()
                    if mn:
                        known_names.add(mn)
                    else:
                        without_name.append(s)

                if not known_names:
                    continue

                if not without_name:
                    continue

                # ─── الحالة 1: اسم واحد فقط معروف → نشره للجميع ───
                if len(known_names) == 1:
                    the_mother = list(known_names)[0]
                    updated_ids = []
                    for s in without_name:
                        updates_batch.append((the_mother, s["id"]))
                        updated_ids.append(s["id"])
                        if s["id"] in self._person_cache:
                            self._person_cache[s["id"]]["mother_name"] = the_mother

                    stats["mothers_propagated"] += 1
                    stats["details_propagated"].append({
                        "father_name": by_id.get(father_id, {}).get("full_name") or "—",
                        "mother_name": the_mother,
                        "applied_to": len(updated_ids),
                        "total_siblings": len(siblings),
                    })

                # ─── الحالة 2: أسماء متعددة → لا نشر ───
                else:
                    stats["fathers_with_multiple_wives"] += 1
                    stats["details_multi_wives"].append({
                        "father_name": by_id.get(father_id, {}).get("full_name") or "—",
                        "mother_names": sorted(known_names),
                        "total_siblings": len(siblings),
                    })

            # ─── حفظ كل تحديثات mother_name دفعة واحدة ───
            if updates_batch:
                db.executemany(
                    "UPDATE persons SET mother_name=? WHERE id=?",
                    updates_batch,
                )
                stats["persons_updated"] = len(updates_batch)

        except Exception as e:
            print(f"[auto_link_relatives] batch update fail: {e}")
            raise

        # ─── إحصاء الأجداد والأحفاد (تقديري) ───
        try:
            for p in persons:
                father = by_id.get(p.get("father_id")) if p.get("father_id") else None
                if father:
                    if father.get("father_id"):
                        stats["grandparents_pairs"] += 1
                    if father.get("mother_id"):
                        stats["grandparents_pairs"] += 1
        except Exception as e:
            print(f"[auto_link_relatives] grandparents count: {e}")

        # إبطال فهارس الذاكرة (لأن البيانات تغيّرت)
        self._person_cache = {}
        self._age_cache = {}

        # ⚠️ لا commit_sync() هنا — يُترك للمستخدم
        return stats

    # ========================================================
    #  أدوات إضافية
    # ========================================================
    def suggest_all_for_person(self, person_id: int) -> dict:
        self.build_indexes()
        p = self._person_cache.get(person_id)
        if not p:
            return {}
        return self.analyze_person_fast(p)


# ============================================================
#  كائن جاهز للاستخدام
# ============================================================
link_service = LinkService()