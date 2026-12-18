# -*- coding: utf-8 -*-
"""
============================================================
  invitation_service.py
  ----------------------------------------------------------
  إدارة الدعوات + اقتراح المدعوين المناسبين.
  ----------------------------------------------------------
  🆕 دوال التقارير المتقدمة (المرحلة 2):
        * get_event_full_report
        * get_all_events_summary
        * get_never_attended_persons
        * get_never_invited_persons
        * get_attendance_by_person
        * get_absentees_for_event
============================================================
"""

from typing import Optional
from database.db_manager import db
from services.person_service import person_service
from services.relationship_service import relationship_service


class InvitationService:

    PRIORITIES = [
        ("عادية", "normal"),
        ("مهمة", "important"),
        ("عالية", "high"),
    ]

    SUITABILITY = [
        ("مناسب للدعوات العامة", "public"),
        ("مناسب للدعوات الخاصة", "private"),
        ("مناسب للفعاليات العائلية", "family"),
        ("مناسب للفعاليات الشبابية", "youth"),
        ("مناسب للأنشطة التعليمية", "educational"),
        ("مناسب للمبادرات المجتمعية", "initiative"),
        ("مناسب لحملات التبرع", "donation"),
    ]

    # ---------------- CRUD ----------------
    def create(self, event_id: int, person_id: int, data: dict = None) -> int:
        if not db.fetch_value("SELECT 1 FROM events WHERE id=?", (event_id,)):
            raise ValueError(f"لا توجد فعالية بالمعرف {event_id}")
        if not person_service.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")
        if self.exists(event_id, person_id):
            raise ValueError("هذا الشخص مدعو مسبقًا لهذه الفعالية")

        data = data or {}
        fields = {
            "event_id": event_id,
            "person_id": person_id,
            "invited": data.get("invited", 0),
            "invite_method": data.get("invite_method"),
            "responded": data.get("responded", 0),
            "attended": data.get("attended", 0),
            "priority": data.get("priority", "normal"),
            "suitability": data.get("suitability"),
            "notes": data.get("notes"),
        }
        cols = ", ".join(fields.keys())
        ph = ", ".join(["?"] * len(fields))
        return db.execute(
            f"INSERT INTO invitations ({cols}) VALUES ({ph})",
            tuple(fields.values()),
        )

    def update(self, invitation_id: int, data: dict) -> bool:
        allowed = {
            "invited", "invite_method", "responded", "attended",
            "priority", "suitability", "notes",
        }
        clean = {k: v for k, v in data.items() if k in allowed}
        if not clean:
            return False
        sets = ", ".join(f"{c}=?" for c in clean.keys())
        db.execute(
            f"UPDATE invitations SET {sets} WHERE id=?",
            tuple(clean.values()) + (invitation_id,),
        )
        return True

    def delete(self, invitation_id: int) -> bool:
        db.execute("DELETE FROM invitations WHERE id=?", (invitation_id,))
        return True

    def exists(self, event_id: int, person_id: int) -> bool:
        return db.fetch_value(
            "SELECT 1 FROM invitations WHERE event_id=? AND person_id=?",
            (event_id, person_id),
        ) is not None

    # ---------------- Read ----------------
    def get(self, invitation_id: int) -> Optional[dict]:
        return db.fetch_one(
            """SELECT i.*, p.full_name AS person_name, p.phone AS person_phone,
                      e.title AS event_title
               FROM invitations i
               JOIN persons p ON p.id = i.person_id
               JOIN events e ON e.id = i.event_id
               WHERE i.id=?""",
            (invitation_id,),
        )

    def get_by_event(self, event_id: int) -> list:
        return db.fetch_all(
            """SELECT i.*, p.full_name AS person_name, p.phone AS person_phone
               FROM invitations i
               JOIN persons p ON p.id = i.person_id
               WHERE i.event_id=?
               ORDER BY CASE i.priority
                   WHEN 'high' THEN 0 WHEN 'important' THEN 1 ELSE 2 END,
                   p.full_name""",
            (event_id,),
        )

    def get_by_person(self, person_id: int) -> list:
        return db.fetch_all(
            """SELECT i.*, e.title AS event_title, e.event_date
               FROM invitations i
               JOIN events e ON e.id = i.event_id
               WHERE i.person_id=?
               ORDER BY e.event_date DESC""",
            (person_id,),
        )

    # ---------------- اقتراح المدعوين ----------------
    def suggest_invitees(self, person_id: int,
                         event_type: Optional[str] = None) -> list:
        candidates = relationship_service.suggest_invitees(person_id, event_type)
        return candidates

    def bulk_invite(self, event_id: int, person_ids: list,
                    priority: str = "normal",
                    suitability: str = None) -> int:
        """دعوة جماعية. يعيد عدد من تمت إضافتهم."""
        added = 0
        for pid in person_ids:
            try:
                self.create(event_id, pid, {
                    "priority": priority,
                    "suitability": suitability,
                })
                added += 1
            except ValueError:
                continue
        return added

    # ---------------- Statistics ----------------
    def statistics(self, event_id: int = None) -> dict:
        where = "WHERE event_id = ?" if event_id else ""
        params = (event_id,) if event_id else ()

        total = db.fetch_value(f"SELECT COUNT(*) FROM invitations {where}", params) or 0
        invited = db.fetch_value(
            f"SELECT COUNT(*) FROM invitations {where} {'AND' if where else 'WHERE'} invited=1",
            params,
        ) or 0
        responded = db.fetch_value(
            f"SELECT COUNT(*) FROM invitations {where} {'AND' if where else 'WHERE'} responded=1",
            params,
        ) or 0
        attended = db.fetch_value(
            f"SELECT COUNT(*) FROM invitations {where} {'AND' if where else 'WHERE'} attended=1",
            params,
        ) or 0

        return {
            "total": total,
            "invited": invited,
            "responded": responded,
            "attended": attended,
            "response_rate": round((responded / invited * 100) if invited else 0, 1),
            "attendance_rate": round((attended / invited * 100) if invited else 0, 1),
        }

    # ========================================================
    #  🆕 دوال التقارير المتقدمة (المرحلة 2)
    # ========================================================

    # ---------- 1) تقرير فعالية كامل ----------
    def get_event_full_report(self, event_id: int) -> list:
        """
        تقرير فعالية كامل: كل مدعو + حالته + ملاحظاته.
        يُعيد list من dict:
            {person_id, person_name, phone, priority, invited,
             responded, attended, notes, suitability}
        """
        if not event_id:
            return []
        try:
            return db.fetch_all(
                """SELECT i.person_id,
                          p.full_name AS person_name,
                          p.phone AS phone,
                          p.region AS region,
                          i.priority,
                          i.invited,
                          i.responded,
                          i.attended,
                          i.suitability,
                          i.notes,
                          i.invite_method
                   FROM invitations i
                   JOIN persons p ON p.id = i.person_id
                   WHERE i.event_id = ?
                   ORDER BY CASE i.priority
                       WHEN 'high' THEN 0
                       WHEN 'important' THEN 1
                       ELSE 2 END,
                       p.full_name""",
                (event_id,),
            )
        except Exception as e:
            print(f"[invitation_service] get_event_full_report error: {e}")
            return []

    # ---------- 2) ملخص كل الفعاليات للمقارنة ----------
    def get_all_events_summary(self) -> list:
        """
        ملخص كل فعالية: عدد الدعوات / الاستجابة / الحضور / النسب.
        استعلام SQL واحد بجلب كل البيانات (لا N+1).
        يُعيد list من dict:
            {event_id, event_title, event_date, status,
             total, invited, responded, attended,
             response_rate, attendance_rate}
        """
        try:
            rows = db.fetch_all(
                """SELECT e.id AS event_id,
                          e.title AS event_title,
                          e.event_date AS event_date,
                          e.status AS status,
                          COUNT(i.id) AS total,
                          SUM(CASE WHEN i.invited = 1 THEN 1 ELSE 0 END) AS invited,
                          SUM(CASE WHEN i.responded = 1 THEN 1 ELSE 0 END) AS responded,
                          SUM(CASE WHEN i.attended = 1 THEN 1 ELSE 0 END) AS attended
                   FROM events e
                   LEFT JOIN invitations i ON i.event_id = e.id
                   GROUP BY e.id
                   ORDER BY e.event_date DESC, e.id DESC"""
            )
            result = []
            for r in rows:
                inv = r["invited"] or 0
                resp = r["responded"] or 0
                att = r["attended"] or 0
                result.append({
                    "event_id": r["event_id"],
                    "event_title": r["event_title"] or "—",
                    "event_date": r["event_date"] or "—",
                    "status": r["status"] or "—",
                    "total": r["total"] or 0,
                    "invited": inv,
                    "responded": resp,
                    "attended": att,
                    "response_rate": round((resp / inv * 100) if inv else 0, 1),
                    "attendance_rate": round((att / inv * 100) if inv else 0, 1),
                })
            return result
        except Exception as e:
            print(f"[invitation_service] get_all_events_summary error: {e}")
            return []

    # ---------- 3) أشخاص دُعوا ولم يحضروا أبداً ----------
    def get_never_attended_persons(self) -> list:
        """
        الأشخاص الذين دُعوا لفعالية واحدة على الأقل، ولم يحضروا أي فعالية.
        يُعيد list من dict:
            {person_id, full_name, phone, region,
             invitations_count, attended_count}
        """
        try:
            return db.fetch_all(
                """SELECT p.id AS person_id,
                          p.full_name AS full_name,
                          p.phone AS phone,
                          p.region AS region,
                          COUNT(i.id) AS invitations_count,
                          SUM(CASE WHEN i.attended = 1 THEN 1 ELSE 0 END)
                              AS attended_count
                   FROM persons p
                   JOIN invitations i ON i.person_id = p.id
                   GROUP BY p.id
                   HAVING attended_count = 0
                   ORDER BY invitations_count DESC, p.full_name"""
            )
        except Exception as e:
            print(f"[invitation_service] get_never_attended_persons error: {e}")
            return []

    # ---------- 4) أشخاص لم يُدعَوا لأي فعالية ----------
    def get_never_invited_persons(self) -> list:
        """
        الأشخاص الذين لا يوجد لهم أي سجل في جدول invitations.
        يُعيد list من dict (بيانات الشخص كاملة).
        """
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   WHERE p.id NOT IN (
                       SELECT DISTINCT person_id FROM invitations
                       WHERE person_id IS NOT NULL
                   )
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[invitation_service] get_never_invited_persons error: {e}")
            return []

    # ---------- 5) عدد الحضور لكل شخص ----------
    def get_attendance_by_person(self) -> list:
        """
        إحصاء حضور لكل شخص (لترتيب الأكثر التزاماً).
        يُعيد list من dict:
            {person_id, full_name, phone, region,
             invitations_count, responded_count, attended_count,
             attendance_rate}
        """
        try:
            rows = db.fetch_all(
                """SELECT p.id AS person_id,
                          p.full_name AS full_name,
                          p.phone AS phone,
                          p.region AS region,
                          COUNT(i.id) AS invitations_count,
                          SUM(CASE WHEN i.responded = 1 THEN 1 ELSE 0 END)
                              AS responded_count,
                          SUM(CASE WHEN i.attended = 1 THEN 1 ELSE 0 END)
                              AS attended_count
                   FROM persons p
                   JOIN invitations i ON i.person_id = p.id
                   GROUP BY p.id
                   ORDER BY attended_count DESC, responded_count DESC,
                            p.full_name"""
            )
            result = []
            for r in rows:
                total = r["invitations_count"] or 0
                att = r["attended_count"] or 0
                result.append({
                    "person_id": r["person_id"],
                    "full_name": r["full_name"] or "—",
                    "phone": r["phone"] or "—",
                    "region": r["region"] or "—",
                    "invitations_count": total,
                    "responded_count": r["responded_count"] or 0,
                    "attended_count": att,
                    "attendance_rate": round((att / total * 100) if total else 0, 1),
                })
            return result
        except Exception as e:
            print(f"[invitation_service] get_attendance_by_person error: {e}")
            return []

    # ---------- 6) الغائبون عن فعالية محددة ----------
    def get_absentees_for_event(self, event_id: int) -> list:
        """
        الغائبون عن فعالية محددة (مدعو = 1 و attended = 0).
        يُعيد list من dict:
            {person_id, person_name, phone, region,
             invited, responded, priority, notes}
        """
        if not event_id:
            return []
        try:
            return db.fetch_all(
                """SELECT i.person_id,
                          p.full_name AS person_name,
                          p.phone AS phone,
                          p.region AS region,
                          i.invited,
                          i.responded,
                          i.priority,
                          i.notes
                   FROM invitations i
                   JOIN persons p ON p.id = i.person_id
                   WHERE i.event_id = ?
                     AND i.invited = 1
                     AND (i.attended IS NULL OR i.attended = 0)
                   ORDER BY CASE i.priority
                       WHEN 'high' THEN 0
                       WHEN 'important' THEN 1
                       ELSE 2 END,
                       p.full_name""",
                (event_id,),
            )
        except Exception as e:
            print(f"[invitation_service] get_absentees_for_event error: {e}")
            return []


invitation_service = InvitationService()