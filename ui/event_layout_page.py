# -*- coding: utf-8 -*-
import json
import os
import tempfile

from PyQt5.QtCore import (
    Qt, QObject, pyqtSignal, pyqtSlot, QUrl, QTimer, QEvent,
)
from PyQt5.QtGui import QColor, QGuiApplication
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QMessageBox, QDialog, QSizePolicy,
    QLineEdit, QApplication,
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
            print(f"[draw.io Alert Suppressed] {msg}")

from database.db_manager import db
from services.event_service import event_service

# 🆕 استيراد الألوان من الملف المركزي
from ui.main_window_utils import COLORS, apply_local_style

FONT_FAMILY = "Segoe UI"
def fs(s): return round(s * 1.5)

def _btn_qss(bg, h, p, pad="12px 22px"):
    return f"""
        QPushButton {{
            background-color: {bg}; color: {COLORS['card']};
            border: none; border-radius: 12px;
            padding: {pad};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px; font-weight: bold;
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
            color: {COLORS['card']};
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

class LayoutService:
    _table_ready = False
    def ensure_table(self):
        if self._table_ready: return
        try:
            db.execute("""
                CREATE TABLE IF NOT EXISTS event_layouts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id INTEGER UNIQUE NOT NULL,
                    xml_content TEXT,
                    updated_at TEXT,
                    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
                )
            """)
            self._table_ready = True
        except Exception as e:
            print(f"[layout_service] ensure_table: {e}")

    def get_xml(self, event_id):
        if not event_id: return ""
        try:
            row = db.fetch_one("SELECT xml_content FROM event_layouts WHERE event_id=?", (event_id,))
            return (row or {}).get("xml_content") or ""
        except Exception as e:
            print(f"[layout_service] get_xml: {e}")
            return ""

    def has_layout(self, event_id):
        if not event_id: return False
        try:
            row = db.fetch_one(
                "SELECT 1 AS x FROM event_layouts WHERE event_id=? AND xml_content IS NOT NULL AND xml_content <> '' LIMIT 1",
                (event_id,)
            )
            return row is not None
        except Exception:
            return False

    def save_xml(self, event_id, xml):
        if not event_id: return False
        self.ensure_table()
        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            existing = db.fetch_one("SELECT id FROM event_layouts WHERE event_id=?", (event_id,))
            if existing:
                db.execute("UPDATE event_layouts SET xml_content=?, updated_at=? WHERE event_id=?", (xml, now, event_id))
            else:
                db.execute("INSERT INTO event_layouts (event_id, xml_content, updated_at) VALUES (?, ?, ?)", (event_id, xml, now))
            return True
        except Exception as e:
            print(f"[layout_service] save_xml: {e}")
            return False

    def delete_xml(self, event_id):
        if not event_id: return False
        try:
            db.execute("DELETE FROM event_layouts WHERE event_id=?", (event_id,))
            return True
        except Exception as e:
            print(f"[layout_service] delete_xml: {e}")
            return False

layout_service = LayoutService()

class _LayoutBridge(QObject):
    save_requested = pyqtSignal(str)

    @pyqtSlot(str)
    def onSave(self, xml):
        try:
            self.save_requested.emit(xml or "")
        except Exception as e:
            print(f"[bridge.onSave] {e}")


class LayoutEditorDialog(QDialog):
    def __init__(self, parent=None, event_id=None, event_title=""):
        super().__init__(parent)
        self.event_id = event_id
        self.event_title = event_title or f"فعالية #{event_id}"
        self._temp_html_path = None
        self._current_xml = ""
        self._saved_ok = False

        self.setWindowTitle(f"📐 مخطط: {self.event_title}")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setWindowFlags(self.windowFlags() | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint)
        apply_local_style(self, f"background-color: {COLORS['bg']};")
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(int(screen.width() * 0.92), int(screen.height() * 0.92))
        self.setMinimumSize(1280, 820)
        try:
            self.showMaximized()
        except Exception:
            pass

        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        if not HAS_WEBENGINE:
            fallback = QLabel("⚠️ QtWebEngine غير متاح...")
            fallback.setAlignment(Qt.AlignCenter)
            apply_local_style(fallback, f"font-family: '{FONT_FAMILY}'; font-size: {fs(14)}px; color: {COLORS['text_muted']}; background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 12px; padding: 40px;")
            root.addWidget(fallback, 1)
            return

        self.web = QWebEngineView()
        self.web.setPage(SilentWebPage(self.web))
        self.web.setZoomFactor(1.2) 
        try:
            self.web.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
            self.web.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)
            self.web.settings().setAttribute(QWebEngineSettings.JavascriptCanOpenWindows, True)
        except Exception as e:
            print(f"[layout editor] settings: {e}")

        self._bridge = _LayoutBridge()
        self._bridge.save_requested.connect(self._on_save_from_js)
        self._channel = QWebChannel()
        self._channel.registerObject("bridge", self._bridge)
        self.web.page().setWebChannel(self._channel)

        initial_xml = ""
        try:
            initial_xml = layout_service.get_xml(self.event_id) or ""
        except Exception as e:
            print(f"[layout editor] load xml: {e}")

        self._load_wrapper(initial_xml)
        root.addWidget(self.web, 1)

    def _load_wrapper(self, initial_xml):
        initial_xml_json = json.dumps(initial_xml or "", ensure_ascii=False)
        html = f"""<!DOCTYPE html><html dir="ltr"><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;height:100%;overflow:hidden;}}#frame{{border:0;width:100vw;height:100vh;display:block;}}#warn{{position:fixed;top:0;left:0;right:0;background:{COLORS['primary_light']};color:{COLORS['text']};padding:12px;text-align:center;font-family:sans-serif;font-size:14px;display:none;z-index:999;}}</style></head><body><div id="warn">⚠️ تعذّر تحميل draw.io</div><iframe id="frame" src="https://embed.diagrams.net/?embed=1&proto=json&spin=1&libraries=1" allow="clipboard-read; clipboard-write"></iframe><script src="qrc:///qtwebchannel/qwebchannel.js"></script><script>window.initialXml={initial_xml_json};window.savedXml="";window.qtBridge=null;const frame=document.getElementById('frame');const warnEl=document.getElementById('warn');new QWebChannel(qt.webChannelTransport,function(channel){{window.qtBridge=channel.objects.bridge;}});function sendToDrawio(msg){{try{{frame.contentWindow.postMessage(JSON.stringify(msg),'*');}}catch(e){{}}}}window.addEventListener('message',function(evt){{if(evt.source!==frame.contentWindow)return;let msg;try{{msg=JSON.parse(evt.data);}}catch(e){{return;}}if(msg.event==='init'){{warnEl.style.display='none';const xml=window.initialXml||'<mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel>';sendToDrawio({{action:'load',xml:xml,autosave:1}});}}else if(msg.event==='save'){{window.savedXml=msg.xml||"";if(window.qtBridge){{window.qtBridge.onSave(window.savedXml);}}}}else if(msg.event==='autosave'){{}}}});setTimeout(function(){{if(!window.qtBridge)return;warnEl.style.display='block';}},8000);</script></body></html>"""
        try:
            fd, path = tempfile.mkstemp(suffix=".html", prefix="drawio_wrap_")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(html)
            self._temp_html_path = path
            self.web.load(QUrl.fromLocalFile(path))
        except Exception as e:
            print(f"[layout editor] temp file: {e}")
            QMessageBox.critical(self, "خطأ", f"تعذّر تحميل صفحة draw.io:\n{e}")

    def _on_save_from_js(self, xml):
        try:
            if not xml or "<mxGraphModel" not in xml:
                QMessageBox.warning(self, "تنبيه", "المخطط فارغ أو غير صالح.")
                return
            ok = layout_service.save_xml(self.event_id, xml)
            if ok:
                self._saved_ok = True
                self._current_xml = xml
                QMessageBox.information(self, "تم", "✅ تم حفظ المخطط بنجاح.")
            else:
                QMessageBox.critical(self, "خطأ", "تعذّر حفظ المخطط في قاعدة البيانات.")
        except Exception as e:
            print(f"[layout editor] save: {e}")
            QMessageBox.critical(self, "خطأ", f"تعذّر الحفظ:\n{e}")

    def _request_save(self):
        try:
            self.web.page().runJavaScript("try { const f = document.getElementById('frame'); f.contentWindow.postMessage(JSON.stringify({ action: 'export', format: 'xml', spinKey: 'saving' }), '*'); } catch(e) { console.error(e); }")
        except Exception as e:
            print(f"[layout editor] request_save: {e}")

    def showEvent(self, event):
        super().showEvent(event)
        try:
            import ctypes
            from ctypes import wintypes
            hwnd = int(self.winId())
            hex_color = COLORS.get("green", "#047857").lstrip("#")
            colorref = (int(hex_color[0:2], 16) | (int(hex_color[2:4], 16) << 8) | (int(hex_color[4:6], 16) << 16))
            ctypes.windll.dwmapi.DwmSetWindowAttribute(wintypes.HWND(hwnd), wintypes.DWORD(35), ctypes.byref(wintypes.DWORD(colorref)), ctypes.sizeof(wintypes.DWORD))
        except Exception:
            pass

    def closeEvent(self, event):
        try:
            if self._temp_html_path and os.path.exists(self._temp_html_path):
                os.remove(self._temp_html_path)
        except Exception:
            pass
        super().closeEvent(event)


