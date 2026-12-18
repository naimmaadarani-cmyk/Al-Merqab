# -*- coding: utf-8 -*-
"""
============================================================
  map_server.launcher  —  مشغّل خادم الخريطة من PyQt5
  ----------------------------------------------------------
  هذا الملف هو الجسر بين PyQt5 و FastAPI:
      • يُشغّل uvicorn في عملية فرعية (subprocess) عند الطلب.
      • ينتظر حتى يصبح المنفذ جاهزًا لاستقبال الطلبات.
      • يُوفّر إيقافًا نظيفًا (terminate → wait → kill).
      • يُخفي نافذة الكونسول على Windows.
      • يتعامل بذكاء مع حالة "المنفذ مشغول مسبقًا".

  الاستخدام النموذجي من PyQt:
      from map_server.launcher import MapServerLauncher
      self._launcher = MapServerLauncher()
      if self._launcher.start():
          webbrowser.open(self._launcher.url)
      ...
      # عند الإغلاق:
      self._launcher.stop()

  خصائص الأمان:
      • لا يحذف أي شيء — فقط يشغّل/يوقف عملية.
      • يستخدم sys.executable — نفس مترجم Python الحالي.
      • إذا كان المنفذ 8766 مشغولًا (خادم آخر يعمل) → يستخدمه.
      • إذا فشل التشغيل خلال 6 ثوانٍ → يُغلق العملية ويعيد False.
============================================================
"""

import os
import sys
import socket
import subprocess
import time
from pathlib import Path


# ═══════════════════════════════════════════════════════════
#  المسارات
# ═══════════════════════════════════════════════════════════
# PROJECT_ROOT = المجلد الذي يحوي services/ و database/ و map_server/
#              = parent of parent of this file
#   هذا الملف في:  PROJECT_ROOT/map_server/launcher.py
#   parent       :  PROJECT_ROOT/map_server/
#   parent.parent:  PROJECT_ROOT/
PROJECT_ROOT = Path(__file__).resolve().parent.parent


# ═══════════════════════════════════════════════════════════
#  أدوات مساعدة
# ═══════════════════════════════════════════════════════════
def is_port_open(host: str, port: int, timeout: float = 0.3) -> bool:
    """
    يفحص هل المنفذ (host, port) مفتوح ويستقبل اتصالات.

    يُستخدم لمعرفة:
        • هل الخادم جاهز بعد التشغيل؟
        • هل هناك خادم آخر يعمل بالفعل على نفس المنفذ؟

    Args:
        host   : عنوان المضيف (عادة "127.0.0.1")
        port   : رقم المنفذ (8766)
        timeout: مدة المحاولة الواحدة بالثواني

    Returns:
        True  إذا كان الاتصال ينجح خلال timeout.
        False إذا فشل الاتصال (المنفذ مغلق أو لا يستجيب).
    """
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


