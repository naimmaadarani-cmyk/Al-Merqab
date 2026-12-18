# -*- coding: utf-8 -*-
"""
============================================================
  map_server.main  —  تطبيق FastAPI الرئيسي
  ----------------------------------------------------------
  الوظائف:
      ① يُسجّل كل الـ routers (persons, locations, groups, event_layouts).
      ② يُفعّل CORS للتطوير (Vite على منفذ آخر).
      ③ يخدم ملفات الواجهة المُجمَّعة (dist/) في الإنتاج.
      ④ يوفر SPA fallback (أي مسار غير /api → index.html).
      ⑤ يوفر /api/health لفحص الحالة.
      ⑥ يخدم صفحة خريطة الفعاليات (MapLibre) عبر /event-map/{id}

  التشغيل اليدوي (للتطوير):
      cd PROJECT_ROOT
      uvicorn map_server.main:app --reload --port 8766
      ثم افتح: http://127.0.0.1:8766/docs

  التشغيل من PyQt:
      from map_server.launcher import MapServerLauncher
      MapServerLauncher().start()
============================================================
"""

import sys
from pathlib import Path

# ═══════════════════════════════════════════════════════════
#  ضبط sys.path — يجب أن يكون قبل أي استيراد من المشروع
# ═══════════════════════════════════════════════════════════
# هذا الملف في: PROJECT_ROOT/map_server/main.py
# PROJECT_ROOT = parent.parent
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ═══════════════════════════════════════════════════════════
#  الاستيرادات
# ═══════════════════════════════════════════════════════════
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse

# تم إضافة event_layouts هنا
from map_server.routers import persons, locations, groups, event_layouts


# ═══════════════════════════════════════════════════════════
#  إنشاء التطبيق
# ═══════════════════════════════════════════════════════════
app = FastAPI(
    title="Family Map API",
    description=(
        "خادم خريطة العناوين العائلية — يُغلّف "
        "`location_service` و `person_service` كواجهة HTTP."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


# ═══════════════════════════════════════════════════════════
#  CORS — للسماح لـ Vite dev server بالاتصال أثناء التطوير
# ═══════════════════════════════════════════════════════════
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # للتطوير فقط — في الإنتاج: ["http://127.0.0.1:8766"]
    allow_credentials=False,  # لا نحتاج cookies
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════
#  تسجيل الـ Routers
# ═══════════════════════════════════════════════════════════
app.include_router(
    persons.router,
    prefix="/api/persons",
    tags=["Persons"],
)
app.include_router(
    locations.router,
    prefix="/api/locations",
    tags=["Locations"],
)
app.include_router(
    groups.router,
    prefix="/api/groups",
    tags=["Groups"],
)
# تسجيل راوتر مخططات الفعاليات الجديد
app.include_router(
    event_layouts.router,
    prefix="/api/event-layouts",
    tags=["EventLayouts"],
)


# ═══════════════════════════════════════════════════════════
#  System endpoints
# ═══════════════════════════════════════════════════════════
@app.get("/api/health", tags=["System"])
def health_check():
    """فحص سريع لحالة الخادم — يُستخدم من PyQt للتحقق من الجاهزية."""
    return {
        "status": "ok",
        "service": "family-map",
        "version": "1.0.0",
    }


# ═══════════════════════════════════════════════════════════
#  خدمة صفحة خريطة الفعاليات (MapLibre + OpenFreeMap)
# ═══════════════════════════════════════════════════════════
@app.get("/event-map/{event_id}", response_class=HTMLResponse, include_in_schema=False)
def serve_event_map(event_id: int):
    """
    يخدم ملف HTML الخاص بخريطة الفعاليات ثلاثية الأبعاد.
    الملف يجب أن يكون في: map_server/templates/event_map.html
    """
    html_path = PROJECT_ROOT / "map_server" / "templates" / "event_map.html"
    if html_path.exists():
        return html_path.read_text(encoding="utf-8")
    
    return HTMLResponse(
        content="""
        <div style="font-family:sans-serif; padding:50px; text-align:center;">
            <h1 style="color:#EF4444;">⚠️ ملف الخريطة غير موجود</h1>
            <p>يرجى التأكد من وجود الملف في المسار:</p>
            <code style="background:#F1F5F9; padding:10px; border-radius:5px;">
                map_server/templates/event_map.html
            </code>
        </div>
        """, 
        status_code=404
    )


# ═══════════════════════════════════════════════════════════
#  خدمة ملفات الواجهة (dist/) — للإنتاج
# ═══════════════════════════════════════════════════════════
FRONTEND_DIST = PROJECT_ROOT / "map_frontend" / "dist"

# نتحقق من وجود dist/ قبل mount — حتى لا يفشل الاستيراد في مرحلة التطوير
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():

    # خدمة الأصول الثابتة (JS/CSS/صور) من dist/assets/
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=str(assets_dir)),
            name="assets",
        )

    # خدمة الصور والأيقونات في جذر dist/
    @app.get("/favicon.ico", include_in_schema=False)
    def favicon():
        fav = FRONTEND_DIST / "favicon.ico"
        if fav.exists():
            return FileResponse(str(fav))
        return JSONResponse({"detail": "no favicon"}, status_code=404)

    # الصفحة الرئيسية
    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(str(FRONTEND_DIST / "index.html"))

    # SPA fallback — أي مسار غير /api يُعاد توجيهه إلى index.html
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        # لا نُدخل أنفسنا في حلقات مع /api أو /docs أو /event-map
        if full_path.startswith(("api/", "docs", "redoc", "openapi.json", "event-map/")):
            return JSONResponse({"detail": "Not Found"}, status_code=404)

        # إن كان الملف موجودًا فعليًا → نخدمه
        candidate = FRONTEND_DIST / full_path
        if candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))

        # وإلا → index.html (Vue Router سيتعامل معه)
        return FileResponse(str(FRONTEND_DIST / "index.html"))

