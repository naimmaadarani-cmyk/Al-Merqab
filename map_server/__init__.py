# -*- coding: utf-8 -*-
"""
============================================================
  map_server  —  الحزمة الخلفية لخريطة العناوين الخارجية
  ----------------------------------------------------------
  هذه الحزمة تُغلّف خدمات المشروع (services/) كواجهة HTTP
  باستخدام FastAPI + Uvicorn، وتُشغَّل من عملية منفصلة
  (subprocess) عند ضغط زر «🌐 الخريطة (متصفح)» في PyQt5.

  البنية:
      map_server/
      ├── __init__.py          ← هذا الملف
      ├── main.py              ← تطبيق FastAPI الرئيسي
      ├── schemas.py           ← نماذج Pydantic
      ├── launcher.py          ← مشغّل uvicorn من PyQt
      ├── requirements.txt     ← متطلبات pip
      └── routers/
          ├── __init__.py
          ├── persons.py       ← /api/persons
          ├── locations.py     ← /api/locations
          └── groups.py        ← /api/groups

  الاستخدام من PyQt:
      from map_server.launcher import MapServerLauncher
      launcher = MapServerLauncher()
      launcher.start()
      webbrowser.open(launcher.url)

  التشغيل اليدوي (للتطوير):
      uvicorn map_server.main:app --reload --port 8766
      ثم افتح: http://127.0.0.1:8766/docs
============================================================
"""

__version__ = "1.0.0"
__all__ = ["main", "schemas", "launcher"]
