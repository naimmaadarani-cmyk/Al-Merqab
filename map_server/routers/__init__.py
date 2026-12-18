# -*- coding: utf-8 -*-
"""
============================================================
  map_server.routers  —  حزمة الـ Routers
  ----------------------------------------------------------
  تُجمّع هذه الحزمة كل مسارات الـ API حسب المورد:

      • persons.py    → /api/persons/*
      • locations.py  → /api/locations/*
      • groups.py     → /api/groups/*

  كل ملف يعرّف كائنًا باسم `router` من نوع APIRouter،
  ويُسجَّل في `map_server/main.py` عبر `app.include_router`.

  بنية الملف النموذجية:
      from fastapi import APIRouter
      router = APIRouter()

      @router.get("")
      def list_xxx():
          ...

  ملاحظة: هذا الملف لا يحوي منطقًا — فقط توثيق وعلامة حزمة.
============================================================
"""

__all__ = ["persons", "locations", "groups"]