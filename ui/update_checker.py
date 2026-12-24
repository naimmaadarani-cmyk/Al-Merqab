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

REPO = "naimmaadarani-cmyk/Al-Merqab"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases"
RAW_VERSION_URL = (
    f"https://raw.githubusercontent.com/{REPO}/master/VERSION"
)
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


def _clean_tag(value) -> str:
    """يزيل بادئة v من الوسم ويعيد رقم الإصدار المجرد."""
    tag = str(value or "").strip()
    return tag[1:] if tag[:1].lower() == "v" else tag


def _result(tag, current, published="", error=None) -> dict:
    """بناء نتيجة موحّدة مع روابط لا تعتمد على API (بلا حدّ معدّل)."""
    version = _clean_tag(tag)
    tagged = f"v{version}" if version else ""
    return {
        "ok": error is None and bool(version),
        "current": current,
        "latest": version,
        "newer": bool(version) and version_tuple(version) > version_tuple(current),
        "published": published,
        "url": f"{RELEASES_URL}/tag/{tagged}" if tagged else RELEASES_URL,
        "zip_url": (
            f"https://github.com/{REPO}/releases/download/{tagged}/"
            f"Al-Merqab-{version}.zip"
            if tagged else ""
        ),
        "error": error,
    }


def _check_via_raw(current) -> dict:
    """الاحتياط: قراءة VERSION من raw.githubusercontent بلا API ولا حدّ طلبات."""
    request = urllib.request.Request(RAW_VERSION_URL, headers={
        "User-Agent": "Al-Merqab-Updater",
        "Cache-Control": "no-cache",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            text = response.read().decode("utf-8", "ignore")
    except Exception as exc:
        return _result("", current, error=f"تعذّر الاتصال بـ GitHub: {exc}")
    match = re.search(r"v?\d+(?:\.\d+){1,3}", text)
    if not match:
        return _result("", current, error="لم يُعثر على رقم إصدار في المستودع.")
    return _result(match.group(0), current)


def check() -> dict:
    """
    إرجاع:
      ok, current, latest, newer, published, url, zip_url, error
    """
    current = current_version()
    request = urllib.request.Request(API_URL, headers={
        "User-Agent": "Al-Merqab-Updater",
        "Accept": "application/vnd.github+json",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8", "ignore"))
        tag = str(data.get("tag_name") or "")
        return _result(tag, current, str(data.get("published_at") or "")[:10])
    except Exception as exc:
        # HTTP 403 غالبًا تجاوز حدّ API غير المصادَق له؛ ننتقل للملف الخام.
        fallback = _check_via_raw(current)
        if fallback["ok"]:
            return fallback
        limit = " (الحدّ اليومي لـ GitHub API)" if "403" in str(exc) or "429" in str(exc) else ""
        return _result(
            "", current,
            error=f"فشل التحقق{limit}: {exc} — {fallback.get('error') or ''}",
        )


def download(zip_url, target_path, on_progress=None):
    """تنزيل ملف الإصدار المضغوط مع إمكانية تحديث شريط/حالة التقدم."""
    urls = [zip_url]
    # إن لم يتوفر ملف الإصدار المسمّى، نرجع إلى أرشيف الوسم
    if "/releases/download/" in zip_url:
        filename = zip_url.rsplit("/", 1)[-1]
        if filename.startswith("Al-Merqab-") and filename.endswith(".zip"):
            ver = filename[len("Al-Merqab-"):-4]
            urls.append(
                f"https://github.com/{REPO}/archive/refs/tags/v{ver}.zip")
    last_exc = None
    for url in urls:
        request = urllib.request.Request(url, headers={
            "User-Agent": "Al-Merqab-Updater",
        })
        try:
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
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code not in (403, 404, 410):
                raise
    raise last_exc


__all__ = [
    "current_version", "version_tuple", "check", "download", "RELEASES_URL",
]
