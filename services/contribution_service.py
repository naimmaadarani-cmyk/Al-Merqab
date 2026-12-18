"""
============================================================
  contribution_service.py
  ----------------------------------------------------------
  إدارة التبرعات والمساهمات.
============================================================
"""

from typing import Optional
from database.db_manager import db
from services.person_service import person_service


class ContributionService:

    TYPES = [
        ("تبرع مالي", "money"),
        ("تبرع عيني", "in_kind"),
        ("جهد تطوعي", "volunteer"),
        ("خدمات", "services"),
        ("أخرى", "other"),
    ]

    # ---------------- CRUD ----------------
    def create(self, data: dict) -> int:
        person_id = data.get("person_id")
        if not person_id or not person_service.exists(person_id):
            raise ValueError("يجب اختيار شخص صالح")

        fields = {
            "person_id": person_id,
            "event_id": data.get("event_id"),
            "contribution_type": data.get("contribution_type", "money"),
            "amount": data.get("amount"),
            "currency": data.get("currency", "USD"),
            "contribution_date": data.get("contribution_date"),
            "notes": data.get("notes"),
        }
        cols = ", ".join(fields.keys())
        ph = ", ".join(["?"] * len(fields))
        return db.execute(
            f"INSERT INTO contributions ({cols}) VALUES ({ph})",
            tuple(fields.values()),
        )

    def update(self, contrib_id: int, data: dict) -> bool:
        allowed = {"event_id", "contribution_type", "amount",
                   "currency", "contribution_date", "notes"}
        clean = {k: v for k, v in data.items() if k in allowed}
        if not clean:
            return False
        sets = ", ".join(f"{c}=?" for c in clean.keys())
        db.execute(
            f"UPDATE contributions SET {sets} WHERE id=?",
            tuple(clean.values()) + (contrib_id,),
        )
        return True

    def delete(self, contrib_id: int) -> bool:
        db.execute("DELETE FROM contributions WHERE id=?", (contrib_id,))
        return True

    def get(self, contrib_id: int) -> Optional[dict]:
        return db.fetch_one(
            """SELECT c.*, p.full_name AS person_name,
                      e.title AS event_title
               FROM contributions c
               JOIN persons p ON p.id = c.person_id
               LEFT JOIN events e ON e.id = c.event_id
               WHERE c.id=?""",
            (contrib_id,),
        )

    def get_by_person(self, person_id: int) -> list:
        return db.fetch_all(
            """SELECT c.*, e.title AS event_title
               FROM contributions c
               LEFT JOIN events e ON e.id = c.event_id
               WHERE c.person_id=?
               ORDER BY c.contribution_date DESC""",
            (person_id,),
        )

    def get_by_event(self, event_id: int) -> list:
        return db.fetch_all(
            """SELECT c.*, p.full_name AS person_name
               FROM contributions c
               JOIN persons p ON p.id = c.person_id
               WHERE c.event_id=?
               ORDER BY c.contribution_date DESC""",
            (event_id,),
        )

    def list_all(self, limit: int = 500) -> list:
        return db.fetch_all(
            """SELECT c.*, p.full_name AS person_name,
                      e.title AS event_title
               FROM contributions c
               JOIN persons p ON p.id = c.person_id
               LEFT JOIN events e ON e.id = c.event_id
               ORDER BY c.contribution_date DESC
               LIMIT ?""",
            (limit,),
        )

    def statistics(self) -> dict:
        total = db.fetch_value("SELECT COUNT(*) FROM contributions") or 0
        total_amount = db.fetch_value(
            "SELECT COALESCE(SUM(amount),0) FROM contributions WHERE amount IS NOT NULL"
        ) or 0
        persons_count = db.fetch_value(
            "SELECT COUNT(DISTINCT person_id) FROM contributions"
        ) or 0

        rows = db.fetch_all(
            """SELECT contribution_type AS k, COUNT(*) AS c
               FROM contributions GROUP BY contribution_type"""
        )
        return {
            "total_contributions": total,
            "total_amount": round(total_amount, 2),
            "contributors_count": persons_count,
            "by_type": {r["k"]: r["c"] for r in rows},
        }


contribution_service = ContributionService()