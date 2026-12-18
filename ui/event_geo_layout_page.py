# -*- coding: utf-8 -*-
"""
============================================================
  ui/event_geo_layout_page.py
  ----------------------------------------------------------
  صفحة 📐 تنظيم الفعاليات الجغرافي (Leaflet + Tabler Icons)
  🆕 دعم الثيمات الديناميكية (فاتح / داكن / فخم) عبر COLORS المركزي.
============================================================
"""

import json
import os
import re
import tempfile
import pathlib

from PyQt5.QtCore import (
    Qt, QObject, pyqtSignal, pyqtSlot, QUrl, QTimer, QEvent,
)
from PyQt5.QtGui import (
    QColor, QGuiApplication, QKeySequence, QFontMetrics, QFont
)
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QMessageBox, QDialog, QLineEdit, QApplication,
    QShortcut, QSizePolicy,
)

try:
    from PyQt5.QtWebEngineWidgets import (
        QWebEngineView, QWebEngineSettings, QWebEnginePage,
    )
    from PyQt5.QtWebChannel import QWebChannel
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False
    QWebEngineView = None
    QWebEngineSettings = None
    QWebEnginePage = None
    QWebChannel = None

if HAS_WEBENGINE:
    class SilentWebPage(QWebEnginePage):
        def javaScriptAlert(self, securityOrigin, msg):
            print(f"[Leaflet Alert Suppressed] {msg}")

from database.db_manager import db
from services.event_service import event_service

# 🆕 استيراد الألوان من الملف المركزي (يدعم كل الثيمات ديناميكياً)
from ui.main_window_utils import COLORS, apply_local_style

FONT_FAMILY = "Segoe UI"

def fs(s): return round(s * 1.5)

def _btn_qss(bg, h, p, pad="12px 22px"):
    txt_color = COLORS['text'] if bg == COLORS['bg'] else "white"
    return f"""
        QPushButton {{
            background-color: {bg}; color: {txt_color};
            border: none; border-radius: 10px;
            padding: {pad};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(10)}px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {h}; }}
        QPushButton:pressed {{ background-color: {p}; }}
        QPushButton:disabled {{
            background-color: {COLORS['border']}; color: {COLORS['text_light']};
        }}
    """

def _table_qss():
    return f"""
        QTableWidget {{
            background: {COLORS['card']};
            alternate-background-color: {COLORS['bg']};
            border: 1px solid {COLORS['border']};
            border-radius: 14px;
            gridline-color: {COLORS['border']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px;
            selection-background-color: {COLORS['primary_light']};
            selection-color: {COLORS['text']};
            outline: none;
        }}
        QHeaderView::section {{
            background: {COLORS['primary']};
            color: white;
            padding: 16px 12px;
            border: none;
            border-right: 1px solid {COLORS['border']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px; font-weight: bold;
        }}
        QTableWidget::item {{
            padding: 12px 16px;
            border-bottom: 1px solid {COLORS['border']};
        }}
        QTableWidget::item:selected {{
            background: {COLORS['primary_light']};
            color: {COLORS['text']};
        }}
    """

def _scrollbar_qss():
    return f"""
        QScrollBar:vertical {{
            background: {COLORS['bg']};
            width: 10px; border-radius: 5px; margin: 2px;
        }}
        QScrollBar::handle:vertical {{
            background: {COLORS['text_light']};
            border-radius: 5px; min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {COLORS['text_muted']};
        }}
        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{ height: 0px; }}
    """

# ============================================================
# استخراج الأيقونات
# ============================================================
def get_all_tabler_icons():
    base_dir = pathlib.Path(__file__).resolve().parent.parent
    css_path = base_dir / "node_modules" / "@tabler" / "icons-webfont" / "dist" / "tabler-icons.min.css"

    blacklist = {
        'cross', 'church', 'jewish', 'menorah', 'torah', 'synagogue',
        'mosque', 'islam', 'muslim', 'quran', 'mecca', 'kaaba',
        'ramadan', 'bible', 'christ', 'catholic', 'vatican',
        'buddha', 'shinto', 'ankh', 'pray', 'prayer', 'religion',
        'sikh', 'khanda', 'bahai', 'pagan', 'star-and-crescent'
    }
    icons = []
    try:
        if css_path.exists():
            with open(css_path, "r", encoding="utf-8") as f:
                css_content = f.read()
            matches = re.findall(r'\.ti-([a-z0-9-]+):before', css_content)
            for m in matches:
                words = m.split('-')
                if not any(w in blacklist for w in words):
                    icons.append(m)
    except Exception as e:
        print(f"Error reading Tabler CSS: {e}")

    if not icons:
        icons = [
            'car', 'bus', 'ambulance', 'truck', 'bike', 'walk',
            'arrow-right', 'arrow-left', 'arrow-up', 'arrow-down',
            'alert-triangle', 'traffic-cone', 'microphone', 'speakerphone',
            'volume', 'camera', 'video', 'bulb', 'lamp', 'screen-share',
            'headphones', 'chair', 'armchair', 'tent', 'building-community',
            'user', 'users', 'man', 'woman', 'wheelchair',
            'first-aid-kit', 'fire-extinguisher', 'wc', 'tools-kitchen-2', 'flag',
            'confetti', 'ticket', 'calendar-event', 'music', 'sparkles',
            'barrier-block', 'sofa', 'bed', 'table', 'star', 'parking'
        ]
    return sorted(list(set(icons)))

# ============================================================
# خدمة قاعدة البيانات
# ============================================================
class GeoLayoutService:
    _table_ready = False
    def ensure_table(self):
        if self._table_ready: return
        try:
            db.execute("""
                CREATE TABLE IF NOT EXISTS event_geo_layouts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id INTEGER UNIQUE NOT NULL,
                    geojson_content TEXT,
                    updated_at TEXT,
                    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
                )
            """)
            self._table_ready = True
        except Exception as e:
            print(f"[geo_layout_service] ensure_table: {e}")

    def get_geojson(self, event_id):
        if not event_id: return ""
        try:
            row = db.fetch_one("SELECT geojson_content FROM event_geo_layouts WHERE event_id=?", (event_id,))
            return (row or {}).get("geojson_content") or ""
        except Exception as e:
            print(f"[geo_layout_service] get_geojson: {e}")
            return ""

    def has_layout(self, event_id):
        if not event_id: return False
        try:
            row = db.fetch_one("SELECT 1 AS x FROM event_geo_layouts WHERE event_id=? AND geojson_content IS NOT NULL AND geojson_content <> '' LIMIT 1", (event_id,))
            return row is not None
        except: return False

    def save_geojson(self, event_id, geojson):
        if not event_id: return False
        self.ensure_table()
        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            existing = db.fetch_one("SELECT id FROM event_geo_layouts WHERE event_id=?", (event_id,))
            if existing:
                db.execute("UPDATE event_geo_layouts SET geojson_content=?, updated_at=? WHERE event_id=?", (geojson, now, event_id))
            else:
                db.execute("INSERT INTO event_geo_layouts (event_id, geojson_content, updated_at) VALUES (?, ?, ?)", (event_id, geojson, now))
            return True
        except Exception as e:
            print(f"[geo_layout_service] save_geojson: {e}")
            return False

    def delete_geojson(self, event_id):
        if not event_id: return False
        try:
            db.execute("DELETE FROM event_geo_layouts WHERE event_id=?", (event_id,))
            return True
        except Exception as e:
            print(f"[geo_layout_service] delete_geojson: {e}")
            return False

