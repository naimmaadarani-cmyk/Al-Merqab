# -*- coding: utf-8 -*-
"""
update_helper.py — مساعد التحديث.

ينتظر خروج التطبيق، ينسخ ملفات الإصدار الجديد فوق مجلد البرنامج
(مع حماية بيانات المستخدم والبيئة الافتراضية)، ثم يعيد تشغيل التطبيق.
يُستدعى من صفحة الإعدادات نفسها، ولا يعمل بمفرده.
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

PROTECTED = {
    "venv", ".venv", "__pycache__", ".git", "node_modules",
    "local_family.db", "app_settings.json", "cloud_config.json",
    "theme_pref.json", "family_app.lock", "cloud_config.test.bak",
}


def wait_for_exit(pid):
    """انتظار خروج العملية الأم بأمان على Windows وغيره."""
    if os.name == "nt":
        try:
            import ctypes
            kernel = ctypes.windll.kernel32
            handle = kernel.OpenProcess(0x1000, False, int(pid))
            if handle:
                kernel.WaitForSingleObject(handle, 90000)
                kernel.CloseHandle(handle)
                return
        except Exception:
            pass
    for _ in range(180):
        try:
            os.kill(int(pid), 0)
        except OSError:
            return
        time.sleep(0.5)


def ignore_names(directory, names):
    return [
        name for name in names
        if name in PROTECTED
        or name.startswith(".db-")
        or name.endswith(".pyc")
    ]


def restart(project):
    creationflags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    run_bat = project / "run.bat"
    if run_bat.exists():
        subprocess.Popen(
            ["cmd", "/c", str(run_bat)], cwd=str(project),
            creationflags=creationflags)
    else:
        subprocess.Popen(
            [sys.executable, str(project / "main.pyw")], cwd=str(project),
            creationflags=creationflags)


def main():
    if len(sys.argv) < 4:
        return 1
    pid, source, project = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    wait_for_exit(pid)
    try:
        shutil.copytree(
            source, project, dirs_exist_ok=True, ignore=ignore_names)
    except Exception as exc:
        print(f"[update_helper] copy failed: {exc}")
        return 1
    shutil.rmtree(source, ignore_errors=True)
    restart(project)
    return 0


if __name__ == "__main__":
    sys.exit(main())
