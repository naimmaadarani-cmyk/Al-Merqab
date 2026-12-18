# -*- coding: utf-8 -*-
"""
============================================================
  event_service.py
  ----------------------------------------------------------
  إدارة الفعاليات والمناسبات.
  ----------------------------------------------------------
  الميزات:
      - CRUD كامل للفعاليات.
      - ربط مسؤول بالفعالية (responsible_person_id).
      - بحث وفلاتر متقدمة.
      - إحصاءات شاملة.
  ----------------------------------------------------------
  🆕 دوال التقارير المتقدمة (المرحلة 2):
        * get_event_full_details
        * get_events_by_period
        * get_events_without_responsible
        * get_events_summary_by_type
        * get_events_summary_by_status
============================================================
"""

from typing import Optional
from database.db_manager import db


class EventService:

    ALLOWED_FIELDS = {
        "title", "event_type", "event_date", "event_time",
        "location", "description", "status",
        "responsible_person_id",
    }

    EVENT_TYPES = [
        ("احتفال", "celebration"),
        ("مناسبة اجتماعية", "social"),
        ("فعالية عامة", "public"),
        ("فعالية عائلية", "family"),
        ("فعالية شبابية", "youth"),
        ("نشاط تعليمي", "educational"),
        ("مبادرة مجتمعية", "initiative"),
        ("حملة تبرع", "donation"),
        ("أخرى", "other"),
    ]

    STATUSES = [
        ("مخططة", "planned"),
        ("جارية", "ongoing"),
        ("منتهية", "done"),
        ("ملغاة", "cancelled"),
    ]

    # ---------------- Create / Update / Delete ----------------
    def create(self, data: dict) -> int:
        if not data.get("title", "").strip():
            raise ValueError("عنوان الفعالية مطلوب")
        clean = {k: v for k, v in data.items() if k in self.ALLOWED_FIELDS}
        cols = ", ".join(clean.keys())
        ph = ", ".join(["?"] * len(clean))
        return db.execute(
            f"INSERT INTO events ({cols}) VALUES ({ph})",
            tuple(clean.values()),
        )

    def update(self, event_id: int, data: dict) -> bool:
        if not self.exists(event_id):
            raise ValueError(f"لا توجد فعالية بالمعرف {event_id}")
        clean = {k: v for k, v in data.items() if k in self.ALLOWED_FIELDS}
        if not clean:
            return False
        sets = ", ".join(f"{c}=?" for c in clean.keys())
        db.execute(
            f"UPDATE events SET {sets} WHERE id=?",
            tuple(clean.values()) + (event_id,),
        )
        return True

    def delete(self, event_id: int) -> bool:
        if not self.exists(event_id):
            return False
        db.execute("DELETE FROM events WHERE id=?", (event_id,))
        return True

    # ---------------- Read ----------------
    def get(self, event_id: int) -> Optional[dict]:
        return db.fetch_one("SELECT * FROM events WHERE id=?", (event_id,))

    def list_all(self) -> list:
        return db.fetch_all("SELECT * FROM events ORDER BY event_date DESC, id DESC")

    def list_upcoming(self, limit: int = 20) -> list:
        return db.fetch_all(
            """SELECT * FROM events
               WHERE event_date >= date('now') AND status IN ('planned','ongoing')
               ORDER BY event_date ASC LIMIT ?""",
            (limit,),
        )

    def list_past(self, limit: int = 50) -> list:
        return db.fetch_all(
            """SELECT * FROM events
               WHERE event_date < date('now') OR status = 'done'
               ORDER BY event_date DESC LIMIT ?""",
            (limit,),
        )

    def exists(self, event_id: int) -> bool:
        return db.fetch_value(
            "SELECT 1 FROM events WHERE id=?", (event_id,)
        ) is not None

    def count(self) -> int:
        return db.count("events")

    # ---------------- المسؤول عن الفعالية ----------------
    def set_responsible(self, event_id: int, person_id: Optional[int]) -> bool:
        """
        يضبط/يزيل المسؤول عن الفعالية.
        - person_id = None لإزالة المسؤول.
        - يتحقق من وجود الفعالية.
        """
        if not self.exists(event_id):
            raise ValueError(f"لا توجد فعالية بالمعرف {event_id}")
        db.execute(
            "UPDATE events SET responsible_person_id=? WHERE id=?",
            (person_id, event_id),
        )
        return True

    def get_responsible(self, event_id: int) -> Optional[dict]:
        """يعيد بيانات المسؤول عن الفعالية أو None."""
        e = self.get(event_id)
        if not e:
            return None
        rid = e.get("responsible_person_id")
        if not rid:
            return None
        return db.fetch_one("SELECT * FROM persons WHERE id=?", (rid,))

    def list_by_responsible(self, person_id: int) -> list:
        """كل الفعاليات التي هذا الشخص مسؤول عنها."""
        return db.fetch_all(
            """SELECT * FROM events
               WHERE responsible_person_id=?
               ORDER BY event_date DESC""",
            (person_id,),
        )

    # ---------------- Search ----------------
    def search(self, term: str = "", event_type: str = None,
               status: str = None, date_from: str = None,
               date_to: str = None, limit: int = 200) -> list:
        clauses, params = [], []
        if term:
            like = f"%{term}%"
            clauses.append("(title LIKE ? OR description LIKE ? OR location LIKE ?)")
            params.extend([like, like, like])
        if event_type:
            clauses.append("event_type = ?")
            params.append(event_type)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if date_from:
            clauses.append("event_date >= ?")
            params.append(date_from)
        if date_to:
            clauses.append("event_date <= ?")
            params.append(date_to)

        sql = "SELECT * FROM events"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY event_date DESC LIMIT ?"
        params.append(limit)
        return db.fetch_all(sql, tuple(params))

    # ---------------- Statistics ----------------
    def statistics(self) -> dict:
        stats = {"total_events": self.count()}
        rows = db.fetch_all(
            """SELECT event_type AS k, COUNT(*) AS c FROM events
               WHERE event_type IS NOT NULL GROUP BY event_type"""
        )
        stats["by_type"] = {r["k"]: r["c"] for r in rows}

        rows = db.fetch_all(
            """SELECT status AS k, COUNT(*) AS c FROM events
               WHERE status IS NOT NULL GROUP BY status"""
        )
        stats["by_status"] = {r["k"]: r["c"] for r in rows}

        stats["upcoming"] = db.fetch_value(
            """SELECT COUNT(*) FROM events
               WHERE event_date >= date('now') AND status IN ('planned','ongoing')"""
        ) or 0
        stats["past"] = db.fetch_value(
            """SELECT COUNT(*) FROM events
               WHERE event_date < date('now') OR status='done'"""
        ) or 0

        # عدد الفعاليات التي لها مسؤول
        stats["with_responsible"] = db.fetch_value(
            """SELECT COUNT(*) FROM events
               WHERE responsible_person_id IS NOT NULL"""
        ) or 0

        return stats

    # ========================================================
    #  🆕 دوال التقارير المتقدمة (المرحلة 2)
    # ========================================================

    # ---------- 1) تفاصيل فعالية كاملة ----------
    def get_event_full_details(self, event_id: int) -> dict:
        """
        كل تفاصيل فعالية: بيانات + مسؤول + إحصاءات دعوات.
        يُعيد dict أو {} إن لم توجد الفعالية.
        """
        if not event_id:
            return {}
        try:
            event = self.get(event_id)
            if not event:
                return {}

            # المسؤول
            responsible = None
            rid = event.get("responsible_person_id")
            if rid:
                responsible = db.fetch_one(
                    "SELECT * FROM persons WHERE id=?", (rid,)
                )

            # إحصاءات الدعوات
            try:
                from services.invitation_service import invitation_service
                inv_stats = invitation_service.statistics(event_id=event_id)
            except Exception:
                inv_stats = {
                    "total": 0, "invited": 0, "responded": 0,
                    "attended": 0, "response_rate": 0, "attendance_rate": 0,
                }

            return {
                "event": event,
                "responsible": responsible,
                "invitation_stats": inv_stats,
            }
        except Exception as e:
            print(f"[event_service] get_event_full_details error: {e}")
            return {}

    # ---------- 2) فعاليات في فترة زمنية ----------
    def get_events_by_period(self, date_from: str,
                             date_to: str) -> list:
        """
        الفعاليات في فترة زمنية [date_from, date_to].
        التواريخ بصيغة 'YYYY-MM-DD'.
        """
        try:
            clauses, params = [], []
            if date_from:
                clauses.append("event_date >= ?")
                params.append(date_from)
            if date_to:
                clauses.append("event_date <= ?")
                params.append(date_to)

            sql = "SELECT * FROM events"
            if clauses:
                sql += " WHERE " + " AND ".join(clauses)
            sql += " ORDER BY event_date DESC"
            return db.fetch_all(sql, tuple(params))
        except Exception as e:
            print(f"[event_service] get_events_by_period error: {e}")
            return []

    # ---------- 3) فعاليات بلا مسؤول ----------
    def get_events_without_responsible(self) -> list:
        """
        الفعاليات التي ليس لها مسؤول (responsible_person_id = NULL).
        """
        try:
            return db.fetch_all(
                """SELECT * FROM events
                   WHERE responsible_person_id IS NULL
                      OR responsible_person_id = 0
                   ORDER BY event_date DESC"""
            )
        except Exception as e:
            print(f"[event_service] get_events_without_responsible error: {e}")
            return []

    # ---------- 4) ملخص حسب النوع ----------
    def get_events_summary_by_type(self) -> list:
        """
        ملخص: كل نوع فعالية + عدد الفعاليات.
        يُعيد list من dict: {event_type, count}
        """
        try:
            rows = db.fetch_all(
                """SELECT event_type, COUNT(*) AS count
                   FROM events
                   WHERE event_type IS NOT NULL
                     AND event_type <> ''
                   GROUP BY event_type
                   ORDER BY count DESC"""
            )
            # نضيف التسمية العربية
            type_ar = dict(self.EVENT_TYPES)
            for r in rows:
                r["label"] = type_ar.get(r["event_type"], r["event_type"])
            return rows
        except Exception as e:
            print(f"[event_service] get_events_summary_by_type error: {e}")
            return []

    # ---------- 5) ملخص حسب الحالة ----------
    def get_events_summary_by_status(self) -> list:
        """
        ملخص: كل حالة فعالية + عدد الفعاليات.
        يُعيد list من dict: {status, count, label}
        """
        try:
            rows = db.fetch_all(
                """SELECT status, COUNT(*) AS count
                   FROM events
                   WHERE status IS NOT NULL
                     AND status <> ''
                   GROUP BY status
                   ORDER BY count DESC"""
            )
            status_ar = dict(self.STATUSES)
            for r in rows:
                r["label"] = status_ar.get(r["status"], r["status"])
            return rows
        except Exception as e:
            print(f"[event_service] get_events_summary_by_status error: {e}")
            return []


event_service = EventService()