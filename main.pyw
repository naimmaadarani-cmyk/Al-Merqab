"""
============================================================
  main.pyw — smart launcher (auto-detects the virtual environment)
============================================================
  All console output is in English; the application UI stays Arabic.
"""

import sys
import os
import subprocess
import io
import traceback
from pathlib import Path

# ============================================================
#  0) Auto-run inside the virtual environment (venv)
# ============================================================
PROJECT_ROOT = Path(__file__).resolve().parent
VENV_PYTHON = PROJECT_ROOT / "venv" / "Scripts" / "python.exe"

# قفل منع تشغيل أكثر من نسخة (يحمي نسخة libsql من تضارب WAL)
APP_LOCK = None


# ============================================================
#  0-b) UTF-8 for the console (before any print)
# ============================================================
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


# Restart with the project venv when running outside of it
if VENV_PYTHON.exists() and Path(sys.executable).resolve() != VENV_PYTHON.resolve():
    print("[INFO] Running outside the virtual environment.")
    print("[INFO] Restarting with the project Python (venv)...")
    try:
        result = subprocess.run([str(VENV_PYTHON)] + sys.argv, cwd=str(PROJECT_ROOT))
        sys.exit(result.returncode)
    except Exception as e:
        print(f"[WARN] Could not restart automatically: {e}")
        print("       Activate it manually: .\\venv\\Scripts\\activate")
        input("Press Enter to exit...")
        sys.exit(1)


# ============================================================
#  1) Project path
# ============================================================
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def log(msg):
    """Print with an immediate flush."""
    print(msg, flush=True)


# ============================================================
#  3) PyQt5 imports
# ============================================================
log("STEP 1: Importing PyQt5...")
try:
    from PyQt5.QtWidgets import QApplication, QMessageBox, QDialog
    from PyQt5.QtCore import Qt, QLockFile
    log("       [OK] PyQt5")
except Exception:
    log("       [FAIL] Could not import PyQt5:")
    traceback.print_exc()
    input("Press Enter to exit...")
    sys.exit(1)


# ============================================================
#  4) Project imports
# ============================================================
log("STEP 2: Importing project modules...")

try:
    from database.db_manager import db
    log("       [OK] database.db_manager")
except Exception:
    log("       [FAIL] Could not import db_manager:")
    traceback.print_exc()
    input("Press Enter to exit...")
    sys.exit(1)

try:
    from services.user_service import user_service
    log("       [OK] services.user_service")
except Exception:
    log("       [FAIL] Could not import user_service:")
    traceback.print_exc()
    input("Press Enter to exit...")
    sys.exit(1)

try:
    from ui.login_window import LoginWindow
    log("       [OK] ui.login_window")
except Exception:
    log("       [FAIL] Could not import login_window:")
    traceback.print_exc()
    input("Press Enter to exit...")
    sys.exit(1)

try:
    from ui.main_window import MainWindow
    log("       [OK] ui.main_window")
except Exception:
    log("       [FAIL] Could not import main_window:")
    traceback.print_exc()
    input("Press Enter to exit...")
    sys.exit(1)


# ============================================================
#  5) Check the MainWindow signature
# ============================================================
log("STEP 3: Checking MainWindow signature...")
try:
    import inspect
    sig = inspect.signature(MainWindow.__init__)
    params = list(sig.parameters.keys())
    log(f"       __init__ parameters: {params}")

    has_username = "username" in params
    has_role = "role" in params
    has_full_name = "full_name" in params

    log(f"       username present? {'[OK]' if has_username else '[FAIL]'}")
    log(f"       role present?     {'[OK]' if has_role else '[FAIL]'}")
    log(f"       full_name present? {'[OK]' if has_full_name else '[FAIL]'}")

    if not (has_username and has_role):
        log("")
        log("[WARN] MainWindow does not accept username/role!")
        log("       -> The main window will open without user data.")
        MAIN_WINDOW_HAS_PARAMS = False
    else:
        MAIN_WINDOW_HAS_PARAMS = True

except Exception:
    log("       [WARN] Could not inspect the signature:")
    traceback.print_exc()
    MAIN_WINDOW_HAS_PARAMS = False