geo_layout_service = GeoLayoutService()

class _GeoLayoutBridge(QObject):
    save_requested = pyqtSignal(str)

    @pyqtSlot(str)
    def onSave(self, geojson):
        try:
            self.save_requested.emit(geojson or "")
        except Exception as e:
            print(f"[bridge.onSave] {e}")

# ============================================================
# نافذة تعديل المخطط (الخريطة)
# ============================================================
class GeoLayoutEditorDialog(QDialog):
    def __init__(self, parent=None, event_id=None, event_title=""):
        super().__init__(parent)
        self.event_id = event_id
        self.event_title = event_title or f"فعالية #{event_id}"
        self._temp_html_path = None

        self.setWindowTitle(f"🗺️ مخطط: {self.event_title}")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint)
        apply_local_style(self, f"background-color: {COLORS['bg']};")
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(int(screen.width() * 0.92), int(screen.height() * 0.92))
        self.setMinimumSize(1280, 820)
        try:
            self.showMaximized()
        except: pass

        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        if not HAS_WEBENGINE:
            fallback = QLabel("⚠️ QtWebEngine غير متاح.")
            fallback.setAlignment(Qt.AlignCenter)
            apply_local_style(fallback, f"color: {COLORS['text']}; font-family: '{FONT_FAMILY}'; font-size: 20px;")
            root.addWidget(fallback, 1)
            return

        self.web = QWebEngineView()
        self.web.setPage(SilentWebPage(self.web))
        self.web.setZoomFactor(1.2)
        self.web.setContextMenuPolicy(Qt.NoContextMenu)

        try:
            self.web.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
            self.web.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)
            self.web.settings().setAttribute(QWebEngineSettings.JavascriptCanOpenWindows, True)
        except: pass

        self._bridge = _GeoLayoutBridge()
        self._bridge.save_requested.connect(self._on_save_from_js)
        self._channel = QWebChannel()
        self._channel.registerObject("bridge", self._bridge)
        self.web.page().setWebChannel(self._channel)

        initial_geojson = ""
        try:
            initial_geojson = geo_layout_service.get_geojson(self.event_id) or ""
        except: pass

        self._load_wrapper(initial_geojson)
        root.addWidget(self.web, 1)

        self.shortcut_save = QShortcut(QKeySequence("Ctrl+S"), self)
        self.shortcut_save.activated.connect(self._request_save)

    def _load_wrapper(self, initial_geojson):
        initial_geojson_json = json.dumps(initial_geojson or "", ensure_ascii=False)
        all_icons = get_all_tabler_icons()
        all_icons_json = json.dumps(all_icons)

        # 🆕 دمج ألوان الثيم في كود HTML/CSS للخريطة
        html = f"""<!DOCTYPE html>
<html dir="ltr">
<head>
<meta charset="utf-8">
<title>Geo Layout</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@tabler/icons-webfont@3.55.0/dist/tabler-icons.min.css" />
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<link rel="stylesheet" href="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.css" />
<style>
    body, html {{ margin: 0; padding: 0; height: 100%; font-family: "Segoe UI", sans-serif; overflow: hidden; background: {COLORS['bg']}; }}

    #map {{ position: absolute; top: 50px; left: 0; right: 320px; bottom: 0; z-index: 1; }}

    .top-toolbar {{
        position: absolute; top: 0; left: 0; right: 320px; height: 50px;
        background: {COLORS['card']}; z-index: 1000; display: flex; align-items: center;
        padding: 0 15px; gap: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        border-bottom: 1px solid {COLORS['border']};
    }}
    .top-toolbar button {{
        background: {COLORS['bg']}; border: 1px solid {COLORS['border']}; border-radius: 8px;
        padding: 6px 12px; cursor: pointer; font-weight: bold; font-size: 14px;
        display: flex; align-items: center; gap: 6px; color: {COLORS['text']};
    }}
    .top-toolbar button:hover {{ background: {COLORS['border']}; }}
    .top-toolbar button.active {{ background: {COLORS['primary']}; color: white; border-color: {COLORS['primary']}; }}
    .top-toolbar i {{ font-size: 18px; }}
    .btn-delete-selected {{
        margin-right: auto; background: {COLORS.get('danger_light', '#FEE2E2')} !important; color: {COLORS['danger']} !important; border-color: {COLORS['danger']} !important;
    }}
    .btn-delete-selected:hover {{ background: {COLORS['danger']} !important; color: white !important; }}

    .toolbar-checkbox {{
        display: flex; align-items: center; gap: 5px; font-weight: bold; font-size: 13px; color: {COLORS['text_muted']}; cursor: pointer;
    }}

    .sidebar-right {{
        position: absolute; top: 0; right: 0; bottom: 0; width: 320px;
        background: {COLORS['card']}; z-index: 1000; box-shadow: -2px 0 10px rgba(0,0,0,0.1);
        display: flex; flex-direction: column; border-left: 1px solid {COLORS['border']};
    }}

    .sidebar-header {{
        background: {COLORS['sidebar']}; color: white; padding: 15px;
        text-align: center; font-weight: bold; font-size: 18px;
    }}

    .search-container {{ padding: 10px 15px; background: {COLORS['bg']}; border-bottom: 1px solid {COLORS['border']}; display: flex; flex-direction: column; gap: 8px; }}
    .search-container input {{
        width: 100%; padding: 10px; border: 1px solid {COLORS['border']};
        border-radius: 8px; font-size: 15px; outline: none; box-sizing: border-box;
        background: {COLORS['card']}; color: {COLORS['text']};
    }}
    .search-container input:focus {{ border-color: {COLORS['primary']}; }}

    .btn-show-all {{
        background: {COLORS['border']}; border: none; padding: 8px; border-radius: 8px;
        cursor: pointer; font-weight: bold; color: {COLORS['text']}; font-size: 13px;
    }}
    .btn-show-all:hover {{ background: {COLORS['text_light']}; color: white; }}

    .tools-container {{
        padding: 12px 15px; border-bottom: 1px solid {COLORS['border']}; display: flex;
        flex-direction: column; gap: 12px; background: {COLORS['card']};
    }}
    .tool-row {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; }}
    .tool-label {{ font-size: 13px; font-weight: bold; color: {COLORS['text_muted']}; width: 40px; }}

    .color-picker-wrapper {{ display: flex; align-items: center; gap: 8px; flex: 1; }}
    .color-picker-wrapper input[type="color"] {{
        width: 32px; height: 32px; padding: 0; border: 2px solid {COLORS['border']}; border-radius: 50%; cursor: pointer;
        background: {COLORS['card']}; overflow: hidden;
    }}
    .color-picker-wrapper input[type="color"]::-webkit-color-swatch-wrapper {{ padding: 0; }}
    .color-picker-wrapper input[type="color"]::-webkit-color-swatch {{ border: none; border-radius: 50%; }}

    .size-slider-wrapper {{ display: flex; align-items: center; gap: 10px; flex: 1; }}
    .size-slider-wrapper input[type="range"] {{
        flex: 1; height: 6px; border-radius: 3px; background: {COLORS['border']}; outline: none; -webkit-appearance: none;
    }}
    .size-slider-wrapper input[type="range"]::-webkit-slider-thumb {{
        -webkit-appearance: none; width: 18px; height: 18px; border-radius: 50%;
        background: {COLORS['primary']}; cursor: pointer; border: 2px solid white; box-shadow: 0 1px 3px rgba(0,0,0,0.3);
    }}
    .size-val {{ font-size: 12px; font-weight: bold; color: {COLORS['primary']}; width: 25px; text-align: center; }}

    .sidebar-content {{ padding: 15px; overflow-y: auto; flex: 1; }}

    .section-title {{
        font-size: 14px; color: {COLORS['text_muted']}; margin-bottom: 10px;
        font-weight: bold; border-bottom: 1px solid {COLORS['border']}; padding-bottom: 5px;
        display: flex; justify-content: space-between; margin-top: 15px;
    }}

    .control-btn {{
        background: {COLORS['bg']}; color: {COLORS['text']}; border: 1px solid {COLORS['border']};
        border-radius: 10px; padding: 12px; width: 100%; cursor: pointer;
        font-weight: bold; font-size: 15px; margin-bottom: 10px;
        display: flex; align-items: center; justify-content: center; gap: 8px;
        transition: all 0.2s; font-family: "Segoe UI";
    }}
    .control-btn:hover {{ background: {COLORS['border']}; }}
    .control-btn.active {{ background: {COLORS['primary']}; color: white; border-color: {COLORS['primary']}; }}
    .control-btn.upload {{ background: {COLORS['success']}; color: white; border-color: {COLORS['success']}; }}
    .control-btn.upload:hover {{ background: {COLORS['success_hover']}; }}

    .symbols-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }}

    .symbol-item {{
        background: {COLORS['bg']}; border: 1px solid {COLORS['border']}; border-radius: 8px;
        padding: 8px 0; text-align: center; cursor: grab; transition: all 0.2s;
        display: flex; flex-direction: column; align-items: center; justify-content: center;
        user-select: none; height: 45px; position: relative;
    }}
    .symbol-item:hover {{ background: {COLORS['border']}; border-color: {COLORS['text_light']}; transform: scale(1.05); }}
    .symbol-item:active {{ cursor: grabbing; }}
    .symbol-item i {{ font-size: 26px; color: {COLORS['text']}; }}

    .symbol-item .tooltip-text {{
        visibility: hidden; width: 120px; background-color: {COLORS['text']}; color: {COLORS['bg']};
        text-align: center; border-radius: 6px; padding: 5px 0; position: absolute;
        z-index: 1; bottom: 125%; left: 50%; margin-left: -60px; opacity: 0;
        transition: opacity 0.3s; font-size: 12px; font-family: "Segoe UI";
    }}
    .symbol-item:hover .tooltip-text {{ visibility: visible; opacity: 1; }}

    .sidebar-left {{
        position: absolute; bottom: 30px; left: 15px; z-index: 1000;
        display: flex; flex-direction: column; gap: 10px;
    }}

    .d-pad {{
        background: {COLORS['card']}; border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2); display: flex;
        flex-direction: column; align-items: center; padding: 5px;
        border: 1px solid {COLORS['border']};
    }}
    .d-pad-row {{ display: flex; gap: 2px; }}
    .d-pad button {{ width: 40px; height: 40px; border: none; background: transparent; font-size: 20px; color: {COLORS['text']}; cursor: pointer; border-radius: 8px; }}
    .d-pad button:hover {{ background: {COLORS['border']}; color: {COLORS['primary']}; }}

    .leaflet-draw-toolbar {{ display: none !important; }}
    .custom-text-icon {{ background: transparent; border: none; }}
    .emoji-icon {{ background: transparent; border: none; font-size: 28px; text-shadow: 1px 1px 3px white; display: flex; align-items: center; justify-content: center; }}
    .map-tabler-icon {{ background: transparent; border: none; display: flex; align-items: center; justify-content: center; }}
    .map-tabler-icon i {{ text-shadow: 1px 1px 2px {COLORS['card']}; }}

    .selected-layer {{
        box-shadow: 0 0 0 3px {COLORS['primary']}, 0 0 10px {COLORS['primary']};
        border-radius: 50%;
    }}
</style>
</head>
<body>
<div class="top-toolbar">
    <button onclick="triggerDraw('rectangle')" id="btn-draw-rect"><i class="ti ti-square"></i> مستطيل</button>
    <button onclick="triggerDraw('circle')" id="btn-draw-circle"><i class="ti ti-circle"></i> دائرة</button>
    <button onclick="triggerDraw('polygon')" id="btn-draw-poly"><i class="ti ti-triangle"></i> مثلث</button>
    <button onclick="triggerDraw('polyline')" id="btn-draw-line"><i class="ti ti-line"></i> خط</button>
    <button onclick="triggerFreehand()" id="btn-draw-pencil" style="background:{COLORS.get('warning_light', '#FEF3C7')}; color:{COLORS['warning']}; border-color:{COLORS['warning']};"><i class="ti ti-pencil"></i> قلم رصاص</button>

    <label class="toolbar-checkbox">
        <input type="checkbox" id="fillShapes"> ملء الشكل
    </label>
    <button class="btn-delete-selected" onclick="deleteSelectedLayer()"><i class="ti ti-trash"></i> حذف المحدد</button>
</div>

<div id="map"></div>

<div class="sidebar-left">
    <div class="d-pad">
        <div class="d-pad-row"><button onclick="map.panBy([0, -250])">▲</button></div>
        <div class="d-pad-row">
            <button onclick="map.panBy([-250, 0])">◀</button>
            <button onclick="map.panBy([250, 0])">▶</button>
        </div>
        <div class="d-pad-row"><button onclick="map.panBy([0, 250])">▼</button></div>
    </div>
</div>

<div class="sidebar-right">
    <div class="sidebar-header">📐 مكتبة الرموز</div>

    <div class="search-container">
        <input type="text" id="symbolSearch" placeholder="ابحث بالعربي أو الإنجليزي..." onkeyup="filterSymbols()">
        <button class="btn-show-all" onclick="showAllIcons()">عرض كل الأيقونات ({len(all_icons)})</button>
    </div>

    <div class="tools-container">
        <div class="tool-row">
            <span class="tool-label">اللون:</span>
            <div class="color-picker-wrapper">
                <input type="color" id="colorPicker" value="{COLORS['primary']}" onchange="updateCurrentStyle()">
                <span style="font-size:12px; color:{COLORS['text_muted']};" id="colorValue">{COLORS['primary']}</span>
            </div>
        </div>
        <div class="tool-row">
            <span class="tool-label">الحجم:</span>
            <div class="size-slider-wrapper">
                <input type="range" id="sizeSlider" min="16" max="100" value="30" oninput="updateCurrentStyle()">
                <span class="size-val" id="sizeValue">30</span>
            </div>
        </div>
    </div>

    <div class="sidebar-content" id="sidebarContent">
        <button id="btn-normal" class="control-btn active" onclick="resetTool()">
            <i class="ti ti-hand-stop" style="font-size:18px;"></i> مؤشر عادي
        </button>

        <button class="control-btn upload" onclick="document.getElementById('imageUpload').click()">
            <i class="ti ti-upload" style="font-size:18px;"></i> جلب صورة من الجهاز
        </button>
        <input type="file" id="imageUpload" accept="image/*" style="display:none" onchange="handleImageUpload(event)">

        <div class="section-title" id="grid-title">الرموز الشائعة</div>
        <div class="symbols-grid" id="symbolsGrid"></div>

        <div class="section-title" id="custom-section-title" style="display:none;">صورك المخصصة</div>
        <div class="symbols-grid" id="custom-symbols-grid"></div>
    </div>
</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.js"></script>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
<script>
    const REFERENCE_ZOOM = 16;
    var map = L.map('map', {{ zoomControl: false }}).setView([33.77412, 35.90133], 16);
    map.on('contextmenu', function(e) {{
        if (!e.originalEvent.target.closest('.leaflet-marker-icon') && !e.originalEvent.target.closest('path')) {{
            L.DomEvent.preventDefault(e);
        }}
    }});

    L.control.zoom({{ position: 'bottomright' }}).addTo(map);

    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
        attribution: '&copy; OpenStreetMap contributors'
    }}).addTo(map);

    var drawnItems = new L.FeatureGroup();
    map.addLayer(drawnItems);

    var drawControl = new L.Control.Draw({{
        edit: {{ featureGroup: drawnItems }},
        draw: {{
            polygon: {{ allowIntersection: false, shapeOptions: {{ color: '{COLORS['primary']}' }} }},
            polyline: {{ shapeOptions: {{ color: '{COLORS['danger']}', weight: 5 }} }},
            rectangle: {{ shapeOptions: {{ color: '{COLORS['success']}' }} }},
            circle: {{ shapeOptions: {{ color: '{COLORS['warning']}' }} }},
            marker: false, circlemarker: false
        }}
    }});
    map.addControl(drawControl);

    var currentColor = document.getElementById('colorPicker').value;
    var currentSize = parseInt(document.getElementById('sizeSlider').value);
    var currentTool = null;
    var isContinuous = false;
    var selectedLayer = null;
    var clickTimer = null;
    var isDrawingFreehand = false;
    var freehandPolyline = null;

    function overrideToGeoJSON(layer) {{
        var orig = layer.toGeoJSON;
        layer.toGeoJSON = function(precision) {{
            var geojson = orig.call(this, precision);
            geojson.properties = geojson.properties || {{}};
            geojson.properties.customType = this._customType;
            geojson.properties.customColor = this._customColor;
            geojson.properties.customSize = this._customSize;
            geojson.properties.customIcon = this._customIcon;
            geojson.properties.customText = this._customText;
            geojson.properties.customImage = this._customImage;
            if (this instanceof L.Circle) {{
                geojson.properties.radius = this.getRadius();
            }}
            return geojson;
        }};
    }}

    function updateScales() {{
        var scaleFactor = Math.pow(2, map.getZoom() - REFERENCE_ZOOM);
        drawnItems.eachLayer(function(layer) {{
            if (layer instanceof L.Marker) {{
                updateMarkerIcon(layer);
            }} else if (layer instanceof L.Path) {{
                var baseWeight = Math.max(1, ((layer._customSize || 30) / 10) * scaleFactor);
                if (layer === selectedLayer) {{
                    layer.setStyle({{ weight: baseWeight + 2, dashArray: '5, 5' }});
                }} else {{
                    layer.setStyle({{ weight: baseWeight, dashArray: null }});
                }}
            }}
        }});
    }}

    map.on('zoomend', updateScales);

    function updateCurrentStyle() {{
        currentColor = document.getElementById('colorPicker').value;
        currentSize = parseInt(document.getElementById('sizeSlider').value);
        document.getElementById('sizeValue').innerText = currentSize;
        document.getElementById('colorValue').innerText = currentColor;

        if (selectedLayer) {{
            if (selectedLayer instanceof L.Marker) {{
                selectedLayer._customColor = currentColor;
                selectedLayer._customSize = currentSize;
                updateMarkerIcon(selectedLayer);
            }} else if (selectedLayer instanceof L.Path) {{
                var isFilled = document.getElementById('fillShapes').checked;
                selectedLayer.options.color = currentColor;
                selectedLayer.options.fillColor = currentColor;
                selectedLayer.options.fill = isFilled;
                selectedLayer._customColor = currentColor;
                selectedLayer._customSize = currentSize;
                var scaleFactor = Math.pow(2, map.getZoom() - REFERENCE_ZOOM);
                var newWeight = Math.max(1, (currentSize / 10) * scaleFactor);
                selectedLayer.setStyle({{ color: currentColor, fillColor: currentColor, fill: isFilled, weight: newWeight }});
            }}
        }}
    }}

    function updateMarkerIcon(marker) {{
        var scaleFactor = Math.pow(2, map.getZoom() - REFERENCE_ZOOM);
        var actualSize = (marker._customSize || 30) * scaleFactor;
        var color = marker._customColor || '{COLORS['primary']}';

        if (marker._customType === 'tabler') {{
            var iconHtml = `<div style="font-size: ${{actualSize}}px; color: ${{color}}; text-shadow: 1px 1px 3px {COLORS['card']};"><i class="ti ti-${{marker._customIcon}}"></i></div>`;
            marker.setIcon(L.divIcon({{ className: 'map-tabler-icon', html: iconHtml, iconSize: [actualSize+10, actualSize+10], iconAnchor: [(actualSize+10)/2, (actualSize+10)/2] }}));
        }} else if (marker._customType === 'text') {{
            var iconHtml = `<div style="color: ${{color}}; font-weight: bold; font-size: ${{actualSize}}px; white-space: nowrap; background: {COLORS['card']}; padding: 6px 12px; border-radius: 8px; border: 1px solid {COLORS['border']}; box-shadow: 0 2px 6px rgba(0,0,0,0.15);">${{marker._customText}}</div>`;
            marker.setIcon(L.divIcon({{ className: 'custom-text-icon', html: iconHtml, iconSize: [marker._customText.length * actualSize * 0.8, actualSize+20], iconAnchor: [marker._customText.length * actualSize * 0.4, (actualSize+20)/2] }}));
        }} else if (marker._customType === 'custom_img') {{
            marker.setIcon(L.icon({{ iconUrl: marker._customImage, iconSize: [actualSize, actualSize], iconAnchor: [actualSize/2, actualSize/2] }}));
        }}
    }}

    function selectLayer(layer) {{
        if (selectedLayer) {{
            if (selectedLayer instanceof L.Marker) {{
                var el = selectedLayer.getElement();
                if (el) el.classList.remove('selected-layer');
            }} else if (selectedLayer instanceof L.Path) {{
                var scaleFactor = Math.pow(2, map.getZoom() - REFERENCE_ZOOM);
                var baseWeight = Math.max(1, ((selectedLayer._customSize || 30) / 10) * scaleFactor);
                selectedLayer.setStyle({{ dashArray: null, weight: baseWeight }});
            }}
        }}

        selectedLayer = layer;
        if (layer instanceof L.Marker) {{
            var el = layer.getElement();
            if (el) el.classList.add('selected-layer');
            document.getElementById('colorPicker').value = layer._customColor || '{COLORS['primary']}';
            document.getElementById('sizeSlider').value = layer._customSize || 30;
            updateCurrentStyle();
        }} else if (layer instanceof L.Path) {{
            var scaleFactor = Math.pow(2, map.getZoom() - REFERENCE_ZOOM);
            var baseWeight = Math.max(1, ((layer._customSize || 30) / 10) * scaleFactor);
            layer.setStyle({{ dashArray: '5, 5', weight: baseWeight + 2 }});
            document.getElementById('colorPicker').value = layer._customColor || layer.options.color || '{COLORS['primary']}';
            document.getElementById('sizeSlider').value = layer._customSize || 30;
            updateCurrentStyle();
        }}
    }}

    function deselectLayer() {{
        if (selectedLayer) {{
            if (selectedLayer instanceof L.Marker) {{
                var el = selectedLayer.getElement();
                if (el) el.classList.remove('selected-layer');
            }} else if (selectedLayer instanceof L.Path) {{
                var scaleFactor = Math.pow(2, map.getZoom() - REFERENCE_ZOOM);
                var baseWeight = Math.max(1, ((selectedLayer._customSize || 30) / 10) * scaleFactor);
                selectedLayer.setStyle({{ dashArray: null, weight: baseWeight }});
            }}
        }}
        selectedLayer = null;
    }}

    function deleteSelectedLayer() {{
        if (selectedLayer) {{
            drawnItems.removeLayer(selectedLayer);
            selectedLayer = null;
        }}
    }}

    var activeDrawer = null;
    function triggerDraw(type) {{
        if (activeDrawer) activeDrawer.disable();
        document.querySelectorAll('.top-toolbar button').forEach(b => b.classList.remove('active'));
        deselectLayer();
        var options = {{
            rectangle: new L.Draw.Rectangle(map, drawControl.options.draw.rectangle),
            circle: new L.Draw.Circle(map, drawControl.options.draw.circle),
            polygon: new L.Draw.Polygon(map, drawControl.options.draw.polygon),
            polyline: new L.Draw.Polyline(map, drawControl.options.draw.polyline)
        }};
        activeDrawer = options[type];
        if (activeDrawer) {{
            activeDrawer.enable();
            var btnId = type === 'rectangle' ? 'btn-draw-rect' : (type === 'circle' ? 'btn-draw-circle' : (type === 'polygon' ? 'btn-draw-poly' : 'btn-draw-line'));
            document.getElementById(btnId).classList.add('active');
        }}
    }}

    function triggerFreehand() {{
        if (activeDrawer) activeDrawer.disable();
        document.querySelectorAll('.top-toolbar button').forEach(b => b.classList.remove('active'));
        deselectLayer();
        currentTool = 'FREEHAND';
        document.getElementById('btn-draw-pencil').classList.add('active');
    }}

    map.on(L.Draw.Event.CREATED, function (e) {{
        var layer = e.layer;
        var isFilled = document.getElementById('fillShapes').checked;
        layer.options.color = currentColor;
        layer.options.fillColor = currentColor;
        layer.options.fill = isFilled;
        layer._customColor = currentColor;
        layer._customSize = currentSize;
        layer._customType = 'shape';
        overrideToGeoJSON(layer);
        layer.on('contextmenu', function(evt) {{
            L.DomEvent.preventDefault(evt);
            L.DomEvent.stopPropagation(evt);
            drawnItems.removeLayer(layer);
            if(selectedLayer===layer) deselectLayer();
        }});
        layer.on('click', function(evt) {{ L.DomEvent.stopPropagation(evt); if(!currentTool) selectLayer(layer); }});
        drawnItems.addLayer(layer);
        updateScales();
        if (activeDrawer) {{
            activeDrawer.disable();
            document.querySelectorAll('.top-toolbar button').forEach(b => b.classList.remove('active'));
        }}
    }});

    map.on('mousedown', function(e) {{
        if (currentTool !== 'FREEHAND') return;
        isDrawingFreehand = true;
        map.dragging.disable();
        var isFilled = document.getElementById('fillShapes').checked;
        freehandPolyline = L.polyline([e.latlng], {{
            color: currentColor, weight: Math.max(2, currentSize / 10), fill: isFilled, fillColor: currentColor
        }}).addTo(map);
    }});

    map.on('mousemove', function(e) {{
        if (isDrawingFreehand && freehandPolyline) {{
            freehandPolyline.addLatLng(e.latlng);
        }}
    }});

    map.on('mouseup', function(e) {{
        if (isDrawingFreehand && freehandPolyline) {{
            isDrawingFreehand = false;
            map.dragging.enable();
            freehandPolyline._customType = 'shape';
            freehandPolyline._customColor = currentColor;
            freehandPolyline._customSize = currentSize;
            overrideToGeoJSON(freehandPolyline);
            freehandPolyline.on('contextmenu', function(evt) {{
                L.DomEvent.preventDefault(evt);
                L.DomEvent.stopPropagation(evt);
                drawnItems.removeLayer(freehandPolyline);
                if(selectedLayer===freehandPolyline) deselectLayer();
            }});
            freehandPolyline.on('click', function(evt) {{ L.DomEvent.stopPropagation(evt); if(!currentTool) selectLayer(freehandPolyline); }});
            drawnItems.addLayer(freehandPolyline);
            updateScales();
            freehandPolyline = null;
            resetTool();
        }}
    }});

    function createMarker(latlng, type, iconClass, text, imgData, color, size) {{
        var marker = L.marker(latlng, {{ draggable: true }});
        marker._customType = type;
        marker._customIcon = iconClass;
        marker._customColor = color;
        marker._customSize = size;
        marker._customText = text;
        marker._customImage = imgData;
        updateMarkerIcon(marker);
        overrideToGeoJSON(marker);
        marker.on('contextmenu', function(evt) {{
            L.DomEvent.preventDefault(evt);
            L.DomEvent.stopPropagation(evt);
            drawnItems.removeLayer(marker);
            if(selectedLayer===marker) deselectLayer();
        }});
        marker.on('click', function(evt) {{ L.DomEvent.stopPropagation(evt); if(!currentTool) selectLayer(marker); }});
        return marker;
    }}

    map.on('click', function(e) {{
        if (!currentTool) {{
            deselectLayer();
            return;
        }}
        if (currentTool === 'TEXT') {{
            var text = prompt("أدخل النص المطلوب:", "");
            if (!text) {{ resetTool(); return; }}
            var marker = createMarker(e.latlng, 'text', null, text, null, currentColor, currentSize);
            drawnItems.addLayer(marker);
        }} else if (currentTool.startsWith('ICON:')) {{
            var iconClass = currentTool.split(':')[1];
            var marker = createMarker(e.latlng, 'tabler', iconClass, null, null, currentColor, currentSize);
            drawnItems.addLayer(marker);
        }} else if (currentTool.startsWith('CUSTOM_IMG:')) {{
            var dataUrl = currentTool.replace('CUSTOM_IMG:', '');
            var marker = createMarker(e.latlng, 'custom_img', null, null, dataUrl, currentColor, currentSize);
            drawnItems.addLayer(marker);
        }}
        if (!isContinuous) resetTool();
    }});

    function resetTool() {{
        currentTool = null;
        isContinuous = false;
        map.getContainer().style.cursor = 'grab';
        document.querySelectorAll('.control-btn').forEach(btn => btn.classList.remove('active'));
        document.querySelectorAll('.top-toolbar button').forEach(btn => btn.classList.remove('active'));
        document.getElementById('btn-normal').classList.add('active');
    }}

    function setActiveTool(toolValue, continuous) {{
        currentTool = toolValue;
        isContinuous = continuous;
        map.getContainer().style.cursor = 'crosshair';
        document.querySelectorAll('.control-btn').forEach(btn => btn.classList.remove('active'));
        document.querySelectorAll('.top-toolbar button').forEach(btn => btn.classList.remove('active'));
        deselectLayer();
    }}

    var allIcons = {all_icons_json};
    const defaultIcons = [
        {{ icon: 'car', name: 'سيارة' }}, {{ icon: 'bus', name: 'باص' }},
        {{ icon: 'ambulance', name: 'إسعاف' }}, {{ icon: 'truck', name: 'شاحنة' }},
        {{ icon: 'bike', name: 'دراجة' }}, {{ icon: 'walk', name: 'مشاة' }},
        {{ icon: 'arrow-right', name: 'يمين' }}, {{ icon: 'arrow-left', name: 'يسار' }},
        {{ icon: 'arrow-up', name: 'أمام' }}, {{ icon: 'arrow-down', name: 'خلف' }},
        {{ icon: 'alert-triangle', name: 'إنذار' }}, {{ icon: 'traffic-cone', name: 'حاجز طرق' }},
        {{ icon: 'barrier-block', name: 'حاجز بلدي' }},
        {{ icon: 'microphone', name: 'ميكروفون' }}, {{ icon: 'speakerphone', name: 'صوتيات' }},
        {{ icon: 'volume', name: 'مكبر صوت' }}, {{ icon: 'music', name: 'موسيقى' }},
        {{ icon: 'camera', name: 'كاميرا' }}, {{ icon: 'video', name: 'فيديو' }},
        {{ icon: 'bulb', name: 'إضاءة' }}, {{ icon: 'lamp', name: 'كشاف' }},
        {{ icon: 'screen-share', name: 'شاشة عرض' }}, {{ icon: 'headphones', name: 'سماعات' }},
        {{ icon: 'chair', name: 'كرسي' }}, {{ icon: 'armchair', name: 'جلسة' }},
        {{ icon: 'sofa', name: 'أريكة' }}, {{ icon: 'bed', name: 'سرير' }},
        {{ icon: 'table', name: 'طاولة' }},
        {{ icon: 'tent', name: 'خيمة' }}, {{ icon: 'building-community', name: 'مبنى' }},
        {{ icon: 'confetti', name: 'ألعاب نارية' }}, {{ icon: 'sparkles', name: 'بريق' }},
        {{ icon: 'calendar-event', name: 'فعالية' }}, {{ icon: 'ticket', name: 'تذكرة' }},
        {{ icon: 'user', name: 'شخص' }}, {{ icon: 'users', name: 'مجموعة' }},
        {{ icon: 'man', name: 'رجل' }}, {{ icon: 'woman', name: 'امرأة' }},
        {{ icon: 'wheelchair', name: 'كرسي متحرك' }},
        {{ icon: 'first-aid-kit', name: 'إسعافات' }}, {{ icon: 'fire-extinguisher', name: 'طفاية' }},
        {{ icon: 'wc', name: 'حمام' }}, {{ icon: 'tools-kitchen-2', name: 'طعام' }},
        {{ icon: 'flag', name: 'علم' }}
    ];

    const arabicDict = {{
        'سيارة': 'car', 'باص': 'bus', 'حافلة': 'bus', 'إسعاف': 'ambulance',
        'شاحنة': 'truck', 'دراجة': 'bike', 'مشاة': 'walk', 'يمين': 'arrow-right',
        'يسار': 'arrow-left', 'أمام': 'arrow-up', 'خلف': 'arrow-down',
        'إنذار': 'alert', 'حاجز': 'barrier', 'طريق': 'cone',
        'ميكروفون': 'microphone', 'صوت': 'volume', 'موسيقى': 'music',
        'كاميرا': 'camera', 'فيديو': 'video', 'إضاءة': 'bulb',
        'كشاف': 'lamp', 'شاشة': 'screen', 'سماعة': 'headphone',
        'كرسي': 'chair', 'أريكة': 'sofa', 'سرير': 'bed', 'طاولة': 'table',
        'خيمة': 'tent', 'مبنى': 'building', 'ألعاب': 'confetti', 'نارية': 'sparkles',
        'فعالية': 'calendar', 'تذكرة': 'ticket',
        'شخص': 'user', 'مجموعة': 'users', 'رجل': 'man', 'امرأة': 'woman',
        'إسعافات': 'first-aid', 'طفاية': 'fire', 'حمام': 'wc',
        'طعام': 'food', 'علم': 'flag'
    }};

    var grid = document.getElementById('symbolsGrid');

    function renderGrid(iconsList) {{
        grid.innerHTML = '';
        iconsList.forEach(item => {{
            let iconName = item.icon;
            let displayName = item.name || iconName;
            let div = document.createElement('div');
            div.className = 'symbol-item';
            div.draggable = true;
            div.innerHTML = `<i class="ti ti-${{iconName}}"></i><span class="tooltip-text">${{displayName}}</span>`;
            div.ondragstart = function(e) {{ e.dataTransfer.setData("symbol_icon", iconName); }};
            div.addEventListener('click', function(e) {{
                if (clickTimer) {{
                    clearTimeout(clickTimer);
                    clickTimer = null;
                    setActiveTool('ICON:' + iconName, true);
                }} else {{
                    clickTimer = setTimeout(function() {{
                        setActiveTool('ICON:' + iconName, false);
                        clickTimer = null;
                    }}, 250);
                }}
            }});
            grid.appendChild(div);
        }});
    }}

    renderGrid(defaultIcons);

    function showAllIcons() {{
        document.getElementById('grid-title').innerText = `كل الأيقونات (${{allIcons.length}})`;
        let fullList = allIcons.map(ic => ({{ icon: ic, name: ic }}));
        renderGrid(fullList);
        document.getElementById('sidebarContent').scrollTop = 0;
    }}

    function filterSymbols() {{
        var term = document.getElementById('symbolSearch').value.toLowerCase().trim();
        if (!term) {{
            document.getElementById('grid-title').innerText = 'الرموز الشائعة';
            renderGrid(defaultIcons);
            return;
        }}
        var filtered = [];
        var engTerm = term;
        for (let [ar, en] of Object.entries(arabicDict)) {{
            if (ar.includes(term)) {{
                engTerm = en;
                break;
            }}
        }}
        defaultIcons.forEach(item => {{
            if (item.name.includes(term) || item.icon.includes(engTerm)) {{
                filtered.push(item);
            }}
        }});
        allIcons.forEach(ic => {{
            if (filtered.some(f => f.icon === ic)) return;
            if (ic.includes(engTerm)) {{
                filtered.push({{ icon: ic, name: ic }});
            }}
        }});
        document.getElementById('grid-title').innerText = `نتائج البحث (${{filtered.length}})`;
        if (filtered.length > 500) {{
            renderGrid(filtered.slice(0, 500));
            let moreBtn = document.createElement('button');
            moreBtn.className = 'btn-show-all';
            moreBtn.style.marginTop = '10px';
            moreBtn.innerText = `عرض كل النتائج (${{filtered.length}})`;
            moreBtn.onclick = function() {{ renderGrid(filtered); }};
            grid.appendChild(moreBtn);
        }} else {{
            renderGrid(filtered);
        }}
    }}

    map.on('dragover', function(e) {{ e.originalEvent.preventDefault(); }});

    map.on('drop', function(e) {{
        e.originalEvent.preventDefault();
        var symbolIcon = e.originalEvent.dataTransfer.getData("symbol_icon");
        if (symbolIcon) {{
            var marker = createMarker(e.latlng, 'tabler', symbolIcon, null, null, currentColor, currentSize);
            drawnItems.addLayer(marker);
            updateScales();
            return;
        }}
        var customImgData = e.originalEvent.dataTransfer.getData("custom_img");
        if (customImgData) {{
            var marker = createMarker(e.latlng, 'custom_img', null, null, customImgData, currentColor, currentSize);
            drawnItems.addLayer(marker);
            updateScales();
            return;
        }}
    }});

    function handleImageUpload(e) {{
        var file = e.target.files[0];
        if (!file) return;
        var reader = new FileReader();
        reader.onload = function(event) {{
            var img = new Image();
            img.onload = function() {{
                var canvas = document.createElement('canvas');
                var ctx = canvas.getContext('2d');
                var max_size = 100;
                var width = img.width, height = img.height;
                if (width > height) {{ if (width > max_size) {{ height *= max_size / width; width = max_size; }} }}
                else {{ if (height > max_size) {{ width *= max_size / height; height = max_size; }} }}
                canvas.width = width; canvas.height = height;
                ctx.drawImage(img, 0, 0, width, height);
                var dataUrl = canvas.toDataURL('image/png');
                var grid = document.getElementById('custom-symbols-grid');
                document.getElementById('custom-section-title').style.display = 'block';
                var div = document.createElement('div');
                div.className = 'symbol-item';
                div.draggable = true;
                div.innerHTML = `<img src="${{dataUrl}}" style="width:24px;height:24px;"><span class="tooltip-text">صورة مخصصة</span>`;
                div.ondragstart = function(ev) {{ ev.dataTransfer.setData("custom_img", dataUrl); }};
                div.onclick = function() {{ setActiveTool('CUSTOM_IMG:' + dataUrl, false); }};
                grid.appendChild(div);
                e.target.value = '';
            }};
            img.src = event.target.result;
        }};
        reader.readAsDataURL(file);
    }}

    window.initialData = {initial_geojson_json};
    if (window.initialData) {{
        try {{
            var parsed = JSON.parse(window.initialData);
            var geoJsonData = parsed.geojson;
            if (!geoJsonData) {{
                geoJsonData = parsed;
            }} else {{
                if (parsed.map_center && parsed.map_zoom) {{
                    map.setView(parsed.map_center, parsed.map_zoom);
                }}
            }}
            L.geoJSON(geoJsonData, {{
                pointToLayer: function(feature, latlng) {{
                    if (feature.properties && feature.properties.radius) {{
                        var circle = L.circle(latlng, {{
                            radius: feature.properties.radius,
                            color: feature.properties.customColor || '{COLORS['primary']}',
                            fillColor: feature.properties.customColor || '{COLORS['primary']}',
                            fill: true
                        }});
                        circle._customType = 'shape';
                        circle._customColor = feature.properties.customColor || '{COLORS['primary']}';
                        circle._customSize = feature.properties.customSize || 30;
                        overrideToGeoJSON(circle);
                        circle.on('contextmenu', function(evt) {{
                            L.DomEvent.preventDefault(evt);
                            L.DomEvent.stopPropagation(evt);
                            drawnItems.removeLayer(circle);
                            if(selectedLayer===circle) deselectLayer();
                        }});
                        return circle;
                    }}
                    var type = feature.properties.customType;
                    if (!type) return L.marker(latlng, {{ draggable: true }});
                    return createMarker(
                        latlng, type,
                        feature.properties.customIcon,
                        feature.properties.customText,
                        feature.properties.customImage,
                        feature.properties.customColor || '{COLORS['primary']}',
                        feature.properties.customSize || 30
                    );
                }},
                style: function(feature) {{
                    return {{
                        color: feature.properties.customColor || '{COLORS['primary']}',
                        fillColor: feature.properties.customColor || '{COLORS['primary']}',
                        fill: true
                    }};
                }},
                onEachFeature: function(feature, layer) {{
                    if (layer instanceof L.Marker) {{
                    }} else if (layer instanceof L.Circle) {{
                        overrideToGeoJSON(layer);
                        layer.on('contextmenu', function(evt) {{ L.DomEvent.preventDefault(evt); L.DomEvent.stopPropagation(evt); drawnItems.removeLayer(layer); if(selectedLayer===layer) deselectLayer(); }});
                        layer.on('click', function(evt) {{ L.DomEvent.stopPropagation(evt); if(!currentTool) selectLayer(layer); }});
                    }} else {{
                        layer._customType = 'shape';
                        layer._customColor = feature.properties.customColor || '{COLORS['primary']}';
                        layer._customSize = feature.properties.customSize || 30;
                        overrideToGeoJSON(layer);
                        layer.on('contextmenu', function(evt) {{ L.DomEvent.preventDefault(evt); L.DomEvent.stopPropagation(evt); drawnItems.removeLayer(layer); if(selectedLayer===layer) deselectLayer(); }});
                        layer.on('click', function(evt) {{ L.DomEvent.stopPropagation(evt); if(!currentTool) selectLayer(layer); }});
                    }}
                    drawnItems.addLayer(layer);
                }}
            }});
            updateScales();
        }} catch(e) {{ console.error("Error loading map data:", e); }}
    }}

    var bridge = null;
    new QWebChannel(qt.webChannelTransport, function(channel) {{ bridge = channel.objects.bridge; }});

    window.saveLayout = function() {{
        try {{
            var geojson = drawnItems.toGeoJSON();
            var center = map.getCenter();
            var zoom = map.getZoom();
            var payload = {{
                map_center: [center.lat, center.lng],
                map_zoom: zoom,
                geojson: geojson
            }};
            if (bridge) {{
                bridge.onSave(JSON.stringify(payload));
                return "ok";
            }} else {{
                return "bridge_not_ready";
            }}
        }} catch(e) {{
            return "error: " + e.message;
        }}
    }};
</script>
</body>
</html>
"""
        try:
            fd, path = tempfile.mkstemp(suffix=".html", prefix="leaflet_geo_")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(html)
            self._temp_html_path = path
            self.web.load(QUrl.fromLocalFile(path))
        except Exception as e:
            print(f"[geo layout editor] temp file: {e}")
            QMessageBox.critical(self, "خطأ", f"تعذّر التحميل:\n{e}")

    def _on_save_from_js(self, geojson):
        try:
            if not geojson:
                QMessageBox.warning(self, "تنبيه", "المخطط فارغ.")
                return
            ok = geo_layout_service.save_geojson(self.event_id, geojson)
            if ok:
                QMessageBox.information(self, "تم", "✅ تم حفظ المخطط بنجاح.")
            else:
                QMessageBox.critical(self, "خطأ", "تعذّر الحفظ في قاعدة البيانات.")
        except Exception as e:
            print(f"[geo layout editor] save: {e}")

    def _request_save(self):
        try:
            def callback(result):
                if result != "ok":
                    QMessageBox.warning(self, "خطأ", f"فشل الحفظ:\n{result}")
            self.web.page().runJavaScript("window.saveLayout();", callback)
        except Exception as e:
            print(f"[geo layout editor] request_save: {e}")

    def showEvent(self, event):
        super().showEvent(event)
        try:
            import ctypes
            from ctypes import wintypes
            hwnd = int(self.winId())
            # 🆕 استخدام اللون المناسب من القاموس المركزي بدلاً من green
            hex_color = COLORS.get("success", "#10B981").lstrip("#")
            colorref = (int(hex_color[0:2], 16) | (int(hex_color[2:4], 16) << 8) | (int(hex_color[4:6], 16) << 16))
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd), wintypes.DWORD(35),
                ctypes.byref(wintypes.DWORD(colorref)), ctypes.sizeof(wintypes.DWORD)
            )
        except Exception:
            pass

    def closeEvent(self, event):
        try:
            if self._temp_html_path and os.path.exists(self._temp_html_path):
                os.remove(self._temp_html_path)
        except Exception:
            pass
        super().closeEvent(event)


