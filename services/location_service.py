# -*- coding: utf-8 -*-
"""
============================================================
  location_service.py
  ----------------------------------------------------------
  عناوين متعددة لكل شخص + تحليل الإحداثيات.
  - تخزين: label + address + latitude + longitude + color + group_id
  - يدعم:
      ① نص العنوان (Nominatim)
      ② إحداثيات خام      "33.8333, 35.8333"
      ③ رابط Google Maps كامل    ".../@33.83,35.83,15z"
      ④ رابط Google Maps مختصر   "maps.app.goo.gl/..."
  ----------------------------------------------------------
  🆕 تعديلات:
      - create() يقبل color و group_id
      - list_by_person() و list_all() يجلبان group_name
      - دوال جديدة: update_color() و update_group()
      - 🆕 دوال للترابط: get_persons_with_locations,
        get_persons_without_locations, get_location_group_map
============================================================
"""

import re
from typing import Optional
from database.db_manager import db
from services.person_service import person_service

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


# ════════════════════════════════════════════════════════════
#  أنماط استخراج الإحداثيات من روابط Google Maps
# ════════════════════════════════════════════════════════════
URL_PATTERNS = [
    # https://.../@33.8333,35.8333,15z     ← الأكثر شيوعًا
    r"@(-?\d{1,3}\.\d+),(-?\d{1,3}\.\d+)",
    # ?q=33.8333,35.8333   أو   &q=...
    r"[?&]q=(-?\d{1,3}\.\d+),\s*(-?\d{1,3}\.\d+)",
    # ?ll=33.8333,35.8333
    r"[?&]ll=(-?\d{1,3}\.\d+),\s*(-?\d{1,3}\.\d+)",
    # /place/33.8333,35.8333
    r"/place/(-?\d{1,3}\.\d+),(-?\d{1,3}\.\d+)",
    # !3d33.8333!4d35.8333   ← بيانات Google الداخلية
    r"!3d(-?\d{1,3}\.\d+)!4d(-?\d{1,3}\.\d+)",
]

# "33.8333, 35.8333" أو "33.8333 35.8333" أو "33.8333;35.8333"
RAW_COORD_RE = re.compile(
    r"^\s*(-?\d{1,3}\.?\d*)\s*[,;\s]\s*(-?\d{1,3}\.?\d*)\s*$"
)


def _valid_coords(lat, lng) -> bool:
    return -90 <= lat <= 90 and -180 <= lng <= 180