class EventLayoutsPage(QWidget):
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
        top.setSpacing(14)
        top.setAlignment(Qt.AlignVCenter)

        title = QLabel("📐  تنظيم الفعاليات")
        apply_local_style(title, f"font-family: '{FONT_FAMILY}'; font-size: {fs(20)}px; font-weight: bold; color: {COLORS['text']};")
        top.addWidget(title)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("🔍  بحث باسم الفعالية...")
        self._search_input.setFixedWidth(320)
        self._search_input.setMinimumHeight(48)
        apply_local_style(self._search_input, f"QLineEdit {{ background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 12px; padding: 10px 16px; font-family: '{FONT_FAMILY}'; font-size: {fs(14)}px; color: {COLORS['text']}; }} QLineEdit:focus {{ border: 2px solid {COLORS['primary']}; }}")
        self._search_input.textChanged.connect(self._apply_filter)
        top.addWidget(self._search_input)

        refresh_btn = QPushButton("🔄  تحديث")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setMinimumHeight(48)
        apply_local_style(refresh_btn, _btn_qss(COLORS["primary"], COLORS["primary_hover"], COLORS["primary_pressed"], pad="10px 24px"))
        refresh_btn.clicked.connect(self.refresh)
        top.addWidget(refresh_btn)
        top.addStretch()
        root.addWidget(top_card)

        info = QLabel("💡  اختر فعالية ثم اضغط «تحرير المخطط» لفتح محرر draw.io. ⚠️ يحتاج المحرر اتصال إنترنت.")
        info.setWordWrap(True)
        info.setAlignment(Qt.AlignVCenter)
        apply_local_style(info, f"background: {COLORS['primary_light']}; color: {COLORS['primary_pressed']}; border: 1px solid {COLORS['border']}; border-radius: 12px; padding: 16px 22px; font-family: '{FONT_FAMILY}'; font-size: {fs(13)}px;")
        info.setMinimumHeight(64)
        root.addWidget(info)

        self._table = QTableWidget()
        self._table.setColumnCount(6)
        self._table.setHorizontalHeaderLabels(["#", "الفعالية", "التاريخ", "المكان", "حالة المخطط", "الإجراءات"])
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        apply_local_style(self._table, _table_qss() + _scrollbar_qss())
        
        h = self._table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.Interactive)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self._table.setColumnWidth(3, 180)
        self._table.doubleClicked.connect(self._on_row_double_clicked)
        root.addWidget(self._table, 1)

        self._empty_label = QLabel("لا توجد فعاليات حالياً", self._table.viewport())
        self._empty_label.setAlignment(Qt.AlignCenter)
        apply_local_style(self._empty_label, f"color: {COLORS['text_muted']}; background: {COLORS['card']}; font-family: '{FONT_FAMILY}'; font-size: {fs(18)}px; font-weight: bold;")
        self._empty_label.hide()
        self._table.viewport().installEventFilter(self)

        self._status = QLabel("")
        apply_local_style(self._status, f"background: {COLORS['card']}; border: 1px solid {COLORS['border']}; border-radius: 10px; font-family: '{FONT_FAMILY}'; font-size: {fs(13)}px; color: {COLORS['text_muted']}; padding: 10px 16px;")
        root.addWidget(self._status)

    def eventFilter(self, obj, event):
        if obj is self._table.viewport() and event.type() == QEvent.Resize:
            self._empty_label.setGeometry(self._table.viewport().rect())
            self._empty_label.raise_()
        return super().eventFilter(obj, event)

    def refresh(self):
        try:
            self._events = event_service.list_all() or []
        except Exception as e:
            print(f"[event_layout_page] refresh: {e}")
            self._events = []
        self._render_rows(self._events)

    def _apply_filter(self):
        term = (self._search_input.text() or "").strip().lower()
        if not term:
            self._render_rows(self._events)
            return
        filtered = [e for e in self._events if term in (e.get("title") or "").lower()]
        self._render_rows(filtered)

    def _render_rows(self, events):
        self._table.setUpdatesEnabled(False)
        self._table.blockSignals(True)
        try:
            self._table.clearContents()
            self._table.setRowCount(0)
            for i, e in enumerate(events, 1):
                r = self._table.rowCount()
                self._table.insertRow(r)
                self._table.setRowHeight(r, 60)

                eid = e.get("id")
                title = e.get("title") or "-"
                date = e.get("event_date") or "-"
                place = e.get("location") or e.get("place") or "-"

                has = layout_service.has_layout(eid)
                status_txt = "✅ له مخطط" if has else "⬜ بلا مخطط"
                status_color = COLORS["success"] if has else COLORS["text_muted"]

                values = [str(i), title, date, place, status_txt]
                for c, val in enumerate(values):
                    item = QTableWidgetItem(str(val))
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter if c in (1, 3) else Qt.AlignCenter)
                    if c == 0: item.setData(Qt.UserRole, eid)
                    if c == 4:
                        item.setForeground(QColor(status_color))
                        f = item.font(); f.setBold(True); item.setFont(f)
                    if c == 1:
                        f = item.font(); f.setBold(True); item.setFont(f)
                    self._table.setItem(r, c, item)

                self._table.setCellWidget(r, 5, self._build_actions(eid, has))

            term = (self._search_input.text() or "").strip()
            self._empty_label.setText("لا توجد نتائج مطابقة للبحث" if term else "لا توجد فعاليات حالياً")
            self._empty_label.setVisible(not events)
            self._empty_label.raise_()
            self._status.setText(f"📋  عدد الفعاليات: {len(events)}")
        finally:
            self._table.blockSignals(False)
            self._table.setUpdatesEnabled(True)

    def _build_actions(self, event_id, has_layout):
        wrap = QWidget()
        wl = QHBoxLayout(wrap)
        wl.setContentsMargins(2, 2, 2, 2)
        wl.setSpacing(6)
        wl.setAlignment(Qt.AlignCenter)

        edit_btn = QPushButton("📐 تحرير")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setFixedSize(140, 48)
        apply_local_style(edit_btn, _btn_qss(COLORS["primary"], COLORS["primary_hover"], COLORS["primary_pressed"], pad="0px") + "QPushButton { min-width: 140px; max-width: 140px; min-height: 48px; max-height: 48px; }")
        edit_btn.clicked.connect(lambda _, eid=event_id: self._open_editor(eid))
        wl.addWidget(edit_btn)

        if has_layout:
            del_btn = QPushButton("🗑️")
            del_btn.setCursor(Qt.PointingHandCursor)
            del_btn.setFixedSize(48, 48)
            del_btn.setToolTip("حذف المخطط")
            apply_local_style(del_btn, _btn_qss(COLORS["danger"], COLORS["danger_hover"], COLORS["danger_pressed"], pad="0px") + "QPushButton { min-width: 48px; max-width: 48px; min-height: 48px; max-height: 48px; }")
            del_btn.clicked.connect(lambda _, eid=event_id: self._delete_layout(eid))
            wl.addWidget(del_btn)

        return wrap

    def _open_editor(self, event_id):
        if not HAS_WEBENGINE:
            QMessageBox.critical(self, "ميزة غير متاحة", "QtWebEngine غير متاح.")
            return
        title = next((e.get("title") or "" for e in self._events if e.get("id") == event_id), "")
        owner = self.window()
        quit_before = None
        app = QApplication.instance()
        if app is not None:
            quit_before = app.quitOnLastWindowClosed()
            app.setQuitOnLastWindowClosed(False)
        if owner is not None and owner is not self:
            try: owner.hide()
            except: pass
        try:
            dlg = LayoutEditorDialog(self, event_id=event_id, event_title=title)
            try:
                import ui.cmd_theme as ct
                ct.replay_local_styles(dlg, force=True)
            except: pass
            dlg.exec_()
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر فتح محرر المخطط:\n{e}")
        finally:
            try:
                if owner is not None and owner is not self: owner.show()
            except: pass
            try:
                if app is not None and quit_before is not None: app.setQuitOnLastWindowClosed(quit_before)
            except: pass

    def _delete_layout(self, event_id):
        if QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف مخطط هذه الفعالية نهائياً؟", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        ok = layout_service.delete_xml(event_id)
        if ok:
            self.refresh()
            QMessageBox.information(self, "تم", "✅ تم حذف المخطط.")
        else:
            QMessageBox.critical(self, "خطأ", "تعذّر حذف المخطط.")

    def _on_row_double_clicked(self, index):
        item = self._table.item(index.row(), 0)
        if item:
            eid = item.data(Qt.UserRole)
            if eid: self._open_editor(eid)