# ============================================================
# الصفحة الرئيسية
# ============================================================
class EventGeoLayoutsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        apply_local_style(self, f"background: {COLORS['bg']};")
        self._events = []
        self._build_ui()
        QTimer.singleShot(50, self.refresh)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(16)

        top_card = QFrame()
        apply_local_style(top_card, f"QFrame {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 16px; }}")
        top = QHBoxLayout(top_card)
        top.setContentsMargins(22, 16, 22, 16)

        title = QLabel("🗺️  تنظيم الفعاليات (خريطة)")
        apply_local_style(title, f"font-family: '{FONT_FAMILY}'; font-size: {fs(20)}px; font-weight: bold; color: {COLORS['text']};")
        top.addWidget(title)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("🔍 بحث...")
        self._search_input.setFixedWidth(300)
        self._search_input.setMinimumHeight(48)
        apply_local_style(self._search_input, f"QLineEdit {{ background: {COLORS['bg']}; border: 1px solid {COLORS['border']}; border-radius: 12px; padding: 10px; font-family: '{FONT_FAMILY}'; font-size: {fs(14)}px; color: {COLORS['text']}; }} QLineEdit:focus {{ border: 2px solid {COLORS['primary']}; }}")
        self._search_input.textChanged.connect(self._apply_filter)
        top.addWidget(self._search_input)

        refresh_btn = QPushButton("🔄  تحديث")
        refresh_btn.setMinimumHeight(48)
        apply_local_style(refresh_btn, _btn_qss(COLORS["primary"], COLORS["primary_hover"], COLORS["primary_pressed"]))
        refresh_btn.clicked.connect(self.refresh)
        top.addWidget(refresh_btn)
        top.addStretch()
        root.addWidget(top_card)

        info = QLabel("💡 انقر على أي عنصر لتحديده وتغيير لونه وحجمه. انقر نقرة مزدوجة على الأيقونة للوضع المتواصل. (الزر الأيمن يمسح العنصر). (Ctrl+S للحفظ).")
        info.setWordWrap(True)
        apply_local_style(info, f"background: {COLORS['primary_light']}; color: {COLORS['text']}; border-radius: 12px; padding: 16px; font-family: '{FONT_FAMILY}'; font-size: {fs(13)}px;")
        root.addWidget(info)

        self._table = QTableWidget()
        self._table.setProperty("skip_autofit", True)
        self._table.setColumnCount(6)
        self._table.setHorizontalHeaderLabels(["#", "الفعالية", "التاريخ", "المكان", "حالة المخطط", "الإجراءات"])
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        apply_local_style(self._table, _table_qss() + _scrollbar_qss())

        h = self._table.horizontalHeader()
        h.setStretchLastSection(False)
        h.setMinimumSectionSize(80)
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.Interactive)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.Fixed)

        self._table.setColumnWidth(3, 180)
        self._table.setColumnWidth(5, 300)
        self._table.doubleClicked.connect(self._on_row_double_clicked)
        root.addWidget(self._table, 1)

        self._status = QLabel("")
        apply_local_style(self._status, f"color: {COLORS['text_muted']}; font-family: '{FONT_FAMILY}'; font-size: {fs(13)}px;")
        root.addWidget(self._status)

    def refresh(self):
        try:
            self._events = event_service.list_all() or []
        except Exception:
            self._events = []
        self._render_rows(self._events)

    def _apply_filter(self):
        term = (self._search_input.text() or "").strip().lower()
        filtered = [e for e in self._events if term in (e.get("title") or "").lower()] if term else self._events
        self._render_rows(filtered)

    def _render_rows(self, events):
        self._table.setUpdatesEnabled(False)
        self._table.setRowCount(0)
        for i, e in enumerate(events, 1):
            r = self._table.rowCount()
            self._table.insertRow(r)
            self._table.setRowHeight(r, 75)

            eid = e.get("id")
            has = geo_layout_service.has_layout(eid)
            status_txt = "✅ له مخطط" if has else "⬜ بلا مخطط"

            values = [str(i), e.get("title") or "-", e.get("event_date") or "-", e.get("location") or "-", status_txt]
            for c, val in enumerate(values):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignCenter)
                if c == 0: item.setData(Qt.UserRole, eid)
                if c == 1: item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self._table.setItem(r, c, item)

            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(4, 4, 4, 4)
            wl.setSpacing(8)
            wl.setAlignment(Qt.AlignCenter)

            edit_btn = QPushButton(" تعديل ")
            edit_btn.setFixedSize(140, 42)
            apply_local_style(edit_btn, _btn_qss(COLORS["primary"], COLORS["primary_hover"], COLORS["primary_pressed"]))
            edit_btn.clicked.connect(lambda _, e=eid: self._open_editor(e))
            wl.addWidget(edit_btn)

            if has:
                del_btn = QPushButton("X")
                del_btn.setFixedSize(60, 42)
                apply_local_style(del_btn, _btn_qss(COLORS["danger"], COLORS["danger_hover"], COLORS["danger_pressed"]))
                del_btn.clicked.connect(lambda _, e=eid: self._delete_layout(e))
                wl.addWidget(del_btn)

            self._table.setCellWidget(r, 5, wrap)

        self._table.setUpdatesEnabled(True)
        self._status.setText(f"📋 عدد الفعاليات: {len(events)}")

    def _open_editor(self, event_id):
        if not HAS_WEBENGINE: return
        title = next((e.get("title") for e in self._events if e.get("id") == event_id), "")

        owner = self.window()
        quit_before = None
        app = QApplication.instance()
        if app is not None:
            quit_before = app.quitOnLastWindowClosed()
            app.setQuitOnLastWindowClosed(False)

        if owner and owner is not self:
            owner.hide()

        try:
            dlg = GeoLayoutEditorDialog(self, event_id=event_id, event_title=title)
            btn_save = QPushButton("💾  حفظ المخطط")
            btn_save.setMinimumHeight(50)
            apply_local_style(btn_save, _btn_qss(COLORS["success"], COLORS["success_hover"], COLORS["success_pressed"]))
            btn_save.clicked.connect(dlg._request_save)

            footer = QFrame()
            apply_local_style(footer, f"background: {COLORS['card']}; border-top: 1px solid {COLORS['border']};")
            fl = QHBoxLayout(footer)
            fl.setContentsMargins(20, 10, 20, 10)
            fl.addStretch()
            fl.addWidget(btn_save)

            dlg.layout().addWidget(footer)
            dlg.exec_()
            self.refresh()
        finally:
            if owner: owner.show()
            if app is not None and quit_before is not None:
                app.setQuitOnLastWindowClosed(quit_before)

    def _delete_layout(self, event_id):
        if QMessageBox.question(self, "تأكيد", "هل تريد حذف المخطط؟", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            geo_layout_service.delete_geojson(event_id)
            self.refresh()

    def _on_row_double_clicked(self, index):
        item = self._table.item(index.row(), 0)
        if item: self._open_editor(item.data(Qt.UserRole))