class LocationService:

    LABELS = [
        "منزل", "منزل ثاني", "منزل ثالث",
        "عمل", "عمل ثاني",
        "مطعم", "دكان", "معمل", "مستودع",
        "مزرعة", "أرض", "شقة", "محل",
        "أخرى",
    ]

    # ========================================================
    #  CRUD
    # ========================================================
    def create(self, person_id: int, label: str,
               address: str, latitude: float = None,
               longitude: float = None,
               color: str = None,
               group_id: int = None) -> int:
        if not person_service.exists(person_id):
            raise ValueError(f"لا يوجد شخص بالمعرف {person_id}")
        address = (address or "").strip()
        if not address:
            raise ValueError("العنوان مطلوب")

        return db.execute(
            """INSERT INTO person_locations
               (person_id, label, address, latitude, longitude,
                color, group_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (person_id, (label or "منزل").strip(), address,
             latitude, longitude,
             color or "#2563EB", group_id),
        )

    def update(self, loc_id: int, data: dict) -> bool:
        allowed = {"label", "address", "latitude", "longitude",
                   "color", "group_id"}
        clean = {k: v for k, v in data.items() if k in allowed}
        if not clean:
            return False
        sets = ", ".join(f"{c}=?" for c in clean.keys())
        db.execute(
            f"UPDATE person_locations SET {sets} WHERE id=?",
            tuple(clean.values()) + (loc_id,),
        )
        return True

    def update_color(self, loc_id: int, color: str) -> bool:
        """تحديث لون الدبوس فقط."""
        db.execute(
            "UPDATE person_locations SET color=? WHERE id=?",
            (color, loc_id),
        )
        return True

    def update_group(self, loc_id: int, group_id) -> bool:
        """تحديث المجموعة المرتبطة بالموقع."""
        db.execute(
            "UPDATE person_locations SET group_id=? WHERE id=?",
            (group_id, loc_id),
        )
        return True

    def delete(self, loc_id: int) -> bool:
        db.execute("DELETE FROM person_locations WHERE id=?", (loc_id,))
        return True

    def get(self, loc_id: int) -> Optional[dict]:
        return db.fetch_one(
            """SELECT l.*, g.name AS group_name
               FROM person_locations l
               LEFT JOIN groups g ON g.id = l.group_id
               WHERE l.id=?""",
            (loc_id,),
        )

    def list_by_person(self, person_id: int) -> list:
        return db.fetch_all(
            """SELECT l.*,
                      g.name AS group_name
               FROM person_locations l
               LEFT JOIN groups g ON g.id = l.group_id
               WHERE l.person_id=?
               ORDER BY l.created_at DESC, l.id DESC""",
            (person_id,),
        )

    def list_all(self) -> list:
        return db.fetch_all(
            """SELECT l.*, p.full_name AS person_name,
                      g.name AS group_name
               FROM person_locations l
               JOIN persons p ON p.id = l.person_id
               LEFT JOIN groups g ON g.id = l.group_id
               ORDER BY p.full_name, l.created_at DESC"""
        )

    def list_by_group(self, group_id: int) -> list:
        """كل المواقع المرتبطة بمجموعة معيّنة."""
        return db.fetch_all(
            """SELECT l.*, p.full_name AS person_name
               FROM person_locations l
               JOIN persons p ON p.id = l.person_id
               WHERE l.group_id=?
               ORDER BY p.full_name, l.created_at DESC""",
            (group_id,),
        )

    def count(self) -> int:
        return db.fetch_value("SELECT COUNT(*) FROM person_locations") or 0

    # ========================================================
    #  ① تحليل الإدخال (إحداثيات خام / روابط Google Maps)
    # ========================================================
    def parse_location_input(self, text: str) -> tuple:
        """
        يعيد (lat, lng) أو (None, None) إن لم ينجح.
        يقبل:
            • "33.8333, 35.8333"
            • "33.8333 35.8333"
            • "33.8333;35.8333"
            • "https://.../@33.83,35.83,15z"
            • "https://...?q=33.83,35.83"
            • "https://maps.app.goo.gl/abc123" (يتبع التحويل)
        """
        if not text:
            return (None, None)
        text = str(text).strip()

        # ─── إحداثيات خام ───
        m = RAW_COORD_RE.match(text)
        if m:
            try:
                lat = float(m.group(1))
                lng = float(m.group(2))
                if _valid_coords(lat, lng):
                    return (lat, lng)
            except ValueError:
                pass

        # ─── روابط ───
        if text.startswith("http"):
            # روابط Google المختصرة → اتبع التحويل
            if ("goo.gl" in text or "maps.app.goo.gl" in text) and HAS_REQUESTS:
                try:
                    r = requests.head(
                        text, allow_redirects=True, timeout=8,
                        headers={"User-Agent": "Mozilla/5.0"}
                    )
                    text = r.url
                except Exception as e:
                    print(f"[parse_location] short url fail: {e}")

            # ابحث عن الأنماط
            for pat in URL_PATTERNS:
                m = re.search(pat, text)
                if m:
                    try:
                        lat = float(m.group(1))
                        lng = float(m.group(2))
                        if _valid_coords(lat, lng):
                            return (lat, lng)
                    except ValueError:
                        continue

        return (None, None)

    # ========================================================
    #  ② ترميز جغرافي (Nominatim — لنصوص العنوان)
    # ========================================================
    def geocode(self, address: str) -> tuple:
        """
        يُرجع (lat, lng) أو (None, None).
        يعتمد على Nominatim من OpenStreetMap.
        """
        if not HAS_REQUESTS:
            return (None, None)
        address = (address or "").strip()
        if not address:
            return (None, None)
        try:
            url = "https://nominatim.openstreetmap.org/search"
            params = {"q": address, "format": "json", "limit": 1}
            headers = {"User-Agent": "FamilyManagerApp/1.0"}
            r = requests.get(url, params=params,
                             headers=headers, timeout=8)
            r.raise_for_status()
            data = r.json()
            if data:
                return (float(data[0]["lat"]), float(data[0]["lon"]))
        except Exception as e:
            print(f"[location_service] geocode fail: {e}")
        return (None, None)

    # ========================================================
    #  ③ موحّد: جرّب التحليل ثم Nominatim
    # ========================================================
    def resolve_location(self, text: str) -> tuple:
        """
        يحاول كل الطرق ويعيد (lat, lng).
        الاستخدام: بدلًا من geocode() مباشرة.
        """
        # 1) إحداثيات خام أو رابط Google Maps
        lat, lng = self.parse_location_input(text)
        if lat is not None and lng is not None:
            return (lat, lng)
        # 2) نص العنوان (Nominatim)
        return self.geocode(text)

    # ========================================================
    #  🆕 دوال مساعدة لصفحة الأشخاص والمجموعات
    # ========================================================
    def get_persons_with_locations(self) -> list:
        """
        يعيد قائمة بأسماء الأشخاص الذين لهم موقع واحد على الأقل،
        مع عدد مواقعهم والمجموعة المرتبطة بكل موقع.
        """
        try:
            return db.fetch_all(
                """SELECT p.id AS person_id,
                          p.full_name AS person_name,
                          p.phone AS phone,
                          p.region AS region,
                          COUNT(l.id) AS location_count,
                          GROUP_CONCAT(DISTINCT g.name) AS group_names
                   FROM persons p
                   JOIN person_locations l ON l.person_id = p.id
                   LEFT JOIN groups g ON g.id = l.group_id
                   GROUP BY p.id
                   ORDER BY location_count DESC, p.full_name"""
            )
        except Exception as e:
            print(f"[location_service] get_persons_with_locations: {e}")
            return []

    def get_persons_without_locations(self) -> list:
        """الأشخاص الذين لا يوجد لهم أي موقع محفوظ."""
        try:
            return db.fetch_all(
                """SELECT p.* FROM persons p
                   WHERE p.id NOT IN (
                       SELECT DISTINCT person_id FROM person_locations
                   )
                   ORDER BY p.full_name"""
            )
        except Exception as e:
            print(f"[location_service] get_persons_without_locations: {e}")
            return []

    def get_location_group_map(self) -> dict:
        """
        قاموس: {person_id: {"count": N, "groups": [names], "colors": [hex]}}
        يُستخدم لعرض العمودين الجديدين في جدول الأشخاص.
        """
        try:
            rows = db.fetch_all(
                """SELECT l.person_id,
                          COUNT(l.id) AS count,
                          GROUP_CONCAT(DISTINCT g.name) AS group_names,
                          GROUP_CONCAT(DISTINCT l.color) AS colors
                   FROM person_locations l
                   LEFT JOIN groups g ON g.id = l.group_id
                   GROUP BY l.person_id"""
            )
            result = {}
            for r in rows:
                pid = r["person_id"]
                result[pid] = {
                    "count": r["count"] or 0,
                    "groups": (r["group_names"] or "").split(",") if r["group_names"] else [],
                    "colors": (r["colors"] or "").split(",") if r["colors"] else [],
                }
            return result
        except Exception as e:
            print(f"[location_service] get_location_group_map: {e}")
            return {}


location_service = LocationService()