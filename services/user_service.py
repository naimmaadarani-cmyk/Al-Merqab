"""
============================================================
  user_service.py
  ----------------------------------------------------------
  إدارة المستخدمين وتسجيل الدخول.
  ----------------------------------------------------------
  - التحقق من كلمة المرور (SHA-256).
  - إنشاء مستخدم admin افتراضي عند أول تشغيل.
  - تحديث آخر دخول تلقائيًا.
============================================================
"""

import hashlib
from typing import Optional, Tuple
from database.db_manager import db


class UserService:

    ROLES = [
        ("مدير",   "admin"),
        ("محرر",   "editor"),
        ("مشاهد",  "viewer"),
    ]

    DEFAULT_ADMIN_USERNAME = "admin"
    DEFAULT_ADMIN_PASSWORD = "admin"   # ← غيّرها لاحقًا من الواجهة
    DEFAULT_ADMIN_FULLNAME = "المدير العام"

    # ========================================================
    #  تجزئة كلمة المرور
    # ========================================================
    @staticmethod
    def hash_password(password: str) -> str:
        if password is None:
            return ""
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    # ========================================================
    #  التحقق من الدخول
    # ========================================================
    def verify(self, username: str, password: str) -> Optional[Tuple[str, str, str]]:
        """
        يعيد (username, role, full_name) عند النجاح.
        يعيد None عند الفشل.
        """
        if not username or not password:
            return None

        user = db.fetch_one(
            "SELECT * FROM users WHERE username=? AND is_active=1",
            (username.strip(),),
        )
        if not user:
            return None

        if user["password_hash"] != self.hash_password(password):
            return None

        # تحديث آخر دخول
        db.execute(
            "UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?",
            (user["id"],),
        )

        return (user["username"],
                user["role"] or "viewer",
                user["full_name"] or user["username"])

    # ========================================================
    #  إنشاء / تعديل / حذف مستخدمين
    # ========================================================
    def create(self, username: str, password: str,
               full_name: str = "", role: str = "viewer") -> int:
        username = (username or "").strip()
        if not username:
            raise ValueError("اسم المستخدم مطلوب")
        if not password:
            raise ValueError("كلمة المرور مطلوبة")
        if self.exists(username):
            raise ValueError(f"اسم المستخدم '{username}' موجود بالفعل")

        return db.execute(
            """INSERT INTO users (username, password_hash, full_name, role, is_active)
               VALUES (?, ?, ?, ?, 1)""",
            (username, self.hash_password(password), full_name or None, role),
        )

    def update_password(self, user_id: int, new_password: str):
        if not new_password:
            raise ValueError("كلمة المرور لا يمكن أن تكون فارغة")
        db.execute(
            "UPDATE users SET password_hash=? WHERE id=?",
            (self.hash_password(new_password), user_id),
        )

    @staticmethod
    def _is_cloud_admin(user) -> bool:
        """الحساب الوحيد المسمّى admin الموجود في السحابة."""
        return bool(user and str(user.get("username") or "").strip().lower() == "admin")

    def _guard_admin(self, user_id: int, action: str):
        if self._is_cloud_admin(self.get(user_id)):
            raise ValueError(f"حساب المدير العام admin محمي ولا يمكن {action}")

    def update_profile(self, user_id: int, username: str,
                       full_name: str = ""):
        """تحديث اسم المستخدم والاسم الكامل لأي حساب (للمدير)."""
        username = (username or "").strip()
        if not username:
            raise ValueError("اسم المستخدم مطلوب")
        if username.lower() != "admin":
            self._guard_admin(user_id, "تغيير اسمه")
        existing = self.get_by_username(username)
        if existing and existing["id"] != user_id:
            raise ValueError(f"اسم المستخدم '{username}' موجود بالفعل")
        db.execute(
            "UPDATE users SET username=?, full_name=? WHERE id=?",
            (username, full_name or None, user_id),
        )

    def set_active(self, user_id: int, active: bool):
        if not active:
            self._guard_admin(user_id, "تعطيله")
        db.execute(
            "UPDATE users SET is_active=? WHERE id=?",
            (1 if active else 0, user_id),
        )

    def set_role(self, user_id: int, role: str):
        if role != "admin":
            self._guard_admin(user_id, "تغيير دوره")
        db.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))

    def delete(self, user_id: int):
        self._guard_admin(user_id, "حذفه")
        db.execute("DELETE FROM users WHERE id=?", (user_id,))

    # ========================================================
    #  قراءة
    # ========================================================
    def get(self, user_id: int) -> Optional[dict]:
        return db.fetch_one("SELECT * FROM users WHERE id=?", (user_id,))

    def get_by_username(self, username: str) -> Optional[dict]:
        return db.fetch_one(
            "SELECT * FROM users WHERE username=?", (username.strip(),)
        )

    def exists(self, username: str) -> bool:
        return self.get_by_username(username) is not None

    def list_all(self) -> list:
        return db.fetch_all(
            "SELECT id, username, full_name, role, is_active, last_login, created_at "
            "FROM users ORDER BY username"
        )

    def count(self) -> int:
        return db.count("users")

    # ========================================================
    #  تهيئة admin افتراضي
    # ========================================================
    def ensure_default_admin(self):
        """
        - إن لم يوجد أي مستخدم، يُنشئ admin/admin.
        - إن وُجد admin بكلمة مرور معطوبة (CHANGE_ME_LATER)، يصلحها.
        """
        try:
            if self.count() == 0:
                self.create(
                    self.DEFAULT_ADMIN_USERNAME,
                    self.DEFAULT_ADMIN_PASSWORD,
                    self.DEFAULT_ADMIN_FULLNAME,
                    "admin",
                )
                return

            # إصلاح admin الافتراضي إن كان بكلمة مرور وهمية
            admin = self.get_by_username(self.DEFAULT_ADMIN_USERNAME)
            if admin and admin["password_hash"] == "CHANGE_ME_LATER":
                self.update_password(admin["id"], self.DEFAULT_ADMIN_PASSWORD)
        except Exception as e:
            print(f"[UserService] تنبيه في ensure_default_admin: {e}")


user_service = UserService()