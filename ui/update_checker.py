# -*- coding: utf-8 -*-
"""
update_checker.py — فحص أحدث إصدار من GitHub دون تعديل أي ملف.

لا يثبّت ولا يستبدل شيئًا؛ يعرض فقط ما إذا كان هناك إصدار جديد
ويرجع رابط صفحة التحميل لفتحه في المتصفح.
"""

import json
import re
import urllib.error
import urllib.request
from pathlib import Path

REPO = "naimmaadarani-cmyk/jozoor"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases"
TIMEOUT = 8


def current_version() -> str:
    """رقم الإصدار المحلي من ملف VERSION في جذر المشروع."""
    path = Path(__file__).resolve().parent.parent / "VERSION"
    try:
        if path.exists():
            value = path.read_text(encoding="utf-8").strip()
            if value:
                return value
    except Exception:
        pass
    return "1.0.6"


def version_tuple(value) -> tuple:
    """تحويل 'v1.0.7' إلى (1, 0, 7) للمقارنة العددية."""
    parts = re.findall(r"\d+", str(value))
    return tuple(int(part) for part in parts[:3]) or (0, 0, 0)


def check() -> dict:
    """
    إرجاع:
      ok, current, latest, newer, published, url, error
    """
    current = current_version()
    request = urllib.request.Request(API_URL, headers={
        "User-Agent": "Al-Merqab-Updater",
        "Accept": "application/vnd.github+json",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8", "ignore"))
    except urllib.error.HTTPError as exc:
        return {
            "ok": False, "current": current, "latest": "", "newer": False,
            "published": "", "url": RELEASES_URL, "zip_url": "",
            "error": f"استجابة GitHub: HTTP {exc.code}",
        }
    except Exception as exc:
        return {
            "ok": False, "current": current, "latest": "", "newer": False,
            "published": "", "url": RELEASES_URL, "zip_url": "",
            "error": f"تعذّر الاتصال بـ GitHub: {exc}",
        }

    tag = str(data.get("tag_name") or "")
    latest = tag[1:] if tag[:1].lower() == "v" else tag
    published = str(data.get("published_at") or "")[:10]
    newer = bool(latest) and version_tuple(latest) > version_tuple(current)
    return {
        "ok": True,
        "current": current,
        "latest": latest,
        "newer": newer,
        "published": published,
        "url": str(data.get("html_url") or RELEASES_URL),
        "zip_url": str(data.get("zipball_url") or ""),
        "error": None,
    }


def download(zip_url, target_path, on_progress=None):
    """تنزيل ملف الإصدار المضغوط مع إمكانية تحديث شريط/حالة التقدم."""
    request = urllib.request.Request(zip_url, headers={
        "User-Agent": "Al-Merqab-Updater",
    })
    with urllib.request.urlopen(request, timeout=90) as response:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        with open(target_path, "wb") as handle:
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                handle.write(chunk)
                done += len(chunk)
                if on_progress is not None:
                    on_progress(done, total)
    return target_path


__all__ = [
    "current_version", "version_tuple", "check", "download", "RELEASES_URL",
]