# ============================================================
#  6) Main entry point
# ============================================================
def main():
    log("")
    log("=" * 60)
    log("  Al-Merqab — Full Diagnostics")
    log("=" * 60)

    # HiDPI
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    log("STEP 4: Creating QApplication...")
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setApplicationName("Al-Merqab")
    app.setStyle("Fusion")

    # ─── نسخة واحدة فقط من التطبيق ───
    global APP_LOCK
    lock_path = PROJECT_ROOT / "family_app.lock"

    def make_lock():
        lock = QLockFile(str(lock_path))
        lock.setStaleLockTime(3000)
        return lock

    def pid_alive(pid):
        """فحص آمن لحيوية عملية — os.kill(pid,0) يقتلها على Windows!"""
        if not pid or pid <= 0:
            return False
        try:
            import psutil
            return psutil.pid_exists(pid)
        except Exception:
            pass
        if os.name == "nt":
            try:
                import ctypes
                STILL_ACTIVE = 259
                PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
                k32 = ctypes.windll.kernel32
                handle = k32.OpenProcess(
                    PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
                if not handle:
                    return False
                code = ctypes.c_ulong()
                ok = k32.GetExitCodeProcess(handle, ctypes.byref(code))
                k32.CloseHandle(handle)
                return bool(ok) and code.value == STILL_ACTIVE
            except Exception:
                return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def live_owner_pid(lock):
        ok, pid, hostname, appname = lock.getLockInfo()
        return pid if ok and pid_alive(pid) else None

    APP_LOCK = make_lock()
    if not APP_LOCK.tryLock(1500):
        owner = live_owner_pid(APP_LOCK)
        if owner is None:
            # قفل قديم من تشغيل سابق — يُحذف ويُعاد المحاولة
            try:
                lock_path.unlink()
            except Exception:
                pass
            APP_LOCK = make_lock()
            if not APP_LOCK.tryLock(1500):
                owner = live_owner_pid(APP_LOCK)
        if owner is not None:
            log(f"[WARN] Another live instance is running (PID {owner}).")
            if QApplication.platformName() != "offscreen":
                try:
                    reply = QMessageBox.question(
                        None, "التطبيق يعمل بالفعل",
                        f"توجد نسخة تعمل حاليًا (PID {owner}).\n"
                        "هل تريد إغلاقها وفتح نسخة جديدة؟",
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                    if reply == QMessageBox.Yes:
                        try:
                            os.kill(owner, 9)
                        except Exception:
                            pass
                        try:
                            lock_path.unlink()
                        except Exception:
                            pass
                        APP_LOCK = make_lock()
                        if APP_LOCK.tryLock(1500):
                            owner = None
                except Exception:
                    pass
            if owner is not None:
                sys.exit(0)

    def release_app_lock():
        """إغلاق جلسة القفل عند خروج التطبيق (يمنع رسالة «يعمل بالفعل»)."""
        global APP_LOCK
        try:
            thread = getattr(app, "_initial_sync_thread", None)
            if thread is not None and thread.isRunning():
                thread.wait(2000)
        except Exception:
            pass
        try:
            if APP_LOCK is not None:
                APP_LOCK.unlock()
        except Exception:
            pass
        try:
            if lock_path.exists():
                lock_path.unlink()
        except Exception:
            pass
        APP_LOCK = None
        log("[OK] App session/lock released.")

    app.aboutToQuit.connect(release_app_lock)

    # Install the unified dark CMD-style theme for the whole UI
    from ui.cmd_theme import install as _install_cmd_theme
    _install_cmd_theme(app)

    # استعادة ثيم المستخدم (داكن/فاتح) قبل عرض النوافذ
    from ui import theme_manager
    theme_manager.apply(app, theme_manager.load_preference())

    # ─── ألوان صفحة عرض الملف (مصدرها هذا الملف) ───
    PROFILE_THEME = {
        "dark": {
            "bg0": "#0A0A0A", "bg1": "#121212",
            "panel": "#141414", "panel2": "#181818",
            "border": "#3F3F3F", "title": "#D6D6D6", "sub": "#9AA0A6",
            "accent": "#4ADE80", "link": "#6AB7C3",
            "ok": "#22C55E", "alert": "#E06C6C",
            "field_bg": "#101010", "field_hover": "#181818",
            "sidebar": "#0C0C0C",
        },
        "light": {
            "bg0": "#FFFFFF", "bg1": "#F4F6F9",
            "panel": "#FFFFFF", "panel2": "#F8FAFC",
            "border": "#E2E8F0", "title": "#1E2A3A", "sub": "#64748B",
            "accent": "#065F46", "link": "#2563EB",
            "ok": "#10B981", "alert": "#EF4444",
            "field_bg": "#FFFFFF", "field_hover": "#F8FAFC",
            "sidebar": "#F4F6F9",
        },
        "daccord": {
            "bg0": "#0B1324", "bg1": "#111C33",
            "panel": "#111C33", "panel2": "#1E293B",
            "border": "#334155", "title": "#E2E8F0", "sub": "#9AA0A6",
            "accent": "#3B82F6", "link": "#7DD3FC",
            "ok": "#60A5FA", "alert": "#F87171",
            "field_bg": "#111C33", "field_hover": "#1E293B",
            "sidebar": "#0B1324", "sidebar_green": "#3B82F6",
        },
    }
    try:
        from ui.profile import profile_theme as _profile_theme
        from ui.profile import dialog_builder as _profile_dialog

        _orig_profile_qss = _profile_theme.build_profile_qss

        def _profile_qss(dark):
            try:
                from ui import theme_manager as _tm
                if _tm.current() == "daccord":
                    return _orig_profile_qss(True, PROFILE_THEME["daccord"])
            except Exception:
                pass
            return _orig_profile_qss(
                dark, PROFILE_THEME["dark" if dark else "light"])

        _profile_dialog.build_profile_qss = _profile_qss
    except Exception as e:
        log(f"       [profile theme] {e}")

    app.setQuitOnLastWindowClosed(False)
    log("       [OK] setQuitOnLastWindowClosed(False)")

    # ─── سحب أولي من السحابة في الخلفية (لا يُجمّد بدء التشغيل) ───
    try:
        from PyQt5.QtCore import QThread

        class _InitialSyncThread(QThread):
            def run(self):
                try:
                    from database import db_manager as _dbm
                    result = _dbm.initial_sync()
                    if result.get("error"):
                        log(f"[WARN] Initial cloud sync: {result['error']}")
                    elif result.get("ok"):
                        log("[OK] Initial cloud sync completed")
                except Exception as exc:
                    log(f"[WARN] Initial cloud sync skipped: {exc}")

        app._initial_sync_thread = _InitialSyncThread()
        app._initial_sync_thread.start()
    except Exception as _e:
        log(f"[WARN] Initial cloud sync skipped: {_e}")

    # Ensure the default admin account exists
    log("STEP 5: ensure_default_admin...")
    try:
        user_service.ensure_default_admin()
        log("       [OK] Default admin is ready")
    except Exception as e:
        log(f"       [WARN] {e}")

    # --------------------------------------------------------
    #  Login window
    # --------------------------------------------------------
    log("STEP 6: Showing the login window...")
    try:
        login = LoginWindow()
    except Exception:
        log("       [FAIL] Could not create LoginWindow:")
        traceback.print_exc()
        input("Press Enter to exit...")
        sys.exit(1)

    result = login.exec_()
    log(f"       Login window closed with result={result}")

    if result != QDialog.Accepted:
        log("Login cancelled. Exiting.")
        sys.exit(0)

    if not login.user_data:
        log("       [FAIL] No user data received!")
        QMessageBox.critical(None, "Error", "No user data was received.")
        sys.exit(1)

    username, role, full_name = login.user_data
    log(f"       [OK] User data: {username} / {role} / {full_name}")

    login.deleteLater()
    del login

    # --------------------------------------------------------
    #  Main window
    # --------------------------------------------------------
    log("STEP 7: Creating the main window...")

    try:
        if MAIN_WINDOW_HAS_PARAMS:
            window = MainWindow(
                username=username, role=role, full_name=full_name
            )
            log("       [OK] MainWindow(username, role, full_name)")
        else:
            window = MainWindow()
            log("       [OK] MainWindow() — no parameters")
    except Exception:
        log("       [FAIL] Could not create MainWindow:")
        log("=" * 60)
        traceback.print_exc()
        log("=" * 60)
        try:
            QMessageBox.critical(
                None, "Main Window Error",
                "Could not create the main window.\n\n"
                "Check the console for the full traceback."
            )
        except Exception:
            pass
        input("\nPress Enter to exit...")
        sys.exit(1)

    log("STEP 8: Showing the main window...")
    try:
        window.setAttribute(Qt.WA_DeleteOnClose, False)
        window.showMaximized()
        window.raise_()
        window.activateWindow()
        log("       [OK] Main window is visible")
    except Exception:
        log("       [FAIL] Could not show the window:")
        traceback.print_exc()
        input("Press Enter to exit...")
        sys.exit(1)

    window.destroyed.connect(app.quit)
    try:
        import atexit
        app.aboutToQuit.connect(window._stop_map_server)
        atexit.register(window._stop_map_server)
        log("       [OK] map server cleanup hooks registered")
    except Exception as e:
        log(f"       [WARN] map server cleanup hook: {e}")

    log("")
    log("=" * 60)
    log("  [OK] The application is running — do not close this console.")
    log("=" * 60)
    log("")

    sys.exit(app.exec_())

# ============================================================
#  7) Startup
# ============================================================
if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        log("\n[ERROR] Unexpected failure:")
        traceback.print_exc()
        input("\nPress Enter to exit...")
        sys.exit(1)