# ═══════════════════════════════════════════════════════════
#  الفئة الرئيسية
# ═══════════════════════════════════════════════════════════
class MapServerLauncher:
    """
    مشغّل خادم الخريطة (uvicorn + FastAPI) في عملية فرعية.

    Attributes:
        host (str)         : عنوان المضيف — افتراضيًا "127.0.0.1"
        port (int)         : رقم المنفذ — افتراضيًا 8766
        proc (Popen|None)  : مقبض العملية الفرعية إن كانت قيد التشغيل
    """

    # -------- إعدادات ثابتة --------
    DEFAULT_HOST = "127.0.0.1"
    DEFAULT_PORT = 8766
    STARTUP_TIMEOUT = 6.0       # ثواني الانتظار القصوى
    STARTUP_POLL_INTERVAL = 0.25  # كل كم ثانية نفحص المنفذ
    STOP_TIMEOUT = 3.0           # ثواني الانتظار قبل kill عند الإيقاف

    # -------- المُنشئ --------
    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT):
        """
        Args:
            host: عنوان المضيف (افتراضي 127.0.0.1)
            port: رقم المنفذ  (افتراضي 8766)
        """
        self.host = host
        self.port = port
        self.proc: subprocess.Popen | None = None

    # ========================================================
    #  خصائص مساعدة
    # ========================================================
    @property
    def url(self) -> str:
        """رابط الخادم الرئيسي — يُستخدم لفتحه في المتصفح."""
        return f"http://{self.host}:{self.port}/"

    @property
    def docs_url(self) -> str:
        """رابط Swagger UI — للتصحيح والتوثيق."""
        return f"http://{self.host}:{self.port}/docs"

    def is_running(self) -> bool:
        """هل العملية الفرعية الحالية لا تزال تعمل؟"""
        return self.proc is not None and self.proc.poll() is None

    # ========================================================
    #  التشغيل
    # ========================================================
    def start(self, wait_seconds: float = None) -> bool:
        """
        يُشغّل خادم uvicorn.

        السلوك:
            1) إذا كان المنفذ مفتوحًا مسبقًا (خادم آخر يعمل) → ينجح فورًا.
            2) إذا كان `self.proc` يعمل بالفعل → ينجح فورًا.
            3) وإلا: يُشغّل uvicorn في subprocess ثم ينتظر جاهزية المنفذ.

        Args:
            wait_seconds: مدة الانتظار القصوى (افتراضيًا STARTUP_TIMEOUT)

        Returns:
            True  إذا كان الخادم جاهزًا.
            False إذا فشل التشغيل خلال المدة المحددة.
        """
        # ─── الحالة 1: خادم يعمل مسبقًا على نفس المنفذ ───
        if is_port_open(self.host, self.port):
            print(f"[MapServerLauncher] ✅ خادم موجود مسبقًا على "
                  f"{self.host}:{self.port}")
            return True

        # ─── الحالة 2: عمليتنا الفرعية تعمل بالفعل ───
        if self.is_running():
            print("[MapServerLauncher] ✅ الخادم قيد التشغيل من هذه الجلسة")
            return True

        # ─── الحالة 3: نُشغّل uvicorn من الصفر ───
        wait_seconds = wait_seconds or self.STARTUP_TIMEOUT

        # إخفاء نافذة الكونسول على Windows
        creationflags = 0
        if sys.platform == "win32":
            # CREATE_NO_WINDOW = 0x08000000
            creationflags = 0x08000000

        # متغيرات البيئة — نمرّر PYTHONPATH حتى يجد uvicorn حزمة map_server
        env = dict(os.environ)
        env["PYTHONPATH"] = str(PROJECT_ROOT)
        # تعطيل تلوين السجلات (لتجنب رموز ANSI في الكونسول)
        env["NO_COLOR"] = "1"

        cmd = [
            sys.executable, "-m", "uvicorn",
            "map_server.main:app",
            "--host", self.host,
            "--port", str(self.port),
            "--log-level", "warning",
        ]

        print(f"[MapServerLauncher] 🚀 تشغيل: {' '.join(cmd)}")

        try:
            self.proc = subprocess.Popen(
                cmd,
                cwd=str(PROJECT_ROOT),
                env=env,
                creationflags=creationflags,
                # إعادة توجيه المخرجات حتى لا تُشوّش على stdout البرنامج
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            print("[MapServerLauncher] ❌ لم يتم العثور على Python. "
                  "تأكد من أن sys.executable صحيح.")
            self.proc = None
            return False
        except Exception as e:
            print(f"[MapServerLauncher] ❌ فشل تشغيل uvicorn: {e}")
            self.proc = None
            return False

        # ─── الانتظار حتى يفتح المنفذ ───
        deadline = time.time() + wait_seconds
        while time.time() < deadline:
            # إذا أنهت العملية نفسها (خطأ في الكود) → خروج مبكر
            if self.proc.poll() is not None:
                print("[MapServerLauncher] ❌ العملية أنهت نفسها فورًا. "
                      "شغّل uvicorn يدويًا لرؤية الخطأ:")
                print(f"    cd {PROJECT_ROOT}")
                print(f"    python -m uvicorn map_server.main:app "
                      f"--port {self.port}")
                self.proc = None
                return False

            # فحص جاهزية المنفذ
            if is_port_open(self.host, self.port, timeout=0.3):
                elapsed = time.time() - (deadline - wait_seconds)
                print(f"[MapServerLauncher] ✅ الخادم جاهز بعد "
                      f"{elapsed:.2f}s → {self.url}")
                return True

            time.sleep(self.STARTUP_POLL_INTERVAL)

        # ─── انتهت المدة دون استجابة ───
        print(f"[MapServerLauncher] ❌ لم يستجب الخادم خلال "
              f"{wait_seconds:.1f} ثانية.")
        self.stop()  # نظّف العملية المعلّقة
        return False

    # ========================================================
    #  الإيقاف
    # ========================================================
    def stop(self) -> None:
        """
        يُوقف الخادم بشكل نظيف.

        التسلسل:
            1) terminate()  — طلب إنهاء لطيف
            2) انتظار STOP_TIMEOUT ثوانٍ
            3) إذا لم تنتهِ: kill() — إنهاء قسري
        """
        if self.proc is None:
            return

        if self.proc.poll() is not None:
            # انتهت مسبقًا
            self.proc = None
            return

        print("[MapServerLauncher] 🛑 إيقاف الخادم...")
        try:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=self.STOP_TIMEOUT)
                print("[MapServerLauncher] ✅ تم الإيقاف اللطيف")
            except subprocess.TimeoutExpired:
                print("[MapServerLauncher] ⚠️ لم يستجب — إنهاء قسري")
                self.proc.kill()
                try:
                    self.proc.wait(timeout=2.0)
                except Exception:
                    pass
        except Exception as e:
            print(f"[MapServerLauncher] ⚠️ خطأ أثناء الإيقاف: {e}")
        finally:
            self.proc = None

    # ========================================================
    #  دعم Context Manager (اختياري)
    # ========================================================
    def __enter__(self):
        """يسمح باستخدام: with MapServerLauncher() as srv: ..."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """يوقف الخادم تلقائيًا عند الخروج من بلوك with."""
        self.stop()
        return False


# ═══════════════════════════════════════════════════════════
#  اختبار سريع (يُشغَّل مباشرة)
# ═══════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 60)
    print("اختبار MapServerLauncher")
    print("=" * 60)
    print(f"PROJECT_ROOT = {PROJECT_ROOT}")
    print(f"sys.executable = {sys.executable}")
    print()

    launcher = MapServerLauncher()

    try:
        if launcher.start():
            print()
            print("=" * 60)
            print(f"✅ الخادم يعمل على: {launcher.url}")
            print(f"📖 Swagger UI:      {launcher.docs_url}")
            print("=" * 60)
            print()
            print("اضغط Ctrl+C لإيقاف الخادم...")

            # انتظار حتى يضغط المستخدم Ctrl+C
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n[اختبار] تم استقبال Ctrl+C")
        else:
            print()
            print("=" * 60)
            print("❌ فشل تشغيل الخادم.")
            print("راجع الرسائل أعلاه لمعرفة السبب.")
            print("=" * 60)
    finally:
        launcher.stop()
        print("[اختبار] انتهى.")