else:
    # ─── لم تُبنَ الواجهة بعد (وضع التطوير) ───
    @app.get("/", include_in_schema=False)
    def dev_placeholder():
        """صفحة مؤقتة عند غياب dist/ — تظهر حتى نبني الواجهة."""
        return JSONResponse({
            "message": "🌐 خادم الخريطة يعمل",
            "status": "development",
            "note": "الواجهة الأمامية لم تُبنَ بعد.",
            "next_steps": [
                "1) cd map_frontend",
                "2) npm install",
                "3) npm run dev  →  http://localhost:5173",
                "أو للإنتاج:",
                "4) npm run build  →  ينشئ dist/",
                "5) أعد تشغيل هذا الخادم",
            ],
            "docs": "/docs",
        })


# ═══════════════════════════════════════════════════════════
#  نقطة التشغيل المباشر (اختياري)
# ═══════════════════════════════════════════════════════════
if __name__ == "__main__":
    # يسمح بـ: python -m map_server.main
    # لكن الطريقة الأفضل: python -m map_server.launcher
    import uvicorn

    print("=" * 60)
    print("🚀 تشغيل خادم الخريطة (وضع مباشر)")
    print("=" * 60)
    print(f"   PROJECT_ROOT : {PROJECT_ROOT}")
    print(f"   FRONTEND_DIST: {FRONTEND_DIST}")
    print(f"   dist/ موجود؟ : {FRONTEND_DIST.exists()}")
    print()
    print("   الصفحة الرئيسية: http://127.0.0.1:8766/")
    print("   Swagger UI:      http://127.0.0.1:8766/docs")
    print()
    print("   اضغط Ctrl+C للإيقاف")
    print("=" * 60)

    uvicorn.run(
        "map_server.main:app",
        host="127.0.0.1",
        port=8766,
        reload=False,
        log_level="info",
    )
