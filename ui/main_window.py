# -*- coding: utf-8 -*-
from ui.daccord_theme import map_color
"""
============================================================
  main_window.py  (النسخة المُجزَّأة — المرحلة 1 مكتملة)
  ----------------------------------------------------------
  بعد التجزئة:
      • كل الثوابت (COLORS, fs, ...) انتقلت إلى ui/main_window_utils.py
      • كل دوال QSS انتقلت إلى ui/main_window_styles.py
      • كل الـ widgets انتقلت إلى ui/main_window_widgets.py
      • كل الـ delegates انتقلت إلى ui/main_window_delegates.py
      • WrappingTableWidget + HidableHeaderView إلى ui/main_window_table_widgets.py
      • BatchEditDialog إلى ui/main_window_dialogs.py
      • CustomField* إلى ui/main_window_custom_fields.py
      • PersonExcelEditorDialog إلى ui/main_window_excel_editor.py

  هذا الملف يحتوي الآن على:
      • إعداد متغيرات البيئة (يجب أن يبقى هنا أولاً)
      • كل الاستيرادات
      • كلاس MainWindow فقط

  حجم متوقع: ~4500 سطر (بدل ~7000)
============================================================
"""

# ═══════════════════════════════════════════════════════════
#  1) إعداد متغيرات البيئة — قبل أي استيراد لـ PyQt5
# ═══════════════════════════════════════════════════════════
import os

os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
    "--enable-webgl "
    "--ignore-gpu-blocklist "
    "--use-gl=angle "
    "--use-angle=swiftshader "
    "--enable-unsafe-swiftshader "
    "--disable-web-security "
    "--no-sandbox "
    "--allow-file-access-from-files"
)
os.environ["QTWEBENGINE_DISABLE_SANDBOX"] = "1"
os.environ.setdefault("QT_LOGGING_RULES", "qt.webenginecontext=false")


# ═══════════════════════════════════════════════════════════
#  2) استيرادات Python القياسية
# ═══════════════════════════════════════════════════════════
import sys
import socket
import time
from pathlib import Path
from datetime import datetime
from io import BytesIO


# ═══════════════════════════════════════════════════════════
#  3) استيرادات PyQt5
# ═══════════════════════════════════════════════════════════
from PyQt5.QtCore import (
    Qt, QTime, QTimer, QPropertyAnimation, QParallelAnimationGroup,
    QEasingCurve, QUrl, QObject, pyqtSlot, pyqtSignal,
    QRect, QCoreApplication, QThread, QEvent,
)
from PyQt5.QtGui import (
    QColor, QPixmap, QTextDocument, QImage, QFont, QPainter, QPen,
    QPainterPath, QPalette, QFontMetrics, QKeySequence,
)
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QTreeWidget, QTreeWidgetItem,
    QHeaderView, QLineEdit, QMessageBox, QDialog, QInputDialog,
    QGraphicsDropShadowEffect, QGraphicsOpacityEffect,
    QAbstractItemView, QStackedWidget,
    QScrollArea, QTextEdit, QFormLayout,
    QMenu, QCheckBox, QComboBox, QSizePolicy,
    QFileDialog, QGridLayout, QColorDialog,
    QStyledItemDelegate, QCompleter,
    QAbstractItemDelegate, QShortcut, QProgressBar,
)

QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
try:
    QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QCoreApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
except Exception:
    pass

# QtWebEngine (اختياري)
try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView
    from PyQt5.QtWebChannel import QWebChannel
    HAS_WEBENGINE = True
    print("[main_window] [OK] QtWebEngine available")
except ImportError as e:
    HAS_WEBENGINE = False
    QWebEngineView = None
    QWebChannel = None
    print(f"[main_window] [WARN] QtWebEngine unavailable: {e}")


# ═══════════════════════════════════════════════════════════
#  4) استيرادات الخدمات (services)
# ═══════════════════════════════════════════════════════════
from services.person_service import person_service
from services import account_permissions as ap
from services.family_service import family_service
from services.relationship_service import relationship_service
from services.event_service import event_service
from services.invitation_service import invitation_service

try:
    from services.location_service import location_service
    HAS_LOCATION = True
except ImportError:
    HAS_LOCATION = False
    location_service = None

try:
    from services.custom_field_service import (
        custom_field_service, BASE_COLUMN_CHOICES,
    )
    HAS_CUSTOM_FIELDS = True
except ImportError as e:
    HAS_CUSTOM_FIELDS = False
    custom_field_service = None
    BASE_COLUMN_CHOICES = []
    print(f"[main_window] [WARN] custom_field_service unavailable: {e}")

try:
    from services.team_service import team_service
    HAS_TEAM_SERVICE = True
except ImportError as e:
    HAS_TEAM_SERVICE = False
    team_service = None
    print(f"[main_window] [WARN] team_service unavailable: {e}")


# ═══════════════════════════════════════════════════════════
#  5) استيرادات النوافذ المستقلة (ui/*_window.py)
# ═══════════════════════════════════════════════════════════
from ui.events_window import EventsWindow
from ui.reports_window import ReportsWindow
from ui.charts_window import ChartsWindow
from ui.groups_window import GroupsWindow
from ui.roles_window import RolesWindow
from ui.link_window import LinkWindow

try:
    from ui.report_builder_dialog import ReportBuilderDialog
    HAS_REPORT_BUILDER = True
except ImportError:
    HAS_REPORT_BUILDER = False
    ReportBuilderDialog = None

try:
    from ui.relations_dialog import RelationsDialog
    HAS_RELATIONS_DIALOG = True
    print("[main_window] [OK] RelationsDialog available")
except ImportError as e:
    HAS_RELATIONS_DIALOG = False
    RelationsDialog = None
    print(f"[main_window] [WARN] RelationsDialog unavailable: {e}")

try:
    from ui.team_window import TeamWindow
    HAS_TEAM_WINDOW = True
    print("[main_window] [OK] TeamWindow available")
except ImportError as e:
    HAS_TEAM_WINDOW = False
    TeamWindow = None
    print(f"[main_window] [WARN] TeamWindow unavailable: {e}")

from ui.pagination_widget import PaginationBar
from ui.excel_filter_widget import ExcelFilterButton, ExcelFilterPopup


# ═══════════════════════════════════════════════════════════
#  6) استيرادات المكوّنات المُستخرجة (main_window_*)
#     ← ← ← هذه هي الاستيرادات الجديدة بعد التجزئة
# ═══════════════════════════════════════════════════════════
from ui.main_window_utils import (
    LOGO_PATH, FONT_FAMILY, FONT_SCALE, fs, COLORS, apply_local_style,
    toolbar_button_palette,
    DYNAMIC_COMBO_FIELDS, smart_text_align,
    SIDEBAR_EXPANDED_WIDTH, SIDEBAR_COLLAPSED_WIDTH,
    SIDEBAR_MAX_WIDTH, SIDEBAR_ANIM_DURATION, SIDEBAR_TEXT_THRESHOLD,
    PERSONS_PAGE_SIZE_DEFAULT, FAMILIES_PAGE_SIZE_DEFAULT,
)
from ui.main_window_styles import (
    button_qss, input_qss, table_qss, tree_qss, scrollbar_qss,
)
from ui.main_window_widgets import (
    Card, MapBridge, LoadingOverlay,
    NetworkMonitor, NetworkIndicator, SidebarButton,
)
from ui.main_window_delegates import (
    ComboDelegate, DynamicComboDelegate, CustomDynamicDelegate,
)
from ui.main_window_table_widgets import (
    WrappingTableWidget, HidableHeaderView,
)
from ui.main_window_dialogs import BatchEditDialog
from ui.main_window_custom_fields import (
    CustomFieldFormDialog, CustomFieldsManagerDialog,
)
from ui.main_window_excel_editor import PersonExcelEditorDialog
from ui.event_layout_page import EventLayoutsPage
from ui.event_geo_layout_page import EventGeoLayoutsPage
from ui.cloud_settings_page import CloudSettingsPage
from ui.family_map3d_page import FamilyMap3DPage

from ui.welcome_overlay import WelcomeOverlay

# ═══════════════════════════════════════════════════════════
#  7) استيرادات اختيارية (خريطة / openpyxl / qrcode)
# ═══════════════════════════════════════════════════════════
try:
    from map_server.launcher import MapServerLauncher
    HAS_MAP_SERVER = True
    print("[main_window] [OK] MapServerLauncher available")
except ImportError as e:
    HAS_MAP_SERVER = False
    MapServerLauncher = None
    print(f"[main_window] [WARN] map_server unavailable: {e}")

try:
    from openpyxl import Workbook
    from openpyxl.styles import (
        Font as XLFont, Alignment as XLAlignment,
        PatternFill, Border, Side as XLSide,
    )
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
    print("[main_window] [OK] openpyxl available")
except ImportError as e:
    HAS_OPENPYXL = False
    print(f"[main_window] [WARN] openpyxl unavailable: {e}")

try:
    import qrcode
    HAS_QRCODE = True
    print("[main_window] [OK] qrcode available")
except ImportError as e:
    HAS_QRCODE = False
    print(f"[main_window] [WARN] qrcode unavailable: {e}")



class MainWindow(QMainWindow):

    def __init__(self, username="", role="viewer", full_name=""):
        super().__init__()
        self.username = username
        self.role = role
        self.full_name = full_name or username or "مستخدم"

        # صلاحيات الحساب المخصّصة (الصفحات الظاهرة + القراءة فقط)
        self.account_perms = ap.get_permissions(username)
        self.allowed_pages = set(self.account_perms.get("allowed_pages") or ap.ALL_PAGES)
        self.read_only = bool(self.account_perms.get("read_only"))

        self.setWindowTitle("🌳 المِرقاب")
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.resize(1350, 850)
        self.setMinimumSize(1100, 700)

        self.drag_pos = None
        self._current_page = None
        self._sidebar_collapsed = False
        self._sidebar_text_state = False
        self._sidebar_expanded_width = SIDEBAR_EXPANDED_WIDTH
        self._section_state_before_collapse = {}
        self._anim_group = None

        self._pending_lat = None
        self._pending_lng = None
        self._selected_pin_color = "#2563EB"

        self._persons_all_results = []
        self._persons_current_page = 0
        self._persons_page_size = PERSONS_PAGE_SIZE_DEFAULT

        self._families_all_results = []
        self._families_current_page = 0
        self._families_page_size = FAMILIES_PAGE_SIZE_DEFAULT

        self._loc_group_cache = {}

        self._map_launcher = MapServerLauncher() if HAS_MAP_SERVER else None

        self._locations_all_data = []
        self._locations_filtered_data = []
        self._loc_status_filter = "with"

        self._last_selected_rows = []

        self._network_monitor = NetworkMonitor()
        self._network_monitor.status_changed.connect(
            self._on_network_status_changed
        )

        self._build_ui()
        self._apply_account_restrictions()

        # 🆕 إنشاء طبقة التحميل (بعد build_ui)
        self._loading_overlay = LoadingOverlay(self)
        self._loading_overlay.setVisible(False)

        self.switch_page("persons", fallback=True)

        self._setup_batch_delete()

        self._network_monitor.start()

    def open_custom_fields_manager(self):
        """فتح إدارة حقول إضافية"""
        # ... محتوى الدالة القديم ...
        pass
        
    # ⬇️ ضع دالة المحرر هنا مباشرة (تحت دالة الحقول المخصصة أو أي دالة أخرى)
    def open_theme_editor(self):
        """فتح نافذة محرر الثيمات"""
        try:
            from ui.themes.editor.theme_editor import ThemeEditorDialog
            dlg = ThemeEditorDialog(self)
            dlg.exec_()
            
            # بعد إغلاق المحرر، نحدث الزر لنعكس أي تغييرات حدثت
            self._update_theme_button()
            self._apply_sidebar_style()
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, "خطأ", 
                f"تعذّر فتح محرر الثيمات:\n{e}\n\n"
                "تأكد من إنشاء جميع ملفات مجلد ui/themes بشكل صحيح."
            )

    # ============================================================
    # 🆕 سبنر التحميل (داخل MainWindow)
    # ============================================================

    def _show_loading(self, message="يرجى الانتظار"):
        """يعرض السبينر ويجمّد التفاعل مع الواجهة."""
        try:
            if not hasattr(self, "_loading_overlay"):
                return
            self._loading_overlay.start(message)
            QApplication.processEvents()
            QApplication.processEvents()
        except Exception as e:
            print(f"[_show_loading] {e}")

    def _hide_loading(self):
        """يخفي السبينر ويعيد التفاعل."""
        try:
            if hasattr(self, "_loading_overlay"):
                self._loading_overlay.stop()
            QApplication.processEvents()
        except Exception as e:
            print(f"[_hide_loading] {e}")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            if hasattr(self, "_loading_overlay"):
                self._loading_overlay.setGeometry(self.rect())
        except Exception:
            pass
        if hasattr(self, 'welcome_overlay'):
            self.welcome_overlay.refresh_position()

    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, 'welcome_overlay') and not self._welcome_initialized:
            self._welcome_initialized = True
            QTimer.singleShot(100, self.welcome_overlay.show_initial)

    # ============================================================
    # 🗑️ الحذف الجماعي (Ctrl+A + Delete)
    # ============================================================

    def _setup_batch_delete(self):
        try:
            if hasattr(self, "person_table"):
                self.person_table.setSelectionMode(
                    QAbstractItemView.ExtendedSelection
                )
                self.person_table.setSelectionBehavior(
                    QAbstractItemView.SelectRows
                )
                self.person_table.installEventFilter(self)
                self.person_table.viewport().installEventFilter(self)
                self.person_table.itemSelectionChanged.connect(
                    self._save_person_selection
                )
                print("[batch-delete] person_table + viewport ready ✅")
        except Exception as e:
            print(f"[_setup_batch_delete persons] {e}")

        try:
            if hasattr(self, "family_tree"):
                self.family_tree.setSelectionMode(
                    QAbstractItemView.ExtendedSelection
                )
                self.family_tree.installEventFilter(self)
                self.family_tree.viewport().installEventFilter(self)
                print("[batch-delete] family_tree + viewport ready ✅")
        except Exception as e:
            print(f"[_setup_batch_delete families] {e}")

        try:
            self._shortcut_delete = QShortcut(
                QKeySequence(Qt.Key_Delete), self
            )
            self._shortcut_delete.activated.connect(
                self._on_delete_shortcut
            )
            print("[batch-delete] QShortcut (Delete) ready ✅")
        except Exception as e:
            print(f"[_setup_batch_delete shortcut] {e}")

    def _save_person_selection(self):
        try:
            self._last_selected_rows = sorted({
                idx.row() for idx in self.person_table.selectedIndexes()
            })
        except Exception:
            self._last_selected_rows = []

    def _on_delete_shortcut(self):
        try:
            fw = QApplication.focusWidget()
            print(f"[delete-shortcut] focus: "
                  f"{type(fw).__name__ if fw else None}")
        except Exception:
            fw = None

        if getattr(self, "_current_page", None) == "persons":
            try:
                if (hasattr(self, "person_table")
                        and (self.person_table.selectedIndexes()
                             or self._last_selected_rows)):
                    print("[delete-shortcut] → _batch_delete_persons")
                    self._batch_delete_persons()
                    return
            except Exception as e:
                print(f"[delete-shortcut persons] {e}")

        if getattr(self, "_current_page", None) == "families":
            try:
                if (hasattr(self, "family_tree")
                        and self.family_tree.selectedItems()):
                    print("[delete-shortcut] → _batch_delete_families")
                    self._batch_delete_families()
                    return
            except Exception as e:
                print(f"[delete-shortcut families] {e}")

        print("[delete-shortcut] [WARN] No suitable selection")

    def eventFilter(self, obj, event):
        if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Delete:
            print(f"[eventFilter] Delete — obj={type(obj).__name__}")
            try:
                if (hasattr(self, "person_table")
                        and (obj is self.person_table
                             or obj is self.person_table.viewport())):
                    print("[eventFilter] → _batch_delete_persons")
                    self._batch_delete_persons()
                    return True
                if (hasattr(self, "family_tree")
                        and (obj is self.family_tree
                             or obj is self.family_tree.viewport())):
                    print("[eventFilter] → _batch_delete_families")
                    self._batch_delete_families()
                    return True
            except Exception as e:
                import traceback
                print(f"[eventFilter] ❌ {e}")
                traceback.print_exc()
        return super().eventFilter(obj, event)

    def _batch_delete_persons(self):
        try:
            print("\n[_batch_delete_persons] started")
            sel = self.person_table.selectedIndexes()
            rows = sorted({idx.row() for idx in sel})
            if not rows and self._last_selected_rows:
                rows = list(self._last_selected_rows)

            if not rows:
                QMessageBox.information(
                    self, "تنبيه",
                    "لم تحدد أي شخص.\n"
                    "استخدم Ctrl+A لتحديد الكل، "
                    "أو Ctrl+Click للتحديد المتعدد."
                )
                return

            items = []
            for r in rows:
                id_item = self.person_table.item(r, 0)
                if not id_item:
                    continue
                pid = id_item.data(Qt.UserRole)
                if not pid:
                    continue
                name_item = self.person_table.item(r, 2)
                name = name_item.text() if name_item else str(pid)
                items.append((pid, name))

            if not items:
                QMessageBox.warning(
                    self, "تنبيه",
                    "لم يتم العثور على معرّفات صحيحة للصفوف المحددة."
                )
                return

            reply = QMessageBox.question(
                self, "⚠️ تأكيد الحذف النهائي",
                f"سيتم حذف {len(items)} شخص نهائياً\n"
                "مع كل العلاقات والمواقع والحقول المخصصة المرتبطة بهم.\n\n"
                "هل أنت متأكد؟",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

            total = len(items)
            CHUNK_SIZE = 50

            # عرض الشاشة مع شريط التقدم
            self._loading_overlay.start(
                f"جارٍ حذف {total} شخص...", total=total)

            ok, fail, errors = 0, 0, []

            try:
                # حذف على دفعات (chunks) لتفادي حدود SQL
                for start in range(0, total, CHUNK_SIZE):
                    chunk = items[start:start + CHUNK_SIZE]
                    chunk_ids = [pid for pid, _ in chunk]

                    # تحديث الشاشة بالاسم الأول في الدفعة
                    first_name = chunk[0][1] if chunk else ""
                    self._loading_overlay.update_progress(
                        start, total,
                        f"{first_name}  "
                        f"(+{len(chunk) - 1} في نفس الدفعة)")

                    try:
                        # محاولة الحذف الجماعي السريع
                        if hasattr(person_service, "delete_bulk"):
                            result = person_service.delete_bulk(chunk_ids)
                            ok += result.get("ok", 0)
                            fail += result.get("fail", 0)
                            if result.get("errors"):
                                errors.extend(result["errors"])
                        else:
                            # fallback: حذف فردي (بطيء)
                            for pid, name in chunk:
                                try:
                                    person_service.delete(pid)
                                    ok += 1
                                except Exception as e:
                                    errors.append(f"{name}: {e}")
                                    fail += 1
                    except Exception as e:
                        # إذا فشل الحذف الجماعي بالكامل، جرب الحذف الفردي
                        print(f"[batch chunk fallback] {e}")
                        for pid, name in chunk:
                            try:
                                person_service.delete(pid)
                                ok += 1
                            except Exception as e2:
                                errors.append(f"{name}: {e2}")
                                fail += 1

                    # تحديث الشاشة بنهاية الدفعة
                    last_name = chunk[-1][1] if chunk else ""
                    self._loading_overlay.update_progress(
                        min(start + CHUNK_SIZE, total),
                        total,
                        f"{last_name}  ✓")
            finally:
                self._hide_loading()

            msg = f"✅ تم حذف {ok} شخص."
            if fail:
                msg += f"\n⚠️ فشل حذف {fail}."
                if errors:
                    msg += "\n\nأول الأخطاء:\n" + "\n".join(errors[:3])
            QMessageBox.information(self, "نتيجة الحذف", msg)
            self.refresh_persons()
        except Exception:
            import traceback
            traceback.print_exc()
            self._hide_loading()
    # ============================================================
    #  بناء الواجهة الرئيسية
    # ============================================================

    def _build_ui(self):
        central = QWidget()
        central.setStyleSheet(f"background-color: {COLORS['bg']};")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_titlebar())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._build_sidebar())
        body.addWidget(self._build_content(), 1)
        root.addLayout(body, 1)



    def _build_titlebar(self):
        bar = QFrame()
        bar.setObjectName("TitleBar")
        bar.setFixedHeight(60)
        bar.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['card']};
                border: none;
                border-radius: 0px;
            }}
        """)
        bar.mousePressEvent = self._titlebar_press
        bar.mouseMoveEvent = self._titlebar_move
        bar.mouseReleaseEvent = self._titlebar_release

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(15, 0, 15, 0)
        layout.setSpacing(10)

        logo = QLabel()
        self.titlebar_logo = logo
        logo.setFixedSize(40, 40)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("background: transparent; border: none;")
        pix_loaded = False
        try:
            if LOGO_PATH.exists():
                pix = QPixmap(str(LOGO_PATH))
                if not pix.isNull():
                    pix = pix.scaled(38, 38, Qt.KeepAspectRatio,
                                     Qt.SmoothTransformation)
                    logo.setPixmap(pix)
                    pix_loaded = True
        except Exception:
            pix_loaded = False
        if not pix_loaded:
            logo.setText("🌳")
            logo.setStyleSheet(
                f"font-size: {fs(26)}px; color: {COLORS['primary']}; "
                "background: transparent; border: none;"
            )
        layout.addWidget(logo)

        title = QLabel("المِرقاب")
        self.titlebar_title = title
        title.setObjectName("BarTitle")
        title.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(15)}px; font-weight: bold;
            color: {COLORS['text']};
        """)
        layout.addWidget(title)
        layout.addStretch()

        if self.username:
            role_ar = {"admin": "مدير", "editor": "محرر",
                       "viewer": "مشاهد"}.get(
                self.role, self.role or "مستخدم"
            )
            user_lbl = QLabel(f"👤  {self.full_name}")
            user_lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px; font-weight: bold;
                color: {COLORS['text']};
                padding: 0 8px;
            """)
            layout.addWidget(user_lbl)

            role_lbl = QLabel(f"({role_ar})")
            role_lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                color: {COLORS['primary']};
                background-color: {COLORS['primary_light']};
                border-radius: 6px;
                padding: 3px 10px;
                font-weight: bold;
            """)
            layout.addWidget(role_lbl)

            sep = QLabel("│")
            sep.setStyleSheet(f"color: {COLORS['border']}; font-size: {fs(16)}px;")
            layout.addWidget(sep)

        self.clock_label = QLabel("--:--")
        self.clock_label.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(14)}px; font-weight: bold;
            color: {COLORS['text_muted']};
        """)
        layout.addWidget(self.clock_label)

        timer = QTimer(self)
        timer.timeout.connect(self._update_clock)
        timer.start(1000)
        self._update_clock()

        layout.addSpacing(15)

        def ctrl_btn(text, slot, tooltip, name="WindowCtrl"):
            b = QPushButton(text)
            b.setObjectName(name)
            b.setFixedSize(44, 38)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tooltip)
            b.clicked.connect(slot)
            return b

        # 🆕 زر الثيم كقائمة منسدلة
        self.theme_btn = QPushButton("☀️ الفاتح")
        self.theme_btn.setObjectName("ThemeToggle")
        self.theme_btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        
        # إنشاء القائمة المنسدلة
        self.theme_menu = QMenu(self.theme_btn)
        self.theme_menu.setLayoutDirection(Qt.RightToLeft)
        
        # إضافة الخيارات
        self.act_light = self.theme_menu.addAction("☀️ المظهر الفاتح")
        self.act_dark = self.theme_menu.addAction("🌙 المظهر الداكن")
        self.act_corp = self.theme_menu.addAction("💙 الأزرق")
        self.theme_menu.addSeparator()
        self.act_editor = self.theme_menu.addAction("🎨 محرر الثيمات...")
        self.act_cloud = self.theme_menu.addAction("⚙️ الإعدادات")
        
        # ربط الأحداث
        self.act_light.triggered.connect(lambda: self._set_theme("light"))
        self.act_dark.triggered.connect(lambda: self._set_theme("dark"))
        self.act_corp.triggered.connect(lambda: self._set_theme("corporate"))
        self.act_editor.triggered.connect(self.open_theme_editor)
        self.act_cloud.triggered.connect(
            lambda: self.switch_page("cloud_settings"))
        
        self.theme_btn.clicked.connect(self._show_theme_menu)
        
        layout.addWidget(self.theme_btn)

        # زر الإعدادات بجانب زر الثيم مباشرة
        self.cloud_btn = QPushButton("⚙️ الإعدادات")
        self.cloud_btn.setObjectName("CloudSettingsBtn")
        self.cloud_btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.cloud_btn.setCursor(Qt.PointingHandCursor)
        self.cloud_btn.setToolTip("⚙️ الإعدادات")
        self.cloud_btn.clicked.connect(
            lambda: self.switch_page("cloud_settings"))
        layout.addWidget(self.cloud_btn)

        # زر رفع التغييرات إلى السحابة — يظهر مفعّلًا عند الحاجة فقط
        self.upload_btn = QPushButton("☁️ رفع")
        self.upload_btn.setObjectName("UploadBtn")
        self.upload_btn.setFixedSize(160, 60)
        self.upload_btn.setEnabled(False)
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.setToolTip("لا توجد تغييرات تحتاج رفعًا")
        self.upload_btn.clicked.connect(self._upload_pending_data)
        layout.addWidget(self.upload_btn)
        self._upload_timer = QTimer(self)
        self._upload_timer.timeout.connect(self._refresh_upload_button)
        self._upload_timer.start(2500)

        self._update_theme_button()

        layout.addWidget(ctrl_btn("−", self.showMinimized, "تصغير"))
        layout.addWidget(ctrl_btn("□", self._toggle_max, "تكبير"))
        layout.addWidget(ctrl_btn("×", self.close, "إغلاق", "WindowClose"))
        return bar

    def _refresh_upload_button(self):
        """تفعيل زر الرفع فقط عند وجود تغييرات محلية لم تُرفع."""
        try:
            from database import db_manager
            pending = db_manager.has_pending_upload()
        except Exception:
            pending = False
        self.upload_btn.setEnabled(pending)
        self.upload_btn.setToolTip(
            "رفع التغييرات إلى السحابة" if pending
            else "لا توجد تغييرات تحتاج رفعًا")

    def _upload_pending_data(self):
        class _UploadThread(QThread):
            def run(self):
                try:
                    from database import db_manager
                    self.result = db_manager.upload_now()
                except Exception as exc:
                    self.result = {"ok": False, "error": str(exc)}

        thread = _UploadThread(self)
        thread.result = None
        self._upload_thread = thread
        thread.finished.connect(lambda: self._on_upload_finished(thread))
        self.upload_btn.setEnabled(False)
        self.upload_btn.setText("⏳ جارٍ الرفع...")
        self._show_loading("☁️ جارٍ رفع البيانات إلى السحابة...")
        thread.start()

    def _on_upload_finished(self, thread):
        self._hide_loading()
        result = getattr(thread, "result", None) or {}
        self.upload_btn.setText("☁️ رفع")
        if result.get("ok"):
            self._refresh_upload_button()
            QMessageBox.information(
                self, "تم", "تم رفع التغييرات إلى السحابة ✅")
        else:
            QMessageBox.warning(
                self, "تنبيه",
                "تعذّر الرفع: " + (result.get("error") or "خطأ غير معروف"))

    def _refresh_theme_menu(self):
        """إضافة الثيمات المخصصة المحفوظة إلى قائمة الثيمات."""
        for action in getattr(self, "_custom_theme_actions", []):
            self.theme_menu.removeAction(action)
        self._custom_theme_actions = []
        try:
            from ui.themes.core.theme_loader import get_available_themes
            builtin = {"light", "dark", "corporate"}
            customs = [t for t in get_available_themes()
                       if t["id"] not in builtin]
        except Exception:
            customs = []
        if not customs:
            return
        self.theme_menu.addSeparator()
        self._custom_theme_actions.append(self.theme_menu.actions()[-1])
        for theme in customs:
            action = self.theme_menu.addAction(f"🎨 {theme['name']}")
            action.triggered.connect(
                lambda checked=False, tid=theme["id"]: self._set_theme(tid))
            self._custom_theme_actions.append(action)

    def _show_theme_menu(self):
        """عرض القائمة المنسدلة للثيمات عند الضغط على الزر"""
        self._refresh_theme_menu()
        pos = self.theme_btn.mapToGlobal(self.theme_btn.rect().bottomLeft())
        self.theme_menu.exec_(pos)

    def _set_theme(self, theme_id):
        """تطبيق ثيم معين (يُستدعى من القائمة)"""
        try:
            from ui import theme_manager
            theme_manager.apply(QApplication.instance(), theme_id)
            self._update_theme_button()
            self._apply_sidebar_style()
            self._apply_logo_band_style()
            self._reapply_map_link_styles()
            
            # تحديثات إضافية للصفحات
            try:
                import ui.cmd_theme as ct
                if hasattr(self, "_event_layouts_page"):
                    ct.replay_local_styles(self._event_layouts_page, force=True)
                if hasattr(self, "_event_geo_layouts_page"):
                    ct.replay_local_styles(self._event_geo_layouts_page, force=True)
            except Exception:
                pass
                
            QApplication.processEvents()
            if not getattr(self, "_sidebar_collapsed", False):
                self._update_sidebar_width()
                
        except Exception as e:
            print(f"[_set_theme] {e}")

    def _update_theme_button(self):
        """تحديث نص وزر الثيم بناءً على الثيم النشط"""
        try:
            from ui import theme_manager
            current = theme_manager.current()
            
            if current == "light":
                self.theme_btn.setText("☀️ الفاتح")
            elif current == "dark":
                self.theme_btn.setText("🌙 الداكن")
            elif current == "corporate":
                self.theme_btn.setText("💙 الأزرق")
            else:
                self.theme_btn.setText(f"🎨 {current}")

            self._apply_toolbar_styles()

        except Exception as e:
            print(f"[_update_theme_button] {e}")

    def _apply_toolbar_styles(self):
        """أزرار الثيم والإعدادات والرفع بدرجات متناسقة من لون القائمة الجانبية."""
        try:
            if not hasattr(self, "theme_btn"):
                return
            p = toolbar_button_palette()
            common = (
                f'font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px; '
                "font-weight: bold; padding: 3px 10px; "
                "border: none; border-radius: 6px;"
            )

            def qss(name, bg, hover):
                return (
                    f"QPushButton#{name} {{ background-color: {bg}; "
                    f"color: {p['text']}; {common} }} "
                    f"QPushButton#{name}:hover {{ background-color: {hover}; }}"
                )

            apply_local_style(
                self.theme_btn,
                qss("ThemeToggle", p["dark"], p["hover_dark"]))
            apply_local_style(
                self.cloud_btn,
                qss("CloudSettingsBtn", p["mid"], p["hover_mid"]))
            apply_local_style(
                self.upload_btn,
                qss("UploadBtn", p["light"], p["hover_light"]) +
                f" QPushButton#UploadBtn:disabled {{ "
                f"background-color: {p['disabled_bg']}; "
                f"color: {p['disabled_text']}; }}"
            )
        except Exception as e:
            print(f"[_apply_toolbar_styles] {e}")

    def _update_clock(self):
        self.clock_label.setText(QTime.currentTime().toString("hh:mm AP"))

    def _on_network_status_changed(self, connected, ping):
        try:
            if getattr(self, "network_indicator", None) is not None:
                self.network_indicator.set_status(connected, ping)
        except Exception as e:
            print(f"[_on_network_status_changed] {e}")

    def _titlebar_press(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def _titlebar_move(self, event):
        if event.buttons() == Qt.LeftButton and self.drag_pos:
            self.move(event.globalPos() - self.drag_pos)
            event.accept()

    def _titlebar_release(self, event):
        self.drag_pos = None

    def _toggle_max(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

        # ═══════════════════════════════════════════════════════
        #  البناء الجديد: صفحات + أقسام قابلة للطي
        # ═══════════════════════════════════════════════════════
    def _build_sidebar(self):
        self.sidebar = QFrame()
        self.sidebar.setProperty("force_ltr", True)
        self.sidebar.setLayoutDirection(Qt.LeftToRight)
        self.sidebar.setObjectName("SidebarPanel")
        self.sidebar.setMinimumWidth(SIDEBAR_EXPANDED_WIDTH)
        self.sidebar.setMaximumWidth(SIDEBAR_EXPANDED_WIDTH)

        outer_layout = QVBoxLayout(self.sidebar)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # ─── فاصل رفيع أعلى القائمة ───
        top_shine = QFrame()
        self._top_shine = top_shine
        top_shine.setObjectName("TopShine")
        top_shine.setFixedHeight(2)
        top_shine.setAttribute(Qt.WA_TransparentForMouseEvents)
        outer_layout.addWidget(top_shine)

        self._sidebar_scroll = QScrollArea()
        self._sidebar_scroll.setObjectName("SidebarScroll")
        self._sidebar_scroll.setProperty("force_ltr", True)
        self._sidebar_scroll.setLayoutDirection(Qt.LeftToRight)
        self._sidebar_scroll.setWidgetResizable(True)
        self._sidebar_scroll.setFrameShape(QFrame.NoFrame)
        self._sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._sidebar_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._sidebar_content = QWidget()
        self._sidebar_content.setObjectName("SidebarContent")
        self._sidebar_content.setProperty("force_ltr", True)
        self._sidebar_content.setLayoutDirection(Qt.LeftToRight)

        layout = QVBoxLayout(self._sidebar_content)
        layout.setContentsMargins(12, 14, 12, 14)
        layout.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(6)

        self.sidebar_title = QLabel("القائمة")
        self.sidebar_title.setObjectName("SidebarTitle")
        self.sidebar_title.setProperty("force_ltr", True)
        self.sidebar_title.setLayoutDirection(Qt.LeftToRight)
        self.sidebar_title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        title_row.addWidget(self.sidebar_title)
        title_row.addStretch()
        layout.addLayout(title_row)

        self._nav_buttons = {}
        self._quick_buttons = []
        self._section_headers = {}
        self._section_containers = {}

        def add_page(key, icon, text):
            btn = SidebarButton(icon, text)
            btn.clicked.connect(lambda _, k=key: self.switch_page(k))
            layout.addWidget(btn)
            self._nav_buttons[key] = btn
            return btn

        def add_action(icon, text, slot, enabled=True,
                       tooltip=None, tooltip_if_disabled=None):
            btn = SidebarButton(icon, text)
            btn.setCheckable(False)
            if tooltip:
                btn.setToolTip(tooltip)
            btn.clicked.connect(slot)
            if not enabled:
                btn.setEnabled(False)
                if tooltip_if_disabled:
                    btn.setToolTip(tooltip_if_disabled)
            layout.addWidget(btn)
            self._quick_buttons.append(btn)
            return btn

        def add_section(section_key, icon, title):
            header = SidebarButton(icon, title, is_section_header=True)
            header.clicked.connect(
                lambda _, k=section_key: self._toggle_section(k)
            )
            layout.addWidget(header)
            self._section_headers[section_key] = header

            container = QWidget()
            container.setProperty("force_ltr", True)
            container.setLayoutDirection(Qt.LeftToRight)
            container.setStyleSheet("background: transparent;")
            cl = QVBoxLayout(container)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(2)
            container.setVisible(False)
            layout.addWidget(container)
            self._section_containers[section_key] = container
            return cl

        def add_sub_page(container_layout, key, icon, text):
            btn = SidebarButton(icon, text, is_sub=True)
            btn.clicked.connect(lambda _, k=key: self.switch_page(k))
            container_layout.addWidget(btn)
            self._nav_buttons[key] = btn
            return btn

        def add_sub_action(container_layout, icon, text, slot,
                           enabled=True, tooltip=None,
                           tooltip_if_disabled=None):
            btn = SidebarButton(icon, text, is_sub=True)
            btn.setCheckable(False)
            if tooltip:
                btn.setToolTip(tooltip)
            btn.clicked.connect(slot)
            if not enabled:
                btn.setEnabled(False)
                if tooltip_if_disabled:
                    btn.setToolTip(tooltip_if_disabled)
            container_layout.addWidget(btn)
            self._quick_buttons.append(btn)
            return btn

        def add_divider():
            line = QFrame()
            line.setObjectName("Divider")
            line.setFixedHeight(1)
            line.setToolTip("")
            layout.addWidget(line)

        add_page("persons", "👥", "الأشخاص")

        c = add_section("section_families", "🏠", "دليل العائلات")
        add_sub_page(c, "families", "🏠", "العائلات")
        add_sub_page(c, "tree",     "🌳", "شجرة العائلات")
        add_sub_page(c, "family_map3d", "🌐", "خريطة العائلات ثلاثية الأبعاد")

        add_page("link", "🧲", "الربط التلقائي")

        self.relations_sidebar_btn = add_action(
            "🔗", "إدارة العلاقات",
            self._open_relations_from_sidebar,
            enabled=HAS_RELATIONS_DIALOG,
            tooltip="اختر شخصًا ثم افتح نافذة إدارة علاقاته",
            tooltip_if_disabled="⚠️ يتطلب وجود ui/relations_dialog.py",
        )
        self.relations_sidebar_btn.setProperty("requires_page", "relations")

        c = add_section("section_map", "🗺️", "الخريطة")
        add_sub_page(c, "map", "🗺️", "خريطة العناوين")
        locate_btn = add_sub_action(
            c, "🌐", "تحديد موقع",
            self.open_external_map,
            enabled=HAS_MAP_SERVER,
            tooltip="تفتح خريطة تفاعلية في المتصفح على http://127.0.0.1:8766",
            tooltip_if_disabled=(
                "⚠️ يتطلب وجود مجلد map_server/\n"
                "تأكد من إنشاء: map_server/launcher.py"
            ),
        )
        locate_btn.setProperty("requires_page", "locate_map")

        c = add_section("section_ops", "⚙️", "إدارة العمليات")
        add_sub_page(c, "events", "📅", "الفعاليات")
        add_sub_page(c, "event_layouts", "📐", "تنظيم الفعاليات")
        add_sub_page(c, "event_geo_layouts", "🗺️", "تنظيم الفعاليات (ج)")
        team_btn = add_sub_page(c, "team", "👥", "الفريق العامل")
        if not HAS_TEAM_WINDOW:
            team_btn.setEnabled(False)
            team_btn.setToolTip(
                "⚠️ يتطلب وجود ui/team_window.py و services/team_service.py"
            )
        add_sub_page(c, "roles",  "🪪", "الأدوار والمهام")
        add_sub_page(c, "groups", "🏷️", "المجموعات")

        c = add_section("section_reports", "📋", "التقارير والتحليلات")
        add_sub_page(c, "reports", "📋", "التقارير")
        report_builder_btn = add_sub_action(
            c, "📇", "منشئ التقارير",
            self.open_report_builder,
            enabled=HAS_REPORT_BUILDER,
            tooltip_if_disabled=(
                "يتطلب وجود ui/report_builder_dialog.py\n"
                "تأكد من إضافته إلى المشروع."
            ),
        )
        report_builder_btn.setProperty("requires_page", "report_builder")
        add_sub_page(c, "charts", "📉", "الرسوم البيانية")
        add_sub_page(c, "stats",  "📊", "الإحصاءات")

        add_divider()

        batch_btn = add_action(
            "✏️", "تعديل جماعي",
            self.batch_edit_persons,
        )
        batch_btn.setProperty("requires_page", "batch_edit")

        fields_btn = add_action(
            "🧩", "حقول إضافية",
            self.open_custom_fields_manager,
            enabled=HAS_CUSTOM_FIELDS,
            tooltip="إضافة / تعديل / حذف أعمدة مخصصة تظهر في وضع ايكسل",
            tooltip_if_disabled="يتطلب وجود services/custom_field_service.py",
        )
        fields_btn.setProperty("requires_page", "custom_fields")

        layout.addStretch()

        self.side_persons = QLabel(
            f"👥  الأشخاص: {person_service.count()}"
        )
        self.side_persons.setObjectName("SidebarStat")
        self.side_persons.setProperty("force_ltr", True)
        self.side_persons.setLayoutDirection(Qt.LeftToRight)
        self.side_persons.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(self.side_persons)

        self.side_families = QLabel(
            f"🏠  العائلات: {family_service.count()}"
        )
        self.side_families.setObjectName("SidebarStat")
        self.side_families.setProperty("force_ltr", True)
        self.side_families.setLayoutDirection(Qt.LeftToRight)
        self.side_families.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(self.side_families)

        layout.addSpacing(10)

        self.exit_btn = QPushButton("  🚪    خروج")
        self.exit_btn.setObjectName("ExitButton")
        self.exit_btn.setProperty("force_ltr", True)
        self.exit_btn.setLayoutDirection(Qt.LeftToRight)
        self.exit_btn.setFixedHeight(44)
        self.exit_btn.setCursor(Qt.PointingHandCursor)
        self.exit_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {COLORS['danger']};
                border: none; border-radius: 8px;
                text-align: left; padding: 0 18px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(13)}px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: rgba(239, 68, 68, 0.15); }}
        """)
        self.exit_btn.clicked.connect(self.close)
        layout.addWidget(self.exit_btn)

        self._sidebar_scroll.setWidget(self._sidebar_content)
        outer_layout.addWidget(self._sidebar_scroll)
        # ═══════════════════════════════════════════════════════
        #  النقر على أي مكان فارغ في القائمة → طي/توسيع
        # ═══════════════════════════════════════════════════════
        def _bg_click(event):
            if event.button() == Qt.LeftButton:
                self._toggle_sidebar()

        self.sidebar.mousePressEvent = _bg_click
        self._sidebar_content.mousePressEvent = _bg_click

        self._update_sidebar_width()
        self._apply_sidebar_style()
        return self.sidebar

    def _update_sidebar_width(self):
        """عرض القائمة يتكيّف مع خط الثيم الحالي (لا حجم ثابت)."""
        try:
            all_btns = (
                list(self._nav_buttons.values())
                + list(self._quick_buttons)
                + list(self._section_headers.values())
                + [self.exit_btn]
            )
            needed = max((b.sizeHint().width() for b in all_btns),
                         default=0) + 55
            self._sidebar_expanded_width = max(
                SIDEBAR_EXPANDED_WIDTH,
                min(needed, SIDEBAR_MAX_WIDTH),
            )
            if not getattr(self, "_sidebar_collapsed", False):
                self.sidebar.setMinimumWidth(self._sidebar_expanded_width)
                self.sidebar.setMaximumWidth(self._sidebar_expanded_width)
        except Exception:
            self._sidebar_expanded_width = SIDEBAR_EXPANDED_WIDTH

    def _apply_account_restrictions(self):
        """إخفاء الصفحات غير المسموحة وتعطيل التعديل للحسابات للقراءة فقط."""
        allowed = set(getattr(self, "allowed_pages", None) or ap.ALL_KEYS)
        # لا نُقفل صفحة الإعدادات على المدير أبدًا كي لا يُحبس خارج الصلاحيات
        if self.role == "admin" or self.username == "admin":
            allowed.add("cloud_settings")
        for key, btn in getattr(self, "_nav_buttons", {}).items():
            btn.setVisible(key in allowed)

        # إخفاء الإجراءات الإضافية غير المسموحة بمفاتيحها المستقلة
        for btn in getattr(self, "_quick_buttons", []):
            required = btn.property("requires_page")
            if required and required not in allowed:
                btn.setVisible(False)

        # إخفاء الأقسام التي لم يبقَ لها أي عنصر مسموح، مع الإبقاء
        # على الأقسام المسموحة مطوية كما كانت (لا نفتحها تلقائيًا)
        for key, container in getattr(self, "_section_containers", {}).items():
            keys_in_section = [
                k for k, b in getattr(self, "_nav_buttons", {}).items()
                if b.parentWidget() is container
            ]
            keys_in_section += [
                b.property("requires_page")
                for b in getattr(self, "_quick_buttons", [])
                if b.parentWidget() is container and b.property("requires_page")
            ]
            has_pages = any(k in allowed for k in keys_in_section)
            header = getattr(self, "_section_headers", {}).get(key)
            if has_pages:
                if header is not None:
                    header.setVisible(True)
            else:
                container.setVisible(False)
                if header is not None:
                    header.setVisible(False)

        if "cloud_settings" not in allowed:
            try:
                self.cloud_btn.setVisible(False)
            except Exception:
                pass
            try:
                self.act_cloud.setVisible(False)
            except Exception:
                pass

        if getattr(self, "read_only", False):
            for btn in getattr(self, "_quick_buttons", []):
                btn.setEnabled(False)
                btn.setToolTip("🔒 هذا الحساب للقراءة فقط")
            try:
                self.upload_btn.setVisible(False)
            except Exception:
                pass
            badge = getattr(self, "role_badge", None)
            if badge is not None and "قراءة فقط" not in badge.text():
                badge.setText(badge.text() + " · قراءة فقط")

    def _apply_page_read_only(self, index):
        """تعطيل أزرار الإضافة/التعديل/الحذف داخل الصفحة لحسابات القراءة فقط."""
        if self.role == "admin" or self.username == "admin":
            return
        if not getattr(self, "read_only", False):
            return
        page = self.stack.widget(index)
        if page is None:
            return
        words = ("إضافة", "تعديل", "حذف", "مسح", "حفظ", "رفع", "استيراد",
                 "إنشاء", "تغيير", "تفعيل", "تعطيل", "تعديل جماعي",
                 "➕", "✏️", "🗑️", "💾")
        for btn in page.findChildren(QPushButton):
            text = btn.text() or ""
            if any(word in text for word in words):
                btn.setEnabled(False)
                if not btn.toolTip():
                    btn.setToolTip("🔒 هذا الحساب للقراءة فقط")

    def _apply_sidebar_style(self):
        """أنماط القائمة الجانبية: خضراء في الفاتح، عامة في الداكن."""
        try:
            from ui import theme_manager
            current_theme = theme_manager.current()
            light = current_theme == "light"
            daccord = current_theme == "daccord"
            custom = current_theme not in ("light", "dark", "daccord", "corporate")
        except Exception:
            light = False
            daccord = False
            custom = False

        # خلفيات القائمة تختلف حسب الثيم، وتُطبَّق محلياً فوراً (وليس عبر
        # setStyleSheet المؤجّل الذي يحتاج إعادة تشغيل لكي يظهر)
        if custom:
            # ثيم مخصص: يُطبَّق لون القائمة محليًا حتى لا يتجاوزه لون العناصر الأبناء
            panel = COLORS.get("sidebar_bg") or COLORS.get("sidebar_green", "#1E293B")
            apply_local_style(
                self.sidebar, f"QFrame {{ background-color: {panel}; }}")
            apply_local_style(self._sidebar_scroll, f"""
                QScrollArea {{ border: none; background: {panel}; }}
                QScrollArea > QWidget > QWidget {{ background: {panel}; }}
                QScrollBar:vertical {{
                    background: {panel}; width: 6px; border-radius: 3px; margin: 0;
                }}
                QScrollBar::handle:vertical {{
                    background: {COLORS.get('sidebar_hover', '#64748B')};
                    border-radius: 3px; min-height: 30px;
                }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                    height: 0; background: none;
                }}
            """)
            apply_local_style(self._sidebar_content, f"background: {panel};")
            for container in getattr(self, "_section_containers", {}).values():
                apply_local_style(container, f"background: {panel};")
            self._top_shine.setVisible(False)
        elif daccord:
            # ثيم مستقل: لوحة كحلية للقائمة الجانبية مع بقاء force_ltr
            panel = "#142B4A"
            apply_local_style(
                self.sidebar, f"QFrame {{ background-color: {panel}; }}")
            apply_local_style(self._sidebar_scroll, f"""
                QScrollArea {{ border: none; background: {panel}; }}
                QScrollArea > QWidget > QWidget {{ background: {panel}; }}
                QScrollBar:vertical {{
                    background: {panel}; width: 6px; border-radius: 3px; margin: 0;
                }}
                QScrollBar::handle:vertical {{
                    background: #3B82F6; border-radius: 3px; min-height: 30px;
                }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                    height: 0; background: none;
                }}
            """)
            apply_local_style(self._sidebar_content, f"background: {panel};")
            for container in getattr(self, "_section_containers", {}).values():
                apply_local_style(container, f"background: {panel};")
            self._top_shine.setVisible(False)
        elif light:
            # لون خاص بتعديلات المحرر فقط؛ لا يغيّر الثيم الفاتح الافتراضي
            green = COLORS.get("editor_sidebar_color") or "#047857"
            apply_local_style(
                self.sidebar, f"QFrame {{ background-color: {green}; }}")
            apply_local_style(self._sidebar_scroll, f"""
                QScrollArea {{ border: none; background: {green}; }}
                QScrollArea > QWidget > QWidget {{ background: {green}; }}
                QScrollBar:vertical {{
                    background: {green}; width: 6px; border-radius: 3px; margin: 0;
                }}
                QScrollBar::handle:vertical {{
                    background: rgba(255,255,255,0.35);
                    border-radius: 3px; min-height: 30px;
                }}
                QScrollBar::handle:vertical:hover {{
                    background: rgba(255,255,255,0.6);
                }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                    height: 0; background: none;
                }}
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                    background: none;
                }}
            """)
            apply_local_style(self._sidebar_content, f"background: {green};")
            for container in getattr(self, "_section_containers", {}).values():
                apply_local_style(container, f"background: {green};")
            self._top_shine.setVisible(False)
        else:
            # الثيم الداكن: أخضر متوسط كما كان (داكن لكن ليس شديدًا)
            panel = "#065F46"
            apply_local_style(
                self.sidebar, f"QFrame {{ background-color: {panel}; }}")
            apply_local_style(self._sidebar_scroll, f"""
                QScrollArea {{ border: none; background: {panel}; }}
                QScrollArea > QWidget > QWidget {{ background: {panel}; }}
                QScrollBar:vertical {{
                    background: {panel}; width: 6px; border-radius: 3px; margin: 0;
                }}
                QScrollBar::handle:vertical {{
                    background: rgba(16,185,129,0.4);
                    border-radius: 3px; min-height: 30px;
                }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                    height: 0; background: none;
                }}
            """)
            apply_local_style(self._sidebar_content, f"background: {panel};")
            for container in getattr(self, "_section_containers", {}).values():
                apply_local_style(container, f"background: {panel};")
            self._top_shine.setVisible(True)

        # أنماط العناصر نفسها (النصوص والأزرار) — واحدة في الثيمين
        self._apply_sidebar_widget_styles()

        # تطبيق فوري دون انتظار حدث الظهور (مثلاً عند التبديل)
        if light or daccord or custom:
            try:
                import ui.cmd_theme as ct
                ct.replay_local_styles(self.sidebar)
            except Exception:
                pass

    def _apply_sidebar_widget_styles(self):
        """إعادة تطبيق أنماط عناصر القائمة بعد كل تبديل ثيم."""
        apply_local_style(self.sidebar_title, f"""
            QLabel#SidebarTitle {{
                font-family: "{FONT_FAMILY}";
                font-size: {fs(10)}px; font-weight: bold;
                color: #94A3B8; padding: 0 12px;
                text-align: left;
            }}
        """)
        for label in (self.side_persons, self.side_families):
            apply_local_style(label, f"""
                QLabel#SidebarStat {{
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(11)}px;
                    color: #ECF0F1; padding: 6px 12px;
                    text-align: left;
                }}
            """)
        self.sidebar_title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for label in (self.side_persons, self.side_families):
            label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        apply_local_style(self.exit_btn, f"""
            QPushButton#ExitButton {{
                background-color: transparent;
                color: {COLORS['danger']};
                border: none; border-radius: 8px;
                text-align: left; padding: 0 13px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(13)}px; font-weight: bold;
            }}
            QPushButton#ExitButton[collapsed="true"] {{
                background-color: transparent;
                color: {COLORS['danger']};
                border: none; border-radius: 8px;
                text-align: center; padding: 0;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(23)}px; font-weight: bold;
            }}
            QPushButton#ExitButton:hover {{
                background-color: rgba(239, 68, 68, 0.15);
            }}
        """)
        for btn in self.sidebar.findChildren(SidebarButton):
            btn._refresh_style()

    def _toggle_section(self, section_key):
        """يفتح/يغلق قسم عند النقر على عنوانه."""
        container = self._section_containers.get(section_key)
        header = self._section_headers.get(section_key)
        if container is None or header is None:
            return

        # إن كانت القائمة مطوية → لا نفتحها من الزر (فقط من الفراغ)
        if self.sidebar.width() <= SIDEBAR_COLLAPSED_WIDTH + 20:
            return

        # قلب الحالة
        currently_open = container.isVisible()
        self._set_section_expanded(section_key, not currently_open)

    def _set_section_expanded(self, section_key, expanded):
        container = self._section_containers.get(section_key)
        header = self._section_headers.get(section_key)
        if container is None or header is None:
            return
        if expanded:
            container.setVisible(True)
            eff = QGraphicsOpacityEffect(container)
            container.setGraphicsEffect(eff)
            anim = QPropertyAnimation(eff, b"opacity", self)
            anim.setDuration(180)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.start()
        else:
            container.setVisible(False)
        header.set_expanded(expanded)

    def _toggle_sidebar(self):
        self._sidebar_collapsed = not self._sidebar_collapsed
        collapsed = self._sidebar_collapsed

        start_width = self.sidebar.width()
        end_width = (SIDEBAR_COLLAPSED_WIDTH if collapsed
                     else self._sidebar_expanded_width)

        anim_min = QPropertyAnimation(self.sidebar, b"minimumWidth")
        anim_min.setDuration(SIDEBAR_ANIM_DURATION)
        anim_min.setStartValue(start_width)
        anim_min.setEndValue(end_width)
        anim_min.setEasingCurve(QEasingCurve.InOutCubic)

        anim_max = QPropertyAnimation(self.sidebar, b"maximumWidth")
        anim_max.setDuration(SIDEBAR_ANIM_DURATION)
        anim_max.setStartValue(start_width)
        anim_max.setEndValue(end_width)
        anim_max.setEasingCurve(QEasingCurve.InOutCubic)

        anim_max.valueChanged.connect(self._on_sidebar_width_changed)

        self._anim_group = QParallelAnimationGroup()
        self._anim_group.addAnimation(anim_min)
        self._anim_group.addAnimation(anim_max)
        self._anim_group.finished.connect(
            lambda: self._on_sidebar_animation_finished(collapsed)
        )
        self._anim_group.start()

    def _on_sidebar_width_changed(self, width):
        should_collapse = width < SIDEBAR_TEXT_THRESHOLD
        if should_collapse == self._sidebar_text_state:
            return
        self._sidebar_text_state = should_collapse
        self._apply_text_state(should_collapse)

    def _on_sidebar_animation_finished(self, collapsed):
        self._apply_text_state(collapsed)
        self._sidebar_text_state = collapsed
        # بعد الفتح يُعاد حساب العرض من النصوص الكاملة (لا من الأيقونات)
        if not collapsed:
            self._update_sidebar_width()
            self._sidebar_content.adjustSize()

    def _apply_text_state(self, collapsed):
        # هوامش أصغر في الوضع المطوي حتى لا تُقتطع الأزرار
        margins = (2, 14, 2, 14) if collapsed else (20, 20, 20, 20)
        self._sidebar_content.layout().setContentsMargins(*margins)
        self.sidebar_title.setVisible(not collapsed)
        self.side_persons.setVisible(not collapsed)
        self.side_families.setVisible(not collapsed)

        if collapsed:
            self.exit_btn.setText("🚪")
            self.exit_btn.setToolTip("خروج")
            self.exit_btn.setFixedSize(52, 50)
        else:
            self.exit_btn.setText("  🚪    خروج")
            self.exit_btn.setToolTip("")
            self.exit_btn.setFixedHeight(44)
        self.exit_btn.setProperty("collapsed", collapsed)
        try:
            self.exit_btn.style().unpolish(self.exit_btn)
            self.exit_btn.style().polish(self.exit_btn)
            self.exit_btn.update()
        except Exception:
            pass

        for btn in self._nav_buttons.values():
            btn.set_collapsed(collapsed)
        for btn in self._quick_buttons:
            btn.set_collapsed(collapsed)
        for header in self._section_headers.values():
            header.set_collapsed(collapsed)
            # عند الطي تُخفى عناوين الأقسام ويبقى أيقونات الصفحات فقط
            header.setVisible(not collapsed)
        if collapsed:
            # حفظ حالة الأقسام قبل الطي لاستعادتها عند التوسيع
            if not self._section_state_before_collapse:
                self._section_state_before_collapse = {
                    key: container.isVisible()
                    for key, container in self._section_containers.items()
                }
            # إبقاء كل الصفحات الفرعية ظاهرة كأيقونات للتنقل أثناء الطي
            for key, container in self._section_containers.items():
                container.setVisible(True)
                header = self._section_headers.get(key)
                if header is not None:
                    header.set_expanded(True)
        else:
            # إعادة الأقسام إلى حالتها الأصلية (لا تبقى مطوية)
            if self._section_state_before_collapse:
                for key, was_open in self._section_state_before_collapse.items():
                    self._set_section_expanded(key, was_open)
                self._section_state_before_collapse = {}

    def _build_main_logo_band(self):
        LOGO_PX = 70
        band = QFrame()
        band.setObjectName("MainLogoBand")
        self.logo_band = band
        band.setFixedHeight(LOGO_PX + 22)
        band.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['card']},
                    stop:0.6 {COLORS['card']},
                    stop:1 {COLORS['primary_light']});
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        lay = QHBoxLayout(band)
        lay.setContentsMargins(20, 10, 20, 10)
        lay.setSpacing(16)

        logo = QLabel()
        self.logo_label = logo
        logo.setFixedSize(LOGO_PX, LOGO_PX)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("background: transparent; border: none;")
        pix_loaded = False
        try:
            if LOGO_PATH.exists():
                pix = QPixmap(str(LOGO_PATH))
                if not pix.isNull():
                    pix = pix.scaled(
                        LOGO_PX - 4, LOGO_PX - 4,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation
                    )
                    logo.setPixmap(pix)
                    pix_loaded = True
        except Exception:
            pix_loaded = False
        if not pix_loaded:
            logo.setText("🌳")
            logo.setStyleSheet(
                f"font-size: {fs(32)}px; color: {COLORS['sidebar']}; "
                "background: transparent; border: none;"
            )
        lay.addWidget(logo)

        txt_col = QVBoxLayout()
        txt_col.setSpacing(4)
        t1 = QLabel("المِرقاب")
        self.logo_title = t1
        t1.setStyleSheet(f"""
            color: {COLORS['sidebar']};
            background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(18)}px; font-weight: bold;
        """)
        txt_col.addWidget(t1)
        t2 = QLabel("نظام إدارة العائلات والعلاقات الاجتماعية")
        self.logo_subtitle = t2
        t2.setStyleSheet(f"""
            color: {COLORS['text_muted']};
            background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        txt_col.addWidget(t2)
        lay.addLayout(txt_col)
        lay.addStretch()
        return band

    def _apply_logo_band_style(self):
        """شريط الشعار: نص أبيض بلا إطار في الثيم الداكن."""
        try:
            from ui import theme_manager
            current = theme_manager.current()
        except Exception:
            current = "light"
        dark = current == "dark"
        blue = current == "corporate"
        # بلا إطار في الثيمات الثلاثة (ples الفاتح والأزرق المطلوبان)
        border = "border: none;"
        # rgb(...) لا يخضع لخريطة تحويل الألوان فيبقى أبيضًا نقيًا
        band_bg = ("rgb(255, 255, 255)" if blue else
                   f"""qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 {COLORS['card']},
                        stop:0.6 {COLORS['card']},
                        stop:1 {COLORS['primary_light']})""")
        title_color = "rgb(255, 255, 255)" if dark else COLORS['sidebar']
        sub_color = "#9AA0A6" if dark else COLORS['text_muted']
        apply_local_style(self.logo_band, f"""
            QFrame {{
                background: {band_bg};
                {border}
                border-radius: 12px;
            }}
        """)
        apply_local_style(self.logo_title, f"""
            color: {title_color}; background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(18)}px; font-weight: bold;
        """)
        apply_local_style(self.logo_subtitle, f"""
            color: {sub_color}; background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)

    def apply_app_identity(self):
        """تطبيق اسم البرنامج والشعار المحفوظين في ملفات المشروع."""
        try:
            from ui.cloud_settings_page import load_app_settings
            cfg = load_app_settings()
            name = cfg.get("app_name", "").strip()
            if name:
                self.setWindowTitle(name)
            bar_title = cfg.get("titlebar_title", "").strip() or name
            header_title = cfg.get("header_title", "").strip() or name
            if bar_title and hasattr(self, "titlebar_title"):
                self.titlebar_title.setText(bar_title)
            if header_title and hasattr(self, "logo_title"):
                self.logo_title.setText(header_title)
            path = cfg.get("logo_path", "").strip()
            if path and Path(path).exists():
                pix = QPixmap(path)
                if not pix.isNull():
                    self.logo_label.setPixmap(pix.scaled(
                        66, 66, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    if hasattr(self, "titlebar_logo"):
                        self.titlebar_logo.setText("")
                        self.titlebar_logo.setPixmap(pix.scaled(
                            38, 38, Qt.KeepAspectRatio,
                            Qt.SmoothTransformation))
        except Exception:
            pass

    def _build_content(self):
        content = QFrame()
        content.setStyleSheet(f"background-color: {COLORS['bg']};")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        layout.addWidget(self._build_main_logo_band())
        self._apply_logo_band_style()
        self.apply_app_identity()

        top = QHBoxLayout()
        self.page_title = QLabel("الأشخاص")
        self.page_title.setObjectName("PageTitle")
        self.page_title.setLayoutDirection(Qt.LeftToRight)
        self._page_title_default_qss = f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(22)}px; font-weight: bold;
            color: {COLORS['text']};
            text-align: left;
        """
        apply_local_style(self.page_title, self._page_title_default_qss)
        top.addWidget(self.page_title)
        top.addStretch()

        self.quick_search_input = QLineEdit()
        self.quick_search_input.setPlaceholderText("🔍  بحث سريع...")
        self.quick_search_input.setFixedWidth(280)
        self.quick_search_input.setStyleSheet(input_qss())
        self.quick_search_input.returnPressed.connect(self.quick_search)
        top.addWidget(self.quick_search_input)

        self.network_indicator = NetworkIndicator()
        top.addWidget(self.network_indicator)

        layout.addLayout(top)

        self.stack = QStackedWidget()
        self.welcome_overlay = WelcomeOverlay(self, content_widget=self.stack)
        self._welcome_initialized = False
        self.stack.addWidget(self._build_persons_page())    # 0
        self.stack.addWidget(self._build_families_page())   # 1
        self.stack.addWidget(GroupsWindow())                # 2
        self.stack.addWidget(RolesWindow())                 # 3
        self.stack.addWidget(LinkWindow())                  # 4
        self.stack.addWidget(EventsWindow())                # 5
        self.stack.addWidget(ReportsWindow())               # 6
        self.stack.addWidget(ChartsWindow())                # 7
        self.stack.addWidget(self._build_stats_page())      # 8
        self.stack.addWidget(self._build_tree_page())       # 9
        self.stack.addWidget(self._build_map_page())        # 10

        if HAS_TEAM_WINDOW:
            try:
                self._team_widget = TeamWindow()
            except Exception as e:
                print(f"[main_window] Could not create TeamWindow: {e}")
                self._team_widget = QLabel(
                    "⚠️ تعذّر تحميل صفحة الفريق العامل"
                )
                self._team_widget.setAlignment(Qt.AlignCenter)
            self.stack.addWidget(self._team_widget)
        else:
            placeholder = QLabel(
                "⚠️  صفحة الفريق العامل غير متاحة\n\n"
                "تأكد من:\n"
                "  • services/team_service.py\n"
                "  • ui/team_window.py"
            )
            placeholder.setAlignment(Qt.AlignCenter)
            placeholder.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}";
                font-size: {fs(14)}px;
                color: {COLORS['text_muted']};
                background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
                padding: 40px;
            """)
            self._team_widget = placeholder
            self.stack.addWidget(placeholder)

        self._event_layouts_page = EventLayoutsPage()
        self.stack.addWidget(self._event_layouts_page)   # 12
        # الأنماط المحلية للصفحة تُطبَّق فوراً في كلا الثيمين
        try:
            import ui.cmd_theme as ct
            ct.replay_local_styles(self._event_layouts_page, force=True)
        except Exception:
            pass

        self._event_geo_layouts_page = EventGeoLayoutsPage()
        self.stack.addWidget(self._event_geo_layouts_page)   # 13
        # أنماط صفحة الخرائط المحلية تُطبَّق في كلا الثيمين أيضاً
        try:
            import ui.cmd_theme as ct
            ct.replay_local_styles(
                self._event_geo_layouts_page, force=True
            )
        except Exception:
            pass

        # صفحة إعدادات السحابة (تُفتح من الزر ⚙️ في الشريط العلوي)
        self.cloud_settings_page = CloudSettingsPage(self)
        self.cloud_settings_page._main_window = self
        self.stack.addWidget(self.cloud_settings_page)   # 14

        # صفحة خريطة العائلات والعلاقات ثلاثية الأبعاد
        self.family_map3d_page = FamilyMap3DPage(self)
        self.stack.addWidget(self.family_map3d_page)     # 15

        # ─── تسجيل الصفحات ذات الألوان المرسومة يدويًا لتُحدَّث مع الثيم ───
        try:
            from ui.themes.core.theme_applier import (
                register_dynamic_widget, register_theme_callback,
            )
            for i in range(self.stack.count()):
                page = self.stack.widget(i)
                if page is not None and (
                        hasattr(page, "apply_theme_colors")
                        or hasattr(page, "apply_theme")):
                    register_dynamic_widget(page)

            # الصفحات الثانوية تعرّف apply_theme_colors() على مستوى الوحدة
            for module_name in (
                    "events_window", "roles_window",
                    "event_layout_page", "event_geo_layout_page"):
                try:
                    module = __import__(
                        f"ui.{module_name}", fromlist=["apply_theme_colors"])
                    callback = getattr(module, "apply_theme_colors", None)
                    if callback:
                        register_theme_callback(callback)
                except Exception:
                    pass
        except Exception:
            pass

        layout.addWidget(self.stack, 1)
        return content

    def switch_page(self, key, fallback=False):
        if hasattr(self, 'welcome_overlay'):
            self.welcome_overlay.dismiss_initial()

        allowed = getattr(self, 'allowed_pages', None)
        if allowed:
            allowed = set(allowed)
            if self.role == "admin" or self.username == "admin":
                allowed.add("cloud_settings")
            if key not in allowed:
                if not fallback:
                    return  # الصفحة غير مسموحة: لا نفتح أي صفحة أخرى
                key = next(
                    (k for k in ("persons", "families", "stats") if k in allowed),
                    next(iter(allowed)),
                )

        index = {
            "persons":  0, "families": 1, "groups": 2, "roles": 3,
            "link": 4, "events": 5, "reports": 6, "charts": 7,
            "stats": 8, "tree": 9, "map": 10,
            "team": 11, "event_layouts": 12,
            "event_geo_layouts": 13,
            "cloud_settings": 14,
            "family_map3d": 15,
        }[key]
        self.stack.setCurrentIndex(index)
        self._apply_page_read_only(index)
        self._current_page = key

        titles = {
            "persons":  "👥  الأشخاص",
            "families": "🏠  العائلات",
            "tree":     "🌳  شجرة العائلات",
            "family_map3d": "🌐  خريطة العائلات ثلاثية الأبعاد",
            "map":      "🗺️  خريطة العناوين",
            "groups":   "🎯  المجموعات",
            "roles":    "🎭  الأدوار والمهام",
            "team":     "👥  الفريق العامل",
            "link":     "🔗  الربط التلقائي",
            "events":   "🎉  الفعاليات والدعوات",
            "reports":  "📋  التقارير",
            "charts":   "📉  الرسوم البيانية",
            "stats":    "📊  لوحة المعلومات",
            "event_layouts": "📐  تنظيم الفعاليات",
            "event_geo_layouts": "🗺️  تنظيم الفعاليات (ج)",
            "cloud_settings": "⚙️  الإعدادات",
        }
        self.page_title.setText(titles[key])
        # عنوان صفحة الإحصاءات يأخذ نفس الأخضر الموحّد لبقية عناوين الصفحة
        if key == "stats":
            apply_local_style(self.page_title, f"""
                font-family: "{FONT_FAMILY}";
                font-size: {fs(15)}px; font-weight: bold; color: #FFFFFF;
                background-color: {COLORS['sidebar_green']};
                border-radius: 10px; padding: 8px 16px;
                text-align: left;
                qproperty-alignment: AlignLeft;
            """)
        else:
            apply_local_style(self.page_title, self._page_title_default_qss)

        for k, btn in self._nav_buttons.items():
            btn.setChecked(k == key)

        try:
            if key == "persons":
                self.refresh_persons()
            elif key == "families":
                self.refresh_families()
            elif key == "tree":
                self._load_top_families()
            elif key == "map":
                self._refresh_map()
                self._refresh_locations_report()
            elif key == "stats":
                self.refresh_stats()
            elif key == "team":
                try:
                    if (hasattr(self, "_team_widget")
                            and hasattr(self._team_widget, "refresh")):
                        self._team_widget.refresh()
                except Exception as e:
                    print(f"[switch_page team refresh] {e}")
            elif key == "groups":
                for i in range(self.stack.count()):
                    w = self.stack.widget(i)
                    if isinstance(w, GroupsWindow):
                        w.refresh(); break
            elif key == "roles":
                for i in range(self.stack.count()):
                    w = self.stack.widget(i)
                    if isinstance(w, RolesWindow):
                        w.refresh(); break
            elif key == "link":
                for i in range(self.stack.count()):
                    w = self.stack.widget(i)
                    if isinstance(w, LinkWindow):
                        w._update_progress(); break
            elif key == "event_layouts":
                try:
                    self._event_layouts_page.refresh()
                except Exception as e:
                    print(f"[switch_page event_layouts refresh] {e}")
            elif key == "event_geo_layouts":
                try:
                    self._event_geo_layouts_page.refresh()
                except Exception as e:
                    print(f"[switch_page event_geo_layouts refresh] {e}")
            elif key == "cloud_settings":
                try:
                    self.cloud_settings_page.reload()
                except Exception as e:
                    print(f"[switch_page cloud_settings reload] {e}")
            elif key == "family_map3d":
                try:
                    self.family_map3d_page.reload_data()
                except Exception as e:
                    print(f"[switch_page family_map3d reload] {e}")
        except Exception:
            import traceback
            traceback.print_exc()

    def closeEvent(self, event):
        try:
            from database.db_manager import is_deferred, commit_sync
            if is_deferred():
                reply = QMessageBox.question(
                    self, "تغييرات غير مرفوعة",
                    "لديك تغييرات محلية لم تُرفع إلى السحابة.\n\n"
                    "هل تريد رفعها الآن قبل الإغلاق؟",
                    QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
                    QMessageBox.Save,
                )
                if reply == QMessageBox.Save:
                    result = commit_sync()
                    if not result["ok"]:
                        confirm = QMessageBox.question(
                            self, "فشل الرفع",
                            f"تعذّر الرفع:\n{result['error']}\n\n"
                            "هل تريد الإغلاق على أي حال؟",
                            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
                        )
                        if confirm != QMessageBox.Yes:
                            event.ignore()
                            return
                elif reply == QMessageBox.Cancel:
                    event.ignore()
                    return
        except Exception as e:
            print(f"[closeEvent is_deferred] {e}")

        try:
            if getattr(self, "_network_monitor", None) is not None:
                self._network_monitor.stop()
        except Exception as e:
            print(f"[main_window.closeEvent] network monitor: {e}")

        self._stop_map_server()
        super().closeEvent(event)
        # البرنامج لا يخرج تلقائيًا (setQuitOnLastWindowClosed=False)،
        # لذا نطلب الخروج صراحةً كي تُطلق aboutToQuit ويُغلق الخادم.
        QApplication.quit()

    def _stop_map_server(self):
        """إيقاف خادم الخريطة بأمان، سواء أنشأه البرنامج أو تبنّاه."""
        try:
            if getattr(self, "_map_launcher", None) is not None:
                self._map_launcher.stop()
        except Exception as e:
            print(f"[main_window._stop_map_server] {e}")
    # ============================================================
    # العلاقات والفريق العامل
    # ============================================================
    def _open_relations_for(self, pid):
        if not HAS_RELATIONS_DIALOG:
            QMessageBox.warning(self, "ميزة غير متاحة",
                "لم يتم العثور على ملف ui/relations_dialog.py\n\n"
                "تأكد من إنشاء الملف في مجلد ui/.")
            return
        if not pid:
            QMessageBox.warning(self, "تنبيه", "معرّف الشخص غير صالح.")
            return
        try:
            dlg = RelationsDialog(self, person_id=pid)
            dlg.exec_()
            self.refresh_persons()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح نافذة العلاقات:\n{e}")

    def _open_relations_from_sidebar(self):
        if not HAS_RELATIONS_DIALOG:
            QMessageBox.warning(self, "ميزة غير متاحة",
                "لم يتم العثور على ملف ui/relations_dialog.py")
            return
        pid = None
        try:
            row = self.person_table.currentRow()
            if row >= 0:
                item = self.person_table.item(row, 0)
                if item:
                    pid = item.data(Qt.UserRole)
        except Exception:
            pid = None
        if not pid:
            pid = self._pick_person_for_relations()
            if not pid:
                return
        self._open_relations_for(pid)

    def _open_team_for(self, pid):
        if not HAS_TEAM_SERVICE:
            QMessageBox.warning(self, "ميزة غير متاحة",
                "خدمة الفريق العامل غير متوفرة.\n"
                "تأكد من وجود services/team_service.py")
            return
        try:
            positions = team_service.get_person_positions(pid)
        except Exception as e:
            positions = []
            print(f"[_open_team_for] {e}")
        if not positions:
            QMessageBox.information(self, "تنبيه",
                "هذا الشخص غير معيّن في أي منصب حاليًا.")
            return
        if len(positions) == 1:
            try:
                self.switch_page("team")
            except Exception:
                pass
            return
        menu = QMenu(self)
        menu.setLayoutDirection(Qt.RightToLeft)
        menu.setStyleSheet(f"""
            QMenu {{ background: white; border: 1px solid {COLORS['border']};
                border-radius: 10px; padding: 6px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                color: {COLORS['text']}; }}
            QMenu::item {{ padding: 10px 24px; border-radius: 6px;
                min-width: 320px; }}
            QMenu::item:selected {{ background-color: {COLORS['primary_light']};
                color: {COLORS['primary_pressed']}; }}
        """)
        title = menu.addAction(f"👥  {len(positions)} منصب:")
        title.setEnabled(False)
        for p in positions:
            icon = p.get("position_icon") or "•"
            text = (f"{icon}  {p.get('position_title') or '—'}"
                    f"  —  {p.get('structure_name') or '—'}")
            menu.addAction(text)
        chosen = menu.exec_(
            self.person_table.viewport().mapToGlobal(
                self.person_table.rect().center()
            )
        ) if self._current_page == "persons" else menu.exec_(
            self.cursor().pos()
        )
        if chosen is not None:
            try:
                self.switch_page("team")
            except Exception:
                pass

    def _pick_person_for_relations(self):
        try:
            persons = person_service.list_all_with_team_marker()
        except Exception as e:
            QMessageBox.warning(self, "تنبيه",
                f"تعذّر تحميل قائمة الأشخاص:\n{e}")
            return None
        if not persons:
            QMessageBox.information(self, "تنبيه",
                "لا يوجد أشخاص بعد. أضف شخصًا أولًا.")
            return None
        dlg = QDialog(self)
        dlg.setWindowTitle("🔗  اختر شخصًا لإدارة علاقاته")
        dlg.setLayoutDirection(Qt.RightToLeft)
        dlg.setStyleSheet(f"background-color: {COLORS['bg']};")
        dlg.setMinimumSize(600, 620)
        dlg.resize(680, 680)
        root = QVBoxLayout(dlg)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        header = QLabel("🔗  اختر شخصًا لإدارة علاقاته")
        header.setStyleSheet(f"""
            background-color: {COLORS['purple']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(15)}px;
            font-weight: bold; padding: 16px 22px;""")
        header.setAlignment(Qt.AlignCenter)
        root.addWidget(header)
        body = QWidget()
        body.setStyleSheet(f"background: {COLORS['card']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(18, 16, 18, 16)
        bl.setSpacing(10)
        search = QLineEdit()
        search.setPlaceholderText("🔍  بحث بالاسم أو رقم السجل أو الهاتف...")
        search.setStyleSheet(input_qss())
        search.setMinimumHeight(42)
        bl.addWidget(search)
        list_widget = QTableWidget()
        list_widget.setColumnCount(4)
        list_widget.setHorizontalHeaderLabels(
            ["#", "الاسم الكامل", "رقم السجل", "الهاتف"])
        list_widget.setEditTriggers(QAbstractItemView.NoEditTriggers)
        list_widget.setSelectionBehavior(QAbstractItemView.SelectRows)
        list_widget.setSelectionMode(QAbstractItemView.SingleSelection)
        list_widget.verticalHeader().setVisible(False)
        list_widget.setAlternatingRowColors(True)
        list_widget.setStyleSheet(table_qss() + scrollbar_qss())
        lh = list_widget.horizontalHeader()
        lh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        lh.setSectionResizeMode(1, QHeaderView.Stretch)
        lh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        lh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        bl.addWidget(list_widget, 1)
        def _render(persons_to_show):
            list_widget.setUpdatesEnabled(False)
            list_widget.blockSignals(True)
            try:
                list_widget.clearContents()
                list_widget.setRowCount(0)
                for i, p in enumerate(persons_to_show, 1):
                    r = list_widget.rowCount()
                    list_widget.insertRow(r)
                    try:
                        is_team = p.get("_is_team", False)
                        name_disp = (f"⭐ {p['full_name']}" if is_team
                                     else (p.get("full_name") or "-"))
                    except Exception:
                        name_disp = p.get("full_name") or "-"
                    values = [str(i), name_disp,
                              p.get("registration_number") or "-",
                              p.get("phone") or "-"]
                    for c, val in enumerate(values):
                        item = QTableWidgetItem(str(val))
                        item.setTextAlignment(
                            Qt.AlignRight | Qt.AlignVCenter if c == 1
                            else Qt.AlignCenter)
                        if c == 0:
                            item.setData(Qt.UserRole, p["id"])
                        list_widget.setItem(r, c, item)
            finally:
                list_widget.blockSignals(False)
                list_widget.setUpdatesEnabled(True)
        _render(persons)
        def _apply_search():
            term = search.text().strip().lower()
            if not term:
                _render(persons)
                return
            filtered = []
            for p in persons:
                name = (p.get("full_name") or "").lower()
                reg = (p.get("registration_number") or "").lower()
                phone = (p.get("phone") or "").lower()
                alt = (p.get("alt_phone") or "").lower()
                if term in name or term in reg or term in phone or term in alt:
                    filtered.append(p)
            _render(filtered)
        search.textChanged.connect(lambda _: _apply_search())
        list_widget.doubleClicked.connect(lambda *_: dlg.accept())
        root.addWidget(body, 1)
        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{ background: white;
                border-top: 1px solid {COLORS['border']}; }}""")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(18, 12, 18, 12)
        fl.addStretch()
        cancel = QPushButton("❌  إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(42)
        cancel.setStyleSheet(button_qss("#94A3B8", "#CBD5E1",
                                        "#64748B", padding="10px 26px"))
        cancel.clicked.connect(dlg.reject)
        fl.addWidget(cancel)
        open_btn = QPushButton("🔗  إدارة العلاقات")
        open_btn.setCursor(Qt.PointingHandCursor)
        open_btn.setMinimumHeight(42)
        open_btn.setStyleSheet(button_qss(COLORS["purple"],
            COLORS["purple_hover"], COLORS["purple_pressed"],
            padding="10px 26px"))
        open_btn.clicked.connect(dlg.accept)
        fl.addWidget(open_btn)
        root.addWidget(footer)
        if dlg.exec_() != QDialog.Accepted:
            return None
        row = list_widget.currentRow()
        if row < 0:
            QMessageBox.information(dlg, "تنبيه",
                "اختر شخصًا من القائمة أولًا.")
            return None
        item = list_widget.item(row, 0)
        if not item:
            return None
        return item.data(Qt.UserRole)

    # ============================================================
    # صفحة الخريطة + تقرير المواقع
    # ============================================================
    def _build_map_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.map_person_combo = QComboBox()
        self.map_person_combo.setEditable(True)
        self.map_person_combo.setStyleSheet(input_qss())
        self.map_person_combo.currentIndexChanged.connect(
            self._on_map_person_changed)
        self.map_label_combo = QComboBox()
        self.map_label_combo.setEditable(True)
        self.map_label_combo.setStyleSheet(input_qss())
        if HAS_LOCATION and location_service is not None:
            for lb in location_service.LABELS:
                self.map_label_combo.addItem(lb)
        self.map_address_input = QLineEdit()
        self.map_address_input.setStyleSheet(input_qss())
        self.map_color_btn = QPushButton("●")
        self._update_color_btn_style()
        self.map_group_combo = QComboBox()
        self.map_group_combo.setStyleSheet(input_qss())
        self._refresh_map_groups()
        self.map_view = None
        self.map_table = None
        self.map_table_header = None
        self.map_status = QLabel("")
        self.map_status.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            color: {COLORS['text_muted']}; padding: 4px 8px;
            background: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 8px;""")
        layout.addWidget(self.map_status)
        report_card = self._build_locations_report_card()
        layout.addWidget(report_card, 1)
        return page

    def _update_color_btn_style(self):
        color = self._selected_pin_color
        try:
            self.map_color_btn.setStyleSheet(f"""
                QPushButton {{ background-color: {color}; color: white;
                    border: 2px solid #FFFFFF; border-radius: 8px;
                    font-size: 20px; font-weight: bold; }}
                QPushButton:hover {{ border: 2px solid {COLORS['primary']}; }}
            """)
        except Exception:
            pass

    def _pick_pin_color(self):
        initial = QColor(self._selected_pin_color)
        color = QColorDialog.getColor(initial, self, "اختر لون الدبوس")
        if color.isValid():
            self._selected_pin_color = color.name()
            self._update_color_btn_style()

    def _refresh_map_groups(self):
        try:
            from services.group_service import group_service
            groups = group_service.list_all()
        except Exception as e:
            print(f"[_refresh_map_groups] {e}")
            groups = []
        if not hasattr(self, "map_group_combo"):
            return
        current = self.map_group_combo.currentData()
        self.map_group_combo.blockSignals(True)
        self.map_group_combo.clear()
        self.map_group_combo.addItem("- بدون مجموعة -", None)
        for g in groups:
            label = f"{g['name']}  ({g.get('members_count', 0)})"
            self.map_group_combo.addItem(label, g["id"])
        if current is not None:
            idx = self.map_group_combo.findData(current)
            if idx >= 0:
                self.map_group_combo.setCurrentIndex(idx)
        self.map_group_combo.blockSignals(False)

    def _refresh_map(self):
        if not HAS_LOCATION or location_service is None:
            try:
                self.map_status.setText("⚠️  خدمة العناوين غير متوفرة.")
            except Exception:
                pass
            return
        current_id = self.map_person_combo.currentData()
        self.map_person_combo.blockSignals(True)
        self.map_person_combo.clear()
        self.map_person_combo.addItem("- اختر شخصًا -", None)
        try:
            persons = person_service.list_all_with_team_marker()
        except Exception:
            persons = []
        for p in persons:
            name = p.get("full_name") or "-"
            if p.get("_is_team"):
                name = f"⭐ {name}"
            self.map_person_combo.addItem(
                f"{name}  (#{p['id']})", p["id"])
        if current_id:
            idx = self.map_person_combo.findData(current_id)
            if idx >= 0:
                self.map_person_combo.setCurrentIndex(idx)
        self.map_person_combo.blockSignals(False)
        self._refresh_map_groups()

    def _on_map_person_changed(self):
        pid = self.map_person_combo.currentData()
        if not pid:
            return
        try:
            for row in range(self.locations_report_table.rowCount()):
                item = self.locations_report_table.item(row, 0)
                if item and item.data(Qt.UserRole) == pid:
                    self.locations_report_table.selectRow(row)
                    self.locations_report_table.scrollToItem(item)
                    break
        except Exception as e:
            print(f"[highlight row] {e}")

    def _on_map_load_finished(self, ok):
        pass

    def _on_map_clicked(self, lat, lng):
        self.map_status.setText(
            f"📍  الإحداثيات المختارة: {lat:.5f}, {lng:.5f}")
        self._pending_lat = lat
        self._pending_lng = lng

    def _geocode_address(self):
        if not HAS_LOCATION or location_service is None:
            QMessageBox.warning(self, "تنبيه",
                "خدمة العناوين غير متوفرة.")
            return
        raw = self.map_address_input.text().strip()
        if not raw:
            QMessageBox.warning(self, "تنبيه",
                "اكتب شيئًا في خانة العنوان.")
            return
        self.map_status.setText("🌐  جارٍ تحديد الإحداثيات...")
        QApplication.processEvents()
        try:
            lat, lng = location_service.resolve_location(raw)
        except Exception:
            lat, lng = location_service.geocode(raw)
        if lat is None or lng is None:
            self.map_status.setText("⚠️  لم يُعثر على الإحداثيات.")
            return
        self._pending_lat = lat
        self._pending_lng = lng
        self.map_status.setText(f"✅  الإحداثيات: {lat:.5f}, {lng:.5f}")

    def _save_location(self):
        if not HAS_LOCATION or location_service is None:
            QMessageBox.warning(self, "تنبيه",
                "خدمة العناوين غير متوفرة.")
            return
        pid = self.map_person_combo.currentData()
        if not pid:
            QMessageBox.warning(self, "تنبيه", "اختر شخصًا أولًا.")
            return
        label = self.map_label_combo.currentText().strip() or "منزل"
        address = self.map_address_input.text().strip()
        if not address:
            QMessageBox.warning(self, "تنبيه", "اكتب العنوان.")
            return
        lat = self._pending_lat
        lng = self._pending_lng
        if lat is None or lng is None:
            try:
                lat, lng = location_service.resolve_location(address)
            except Exception:
                lat, lng = location_service.geocode(address)
        color = self._selected_pin_color
        group_id = self.map_group_combo.currentData()
        try:
            location_service.create(
                pid, label, address, lat, lng,
                color=color, group_id=group_id)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر الحفظ:\n{e}")
            return
        self._pending_lat = None
        self._pending_lng = None
        self.map_address_input.clear()
        self._refresh_locations_report()

    def _delete_location(self, loc_id):
        try:
            location_service.delete(loc_id)
        except Exception:
            pass
        self._refresh_locations_report()

    def _redraw_all_markers(self):
        pass

    def _refresh_map_persons_overlay(self):
        pass

    def _init_map_html(self):
        pass

    def _on_map_overlay_person_clicked(self, person_id):
        pass

    def _on_map_row_double_click(self, row, col):
        pass

    def _build_locations_report_card(self):
        card = Card()
        root = QVBoxLayout(card)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        header = QLabel("📋  تقرير المواقع الشامل - كل الأشخاص")
        header.setStyleSheet(f"""
            background-color: {COLORS['success']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px;
            font-weight: bold; padding: 12px 18px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;""")
        root.addWidget(header)
        filters_bar = QWidget()
        filters_bar.setStyleSheet(f"background: {COLORS['card']};")
        fb = QHBoxLayout(filters_bar)
        fb.setContentsMargins(14, 12, 14, 12)
        fb.setSpacing(8)
        self._loc_status_filter = "with"
        self._loc_status_btns = {}
        for key, label in [
            ("all", "📋  الكل"), ("with", "📍  لديهم مواقع"),
            ("without", "❌  بلا مواقع")
        ]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumHeight(38)
            btn.clicked.connect(lambda _, k=key:
                self._on_loc_status_filter(k))
            fb.addWidget(btn)
            self._loc_status_btns[key] = btn
        self._loc_status_btns["with"].setChecked(True)
        self._update_loc_status_btn_styles()
        fb.addSpacing(10)
        lbl_grp = QLabel("👥")
        lbl_grp.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(14)}px;
            color: {COLORS['text']};""")
        fb.addWidget(lbl_grp)
        self.loc_filter_group = QComboBox()
        self.loc_filter_group.setStyleSheet(input_qss())
        self.loc_filter_group.setMinimumHeight(38)
        self.loc_filter_group.setMinimumWidth(180)
        self.loc_filter_group.currentIndexChanged.connect(
            lambda _: self._apply_locations_filters())
        fb.addWidget(self.loc_filter_group)
        lbl_type = QLabel("📍")
        lbl_type.setStyleSheet(lbl_grp.styleSheet())
        fb.addWidget(lbl_type)
        self.loc_filter_type = QComboBox()
        self.loc_filter_type.setStyleSheet(input_qss())
        self.loc_filter_type.setMinimumHeight(38)
        self.loc_filter_type.setMinimumWidth(150)
        self.loc_filter_type.currentIndexChanged.connect(
            lambda _: self._apply_locations_filters())
        fb.addWidget(self.loc_filter_type)
        self.loc_search_input = QLineEdit()
        self.loc_search_input.setPlaceholderText(
            "🔍  بحث بالاسم / الهاتف / رقم السجل...")
        self.loc_search_input.setStyleSheet(input_qss())
        self.loc_search_input.setMinimumHeight(38)
        self.loc_search_input.setMinimumWidth(240)
        self.loc_search_input.textChanged.connect(
            lambda _: self._apply_locations_filters())
        fb.addWidget(self.loc_search_input, 1)
        export_btn = QPushButton("📊  تصدير Excel")
        export_btn.setCursor(Qt.PointingHandCursor)
        export_btn.setMinimumHeight(38)
        export_btn.setStyleSheet(button_qss(COLORS["success"],
            COLORS["success_hover"], COLORS["success_pressed"],
            padding="8px 18px"))
        export_btn.clicked.connect(self._export_locations_excel)
        fb.addWidget(export_btn)
        refresh_btn = QPushButton("🔄")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setMinimumHeight(38)
        refresh_btn.setMinimumWidth(48)
        refresh_btn.setToolTip("تحديث البيانات")
        refresh_btn.setStyleSheet(button_qss(COLORS["primary"],
            COLORS["primary_hover"], COLORS["primary_pressed"],
            padding="8px 14px"))
        refresh_btn.clicked.connect(self._refresh_locations_report)
        fb.addWidget(refresh_btn)
        root.addWidget(filters_bar)
        self.loc_stats_lbl = QLabel("")
        self.loc_stats_lbl.setStyleSheet(f"""
            background: {COLORS['primary_light']};
            color: {COLORS['primary_pressed']};
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
            font-weight: bold; padding: 10px 18px;
            border-top: 1px solid {COLORS['border']};
            border-bottom: 1px solid {COLORS['border']};""")
        root.addWidget(self.loc_stats_lbl)
        self.locations_report_table = QTableWidget()
        # جدول المواقع ضبط أعمدته يدوياً (أزرار السيمبولز) — لا يلمسه المُكيّف الدوري
        self.locations_report_table.setProperty("skip_autofit", True)
        self.locations_report_table.setColumnCount(11)
        self.locations_report_table.setHorizontalHeaderLabels([
            "#", "الاسم الكامل", "رقم السجل", "الهاتف",
            "المنطقة", "📍 عدد المواقع", "أنواع المواقع",
            "🧭 الإحداثيات", "🌐 رابط الموقع",
            "👥 المجموعات", "الحالة"])
        self.locations_report_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers)
        self.locations_report_table.setSelectionBehavior(
            QAbstractItemView.SelectRows)
        self.locations_report_table.setAlternatingRowColors(True)
        self.locations_report_table.verticalHeader().setVisible(False)
        self.locations_report_table.setStyleSheet(
            table_qss() + scrollbar_qss())
        self.locations_report_table.setSortingEnabled(False)
        self.locations_report_table.setContextMenuPolicy(
            Qt.CustomContextMenu)
        self.locations_report_table.customContextMenuRequested.connect(
            self._on_locations_context_menu)
        self.locations_report_table.cellDoubleClicked.connect(
            self._on_locations_row_double_clicked)
        h = self.locations_report_table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Interactive)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.Interactive)
        h.setSectionResizeMode(7, QHeaderView.Interactive)
        h.setSectionResizeMode(8, QHeaderView.Fixed)
        h.setSectionResizeMode(9, QHeaderView.Stretch)
        h.setSectionResizeMode(10, QHeaderView.ResizeToContents)
        self.locations_report_table.setColumnWidth(1, 240)
        self.locations_report_table.setColumnWidth(6, 160)
        self.locations_report_table.setColumnWidth(7, 180)
        self.locations_report_table.setColumnWidth(8, 280)
        root.addWidget(self.locations_report_table, 1)
        self.locations_pagination = PaginationBar(page_size=50)
        self.locations_pagination.page_changed.connect(
            self._on_locations_page_changed)
        self.locations_pagination.page_size_changed.connect(
            self._on_locations_page_size_changed)
        root.addWidget(self.locations_pagination)
        return card

    def _update_loc_status_btn_styles(self):
        for key, btn in self._loc_status_btns.items():
            checked = (key == self._loc_status_filter)
            if key == "all":
                bg, hov, pre = (COLORS["primary"], COLORS["primary_hover"],
                                COLORS["primary_pressed"])
            elif key == "with":
                bg, hov, pre = (COLORS["success"], COLORS["success_hover"],
                                COLORS["success_pressed"])
            else:
                bg, hov, pre = (COLORS["warning"], COLORS["warning_hover"],
                                COLORS["warning_pressed"])
            if checked:
                btn.setStyleSheet(button_qss(bg, hov, pre))
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {COLORS['card']};
                        color: {COLORS['text']};
                        border: 2px solid {COLORS['border']};
                        border-radius: 8px; padding: 8px 16px;
                        font-family: "{FONT_FAMILY}";
                        font-size: {fs(11)}px; font-weight: bold; }}
                    QPushButton:hover {{
                        background-color: {COLORS['bg']};
                        border-color: {bg}; color: {bg}; }}""")

    def _on_loc_status_filter(self, key):
        self._loc_status_filter = key
        for k, btn in self._loc_status_btns.items():
            btn.setChecked(k == key)
        self._update_loc_status_btn_styles()
        self._apply_locations_filters()

    def _refresh_group_filter_options(self):
        if not hasattr(self, "loc_filter_group"):
            return
        current = self.loc_filter_group.currentData()
        self.loc_filter_group.blockSignals(True)
        self.loc_filter_group.clear()
        self.loc_filter_group.addItem("- كل المجموعات -", None)
        self.loc_filter_group.addItem("- بدون مجموعة -", "__none__")
        groups_set = set()
        try:
            from services.group_service import group_service
            for g in group_service.list_all():
                groups_set.add(g["name"])
        except Exception as e:
            print(f"[group filter] {e}")
        for gname in sorted(groups_set):
            self.loc_filter_group.addItem(f"👥 {gname}", gname)
        if current is not None:
            idx = self.loc_filter_group.findData(current)
            if idx >= 0:
                self.loc_filter_group.setCurrentIndex(idx)
        self.loc_filter_group.blockSignals(False)

    def _refresh_type_filter_options(self):
        if not hasattr(self, "loc_filter_type"):
            return
        current = self.loc_filter_type.currentData()
        self.loc_filter_type.blockSignals(True)
        self.loc_filter_type.clear()
        self.loc_filter_type.addItem("- كل الأنواع -", None)
        types_set = set()
        if HAS_LOCATION and location_service is not None:
            try:
                for t in getattr(location_service, "LABELS", []):
                    types_set.add(t)
            except Exception:
                pass
        for row in getattr(self, "_locations_all_data", []):
            for t in row.get("types", []):
                if t:
                    types_set.add(t)
        for t in sorted(types_set):
            self.loc_filter_type.addItem(f"📍 {t}", t)
        if current is not None:
            idx = self.loc_filter_type.findData(current)
            if idx >= 0:
                self.loc_filter_type.setCurrentIndex(idx)
        self.loc_filter_type.blockSignals(False)

    def _load_locations_report_data(self):
        from database.db_manager import db
        rows = []
        try:
            persons = person_service.list_all_with_team_marker()
        except Exception as e:
            print(f"[loc report load persons] {e}")
            persons = []
        all_locs = []
        if HAS_LOCATION and location_service is not None:
            try:
                all_locs = location_service.list_all()
            except Exception as e:
                print(f"[loc report load locations] {e}")
                all_locs = []
        locs_by_person = {}
        for loc in all_locs:
            pid = loc.get("person_id")
            if pid is not None:
                locs_by_person.setdefault(pid, []).append(loc)
        groups_by_person = {}
        try:
            group_rows = db.fetch_all(
                """SELECT gm.person_id, g.name
                   FROM group_members gm
                   JOIN groups g ON g.id = gm.group_id""")
            for r in group_rows:
                groups_by_person.setdefault(
                    r["person_id"], []).append(r["name"])
        except Exception as e:
            print(f"[groups by person] {e}")
        for p in persons:
            pid = p["id"]
            locs = locs_by_person.get(pid, [])
            types = []
            for l in locs:
                t = (l.get("label") or "").strip()
                if t and t not in types:
                    types.append(t)
            rows.append({
                "id": pid, "person": p,
                "name": p.get("full_name") or "-",
                "registration_number": p.get("registration_number") or "",
                "phone": p.get("phone") or "",
                "region": p.get("region") or "",
                "location_count": len(locs),
                "types": types,
                "groups": groups_by_person.get(pid, []),
                "locations": locs,
            })
        self._locations_all_data = rows
        self._refresh_group_filter_options()
        self._refresh_type_filter_options()
        return rows

    def _refresh_locations_report(self):
        try:
            self._load_locations_report_data()
            self._apply_locations_filters()
        except Exception:
            import traceback
            traceback.print_exc()

    def _apply_locations_filters(self):
        try:
            rows = getattr(self, "_locations_all_data", [])
            if not rows:
                rows = self._load_locations_report_data()
            status = self._loc_status_filter
            if status == "with":
                rows = [r for r in rows if r["location_count"] > 0]
            elif status == "without":
                rows = [r for r in rows if r["location_count"] == 0]
            grp_filter = None
            if hasattr(self, "loc_filter_group"):
                grp_filter = self.loc_filter_group.currentData()
            if grp_filter == "__none__":
                rows = [r for r in rows if not r.get("groups")]
            elif grp_filter:
                rows = [r for r in rows
                        if grp_filter in r.get("groups", [])]
            type_filter = None
            if hasattr(self, "loc_filter_type"):
                type_filter = self.loc_filter_type.currentData()
            if type_filter:
                rows = [r for r in rows
                        if type_filter in r.get("types", [])]
            term = ""
            if hasattr(self, "loc_search_input"):
                term = self.loc_search_input.text().strip().lower()
            if term:
                def matches(r):
                    p = r["person"]
                    if term in (r["name"] or "").lower():
                        return True
                    if term in (r["phone"] or "").lower():
                        return True
                    if term in (r["registration_number"] or "").lower():
                        return True
                    if term in (p.get("alt_phone") or "").lower():
                        return True
                    return False
                rows = [r for r in rows if matches(r)]
            self._locations_filtered_data = rows
            if hasattr(self, "locations_pagination"):
                self.locations_pagination.reset(len(rows))
            self._render_locations_report()
            self._update_locations_stats()
        except Exception:
            import traceback
            traceback.print_exc()

    def _render_locations_report(self, rows=None):
        if rows is None:
            rows = getattr(self, "_locations_filtered_data", [])
        t = self.locations_report_table
        t.setSortingEnabled(False)
        t.setUpdatesEnabled(False)
        t.blockSignals(True)
        try:
            t.clearContents()
            t.setRowCount(0)
            all_rows = sorted(rows,
                key=lambda r: (-r["location_count"], r["name"]))
            if hasattr(self, "locations_pagination"):
                page_rows = self.locations_pagination.page_slice(all_rows)
                start_index = (self.locations_pagination.current_page()
                               * self.locations_pagination.page_size())
            else:
                page_rows = all_rows
                start_index = 0
            for i, r in enumerate(page_rows):
                row_num = t.rowCount()
                t.insertRow(row_num)
                t.setRowHeight(row_num, 52)
                has_locs = r["location_count"] > 0
                count_txt = str(r["location_count"]) if has_locs else "-"
                types_txt = "، ".join(r["types"]) if r["types"] else "-"
                groups_txt = "، ".join(r["groups"]) if r["groups"] else "-"
                status_txt = "✅ موثّق" if has_locs else "❌ بلا موقع"
                first_lat = None
                first_lng = None
                if r["locations"]:
                    first_lat = r["locations"][0].get("latitude")
                    first_lng = r["locations"][0].get("longitude")
                if first_lat is not None and first_lng is not None:
                    coords_txt = f"{first_lat:.5f}, {first_lng:.5f}"
                else:
                    coords_txt = "-"
                values = [str(start_index + i + 1), r["name"],
                    r["registration_number"] or "-", r["phone"] or "-",
                    r["region"] or "-", count_txt, types_txt, coords_txt,
                    "", groups_txt, status_txt]
                for c, val in enumerate(values):
                    item = QTableWidgetItem(str(val))
                    if c == 1:
                        item.setTextAlignment(
                            Qt.AlignRight | Qt.AlignVCenter)
                    elif c in (6, 9):
                        item.setTextAlignment(
                            Qt.AlignRight | Qt.AlignVCenter)
                    elif c == 7:
                        item.setTextAlignment(
                            Qt.AlignLeft | Qt.AlignVCenter)
                    else:
                        item.setTextAlignment(Qt.AlignCenter)
                    if c == 0:
                        item.setData(Qt.UserRole, r["id"])
                    if c == 7:
                        item.setData(Qt.UserRole + 1, first_lat)
                        item.setData(Qt.UserRole + 2, first_lng)
                        if first_lat is not None:
                            item.setForeground(
                                QColor(map_color(COLORS["primary"])))
                            f = item.font(); f.setBold(True)
                            item.setFont(f)
                    if c == 5:
                        if has_locs:
                            item.setForeground(QColor(map_color(COLORS["success"])))
                            f = item.font(); f.setBold(True)
                            item.setFont(f)
                        else:
                            item.setForeground(
                                QColor(map_color(COLORS["text_light"])))
                    if c == 10:
                        if has_locs:
                            item.setForeground(QColor(map_color(COLORS["success"])))
                        else:
                            item.setForeground(QColor(map_color(COLORS["warning"])))
                        f = item.font(); f.setBold(True)
                        item.setFont(f)
                    if not has_locs and c in (5, 6, 7):
                        item.setForeground(QColor(map_color(COLORS["text_light"])))
                    t.setItem(row_num, c, item)
                self._build_maps_link_cell(row_num, r, first_lat, first_lng)
        finally:
            t.blockSignals(False)
            t.setUpdatesEnabled(True)
            t.setSortingEnabled(False)

    def _update_locations_stats(self):
        all_rows = getattr(self, "_locations_all_data", [])
        filtered = getattr(self, "_locations_filtered_data", all_rows)
        total = len(all_rows)
        with_locs = sum(1 for r in all_rows if r["location_count"] > 0)
        without_locs = total - with_locs
        coverage = (with_locs / total * 100) if total else 0
        shown = len(filtered)
        self.loc_stats_lbl.setText(
            f"📊  الكل: {total}   │   "
            f"📍 لديهم مواقع: {with_locs}   │   "
            f"❌ بلا مواقع: {without_locs}   │   "
            f"📈 نسبة التغطية: {coverage:.1f}%   │   "
            f"👁️ معروض الآن: {shown}")

    def _reapply_map_link_styles(self):
        """إعادة تطبيق أنماط أزرار رابط الموقع بعد تبديل الثيم."""
        table = getattr(self, "locations_report_table", None)
        if table is None:
            return
        for row in range(table.rowCount()):
            wrap = table.cellWidget(row, 8)
            if wrap is None:
                continue
            for btn in wrap.findChildren(QPushButton):
                qss = btn.property("map_link_qss")
                if qss:
                    apply_local_style(btn, qss)

    # أبعاد أزرار سيمبولات «رابط الموقع» — تُضبط مرة واحدة لكل الثيمات والخطوط
    _MAP_LINK_BTN_W = 60
    _MAP_LINK_BTN_H = 44

    def _build_maps_link_cell(self, row, row_data, lat, lng):
        try:
            table = self.locations_report_table
            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(3, 3, 3, 3)
            wl.setSpacing(4)
            wl.setAlignment(Qt.AlignCenter)

            def add_btn(symbol, tip, colors, slot):
                btn = QPushButton(symbol)
                btn.setToolTip(tip)
                btn.setCursor(Qt.PointingHandCursor)
                btn.setFixedSize(self._MAP_LINK_BTN_W, self._MAP_LINK_BTN_H)
                qss = button_qss(
                    colors[0], colors[1], colors[2],
                    padding="0px", radius=6) + f"""
                    QPushButton {{
                        min-width: {self._MAP_LINK_BTN_W}px;
                        max-width: {self._MAP_LINK_BTN_W}px;
                        min-height: {self._MAP_LINK_BTN_H}px;
                        max-height: {self._MAP_LINK_BTN_H}px;
                    }}
                """
                btn.setProperty("map_link_qss", qss)
                apply_local_style(btn, qss)
                btn.clicked.connect(slot)
                wl.addWidget(btn)

            if lat is None or lng is None:
                empty = QLabel("-")
                empty.setAlignment(Qt.AlignCenter)
                apply_local_style(empty, f"""
                    color: {COLORS['text_light']};
                    font-size: {fs(14)}px;
                    background: transparent;""")
                wl.addWidget(empty)
            else:
                add_btn("🌐",
                    f"فتح في Google Maps\nالإحداثيات: {lat:.5f}, {lng:.5f}",
                    (COLORS["primary"], COLORS["primary_hover"],
                     COLORS["primary_pressed"]),
                    lambda _, la=lat, ln=lng: self._open_maps_at(la, ln))
                add_btn("📋", "نسخ رابط Google Maps",
                    (COLORS["success"], COLORS["success_hover"],
                     COLORS["success_pressed"]),
                    lambda _, nm=row_data["name"], la=lat, ln=lng:
                        self._copy_maps_link(nm, la, ln))
                add_btn("📱", "إرسال عبر واتساب",
                    (COLORS["whatsapp"], COLORS["whatsapp_hover"],
                     COLORS["whatsapp_pressed"]),
                    lambda _, nm=row_data["name"],
                           ph=row_data.get("phone") or "",
                           la=lat, ln=lng:
                        self._send_via_whatsapp(nm, ph, la, ln))
                add_btn("🔲", "عرض رمز QR للموقع",
                    (COLORS["purple"], COLORS["purple_hover"],
                     COLORS["purple_pressed"]),
                    lambda _, nm=row_data["name"], la=lat, ln=lng:
                        self._show_qr_code(nm, la, ln))

            table.setCellWidget(row, 8, wrap)
            # الخلية أطول من الزر بهامش بسيط حتى لا يُقتطع السيمبول رأسياً
            wrap.setFixedHeight(table.rowHeight(row))
        except Exception as e:
            print(f"[_build_maps_link_cell] {e}")

    def _open_maps_at(self, lat, lng):
        try:
            import webbrowser
            url = f"https://maps.google.com/?q={lat},{lng}"
            webbrowser.open(url)
            try:
                self.map_status.setText(
                    f"✅  فُتح Google Maps على: {lat:.5f}, {lng:.5f}")
            except Exception:
                pass
        except Exception as e:
            QMessageBox.warning(self, "تعذّر الفتح",
                f"لم نتمكن من فتح المتصفح تلقائيًا.\n\n"
                f"الرابط:\nhttps://maps.google.com/?q={lat},{lng}\n\n"
                f"الخطأ: {e}")

    def _copy_maps_link(self, person_name, lat, lng):
        try:
            link = f"https://maps.google.com/?q={lat},{lng}"
            text = f"📍 موقع {person_name}:\n{link}"
            cb = QApplication.clipboard()
            cb.setText(text)
            try:
                self.map_status.setText(
                    "📋  تم نسخ رابط الموقع - الصقه في واتساب")
            except Exception:
                pass
            QMessageBox.information(self, "تم النسخ",
                f"✅ تم نسخ رابط Google Maps للحافظة.\n\n"
                f"👤 الاسم: {person_name}\n"
                f"🧭 الإحداثيات: {lat:.5f}, {lng:.5f}\n\n"
                f"📱 الرابط جاهز للصق في واتساب -\n"
                f"سيُفتح عند الضغط عليه مباشرة.")
        except Exception as e:
            QMessageBox.warning(self, "خطأ", f"تعذّر النسخ:\n{e}")

    def _copy_coords_only(self, lat, lng):
        try:
            text = f"{lat:.5f}, {lng:.5f}"
            QApplication.clipboard().setText(text)
            try:
                self.map_status.setText(
                    f"📋  نُسخت الإحداثيات: {text}")
            except Exception:
                pass
        except Exception as e:
            QMessageBox.warning(self, "خطأ", f"تعذّر النسخ:\n{e}")

    def _send_via_whatsapp(self, person_name, phone, lat, lng):
        try:
            import webbrowser
            from urllib.parse import quote
            link = f"https://maps.google.com/?q={lat},{lng}"
            text = f"📍 موقع {person_name}:\n{link}"
            ph_clean = "".join(ch for ch in (phone or "") if ch.isdigit())
            if ph_clean:
                if ph_clean.startswith("00"):
                    ph_clean = ph_clean[2:]
                elif ph_clean.startswith("0") and len(ph_clean) <= 11:
                    ph_clean = "961" + ph_clean.lstrip("0")
                url = f"https://wa.me/{ph_clean}?text={quote(text)}"
            else:
                url = f"https://wa.me/?text={quote(text)}"
            webbrowser.open(url)
            try:
                self.map_status.setText(
                    "📱  جارٍ فتح واتساب لإرسال الموقع...")
            except Exception:
                pass
            if not ph_clean:
                QMessageBox.information(self, "واتساب",
                    "لم يكن هناك رقم هاتف مسجّل لهذا الشخص.\n"
                    "سيُفتح واتساب بدون رقم - اختر جهة الاتصال يدويًا.")
        except Exception as e:
            QMessageBox.warning(self, "خطأ",
                f"تعذّر فتح واتساب:\n{e}")

    def _show_qr_code(self, person_name, lat, lng):
        try:
            data = f"https://maps.google.com/?q={lat},{lng}"
            pix = self._generate_qr_pixmap(data)
            dlg = QDialog(self)
            dlg.setWindowTitle(f"🔲 رمز QR - {person_name}")
            dlg.setLayoutDirection(Qt.RightToLeft)
            dlg.setStyleSheet(f"background-color: {COLORS['bg']};")
            dlg.setMinimumSize(480, 640)
            dlg.resize(500, 680)
            root = QVBoxLayout(dlg)
            root.setContentsMargins(0, 0, 0, 0)
            root.setSpacing(0)
            header = QLabel("🔲  رمز QR للموقع")
            header.setStyleSheet(f"""
                background-color: {COLORS['purple']}; color: white;
                font-family: "{FONT_FAMILY}"; font-size: {fs(15)}px;
                font-weight: bold; padding: 16px 20px;""")
            header.setAlignment(Qt.AlignCenter)
            root.addWidget(header)
            body = QWidget()
            body.setStyleSheet(f"background: {COLORS['card']};")
            bl = QVBoxLayout(body)
            bl.setContentsMargins(24, 24, 24, 24)
            bl.setSpacing(16)
            name_lbl = QLabel(f"👤  {person_name}")
            name_lbl.setAlignment(Qt.AlignCenter)
            name_lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(16)}px;
                font-weight: bold; color: {COLORS['text']};""")
            bl.addWidget(name_lbl)
            coords_lbl = QLabel(f"🧭  {lat:.5f}, {lng:.5f}")
            coords_lbl.setAlignment(Qt.AlignCenter)
            coords_lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                color: {COLORS['primary']};
                background-color: {COLORS['primary_light']};
                border-radius: 8px; padding: 8px 14px;""")
            bl.addWidget(coords_lbl)
            if pix is None:
                err = QLabel(
                    "⚠️  مكتبة qrcode غير مثبّتة.\n\n"
                    "لتوليد رموز QR، شغّل:\n"
                    "    pip install qrcode[pil]\n\n"
                    "ثم أعد تشغيل البرنامج.")
                err.setWordWrap(True)
                err.setAlignment(Qt.AlignCenter)
                err.setStyleSheet(f"""
                    font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                    color: {COLORS['warning_pressed']};
                    background-color: {COLORS['warning_light']};
                    border-radius: 10px; padding: 20px;""")
                bl.addWidget(err)
            else:
                qr_card = QFrame()
                qr_card.setStyleSheet(f"""
                    QFrame {{ background: white;
                        border: 3px solid {COLORS['purple']};
                        border-radius: 16px; }}""")
                qcl = QVBoxLayout(qr_card)
                qcl.setContentsMargins(16, 16, 16, 16)
                qr_lbl = QLabel()
                qr_lbl.setAlignment(Qt.AlignCenter)
                qr_lbl.setPixmap(pix)
                qcl.addWidget(qr_lbl)
                bl.addWidget(qr_card)
            link_lbl = QLabel(
                f"https://maps.google.com/?q={lat:.5f},{lng:.5f}")
            link_lbl.setAlignment(Qt.AlignCenter)
            link_lbl.setWordWrap(True)
            link_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
            link_lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                color: {COLORS['text_muted']};
                background-color: {COLORS['bg']};
                border-radius: 6px; padding: 8px 12px;""")
            bl.addWidget(link_lbl)
            bl.addStretch()
            root.addWidget(body, 1)
            footer = QFrame()
            footer.setStyleSheet(f"""
                QFrame {{ background: white;
                    border-top: 1px solid {COLORS['border']}; }}""")
            fl = QHBoxLayout(footer)
            fl.setContentsMargins(20, 12, 20, 12)
            fl.setSpacing(10)
            fl.addStretch()
            copy_btn = QPushButton("📋  نسخ الرابط")
            copy_btn.setCursor(Qt.PointingHandCursor)
            copy_btn.setMinimumHeight(42)
            copy_btn.setStyleSheet(button_qss(COLORS["success"],
                COLORS["success_hover"], COLORS["success_pressed"],
                padding="10px 24px"))
            copy_btn.clicked.connect(
                lambda: self._copy_maps_link(person_name, lat, lng))
            fl.addWidget(copy_btn)
            close_btn = QPushButton("إغلاق")
            close_btn.setCursor(Qt.PointingHandCursor)
            close_btn.setMinimumHeight(42)
            close_btn.setStyleSheet(button_qss("#94A3B8", "#CBD5E1",
                "#64748B", padding="10px 28px"))
            close_btn.clicked.connect(dlg.accept)
            fl.addWidget(close_btn)
            root.addWidget(footer)
            dlg.exec_()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "خطأ", f"تعذّر عرض QR:\n{e}")

    def _generate_qr_pixmap(self, data, size=340):
        if not HAS_QRCODE:
            return None
        try:
            img = qrcode.make(data)
            try:
                from PIL import Image
                if isinstance(img, Image.Image):
                    img = img.resize((size, size), Image.LANCZOS)
            except Exception:
                pass
            buf = BytesIO()
            img.save(buf, format="PNG")
            pix = QPixmap()
            pix.loadFromData(buf.getvalue())
            if pix.isNull():
                return None
            if pix.width() > size or pix.height() > size:
                pix = pix.scaled(size, size, Qt.KeepAspectRatio,
                                 Qt.SmoothTransformation)
            return pix
        except Exception as e:
            print(f"[_generate_qr_pixmap] {e}")
            try:
                qr = qrcode.QRCode(version=None,
                    error_correction=qrcode.constants.ERROR_CORRECT_M,
                    box_size=10, border=2)
                if hasattr(qr, "add_data"):
                    qr.add_data(data)
                else:
                    qr.addData(data)
                qr.make(fit=True)
                img = qr.make_image(fill_color="black",
                                    back_color="white")
                buf = BytesIO()
                img.save(buf, format="PNG")
                pix = QPixmap()
                pix.loadFromData(buf.getvalue())
                if pix.isNull():
                    return None
                if pix.width() > size or pix.height() > size:
                    pix = pix.scaled(size, size, Qt.KeepAspectRatio,
                                     Qt.SmoothTransformation)
                return pix
            except Exception as e2:
                print(f"[_generate_qr_pixmap f2] {e2}")
                return None

    def _on_locations_page_changed(self, page_index):
        self._render_locations_report()

    def _on_locations_page_size_changed(self, size):
        self._render_locations_report()

    def _on_locations_row_double_clicked(self, row, col):
        try:
            item = self.locations_report_table.item(row, 0)
            if not item:
                return
            pid = item.data(Qt.UserRole)
            if pid:
                self.show_person_profile(pid)
        except Exception as e:
            print(f"[loc row dbl click] {e}")

    def _on_locations_context_menu(self, pos):
        try:
            item = self.locations_report_table.itemAt(pos)
            if not item:
                return
            row = item.row()
            id_item = self.locations_report_table.item(row, 0)
            if not id_item:
                return
            pid = id_item.data(Qt.UserRole)
            if not pid:
                return
            self.locations_report_table.selectRow(row)
            row_data = None
            for r in getattr(self, "_locations_filtered_data", []):
                if r["id"] == pid:
                    row_data = r
                    break
            if not row_data:
                return
            menu = QMenu(self)
            menu.setLayoutDirection(Qt.RightToLeft)
            menu.setStyleSheet(f"""
                QMenu {{ background: white;
                    border: 1px solid {COLORS['border']};
                    border-radius: 10px; padding: 6px;
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(12)}px; color: {COLORS['text']}; }}
                QMenu::item {{ padding: 10px 24px; border-radius: 6px;
                    min-width: 280px; }}
                QMenu::item:selected {{
                    background-color: {COLORS['primary_light']};
                    color: {COLORS['primary_pressed']}; }}
                QMenu::separator {{ height: 1px;
                    background: {COLORS['border']}; margin: 6px 12px; }}""")
            title = menu.addAction(f"👤  {row_data['name']}")
            title.setEnabled(False)
            if row_data["location_count"] > 0:
                first = row_data["locations"][0]
                lat0 = first.get("latitude")
                lng0 = first.get("longitude")
                if lat0 is not None and lng0 is not None:
                    coords_info = menu.addAction(
                        f"🧭  {lat0:.5f}, {lng0:.5f}")
                    coords_info.setEnabled(False)
            menu.addSeparator()
            act_view = menu.addAction("📋  عرض الملف الشخصي")
            act_edit = menu.addAction("✏️  تعديل البيانات")
            act_rel = menu.addAction("🔗  إدارة العلاقات")
            act_open_maps = act_copy_link = act_copy_coords = None
            act_gmaps = act_del_all = act_whatsapp = act_qr = None
            if row_data["location_count"] > 0:
                menu.addSeparator()
                act_open_maps = menu.addAction(
                    "🌐  فتح الموقع في Google Maps")
                act_copy_link = menu.addAction(
                    "📋  نسخ رابط Google Maps")
                act_copy_coords = menu.addAction(
                    "📋  نسخ الإحداثيات فقط")
                menu.addSeparator()
                act_whatsapp = menu.addAction(
                    "📱  إرسال الموقع عبر واتساب")
                act_qr = menu.addAction("🔲  عرض رمز QR للموقع")
                menu.addSeparator()
                act_gmaps = menu.addAction(
                    "🌍  فتح في المتصفح الافتراضي")
                act_del_all = menu.addAction(
                    f"🗑️  حذف كل المواقع "
                    f"({row_data['location_count']})")
            chosen = menu.exec_(
                self.locations_report_table.viewport().mapToGlobal(pos))
            if chosen is None:
                return
            first = row_data["locations"][0] if row_data["locations"] else {}
            lat = first.get("latitude")
            lng = first.get("longitude")
            if chosen == act_view:
                self.show_person_profile(pid)
            elif chosen == act_edit:
                self._edit_person_by_id(pid)
            elif chosen == act_rel:
                self._open_relations_for(pid)
            elif act_open_maps is not None and chosen == act_open_maps:
                if lat is not None and lng is not None:
                    self._open_maps_at(lat, lng)
            elif act_copy_link is not None and chosen == act_copy_link:
                if lat is not None and lng is not None:
                    self._copy_maps_link(row_data["name"], lat, lng)
            elif (act_copy_coords is not None
                  and chosen == act_copy_coords):
                if lat is not None and lng is not None:
                    self._copy_coords_only(lat, lng)
            elif act_whatsapp is not None and chosen == act_whatsapp:
                if lat is not None and lng is not None:
                    self._send_via_whatsapp(row_data["name"],
                        row_data.get("phone") or "", lat, lng)
            elif act_qr is not None and chosen == act_qr:
                if lat is not None and lng is not None:
                    self._show_qr_code(row_data["name"], lat, lng)
            elif act_gmaps is not None and chosen == act_gmaps:
                self._open_person_in_gmaps(pid)
            elif act_del_all is not None and chosen == act_del_all:
                self._delete_all_person_locations(pid)
        except Exception:
            import traceback
            traceback.print_exc()

    def _open_person_in_gmaps(self, pid):
        try:
            if not HAS_LOCATION or location_service is None:
                return
            locs = location_service.list_by_person(pid)
            if not locs:
                return
            first = locs[0]
            lat = first.get("latitude")
            lng = first.get("longitude")
            if lat is None or lng is None:
                return
            import webbrowser
            webbrowser.open(f"https://www.google.com/maps?q={lat},{lng}")
        except Exception as e:
            print(f"[gmaps] {e}")

    def _delete_all_person_locations(self, pid):
        try:
            if not HAS_LOCATION or location_service is None:
                return
            locs = location_service.list_by_person(pid)
            if not locs:
                return
            reply = QMessageBox.question(
                self, "تأكيد",
                f"حذف كل المواقع ({len(locs)}) لهذا الشخص؟",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply != QMessageBox.Yes:
                return
            for loc in locs:
                try:
                    location_service.delete(loc["id"])
                except Exception as e:
                    print(f"[del loc {loc['id']}] {e}")
            self._refresh_locations_report()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))

    def _export_locations_excel(self):
        if not HAS_OPENPYXL:
            QMessageBox.warning(self, "ميزة غير متاحة",
                "مكتبة openpyxl غير مثبّتة.\n\n"
                "الحل:\n    pip install openpyxl")
            return
        rows = getattr(self, "_locations_filtered_data", [])
        if not rows:
            QMessageBox.information(self, "تنبيه",
                "لا توجد بيانات للتصدير.")
            return
        default_name = (f"locations_report_"
                        f"{datetime.now():%Y%m%d_%H%M}.xlsx")
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ تقرير المواقع", default_name, "Excel (*.xlsx)")
        if not path:
            return
        try:
            wb = Workbook()
            ws1 = wb.active
            ws1.title = "ملخص الأشخاص"
            ws1.sheet_view.rightToLeft = True
            header1 = ["#", "ID", "الاسم الكامل", "اسم الأب",
                "رقم السجل", "الهاتف", "هاتف بديل", "المنطقة",
                "عدد المواقع", "أنواع المواقع", "المجموعات",
                "🧭 الإحداثيات", "🌐 رابط Google Maps", "الحالة"]
            ws1.append(header1)
            header_fill = PatternFill("solid", fgColor="065F46")
            header_font = XLFont(bold=True, color="FFFFFF", size=12)
            border = Border(
                left=XLSide(style="thin", color="D1FAE5"),
                right=XLSide(style="thin", color="D1FAE5"),
                top=XLSide(style="thin", color="D1FAE5"),
                bottom=XLSide(style="thin", color="D1FAE5"))
            for c, _ in enumerate(header1, 1):
                cell = ws1.cell(row=1, column=c)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = XLAlignment(
                    horizontal="center", vertical="center")
                cell.border = border
            ws1.row_dimensions[1].height = 30
            rows_sorted = sorted(rows,
                key=lambda r: (-r["location_count"], r["name"]))
            green_fill = PatternFill("solid", fgColor="D1FAE5")
            gray_fill = PatternFill("solid", fgColor="F1F5F9")
            for i, r in enumerate(rows_sorted, 1):
                p = r["person"]
                has_locs = r["location_count"] > 0
                first_lat = first_lng = None
                if r["locations"]:
                    first_lat = r["locations"][0].get("latitude")
                    first_lng = r["locations"][0].get("longitude")
                coords_txt = "-"
                maps_link = ""
                if first_lat is not None and first_lng is not None:
                    coords_txt = f"{first_lat:.5f}, {first_lng:.5f}"
                    maps_link = (f"https://maps.google.com/?q="
                                 f"{first_lat},{first_lng}")
                values = [i, r["id"], r["name"],
                    p.get("father_name") or "",
                    r["registration_number"] or "",
                    r["phone"] or "", p.get("alt_phone") or "",
                    r["region"] or "", r["location_count"],
                    "، ".join(r["types"]) if r["types"] else "-",
                    "، ".join(r["groups"]) if r["groups"] else "-",
                    coords_txt, maps_link,
                    "✅ موثّق" if has_locs else "❌ بلا موقع"]
                ws1.append(values)
                excel_row = i + 1
                fill = green_fill if has_locs else gray_fill
                for c in range(1, len(header1) + 1):
                    cell = ws1.cell(row=excel_row, column=c)
                    cell.border = border
                    cell.fill = fill
                    cell.alignment = XLAlignment(
                        horizontal="right" if c in (3, 4) else "center",
                        vertical="center")
                    if c == 13 and values[12]:
                        cell.hyperlink = values[12]
                        cell.font = XLFont(color="0563C1",
                                          underline="single")
            widths1 = [5, 7, 22, 18, 12, 14, 14, 14, 10, 22, 22, 18, 40, 12]
            for i, w in enumerate(widths1, 1):
                ws1.column_dimensions[get_column_letter(i)].width = w
            ws1.freeze_panes = "A2"
            wb.save(path)
            QMessageBox.information(self, "تم التصدير",
                f"✅ تم حفظ التقرير:\n{path}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر التصدير:\n{e}")

    # ============================================================
    # صفحة شجرة العائلات
    # ============================================================
    def _build_tree_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        info_lbl = QLabel("🌳  البحث في شجرة العائلات")
        info_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(15)}px;
            font-weight: bold; color: {COLORS['text']};""")
        toolbar.addWidget(info_lbl)
        toolbar.addStretch()
        hint = QLabel("💡 اضغط Enter داخل أي حقل للبحث مباشرة")
        hint.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
            color: {COLORS['text_muted']}; padding: 4px 10px;
            background-color: {COLORS['primary_light']};
            border-radius: 8px;""")
        toolbar.addWidget(hint)
        layout.addLayout(toolbar)
        search_card = Card()
        sc = QVBoxLayout(search_card)
        sc.setContentsMargins(18, 14, 18, 14)
        sc.setSpacing(10)
        title = QLabel("🔍  معايير البحث")
        title.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px;
            font-weight: bold; color: {COLORS['text']};""")
        sc.addWidget(title)
        fields_row = QHBoxLayout()
        fields_row.setSpacing(10)
        self.tree_id_input = QLineEdit()
        self.tree_name_input = QLineEdit()
        self.tree_family_input = QLineEdit()
        self.tree_reg_input = QLineEdit()
        for label, inp, placeholder in [
            ("🆔 الرقم (ID)", self.tree_id_input, "مثال: 123"),
            ("👤 اسم الشخص", self.tree_name_input, "اكتب اسمًا..."),
            ("🏠 اسم العائلة", self.tree_family_input,
             "اكتب اسم العائلة..."),
            ("📋 رقم السجل", self.tree_reg_input, "رقم السجل..."),
        ]:
            col = QVBoxLayout()
            lbl = QLabel(label)
            lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                font-weight: bold; color: {COLORS['text_muted']};""")
            col.addWidget(lbl)
            inp.setStyleSheet(input_qss())
            inp.setMinimumHeight(38)
            inp.setPlaceholderText(placeholder)
            inp.returnPressed.connect(self._do_tree_search)
            col.addWidget(inp)
            fields_row.addLayout(col, 1)
        btn_col = QVBoxLayout()
        btn_col.addWidget(QLabel(" "))
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        search_btn = QPushButton("🔍  بحث")
        search_btn.setCursor(Qt.PointingHandCursor)
        search_btn.setMinimumHeight(38)
        search_btn.setStyleSheet(button_qss(COLORS["primary"],
            COLORS["primary_hover"], COLORS["primary_pressed"],
            padding="10px 24px"))
        search_btn.clicked.connect(self._do_tree_search)
        btn_row.addWidget(search_btn)
        clear_btn = QPushButton("🗑️  مسح")
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setMinimumHeight(38)
        clear_btn.setStyleSheet(button_qss("#94A3B8", "#CBD5E1",
            "#64748B", padding="10px 18px"))
        clear_btn.clicked.connect(self._clear_tree_search)
        btn_row.addWidget(clear_btn)
        btn_col.addLayout(btn_row)
        fields_row.addLayout(btn_col)
        sc.addLayout(fields_row)
        layout.addWidget(search_card)
        main_content = QHBoxLayout()
        main_content.setSpacing(12)
        res_card = Card()
        rl = QVBoxLayout(res_card)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        res_header_frame = QFrame()
        res_header_frame.setStyleSheet(f"""
            QFrame {{ background-color: {COLORS['primary']};
                border-top-left-radius: 12px;
                border-top-right-radius: 12px; }}""")
        rhl = QHBoxLayout(res_header_frame)
        rhl.setContentsMargins(18, 10, 18, 10)
        rhl.setSpacing(10)
        res_header = QLabel("📋  نتائج البحث")
        res_header.setStyleSheet(f"""
            color: white; font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
            background: transparent;""")
        rhl.addWidget(res_header)
        rhl.addStretch()
        self.tree_results_count_lbl = QLabel("— ابدأ البحث")
        self.tree_results_count_lbl.setStyleSheet(f"""
            background-color: rgba(255, 255, 255, 0.22);
            color: white; border-radius: 10px; padding: 4px 14px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            font-weight: bold; border: none;""")
        rhl.addWidget(self.tree_results_count_lbl)
        rl.addWidget(res_header_frame)
        self.tree_results_table = QTableWidget()
        self.tree_results_table.setColumnCount(7)
        self.tree_results_table.setHorizontalHeaderLabels([
            "ID", "الاسم", "اسم الأب", "اسم الأم",
            "رقم السجل", "المنطقة", "إجراءات"])
        self.tree_results_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers)
        self.tree_results_table.setSelectionBehavior(
            QAbstractItemView.SelectRows)
        self.tree_results_table.setAlternatingRowColors(True)
        self.tree_results_table.verticalHeader().setVisible(False)
        self.tree_results_table.setStyleSheet(
            table_qss() + scrollbar_qss())
        rh = self.tree_results_table.horizontalHeader()
        rh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        rh.setSectionResizeMode(1, QHeaderView.Interactive)
        rh.setSectionResizeMode(2, QHeaderView.Interactive)
        rh.setSectionResizeMode(3, QHeaderView.Interactive)
        rh.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        rh.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        rh.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.tree_results_table.setColumnWidth(1, 200)
        self.tree_results_table.setColumnWidth(2, 140)
        self.tree_results_table.setColumnWidth(3, 140)
        self.tree_results_table.doubleClicked.connect(
            self._on_tree_result_double_click)
        rl.addWidget(self.tree_results_table, 1)
        main_content.addWidget(res_card, 2)
        top_card = Card()
        tl = QVBoxLayout(top_card)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(0)
        top_header = QLabel("🏆  أكبر 10 عائلات")
        top_header.setStyleSheet(f"""
            background-color: {COLORS['success']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
            font-weight: bold; padding: 10px 14px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;""")
        tl.addWidget(top_header)
        self.top_families_table = QTableWidget()
        self.top_families_table.setColumnCount(4)
        self.top_families_table.setHorizontalHeaderLabels(
            ["#", "العائلة", "الأعضاء", "المنطقة"])
        self.top_families_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers)
        self.top_families_table.setSelectionBehavior(
            QAbstractItemView.SelectRows)
        self.top_families_table.setAlternatingRowColors(True)
        self.top_families_table.verticalHeader().setVisible(False)
        self.top_families_table.setStyleSheet(
            table_qss() + scrollbar_qss())
        th = self.top_families_table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        th.setSectionResizeMode(1, QHeaderView.Stretch)
        th.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        th.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        tl.addWidget(self.top_families_table, 1)
        main_content.addWidget(top_card, 1)
        layout.addLayout(main_content, 1)
        self.tree_status_lbl = QLabel("")
        self.tree_status_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            color: {COLORS['text_muted']}; padding: 4px 8px;""")
        layout.addWidget(self.tree_status_lbl)
        return page

    def _clear_tree_search(self):
        self.tree_id_input.clear()
        self.tree_name_input.clear()
        self.tree_family_input.clear()
        self.tree_reg_input.clear()
        self.tree_results_table.setRowCount(0)
        self.tree_status_lbl.setText("")
        self._load_top_families()

    def _load_top_families(self):
        try:
            self.top_families_table.blockSignals(True)
            self.top_families_table.clearContents()
            self.top_families_table.setRowCount(0)
            families = family_service.list_all()
            enriched = []
            for f in families:
                try:
                    count = family_service.count_members(f["id"])
                except Exception:
                    count = 0
                enriched.append((f, count))
            enriched.sort(key=lambda x: -x[1])
            top10 = enriched[:10]
            for i, (f, count) in enumerate(top10, 1):
                r = self.top_families_table.rowCount()
                self.top_families_table.insertRow(r)
                values = [str(i), f.get("name") or "-",
                          str(count), f.get("origin_region") or "-"]
                for c, val in enumerate(values):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(Qt.AlignCenter)
                    if c == 1:
                        item.setTextAlignment(
                            Qt.AlignRight | Qt.AlignVCenter)
                    if c == 2 and count > 0:
                        item.setForeground(QColor(map_color(COLORS["success"])))
                    self.top_families_table.setItem(r, c, item)
        except Exception as e:
            print(f"[_load_top_families] {e}")
        finally:
            try:
                self.top_families_table.blockSignals(False)
            except Exception:
                pass

    def _do_tree_search(self):
        try:
            filters = {}
            id_txt = self.tree_id_input.text().strip()
            name_txt = self.tree_name_input.text().strip()
            fam_txt = self.tree_family_input.text().strip()
            reg_txt = self.tree_reg_input.text().strip()
            results = []
            if id_txt:
                try:
                    pid = int(id_txt)
                except ValueError:
                    self.tree_status_lbl.setText(
                        "⚠️ الرقم ID يجب أن يكون صحيحًا.")
                    return
                p = person_service.get(pid)
                results = [p] if p else []
            else:
                if name_txt:
                    filters["name"] = name_txt
                if reg_txt:
                    filters["registration_number"] = reg_txt
                results = (person_service.search(**filters)
                           if filters else person_service.list_all())
                if fam_txt:
                    ft = fam_txt.lower()
                    results = [p for p in results
                               if ft in (p.get("family_name") or "").lower()
                               or ft in (p.get("full_name") or "").lower()]
            self._render_tree_results(results)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.tree_status_lbl.setText(f"⚠️ خطأ في البحث: {e}")

    def _render_tree_results(self, results):
        try:
            self.tree_results_table.blockSignals(True)
            self.tree_results_table.clearContents()
            self.tree_results_table.setRowCount(0)
            for p in results:
                r = self.tree_results_table.rowCount()
                self.tree_results_table.insertRow(r)
                self.tree_results_table.setRowHeight(r, 42)
                name = p.get("full_name") or "-"
                try:
                    if person_service.is_team_member(p["id"]):
                        name = f"⭐ {name}"
                except Exception:
                    pass
                values = [str(p["id"]), name,
                    p.get("father_name") or "-",
                    p.get("mother_name") or "-",
                    p.get("registration_number") or "-",
                    p.get("region") or "-"]
                for c, val in enumerate(values):
                    item = QTableWidgetItem(val)
                    item.setTextAlignment(
                        Qt.AlignRight | Qt.AlignVCenter if c == 1
                        else Qt.AlignCenter)
                    if c == 0:
                        item.setData(Qt.UserRole, p["id"])
                    if c == 1:
                        f = item.font(); f.setBold(True)
                        item.setFont(f)
                    self.tree_results_table.setItem(r, c, item)
                wrap = QWidget()
                wl = QHBoxLayout(wrap)
                wl.setContentsMargins(2, 2, 2, 2)
                wl.setSpacing(4)
                wl.setAlignment(Qt.AlignCenter)
                tree_btn = QPushButton("🌳")
                tree_btn.setToolTip("عرض الشجرة التفصيلية")
                tree_btn.setCursor(Qt.PointingHandCursor)
                tree_btn.setFixedSize(34, 30)
                tree_btn.setStyleSheet(button_qss(COLORS["success"],
                    COLORS["success_hover"],
                    COLORS["success_pressed"],
                    padding="2px", radius=6))
                tree_btn.clicked.connect(
                    lambda _, x=p["id"]: self._open_tree_for(x))
                wl.addWidget(tree_btn)
                view_btn = QPushButton("📋")
                view_btn.setToolTip("عرض الملف الشخصي")
                view_btn.setCursor(Qt.PointingHandCursor)
                view_btn.setFixedSize(34, 30)
                view_btn.setStyleSheet(button_qss(COLORS["primary"],
                    COLORS["primary_hover"],
                    COLORS["primary_pressed"],
                    padding="2px", radius=6))
                view_btn.clicked.connect(
                    lambda _, x=p["id"]: self.show_person_profile(x))
                wl.addWidget(view_btn)
                self.tree_results_table.setCellWidget(r, 6, wrap)
            n = len(results)
            if n == 0:
                self.tree_results_count_lbl.setText("📭  لا نتائج")
            elif n == 1:
                self.tree_results_count_lbl.setText("📊  نتيجة واحدة")
            elif n == 2:
                self.tree_results_count_lbl.setText("📊  نتيجتان")
            elif n <= 10:
                self.tree_results_count_lbl.setText(f"📊  {n} نتائج")
            else:
                self.tree_results_count_lbl.setText(f"📊  {n} نتيجة")
            self.tree_status_lbl.setText(f"📋  عدد النتائج: {n}")
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            try:
                self.tree_results_table.blockSignals(False)
            except Exception:
                pass

    def _on_tree_result_double_click(self, index):
        try:
            row = index.row()
            item = self.tree_results_table.item(row, 0)
            if not item:
                return
            pid = item.data(Qt.UserRole)
            if pid:
                self._open_tree_for(pid)
        except Exception as e:
            print(f"[_on_tree_result_double_click] {e}")

    # ============================================================
    # صفحة الأشخاص
    # ============================================================
    def _build_persons_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        actions = [
            ("➕  إضافة شخص", self.add_person,
             COLORS["success"], COLORS["success_hover"],
             COLORS["success_pressed"]),
            ("✏️  تعديل", self.edit_person,
             COLORS["primary"], COLORS["primary_hover"],
             COLORS["primary_pressed"]),
            ("📊  وضع ايكسل", self.open_excel_editor,
             COLORS["purple"], COLORS["purple_hover"],
             COLORS["purple_pressed"]),
            ("👁️  عرض الملف", self.view_person,
             COLORS["warning"], COLORS["warning_hover"],
             COLORS["warning_pressed"]),
            ("🗑️  حذف", self.delete_person,
             COLORS["danger"], COLORS["danger_hover"],
             COLORS["danger_pressed"]),
            ("🔄  تحديث", self.refresh_persons,
             COLORS["primary"], COLORS["primary_hover"],
             COLORS["primary_pressed"]),
        ]
        self._persons_toolbar_buttons = []
        for text, slot, bg, hov, pre in actions:
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            qss = button_qss(bg, hov, pre)
            b.setProperty("persons_action_qss", qss)
            apply_local_style(b, qss)
            b.clicked.connect(slot)
            toolbar.addWidget(b)
            self._persons_toolbar_buttons.append(b)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        search_card = Card()
        search_layout = QVBoxLayout(search_card)
        search_layout.setContentsMargins(18, 14, 18, 14)
        search_layout.setSpacing(10)
        search_title = QLabel("🔍  بحث متقدم")
        search_title.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px;
            font-weight: bold; color: {COLORS['text']};""")
        search_layout.addWidget(search_title)
        fields_row = QHBoxLayout()
        fields_row.setSpacing(10)
        self.search_inputs = {}
        for key, label in [
            ("name", "الاسم"),
            ("registration_number", "رقم السجل"),
            ("phone", "الهاتف"),
            ("occupation", "المهنة"),
            ("region", "المنطقة"),
            ("school", "المدرسة/الجامعة"),
        ]:
            col = QVBoxLayout()
            lbl = QLabel(label)
            lbl.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                font-weight: bold; color: {COLORS['text_muted']};""")
            col.addWidget(lbl)
            inp = QLineEdit()
            inp.setStyleSheet(input_qss())
            col.addWidget(inp)
            self.search_inputs[key] = inp
            fields_row.addLayout(col, 1)
        btn_col = QVBoxLayout()
        btn_col.addWidget(QLabel(" "))
        btn_row = QHBoxLayout()
        search_btn = QPushButton("بحث")
        search_btn.setStyleSheet(button_qss(COLORS["primary"],
            COLORS["primary_hover"], COLORS["primary_pressed"]))
        search_btn.setCursor(Qt.PointingHandCursor)
        search_btn.clicked.connect(self.apply_search)
        btn_row.addWidget(search_btn)
        clear_btn = QPushButton("مسح")
        clear_btn.setStyleSheet(button_qss("#94A3B8", "#CBD5E1",
            "#64748B"))
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.clicked.connect(self.clear_search)
        btn_row.addWidget(clear_btn)
        btn_col.addLayout(btn_row)
        fields_row.addLayout(btn_col)
        search_layout.addLayout(fields_row)
        layout.addWidget(search_card)
        table_card = Card()
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(3, 3, 3, 3)
        self.person_table = QTableWidget()
        self.person_table.setColumnCount(13)
        self.person_table.setHorizontalHeaderLabels([
            "#", "⭐", "الاسم الكامل", "اسم الأب", "رقم السجل",
            "الجنس", "الميلاد", "الهاتف", "المهنة",
            "المنطقة", "التعليم", "📍 المواقع", "👥 المجموعة"])
        self.person_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers)
        self.person_table.setSelectionBehavior(
            QAbstractItemView.SelectRows)
        self.person_table.setAlternatingRowColors(True)
        self.person_table.verticalHeader().setVisible(False)
        self.person_table.setStyleSheet(
            table_qss() + scrollbar_qss())
        h = self.person_table.horizontalHeader()
        for i in range(13):
            h.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.Interactive)
        h.setSectionResizeMode(3, QHeaderView.Interactive)
        h.setSectionResizeMode(8, QHeaderView.Stretch)
        self.person_table.setColumnWidth(2, 220)
        self.person_table.setColumnWidth(3, 140)
        self.person_table.doubleClicked.connect(self.view_person)
        self.person_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.person_table.customContextMenuRequested.connect(
            self._show_person_context_menu)
        table_layout.addWidget(self.person_table)
        self.persons_pagination = PaginationBar(
            page_size=self._persons_page_size)
        self.persons_pagination.page_changed.connect(
            self._on_persons_page_changed)
        self.persons_pagination.page_size_changed.connect(
            self._on_persons_page_size_changed)
        table_layout.addWidget(self.persons_pagination)
        layout.addWidget(table_card, 1)
        self.persons_status = QLabel("")
        self.persons_status.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            color: {COLORS['text_muted']};""")
        layout.addWidget(self.persons_status)
        return page

    # ============================================================
    # صفحة العائلات
    # ============================================================
    def _build_families_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        actions = [
            ("➕  إضافة عائلة", self.add_family,
             COLORS["success"], COLORS["success_hover"],
             COLORS["success_pressed"]),
            ("✏️  تعديل", self.edit_family,
             COLORS["primary"], COLORS["primary_hover"],
             COLORS["primary_pressed"]),
            ("👁️  عرض الأعضاء", self.view_family_members,
             COLORS["purple"], COLORS["purple_hover"],
             COLORS["purple_pressed"]),
            ("🔗  العائلات المرتبطة", self.view_related_families,
             COLORS["warning"], COLORS["warning_hover"],
             COLORS["warning_pressed"]),
            ("🗑️  حذف", self.delete_family,
             COLORS["danger"], COLORS["danger_hover"],
             COLORS["danger_pressed"]),
            ("🔄  تحديث", self.refresh_families,
             COLORS["warning"], COLORS["warning_hover"],
             COLORS["warning_pressed"]),
        ]
        for text, slot, bg, hov, pre in actions:
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(button_qss(bg, hov, pre))
            b.clicked.connect(slot)
            toolbar.addWidget(b)
        toolbar.addStretch()
        expand_btn = QPushButton("⬇️  توسيع الكل")
        expand_btn.setCursor(Qt.PointingHandCursor)
        expand_btn.setStyleSheet(button_qss(COLORS["primary"],
            COLORS["primary_hover"], COLORS["primary_pressed"],
            padding="10px 18px"))
        expand_btn.clicked.connect(lambda: self.family_tree.expandAll())
        toolbar.addWidget(expand_btn)
        collapse_btn = QPushButton("⬆️  طي الكل")
        collapse_btn.setCursor(Qt.PointingHandCursor)
        collapse_btn.setStyleSheet(button_qss("#94A3B8", "#CBD5E1",
            "#64748B", padding="10px 18px"))
        collapse_btn.clicked.connect(
            lambda: self.family_tree.collapseAll())
        toolbar.addWidget(collapse_btn)
        layout.addLayout(toolbar)
        info_card = QFrame()
        info_card.setStyleSheet(f"""
            QFrame {{ background-color: {COLORS['primary_light']};
                border-radius: 10px; }}""")
        il = QHBoxLayout(info_card)
        il.setContentsMargins(18, 10, 18, 10)
        icon_lbl = QLabel("💡")
        icon_lbl.setStyleSheet(
            f"font-size: {fs(18)}px; background: transparent;")
        il.addWidget(icon_lbl)
        tip = QLabel(
            "انقر على اسم العائلة → لتنفتح أرقام سجلها. "
            "ثم انقر على رقم السجل → لتظهر أسماء كل الأشخاص "
            "المرتبطين به. اضغط Delete لحذف العائلات المحددة.")
        tip.setWordWrap(True)
        tip.setStyleSheet(f"""
            color: {COLORS['primary_pressed']};
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            padding: 4px;""")
        il.addWidget(tip, 1)
        layout.addWidget(info_card)
        table_card = Card()
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(3, 3, 3, 3)
        table_layout.setSpacing(0)
        self.family_tree = QTreeWidget()
        self.family_tree.setColumnCount(4)
        self.family_tree.setHeaderLabels([
            "🏠  العائلة / 📋 رقم السجل",
            "الأعضاء / 👤 الأشخاص", "",
            "📍 المنطقة"])
        self.family_tree.setAlternatingRowColors(True)
        self.family_tree.setAnimated(True)
        self.family_tree.setStyleSheet(tree_qss() + scrollbar_qss())
        self.family_tree.setLayoutDirection(Qt.RightToLeft)
        self.family_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.family_tree.customContextMenuRequested.connect(
            self._show_family_context_menu)
        self.family_tree.itemExpanded.connect(
            self._on_family_item_expanded)
        tree_header = self.family_tree.header()
        tree_header.setSectionResizeMode(0, QHeaderView.Stretch)
        tree_header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        tree_header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        tree_header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        table_layout.addWidget(self.family_tree)
        self.families_pagination = PaginationBar(
            page_size=self._families_page_size)
        self.families_pagination.page_changed.connect(
            self._on_families_page_changed)
        self.families_pagination.page_size_changed.connect(
            self._on_families_page_size_changed)
        table_layout.addWidget(self.families_pagination)
        layout.addWidget(table_card, 1)
        return page

    def _on_family_item_expanded(self, item):
        try:
            data = item.data(0, Qt.UserRole)
            if not data or not isinstance(data, (list, tuple)):
                return
            if data[0] != "reg":
                return
            fid = data[1]
            reg_num = data[2]
            has_placeholder = False
            if item.childCount() > 0:
                first = item.child(0)
                fd = first.data(0, Qt.UserRole)
                if (fd and isinstance(fd, (list, tuple))
                        and fd[0] == "placeholder"):
                    has_placeholder = True
            if not has_placeholder:
                return
            while item.childCount() > 0:
                item.removeChild(item.child(0))
            try:
                all_members = family_service.get_members(fid)
            except Exception as e:
                print(f"[_on_family_item_expanded] {e}")
                all_members = []
            matching = [m for m in all_members
                        if (m.get("registration_number") or "")
                        == (reg_num or "")]
            if not matching:
                no_child = QTreeWidgetItem(item)
                no_child.setText(0,
                    "            ⚠️  لا يوجد أشخاص بهذا الرقم")
                no_child.setForeground(0, QColor(map_color(COLORS["text_light"])))
                no_child.setData(0, Qt.UserRole,
                                 ("empty_persons", None, None))
                return
            for m in matching:
                m_item = QTreeWidgetItem(item)
                try:
                    name = m.get("full_name") or "-"
                    if person_service.is_team_member(m["id"]):
                        name = f"⭐ {name}"
                except Exception:
                    name = m.get("full_name") or "-"
                m_item.setText(0, f"            👤  {name}")
                m_item.setText(1, m.get("phone") or "-")
                m_item.setText(2, "")
                m_item.setText(3, m.get("region") or "-")
                m_item.setData(0, Qt.UserRole,
                               ("person", m["id"], None))
                m_item.setTextAlignment(1, Qt.AlignCenter)
                m_item.setTextAlignment(3, Qt.AlignCenter)
        except Exception:
            import traceback
            traceback.print_exc()

    # ============================================================
    # صفحة الإحصاءات
    # ============================================================
    def _build_stats_page(self):
        page = QWidget()
        page.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        top = QHBoxLayout()
        top.setSpacing(8)
        title_lbl = QLabel("📊  لوحة المعلومات")
        title_lbl.setLayoutDirection(Qt.LeftToRight)
        apply_local_style(title_lbl, f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(15)}px;
            font-weight: bold; color: #FFFFFF;
            background-color: {COLORS['sidebar_green']};
            border-radius: 10px; padding: 8px 16px;
            text-align: left;
            qproperty-alignment: AlignLeft;""")
        top.addWidget(title_lbl)
        top.addStretch()
        refresh_btn = QPushButton("🔄  تحديث")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setStyleSheet(button_qss(COLORS["warning"],
            COLORS["warning_hover"], COLORS["warning_pressed"],
            padding="8px 16px"))
        refresh_btn.clicked.connect(self.refresh_stats)
        top.addWidget(refresh_btn)
        pdf_btn = QPushButton("📄  حفظ PDF")
        pdf_btn.setCursor(Qt.PointingHandCursor)
        pdf_btn.setStyleSheet(button_qss(COLORS["danger"],
            COLORS["danger_hover"], COLORS["danger_pressed"],
            padding="8px 16px"))
        pdf_btn.clicked.connect(self._export_stats_pdf)
        top.addWidget(pdf_btn)
        layout.addLayout(top)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"QScrollArea {{ border: none; background: {COLORS['bg']}; }}")
        self.stats_container = QWidget()
        self.stats_container.setStyleSheet(
            f"background-color: {COLORS['bg']};")
        self.stats_layout = QVBoxLayout(self.stats_container)
        self.stats_layout.setContentsMargins(0, 0, 0, 0)
        self.stats_layout.setSpacing(10)
        scroll.setWidget(self.stats_container)
        layout.addWidget(scroll, 1)
        return page

    def refresh_stats(self):
        try:
            while self.stats_layout.count():
                item = self.stats_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        except Exception:
            pass
        try:
            p_stats = person_service.statistics()
            r_stats = relationship_service.statistics()
            f_stats = family_service.statistics()
            e_stats = event_service.statistics()
            i_stats = invitation_service.statistics()
        except Exception:
            import traceback
            traceback.print_exc()
            return
        def g(d, k, default=0):
            try:
                v = d.get(k, default)
                return default if v is None else v
            except Exception:
                return default
        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        top_cards = [
            ("👥", "الأشخاص", g(p_stats, "total_persons", 0),
             COLORS["primary"]),
            ("🏠", "العائلات", g(f_stats, "total_families", 0),
             COLORS["success"]),
            ("🎉", "الفعاليات", g(e_stats, "total_events", 0),
             COLORS["warning"]),
            ("📨", "الدعوات", g(i_stats, "total", 0),
             COLORS["purple"]),
        ]
        for icon, label, value, color in top_cards:
            top_row.addWidget(
                self._make_stat_card(icon, label, value, color))
        top_widget = QWidget()
        top_widget.setLayout(top_row)
        self.stats_layout.addWidget(top_widget)
        by_age = g(p_stats, "by_age_group", {}) or {}
        sections = [
            ("⭐  فريق العمل",
             {"عدد المسؤولين": g(p_stats, "team_members", 0)}),
            ("📋  أرقام السجل", {
                "أشخاص لهم رقم سجل":
                    g(p_stats, "persons_with_registration", 0),
                "أشخاص بلا رقم سجل":
                    g(p_stats, "persons_without_registration", 0),
                "عائلات لها رقم سجل":
                    g(f_stats, "families_with_registration", 0),
                "عائلات بلا رقم سجل":
                    g(f_stats, "families_without_registration", 0),
            }),
            ("⚖️  توزيع الجنس", {
                "ذكور": g(p_stats, "males", 0),
                "إناث": g(p_stats, "females", 0),
                "غير محدد": max(0,
                    g(p_stats, "total_persons", 0)
                    - g(p_stats, "males", 0)
                    - g(p_stats, "females", 0)),
            }),
            ("فئات العمر", {
                "أطفال (<18)": by_age.get("children", 0),
                "شباب (18-25)": by_age.get("youth", 0),
                "بالغون (26-40)": by_age.get("adults", 0),
                "متوسط (41-60)": by_age.get("middle", 0),
                "كبار (>60)": by_age.get("seniors", 0),
                "غير محدد": by_age.get("unknown", 0),
            }),
            ("🎓  الحالة التعليمية", {
                {"student": "طالب", "employee": "موظف",
                 "graduate": "خريج", "other": "أخرى",
                 "unknown": "غير محدد"}.get(k, k): v
                for k, v in (g(p_stats, "by_education", {}) or {}).items()
            } or {"-": "لا توجد بيانات"}),
            ("💼  أعلى المهن",
                (g(p_stats, "top_occupations", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("📍  المناطق",
                (g(p_stats, "by_region", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("💍  الحالة الاجتماعية", {
                {"single": "أعزب/عزباء", "married": "متزوج/متزوجة",
                 "divorced": "مطلق/مطلقة", "widowed": "أرمل/أرملة",
                 "unknown": "غير محدد"}.get(k, k): v
                for k, v in (g(p_stats, "by_marital_status", {}) or {}).items()
            } or {"-": "لا توجد بيانات"}),
            ("🎉  التفاعل مع الفعاليات",
                (g(p_stats, "by_events_engagement", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("✉️  الاستجابة للدعوات",
                (g(p_stats, "by_invitation_response", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("🏃  المشاركة في الأنشطة",
                (g(p_stats, "by_activities_participation", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("🌟  المساهمة في المبادرات",
                (g(p_stats, "by_initiatives_contribution", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("🏆  أكبر العائلات",
                (g(f_stats, "top_families_by_size", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("📊  الدعوات", {
                "إجمالي الدعوات": g(i_stats, "total", 0),
                "تمت دعوتهم": g(i_stats, "invited", 0),
                "استجابوا": g(i_stats, "responded", 0),
                "حضروا": g(i_stats, "attended", 0),
                "نسبة الاستجابة %": g(i_stats, "response_rate", 0),
                "نسبة الحضور %": g(i_stats, "attendance_rate", 0),
            }),
            ("🎉  أنواع الفعاليات",
                (g(e_stats, "by_type", {}) or {})
                or {"-": "لا توجد بيانات"}),
            ("ℹ️  معلومات إضافية", {
                "متوسط حجم العائلة":
                    g(f_stats, "average_family_size", 0),
                "أشخاص بلا عائلة":
                    g(f_stats, "persons_without_family", 0),
                "عائلات فارغة": g(f_stats, "empty_families", 0),
                "علاقات غير مؤكدة":
                    g(r_stats, "unconfirmed_relations", 0),
                "علاقات الوالدين":
                    g(r_stats, "total_parent_relations", 0),
                "علاقات الزواج":
                    g(r_stats, "total_spouse_relations", 0),
                "علاقات الأخوة":
                    g(r_stats, "total_sibling_relations", 0),
            }),
        ]
        grid = QGridLayout()
        grid.setSpacing(8)
        grid.setContentsMargins(0, 0, 0, 0)
        col = 0
        row = 0
        for title, data in sections:
            if not data:
                continue
            card = self._make_stats_section(title, data)
            grid.addWidget(card, row, col)
            col += 1
            if col == 2:
                col = 0
                row += 1
        grid_widget = QWidget()
        grid_widget.setLayout(grid)
        self.stats_layout.addWidget(grid_widget)
        self.stats_layout.addStretch()
        # تطبيق أنماط البطاقات المُنشأة حديثاً حتى مع ثيم يعترض setStyleSheet
        try:
            from ui import cmd_theme
            cmd_theme.replay_local_styles(self.stats_container, force=True)
        except Exception:
            pass

    def _make_stat_card(self, icon, label, value, color):
        card = Card()
        card.setLayoutDirection(Qt.LeftToRight)
        card.setFixedHeight(85)
        card.setMinimumWidth(140)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)
        ic = QLabel(str(icon))
        ic.setLayoutDirection(Qt.LeftToRight)
        apply_local_style(ic,
            f"font-size: {fs(22)}px; color: {color}; "
            f"background: transparent; "
            f"text-align: left;")
        ic.setFixedWidth(32)
        layout.addWidget(ic)
        col = QVBoxLayout()
        col.setSpacing(0)
        v = QLabel(str(value) if value is not None else "0")
        v.setLayoutDirection(Qt.LeftToRight)
        apply_local_style(v, f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(16)}px;
            font-weight: bold; color: {color};
            text-align: left;
            qproperty-alignment: AlignLeft;""")
        col.addWidget(v)
        l = QLabel(str(label))
        l.setLayoutDirection(Qt.LeftToRight)
        apply_local_style(l, f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
            font-weight: bold; color: #FFFFFF;
            background-color: {COLORS['sidebar_green']};
            border-radius: 8px; padding: 3px 10px;
            text-align: left;
            qproperty-alignment: AlignLeft;""")
        col.addWidget(l)
        layout.addLayout(col, 1)
        return card

    def _make_stats_section(self, title, data):
        card = Card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        header = QLabel(str(title))
        header.setLayoutDirection(Qt.LeftToRight)
        apply_local_style(header, f"""
            background-color: {COLORS['sidebar_green']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            font-weight: bold; padding: 6px 12px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;
            text-align: left;
            qproperty-alignment: AlignLeft;""")
        layout.addWidget(header)
        body = QWidget()
        body.setLayoutDirection(Qt.LeftToRight)
        apply_local_style(body, f"background-color: {COLORS['card']};")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(12, 6, 12, 8)
        body_layout.setSpacing(2)
        try:
            items = data.items() if isinstance(data, dict) else []
        except Exception:
            items = []
        for k, v in items:
            row = QHBoxLayout()
            row.setSpacing(6)
            key_lbl = QLabel(str(k) if k is not None else "-")
            key_lbl.setLayoutDirection(Qt.LeftToRight)
            apply_local_style(key_lbl, f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
                color: {COLORS['text_muted']};
                background: transparent; border: none;
                text-align: left;
                qproperty-alignment: AlignLeft;""")
            key_lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            row.addWidget(key_lbl, 1)
            val_lbl = QLabel(str(v) if v is not None else "0")
            val_lbl.setLayoutDirection(Qt.LeftToRight)
            apply_local_style(val_lbl, f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
                font-weight: bold; color: {COLORS['primary']};
                background: transparent; border: none;
                text-align: left;
                qproperty-alignment: AlignLeft;""")
            val_lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            row.addWidget(val_lbl)
            body_layout.addLayout(row)
        layout.addWidget(body)
        return card

    def _export_stats_pdf(self):
        try:
            p_stats = person_service.statistics()
            r_stats = relationship_service.statistics()
        except Exception as e:
            QMessageBox.critical(self, "خطأ",
                f"تعذّر تجميع الإحصاءات:\n{e}")
            return
        default_name = f"stats_report_{datetime.now():%Y%m%d_%H%M}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ الإحصاءات PDF", default_name, "PDF (*.pdf)")
        if not path:
            return
        try:
            doc = QTextDocument()
            try:
                doc.setDefaultFont(QFont("Segoe UI", 10))
            except Exception:
                pass
            html = [
                '<html dir="rtl"><head><style>',
                'body { font-family: "Segoe UI", Tahoma, Arial; '
                'direction: rtl; color: #0F172A; }',
                'h1 { color: #047857; text-align: center; '
                'font-size: 22pt; margin: 0 0 6pt 0; }',
                'h2 { color: #047857; font-size: 15pt; '
                'margin: 16pt 0 6pt 0; border-bottom: 2px solid #047857; '
                'padding-bottom: 3pt; }',
                '.sub { color: #64748B; font-size: 10pt; '
                'text-align: center; margin: 0 0 14pt 0; }',
                'table { border-collapse: collapse; '
                'margin: 6pt 0 12pt 0; width: 100%; }',
                'td { padding: 4pt 8pt; border-bottom: 1px solid #E2E8F0; '
                'font-size: 10pt; }',
                'td.k { font-weight: bold; color: #64748B; width: 65%; }',
                'td.v { color: #065F46; font-weight: bold; '
                'text-align: left; }',
                '</style></head><body>',
                '<h1>📊  لوحة الإحصاءات الشاملة</h1>',
                f'<p class="sub">تاريخ الإنشاء: '
                f'{datetime.now():%Y-%m-%d %H:%M}</p>',
            ]
            sections = [
                ("👥  بيانات الأشخاص", {
                    "إجمالي الأشخاص": p_stats["total_persons"],
                    "ذكور": p_stats["males"],
                    "إناث": p_stats["females"],
                    "أعضاء الفريق": p_stats.get("team_members", 0),
                }),
                ("🔗  بيانات العلاقات", {
                    "علاقات الوالدين":
                        r_stats["total_parent_relations"],
                    "علاقات الزواج":
                        r_stats["total_spouse_relations"],
                    "علاقات الأخوة":
                        r_stats.get("total_sibling_relations", 0),
                }),
            ]
            for title, data in sections:
                if not data:
                    continue
                html.append(f"<h2>{title}</h2><table>")
                for k, v in data.items():
                    html.append(
                        f'<tr><td class="k">{k}</td>'
                        f'<td class="v">{v}</td></tr>')
                html.append("</table>")
            html.append("</body></html>")
            doc.setHtml("".join(html))
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(path)
            printer.setPageSize(QPrinter.A4)
            printer.setOrientation(QPrinter.Portrait)
            try:
                printer.setPageMargins(15, 15, 15, 15,
                                       QPrinter.Millimeter)
            except Exception:
                pass
            doc.print_(printer)
            QMessageBox.information(self, "تم",
                f"✅ تم حفظ الإحصاءات:\n{path}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر التصدير:\n{e}")

    # ============================================================
    # تحديث وعرض الأشخاص والعائلات
    # ============================================================
    def refresh_persons(self, results=None):
        try:
            if isinstance(results, bool) or results is None:
                results = person_service.list_all_with_team_marker()
            self.person_table.blockSignals(True)
            self._persons_all_results = list(results)
            try:
                if HAS_LOCATION and location_service is not None:
                    self._loc_group_cache = (
                        location_service.get_location_group_map())
                else:
                    self._loc_group_cache = {}
            except Exception as e:
                print(f"[refresh_persons] {e}")
                self._loc_group_cache = {}
            self._persons_current_page = 0
            self.persons_pagination.reset(len(self._persons_all_results))
            self._render_persons_page()
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            try:
                self.person_table.blockSignals(False)
            except Exception:
                pass
            try:
                self._update_sidebar_counters()
            except Exception:
                pass

    def _on_persons_page_changed(self, page_index):
        self._persons_current_page = page_index
        self._render_persons_page()

    def _on_persons_page_size_changed(self, size):
        self._persons_page_size = size
        self.persons_pagination.reset(len(self._persons_all_results))
        self._render_persons_page()

    def _render_persons_page(self):
        try:
            self.person_table.blockSignals(True)
            self.person_table.clearContents()
            self.person_table.setRowCount(0)
            page_rows = self.persons_pagination.page_slice(
                self._persons_all_results)
            team_ids = person_service.get_team_member_ids()
            loc_map = getattr(self, "_loc_group_cache", {})

            # ─── المجموعات الفعلية من group_members (وليس من المواقع) ───
            groups_map = {}
            try:
                from services.group_service import group_service
                for g in group_service.list_all():
                    for pid in group_service.get_member_ids(g["id"]):
                        groups_map.setdefault(pid, []).append(g["name"])
            except Exception as e:
                print(f"[_render_persons_page groups] {e}")

            for p in page_rows:
                r = self.person_table.rowCount()
                self.person_table.insertRow(r)
                is_team = p.get("_is_team")
                if is_team is None:
                    is_team = p["id"] in team_ids
                info = loc_map.get(p["id"], {})
                loc_count = info.get("count", 0)
                loc_groups = info.get("groups", [])
                # المجموعات الحقيقية للشخص + احتياطي من ربط المواقع
                person_groups = groups_map.get(p["id"], []) or list(loc_groups)
                grp_display = ("، ".join(person_groups)
                               if person_groups else "-")
                values = [str(p["id"]), "⭐" if is_team else "",
                    p.get("full_name") or "",
                    p.get("father_name") or "-",
                    p.get("registration_number") or "-",
                    "ذكر" if p["gender"] == "male"
                    else "أنثى" if p["gender"] == "female" else "-",
                    p.get("birth_date") or "-",
                    p.get("phone") or "-",
                    p.get("occupation") or "-",
                    p.get("region") or "-",
                    p.get("education_status") or "-",
                    str(loc_count) if loc_count > 0 else "-",
                    grp_display]
                for c, val in enumerate(values):
                    item = QTableWidgetItem(str(val))
                    if c in (2, 3, 8, 10, 12):
                        item.setTextAlignment(smart_text_align(val))
                    else:
                        item.setTextAlignment(Qt.AlignCenter)
                    if c == 0:
                        item.setData(Qt.UserRole, p["id"])
                    if c == 1 and is_team:
                        item.setForeground(QColor(map_color(COLORS["star"])))
                    if c == 11 and loc_count > 0:
                        item.setForeground(QColor(map_color(COLORS["success"])))
                    if c == 12 and person_groups:
                        item.setForeground(QColor(map_color(COLORS["primary"])))
                    self.person_table.setItem(r, c, item)
            total = len(self._persons_all_results)
            shown = len(page_rows)
            self.persons_status.setText(
                f"📋  إجمالي النتائج: {total}   •   "
                f"المعروض في هذه الصفحة: {shown}")
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            try:
                self.person_table.blockSignals(False)
            except Exception:
                pass
            # يُترك ضبط الأعمدة للضبط التلقائي العام حتى لا تُقتطع الأسماء

    def refresh_families(self):
        try:
            self.family_tree.blockSignals(True)
            self.family_tree.clear()
            self._families_all_results = family_service.list_all()
            self._families_current_page = 0
            self.families_pagination.reset(
                len(self._families_all_results))
            self._render_families_page()
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            try:
                self.family_tree.blockSignals(False)
            except Exception:
                pass
            try:
                self._update_sidebar_counters()
            except Exception:
                pass

    def _on_families_page_changed(self, page_index):
        self._families_current_page = page_index
        self._render_families_page()

    def _on_families_page_size_changed(self, size):
        self._families_page_size = size
        self.families_pagination.reset(len(self._families_all_results))
        self._render_families_page()

    def _render_families_page(self):
        try:
            self.family_tree.blockSignals(True)
            self.family_tree.clear()
            page_families = self.families_pagination.page_slice(
                self._families_all_results)
            try:
                all_regs = family_service.get_all_registration_numbers()
            except Exception:
                all_regs = {}
            for f in page_families:
                fid = f["id"]
                nums = all_regs.get(fid, [])
                try:
                    counts = family_service.get_counts_by_reg(fid)
                except Exception:
                    counts = {}
                fam_item = QTreeWidgetItem(self.family_tree)
                fam_item.setData(0, Qt.UserRole, ("family", fid, None))
                fam_item.setText(0, f"🏠  {f['name']}")
                if nums:
                    try:
                        nums_text = family_service.get_registration_numbers_text(
                            fid, max_show=3)
                    except Exception:
                        nums_text = "، ".join(nums[:3])
                    fam_item.setText(1, f"📋 {nums_text}  ({len(nums)})")
                else:
                    fam_item.setText(1, "- بدون أرقام -")
                fam_item.setText(2, "")
                fam_item.setText(3, f["origin_region"] or "-")
                fam_item.setTextAlignment(1, Qt.AlignCenter)
                fam_item.setTextAlignment(3, Qt.AlignCenter)
                font = fam_item.font(0)
                font.setBold(True)
                fam_item.setFont(0, font)
                fam_item.setFont(1, font)
                if nums:
                    for n in nums:
                        cnt = counts.get(n, 0)
                        reg_item = QTreeWidgetItem(fam_item)
                        reg_item.setData(0, Qt.UserRole, ("reg", fid, n))
                        reg_item.setText(0, f"      📋  {n}")
                        reg_item.setText(
                            1, f"👥 {cnt} شخص" if cnt else "")
                        reg_item.setTextAlignment(1, Qt.AlignCenter)
                        reg_item.setForeground(
                            0, QColor(map_color(COLORS["text_muted"])))
                        placeholder = QTreeWidgetItem(reg_item)
                        placeholder.setText(
                            0, "            ⏳ جارٍ التحميل عند التوسيع...")
                        placeholder.setForeground(
                            0, QColor(map_color(COLORS["text_light"])))
                        placeholder.setData(
                            0, Qt.UserRole, ("placeholder", None, None))
                else:
                    empty_child = QTreeWidgetItem(fam_item)
                    empty_child.setText(
                        0, "      ⚠️  لا توجد أرقام سجل لأعضاء هذه العائلة")
                    empty_child.setForeground(
                        0, QColor(map_color(COLORS["text_light"])))
                    empty_child.setData(
                        0, Qt.UserRole, ("empty", None, None))
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            try:
                self.family_tree.blockSignals(False)
            except Exception:
                pass

    def _update_sidebar_counters(self):
        try:
            self.side_persons.setText(
                f"👥  الأشخاص: {person_service.count()}")
            self.side_families.setText(
                f"🏠  العائلات: {family_service.count()}")
        except Exception as e:
            print(f"[_update_sidebar_counters] {e}")

    # ============================================================
    # البحث
    # ============================================================
    def apply_search(self):
        try:
            filters = {k: (v.text().strip() or None)
                       for k, v in self.search_inputs.items()}
            results = person_service.search(**filters)
            self.refresh_persons(results)
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "تنبيه",
                f"تعذّر البحث:\n{e}")

    def clear_search(self):
        try:
            for v in self.search_inputs.values():
                v.clear()
            self.refresh_persons()
        except Exception as e:
            print(f"[clear_search] {e}")

    def quick_search(self):
        try:
            term = self.quick_search_input.text().strip()
            if not term:
                return
            results = person_service.search_by_any(term)
            self.switch_page("persons")
            self.refresh_persons(results)
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "تنبيه",
                f"تعذّر البحث السريع:\n{e}")

    # ============================================================
    # فتح النوافذ المساعدة
    # ============================================================
    def batch_edit_persons(self):
        try:
            preselected = []
            try:
                row = self.person_table.currentRow()
                if row >= 0:
                    item = self.person_table.item(row, 0)
                    if item:
                        pid = item.data(Qt.UserRole)
                        if pid:
                            preselected = [pid]
            except Exception:
                pass
            dlg = BatchEditDialog(self, preselected_ids=preselected)
            if dlg.exec_() == QDialog.Accepted:
                self.refresh_persons()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح نافذة التعديل الجماعي:\n{e}")

    def open_external_map(self):
        # مصدر الخريطة من صفحة الإعدادات: موقع خارجي أو خريطة البرنامج
        import webbrowser
        try:
            from ui.cloud_settings_page import load_app_settings
            cfg = load_app_settings()
            if cfg.get("map_mode") == "external":
                url = (cfg.get("map_url") or "").strip()
                if url:
                    webbrowser.open(url)
                    try:
                        self.map_status.setText(f"🌐  {url}")
                    except Exception:
                        pass
                    return
                QMessageBox.warning(
                    self, "تنبيه", "أدخل رابط الموقع في تبويب «🗺️ الخريطة».")
                return
        except Exception:
            pass

        if not HAS_MAP_SERVER or self._map_launcher is None:
            QMessageBox.warning(self, "ميزة غير متاحة",
                "لم يتم العثور على map_server/launcher.py")
            return
        try:
            self.map_status.setText(
                "🌐  جارٍ تشغيل خادم الخريطة...")
            QApplication.processEvents()
        except Exception:
            pass
        started = self._map_launcher.start()
        if not started:
            QMessageBox.critical(self, "خطأ في تشغيل الخادم",
                "تعذّر تشغيل خادم الخريطة.\n\n"
                "الأسباب المحتملة:\n"
                "  • fastapi أو uvicorn غير مثبّت\n"
                "  • المنفذ 8766 مشغول بتطبيق آخر\n"
                "  • خطأ في ملفات map_server/")
            try:
                self.map_status.setText("❌  فشل تشغيل خادم الخريطة")
            except Exception:
                pass
            return
        try:
            import webbrowser
            url = self._map_launcher.url
            webbrowser.open(url)
            try:
                self.map_status.setText(
                    f"✅  خادم الخريطة يعمل على {url}")
            except Exception:
                pass
        except Exception as e:
            QMessageBox.warning(self, "تنبيه",
                f"الخادم يعمل لكن تعذّر فتح المتصفح تلقائيًا.\n\n"
                f"افتح المتصفح يدويًا على:\n"
                f"{self._map_launcher.url}\n\n{e}")

    def open_report_builder(self):
        if not HAS_REPORT_BUILDER:
            QMessageBox.warning(self, "ميزة غير متاحة",
                "لم يتم العثور على ملف ui/report_builder_dialog.py")
            return
        try:
            dlg = ReportBuilderDialog(parent=self)
            dlg.exec_()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"فشل فتح منشئ التقارير:\n{e}")

    def open_custom_fields_manager(self):
        if not HAS_CUSTOM_FIELDS:
            QMessageBox.warning(self, "ميزة غير متاحة",
                "لم يتم العثور على "
                "services/custom_field_service.py")
            return
        try:
            dlg = CustomFieldsManagerDialog(self)
            dlg.exec_()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح إدارة حقول إضافية:\n{e}")

    def open_excel_editor(self):
        try:
            dlg = PersonExcelEditorDialog(self)
            try:
                dlg.setGeometry(
                    QApplication.primaryScreen().availableGeometry())
            except Exception:
                pass
            dlg.exec_()
            self.refresh_persons()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح محرر البيانات:\n{e}")

    # ============================================================
    # إجراءات الأشخاص
    # ============================================================
    def _selected_person_id(self):
        try:
            row = self.person_table.currentRow()
            if row < 0:
                QMessageBox.warning(self, "تنبيه",
                    "الرجاء اختيار شخص أولًا")
                return None
            item = self.person_table.item(row, 0)
            return item.data(Qt.UserRole) if item else None
        except Exception as e:
            print(f"[_selected_person_id] {e}")
            return None

    def add_person(self):
        try:
            from ui.person_form import PersonForm
            dlg = PersonForm(self)
            if dlg.exec_() == QDialog.Accepted:
                self.refresh_persons()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح نموذج الإضافة:\n{e}")

    def edit_person(self):
        pid = self._selected_person_id()
        if not pid:
            return
        self._edit_person_by_id(pid)

    def _edit_person_by_id(self, pid):
        if not pid:
            return
        try:
            from ui.person_form import PersonForm
            dlg = PersonForm(self, person_id=pid)
            if dlg.exec_() == QDialog.Accepted:
                self.refresh_persons()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح نموذج التعديل:\n{e}")

    def delete_person(self):
        pid = self._selected_person_id()
        if not pid:
            return
        try:
            p = person_service.get(pid)
            if not p:
                return
            reg_txt = ""
            if p.get("registration_number"):
                reg_txt = f"\n📋 رقم السجل: {p['registration_number']}"
            reply = QMessageBox.question(self, "تأكيد الحذف",
                f"هل أنت متأكد من حذف:\n{p['full_name']}؟{reg_txt}\n\n"
                "سيتم حذف كل العلاقات المرتبطة به.",
                QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self._show_loading("جارٍ الحذف...")
                try:
                    person_service.delete(pid)
                finally:
                    self._hide_loading()
                self.refresh_persons()
                QMessageBox.information(self, "تم",
                    "تم حذف الشخص بنجاح")
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._hide_loading()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر الحذف:\n{e}")

    def view_person(self):
        pid = self._selected_person_id()
        if not pid:
            return
        self.show_person_profile(pid)

    def _show_person_context_menu(self, pos):
        item = self.person_table.itemAt(pos)
        if not item:
            return
        row = item.row()
        id_item = self.person_table.item(row, 0)
        if not id_item:
            return
        pid = id_item.data(Qt.UserRole)
        if not pid:
            return
        self.person_table.selectRow(row)
        person = person_service.get(pid)
        if not person:
            return
        is_team = person_service.is_team_member(pid)
        is_global = person_service.is_global_team_member(pid)
        team_events = person_service.get_team_events(pid)
        try:
            person_roles = person_service.get_roles(pid)
        except Exception:
            person_roles = []
        team_positions_count = 0
        if HAS_TEAM_SERVICE:
            try:
                team_positions_count = len(
                    team_service.get_person_positions(pid) or [])
            except Exception as e:
                print(f"[ctx team positions] {e}")
        menu = QMenu(self)
        menu.setLayoutDirection(Qt.RightToLeft)
        menu.setStyleSheet(f"""
            QMenu {{ background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 10px; padding: 6px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px; color: {COLORS['text']}; }}
            QMenu::item {{ padding: 10px 24px; border-radius: 6px;
                min-width: 280px; }}
            QMenu::item:selected {{
                background-color: {COLORS['primary_light']};
                color: {COLORS['primary_pressed']}; }}
            QMenu::item:disabled {{
                color: {COLORS['text_muted']}; }}
            QMenu::separator {{ height: 1px;
                background: {COLORS['border']}; margin: 6px 12px; }}""")
        title = menu.addAction(f"👤  {person['full_name']}")
        title.setEnabled(False)
        if person.get("registration_number"):
            reg_hdr = menu.addAction(
                f"📋  رقم السجل: {person['registration_number']}")
            reg_hdr.setEnabled(False)
        menu.addSeparator()
        act_view = menu.addAction("📋  عرض الملف الشخصي")
        act_edit = menu.addAction("✏️  تعديل البيانات")
        act_relations = menu.addAction("🔗  إدارة العلاقات")
        act_tree = menu.addAction("🌳  عرض شجرة العائلة")
        act_team = None
        if HAS_TEAM_SERVICE:
            if team_positions_count > 0:
                act_team = menu.addAction(
                    f"👥  عضويته في الفريق العامل  "
                    f"({team_positions_count})")
            else:
                act_team = menu.addAction(
                    "👥  عضويته في الفريق العامل")
        menu.addSeparator()
        if is_team:
            tag = " (مسؤول عام)" if is_global else ""
            hdr = menu.addAction(f"⭐  عضو فريق{tag}")
            hdr.setEnabled(False)
        act_set_global = None
        act_unset_global = None
        if is_global:
            act_unset_global = menu.addAction(
                "❌  إزالة العضوية العامة (لكل الفعاليات)")
        else:
            act_set_global = menu.addAction(
                "⭐  تعيين كعضو فريق عام (لكل الفعاليات)")
        act_manage = menu.addAction(
            f"🎉  إدارة الفعاليات المسؤول عنها  "
            f"({len(team_events)})")
        act_roles = menu.addAction(
            f"🎭  عرض أدواره في صفحة الأدوار  "
            f"({len(person_roles)})")
        chosen = menu.exec_(
            self.person_table.viewport().mapToGlobal(pos))
        if chosen == act_view:
            self.show_person_profile(pid)
        elif chosen == act_edit:
            self._edit_person_by_id(pid)
        elif chosen == act_relations:
            self._open_relations_for(pid)
        elif chosen == act_tree:
            self._open_tree_for(pid)
        elif act_team is not None and chosen == act_team:
            self._open_team_for(pid)
        elif (act_set_global is not None
              and chosen == act_set_global):
            self._set_team_global(pid, True)
        elif (act_unset_global is not None
              and chosen == act_unset_global):
            self._set_team_global(pid, False)
        elif chosen == act_manage:
            self._manage_person_events(pid)
        elif chosen == act_roles:
            self._open_roles_for(pid)

    def _open_roles_for(self, pid):
        try:
            self.switch_page("roles")
            for i in range(self.stack.count()):
                w = self.stack.widget(i)
                if isinstance(w, RolesWindow):
                    try:
                        w.refresh()
                    except Exception:
                        pass
                    break
        except Exception as e:
            print(f"[_open_roles_for] {e}")

    def _set_team_global(self, pid, value):
        try:
            person_service.set_team_member(pid, value)
            self.refresh_persons()
            QMessageBox.information(self, "تم",
                "✅ تم تعيينه كعضو فريق عام." if value
                else "✅ تم إزالة العضوية العامة.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))

    def _manage_person_events(self, pid):
        person = person_service.get(pid)
        if not person:
            return
        events = event_service.list_all()
        if not events:
            QMessageBox.information(self, "تنبيه",
                "لا توجد فعاليات بعد.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(
            f"الفعاليات المسؤول عنها - {person['full_name']}")
        dlg.setLayoutDirection(Qt.RightToLeft)
        dlg.setMinimumSize(650, 600)
        dlg.resize(720, 650)
        dlg.setStyleSheet(f"background-color: {COLORS['bg']};")
        root = QVBoxLayout(dlg)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        header = QLabel(
            f"🎉  الفعاليات المسؤول عنها: {person['full_name']}")
        header.setStyleSheet(f"""
            background-color: {COLORS['purple']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(15)}px;
            font-weight: bold; padding: 18px 24px;""")
        root.addWidget(header)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"QScrollArea {{ border: none; "
            f"background: {COLORS['bg']}; }}")
        container = QWidget()
        container.setStyleSheet(f"background-color: {COLORS['bg']};")
        cl = QVBoxLayout(container)
        cl.setContentsMargins(20, 20, 20, 20)
        cl.setSpacing(8)
        checkboxes = {}
        for e in events:
            row = QFrame()
            row.setStyleSheet(f"""
                QFrame {{ background-color: white;
                    border: 1px solid {COLORS['border']};
                    border-radius: 10px; }}""")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(16, 12, 16, 12)
            chk = QCheckBox()
            chk.setChecked(e.get("responsible_person_id") == pid)
            chk.setStyleSheet(
                "QCheckBox::indicator { width: 22px; height: 22px; }")
            checkboxes[e["id"]] = chk
            rl.addWidget(chk)
            t = QLabel(e["title"])
            t.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px;
                font-weight: bold; color: {COLORS['text']};""")
            rl.addWidget(t, 1)
            cl.addWidget(row)
        cl.addStretch()
        scroll.setWidget(container)
        root.addWidget(scroll, 1)
        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{ background: white;
                border-top: 1px solid {COLORS['border']}; }}""")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 12, 20, 12)
        fl.addStretch()
        cancel = QPushButton("إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(42)
        cancel.setStyleSheet(button_qss("#94A3B8", "#CBD5E1",
            "#64748B", padding="10px 24px"))
        cancel.clicked.connect(dlg.reject)
        fl.addWidget(cancel)
        save = QPushButton("💾 حفظ")
        save.setCursor(Qt.PointingHandCursor)
        save.setMinimumHeight(42)
        save.setStyleSheet(button_qss(COLORS["success"],
            COLORS["success_hover"], COLORS["success_pressed"],
            padding="10px 28px"))
        def do_save():
            try:
                for eid, chk in checkboxes.items():
                    if chk.isChecked():
                        event_service.set_responsible(eid, pid)
                    else:
                        e = event_service.get(eid)
                        if (e and e.get("responsible_person_id")
                                == pid):
                            event_service.set_responsible(eid, None)
                dlg.accept()
                self.refresh_persons()
                QMessageBox.information(self, "تم",
                    "✅ تم تحديث الصلاحيات.")
            except Exception as e:
                import traceback
                traceback.print_exc()
                QMessageBox.critical(self, "خطأ",
                    f"تعذّر الحفظ:\n{e}")
        save.clicked.connect(do_save)
        fl.addWidget(save)
        root.addWidget(footer)
        dlg.exec_()

    def _open_tree_for(self, pid):
        try:
            from ui.family_tree_view import FamilyTreeView
            dlg = FamilyTreeView(self, person_id=pid)
            dlg.exec_()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر عرض الشجرة:\n{e}")

    def show_person_profile(self, pid):
        """عرض الملف الشخصي الكامل — منسق فقط (~3 أسطر)."""
        from ui.profile.dialog_builder import build_profile_dialog
        build_profile_dialog(self, pid)

    def _build_profile_custom_fields_section(self, pid):
        if not HAS_CUSTOM_FIELDS:
            return None
        try:
            defs = custom_field_service.list_definitions(only_active=True)
        except Exception as e:
            print(f"[cf profile defs] {e}")
            return None
        if not defs:
            return None
        try:
            values = custom_field_service.get_values_for_person(pid)
        except Exception as e:
            print(f"[cf profile values] {e}")
            values = {}
        rows = []
        for cf in defs:
            fid = cf["id"]
            v = values.get(fid)
            if v in (None, ""):
                continue
            label = cf.get("field_label") or "-"
            ftype = cf.get("field_type") or "text"
            if ftype == "code":
                meaning = None
                for item in (cf.get("options_list") or []):
                    if (isinstance(item, dict)
                            and item.get("code") == str(v)):
                        meaning = item.get("meaning")
                        break
                display = (f"{v}  ←  {meaning}"
                           if meaning else str(v))
            else:
                display = str(v)
            rows.append((label, display))
        if not rows:
            return None
        return self._profile_section_v2(
            "🧩  حقول مخصصة", rows, COLORS["primary"])

    def _tree_connector(self):
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        h = QHBoxLayout(container)
        h.setContentsMargins(0, 4, 0, 4)
        h.addStretch()
        line = QFrame()
        line.setFixedSize(3, 22)
        line.setStyleSheet(f"""
            background-color: {COLORS['text_light']};
            border-radius: 2px;""")
        h.addWidget(line)
        h.addStretch()
        return container

    def _tree_label(self, text):
        lbl = QLabel(text)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
            font-weight: bold; color: {COLORS['text_muted']};
            background-color: transparent; padding: 6px 0;""")
        return lbl

    def _relative_card(self, person, is_root=False):
        card = QFrame()
        card.setFixedSize(190, 88)
        if is_root:
            bg = (f"qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                  f"stop:0 {COLORS['primary']}, "
                  f"stop:1 {COLORS['purple']})")
            border_color = COLORS['primary_pressed']
            name_color = "white"
            sub_color = "rgba(255,255,255,0.9)"
            icon_bg = "rgba(255,255,255,0.25)"
        else:
            gender = person.get("gender")
            if gender == "male":
                bg = ("qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                      "stop:0 #FFFFFF, stop:1 #DBEAFE)")
                border_color = "#3B82F6"
            elif gender == "female":
                bg = ("qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                      "stop:0 #FFFFFF, stop:1 #FCE7F3)")
                border_color = "#EC4899"
            else:
                bg = ("qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                      "stop:0 #FFFFFF, stop:1 #F1F5F9)")
                border_color = "#94A3B8"
            name_color = COLORS['text']
            sub_color = COLORS['text_muted']
            icon_bg = "transparent"
        card.setStyleSheet(f"""
            QFrame {{ background: {bg};
                border: 2px solid {border_color};
                border-radius: 12px; }}""")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(8)
        gender = person.get("gender")
        icon_txt = ("👨" if gender == "male"
                    else "👩" if gender == "female" else "👤")
        avatar = QLabel(icon_txt)
        avatar.setFixedSize(34, 34)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setStyleSheet(f"""
            font-size: 24px; background: {icon_bg};
            border-radius: 17px; border: none;""")
        layout.addWidget(avatar)
        col = QVBoxLayout()
        col.setSpacing(1)
        col.setContentsMargins(0, 0, 0, 0)
        try:
            is_team = person_service.is_team_member(person["id"])
        except Exception:
            is_team = False
        name_row = QHBoxLayout()
        name_row.setSpacing(3)
        name_row.setContentsMargins(0, 0, 0, 0)
        if is_team:
            star = QLabel("⭐")
            star.setStyleSheet(
                "font-size: 11px; background: transparent; "
                "border: none;")
            name_row.addWidget(star)
        text = person.get("full_name") or "-"
        name_lbl = QLabel(text)
        fm = name_lbl.fontMetrics()
        if fm.horizontalAdvance(text) > 105:
            while (len(text) > 3
                   and fm.horizontalAdvance(text + "…") > 105):
                text = text[:-1]
            text += "…"
        name_lbl.setText(text)
        name_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
            font-weight: bold; color: {name_color};
            background: transparent; border: none;""")
        name_row.addWidget(name_lbl)
        name_row.addStretch()
        col.addLayout(name_row)
        occ = person.get("occupation")
        occ_txt = f"💼 {occ}" if occ else "💼 -"
        occ_lbl = QLabel(occ_txt)
        fm2 = occ_lbl.fontMetrics()
        if fm2.horizontalAdvance(occ_txt) > 130:
            while (len(occ_txt) > 3
                   and fm2.horizontalAdvance(occ_txt + "…") > 130):
                occ_txt = occ_txt[:-1]
            occ_txt += "…"
        occ_lbl.setText(occ_txt)
        occ_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(8)}px;
            color: {sub_color};
            background: transparent; border: none;""")
        col.addWidget(occ_lbl)
        try:
            age = person_service.age_of(person["id"])
        except Exception:
            age = None
        age_txt = f"🎂 {age} سنة" if age is not None else "🎂 -"
        age_lbl = QLabel(age_txt)
        age_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(8)}px;
            color: {sub_color};
            background: transparent; border: none;""")
        col.addWidget(age_lbl)
        layout.addLayout(col, 1)
        return card

    def _tree_row(self, persons, root_pid=None, max_per_row=5):
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(8)
        if not persons:
            return container
        for i in range(0, len(persons), max_per_row):
            chunk = persons[i:i + max_per_row]
            row_w = QWidget()
            row_w.setStyleSheet("background: transparent;")
            row = QHBoxLayout(row_w)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(10)
            row.setAlignment(Qt.AlignCenter)
            row.addStretch()
            for p in chunk:
                is_root = (root_pid is not None
                           and p["id"] == root_pid)
                row.addWidget(
                    self._relative_card(p, is_root=is_root))
            row.addStretch()
            vbox.addWidget(row_w)
        return container

    def _family_tree_section(self, pid, father, mother, siblings,
                             spouses, children, grandparents,
                             grandchildren):
        card = Card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        header = QLabel("🌳  شجرة العائلة")
        header.setStyleSheet(f"""
            background-color: {COLORS['warning']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(14)}px;
            font-weight: bold; padding: 12px 20px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;""")
        layout.addWidget(header)
        body = QWidget()
        body.setStyleSheet(f"background-color: {COLORS['card']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 20, 20, 20)
        bl.setSpacing(6)
        if grandparents:
            bl.addWidget(self._tree_label("👴👵  الأجداد"))
            bl.addWidget(self._tree_row(grandparents))
            bl.addWidget(self._tree_connector())
        parents_list = [p for p in (father, mother) if p]
        if parents_list:
            bl.addWidget(self._tree_label("👨👩  الوالدان"))
            bl.addWidget(self._tree_row(parents_list))
            bl.addWidget(self._tree_connector())
        bl.addWidget(self._tree_label("👤  الجيل الحالي"))
        current_gen = []
        for sib in siblings:
            current_gen.append(sib)
        root_person = person_service.get(pid)
        if root_person:
            current_gen.append(root_person)
        for sp in spouses:
            current_gen.append(sp)
        bl.addWidget(self._tree_row(current_gen, root_pid=pid))
        if children:
            bl.addWidget(self._tree_connector())
            bl.addWidget(self._tree_label("👶  الأبناء"))
            bl.addWidget(self._tree_row(children))
        if grandchildren:
            bl.addWidget(self._tree_connector())
            bl.addWidget(self._tree_label("🧒  الأحفاد"))
            bl.addWidget(self._tree_row(grandchildren))
        layout.addWidget(body)
        return card

    def _profile_stat_card(self, icon, label, value, color):
        card = Card()
        card.setFixedHeight(95)
        card.setMinimumWidth(150)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(12)
        ic = QLabel(icon)
        ic.setStyleSheet(
            f"font-size: {fs(28)}px; color: {color}; "
            f"background: transparent;")
        ic.setFixedWidth(40)
        layout.addWidget(ic)
        col = QVBoxLayout()
        col.setSpacing(2)
        v = QLabel(str(value))
        v.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(15)}px;
            font-weight: bold; color: {COLORS['text']};""")
        col.addWidget(v)
        l = QLabel(label)
        l.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
            color: {COLORS['text_muted']};""")
        col.addWidget(l)
        layout.addLayout(col, 1)
        return card

    def _profile_section_v2(self, title, rows, color):
        """
        يعرض البيانات في جدول منظم بخطوط بين الصفوف والأعمدة،
        مع نصوص ممركزة.
        """
        card = Card()
        card.setObjectName("ProfileSection")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ═══ رأس الجدول ═══
        h = QLabel(f"  {title}")
        h.setObjectName("ProfileSectionTitle")
        h.setAlignment(Qt.AlignCenter)
        h.setStyleSheet(f"""
            background-color: {COLORS['sidebar_green']};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px;
            font-weight: bold;
            padding: 10px 16px;
            border-top-left-radius: 10px;
            border-top-right-radius: 10px;
        """)
        layout.addWidget(h)

        # ═══ جسم الجدول ═══
        body = QWidget()
        body.setStyleSheet(
            "background: white; "
            "border-bottom-left-radius: 10px; "
            "border-bottom-right-radius: 10px;"
        )
        grid = QGridLayout(body)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(0)
        grid.setVerticalSpacing(0)

        cols = 4
        num_rows = (len(rows) + cols - 1) // cols

        # ─── خلايا البيانات ───
        for i, (label, value) in enumerate(rows):
            r, c = divmod(i, cols)

            field = QWidget()
            field.setStyleSheet(f"""
                QWidget {{
                    background-color: white;
                    border-bottom: 1px solid {COLORS['border']};
                    border-right: 1px solid {COLORS['border']};
                }}
                QWidget:hover {{ background-color: {COLORS['bg']}; }}
            """)
            fv = QVBoxLayout(field)
            fv.setContentsMargins(8, 10, 8, 10)
            fv.setSpacing(3)

            # تسمية الحقل (ممركزة)
            l = QLabel(str(label))
            l.setAlignment(Qt.AlignCenter)
            l.setWordWrap(True)
            l.setStyleSheet(f"""
                color: {COLORS['text_muted']};
                font-family: "{FONT_FAMILY}";
                font-size: {fs(10)}px;
                font-weight: bold;
                background: transparent;
                border: none;
            """)
            fv.addWidget(l)

            # قيمة الحقل (ممركزة)
            v = QLabel(str(value) if value else "-")
            v.setWordWrap(True)
            v.setAlignment(Qt.AlignCenter)
            v.setTextInteractionFlags(Qt.TextSelectableByMouse)
            v.setStyleSheet(f"""
                color: {COLORS['text']};
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px;
                font-weight: bold;
                background: transparent;
                border: none;
            """)
            fv.addWidget(v)

            grid.addWidget(field, r, c)

        # ─── ملء الفراغات في الصف الأخير (لمنع كسر الشكل) ───
        last_row_fill = (cols - (len(rows) % cols)) % cols
        if last_row_fill:
            last_row = num_rows - 1
            last_col_in_row = (len(rows) - 1) % cols
            for c in range(last_col_in_row + 1, cols):
                filler = QWidget()
                filler.setStyleSheet(f"""
                    QWidget {{
                        background-color: #F8FAFC;
                        border-bottom: 1px solid {COLORS['border']};
                        border-right: 1px solid {COLORS['border']};
                    }}
                """)
                grid.addWidget(filler, last_row, c)

        layout.addWidget(body)
        return card

    def _team_events_section(self, events):
        card = Card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        h = QLabel(f"⭐  مسؤول عن {len(events)} فعالية")
        h.setStyleSheet(f"""
            background-color: {COLORS['warning']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(14)}px;
            font-weight: bold; padding: 12px 20px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;""")
        layout.addWidget(h)
        body = QWidget()
        body.setStyleSheet(f"background-color: {COLORS['card']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 12, 20, 14)
        bl.setSpacing(6)
        for e in events:
            row = QHBoxLayout()
            t = QLabel(f"🎉  {e['title']}")
            t.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                color: {COLORS['text']};""")
            row.addWidget(t, 1)
            d = QLabel(e.get("event_date") or "-")
            d.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
                color: {COLORS['text_muted']};""")
            row.addWidget(d)
            bl.addLayout(row)
        layout.addWidget(body)
        return card

    def _invitations_section(self, invitations):
        card = Card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        h = QLabel(f"🎉  الفعاليات  ({len(invitations)})")
        h.setStyleSheet(f"""
            background-color: {COLORS['primary']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(14)}px;
            font-weight: bold; padding: 12px 20px;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;""")
        layout.addWidget(h)
        body = QWidget()
        body.setStyleSheet(f"background-color: {COLORS['card']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(16, 12, 16, 14)
        bl.setSpacing(6)
        for inv in invitations:
            if inv.get("attended"):
                icon, text, color = ("✅", "حضر", COLORS["success"])
            elif inv.get("responded"):
                icon, text, color = ("✋", "استجاب", COLORS["warning"])
            elif inv.get("invited"):
                icon, text, color = ("✉️", "دُعي", COLORS["primary"])
            else:
                icon, text, color = ("-", "لم يُدعَ",
                                     COLORS["text_muted"])
            row = QFrame()
            row.setStyleSheet(f"""
                QFrame {{ background-color: {COLORS['bg']};
                    border-radius: 8px; border: none; }}""")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(14, 10, 14, 10)
            rl.setSpacing(12)
            ic = QLabel(icon)
            ic.setStyleSheet(
                f"font-size: {fs(18)}px; background: transparent; "
                f"border: none;")
            rl.addWidget(ic)
            col = QVBoxLayout()
            col.setSpacing(2)
            t = QLabel(inv["event_title"])
            t.setStyleSheet(f"""
                font-family: "{FONT_FAMILY}"; font-size: {fs(13)}px;
                font-weight: bold; color: {COLORS['text']};
                background: transparent; border: none;""")
            col.addWidget(t)
            if inv.get("event_date"):
                m = QLabel(f"📅 {inv['event_date']}")
                m.setStyleSheet(f"""
                    font-family: "{FONT_FAMILY}";
                    font-size: {fs(10)}px;
                    color: {COLORS['text_muted']};
                    background: transparent; border: none;""")
                col.addWidget(m)
            rl.addLayout(col, 1)
            s = QLabel(f"{icon}  {text}")
            s.setStyleSheet(f"""
                background-color: {color}; color: white;
                border-radius: 10px; padding: 5px 14px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
                font-weight: bold; border: none;""")
            rl.addWidget(s)
            bl.addWidget(row)
        layout.addWidget(body)
        return card

    # ============================================================
    # إجراءات العائلات
    # ============================================================
    def _selected_family_id(self):
        try:
            item = self.family_tree.currentItem()
            if not item:
                QMessageBox.warning(self, "تنبيه",
                    "الرجاء اختيار عائلة أولًا")
                return None
            while item.parent() is not None:
                item = item.parent()
            data = item.data(0, Qt.UserRole)
            if not data or not isinstance(data, (list, tuple)):
                QMessageBox.warning(self, "تنبيه",
                    "الرجاء اختيار عائلة أولًا")
                return None
            kind = data[0]
            fid = data[1] if len(data) > 1 else None
            if kind != "family" or not fid:
                QMessageBox.warning(self, "تنبيه",
                    "الرجاء اختيار عائلة أولًا")
                return None
            return fid
        except Exception as e:
            print(f"[_selected_family_id] {e}")
            return None

    def _show_family_context_menu(self, pos):
        item = self.family_tree.itemAt(pos)
        if not item:
            return
        while item.parent() is not None:
            item = item.parent()
        data = item.data(0, Qt.UserRole)
        if not data or not isinstance(data, (list, tuple)):
            return
        kind = data[0]
        fid = data[1] if len(data) > 1 else None
        if kind != "family" or not fid:
            return
        self.family_tree.setCurrentItem(item)
        fam = family_service.get(fid)
        if not fam:
            return
        menu = QMenu(self)
        menu.setLayoutDirection(Qt.RightToLeft)
        menu.setStyleSheet(f"""
            QMenu {{ background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 10px; padding: 6px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px; color: {COLORS['text']}; }}
            QMenu::item {{ padding: 10px 24px; border-radius: 6px;
                min-width: 240px; }}
            QMenu::item:selected {{
                background-color: {COLORS['primary_light']};
                color: {COLORS['primary_pressed']}; }}
            QMenu::separator {{ height: 1px;
                background: {COLORS['border']}; margin: 6px 12px; }}""")
        title = menu.addAction(f"🏠  {fam['name']}")
        title.setEnabled(False)
        try:
            nums = family_service.get_registration_numbers(fid)
        except Exception:
            nums = []
        if nums:
            txt = "📋  أرقام السجل: " + "، ".join(nums[:5])
            if len(nums) > 5:
                txt += f"  (+{len(nums) - 5})"
            reg_lbl = menu.addAction(txt)
            reg_lbl.setEnabled(False)
        menu.addSeparator()
        act_expand = menu.addAction("⬇️  توسيع")
        act_collapse = menu.addAction("⬆️  طيّ")
        menu.addSeparator()
        act_view = menu.addAction("👁️  عرض الأعضاء")
        act_edit = menu.addAction("✏️  تعديل بيانات العائلة")
        act_related = menu.addAction("🔗  العائلات المرتبطة")
        chosen = menu.exec_(
            self.family_tree.viewport().mapToGlobal(pos))
        if chosen == act_expand:
            item.setExpanded(True)
        elif chosen == act_collapse:
            item.setExpanded(False)
        elif chosen == act_view:
            self.view_family_members()
        elif chosen == act_edit:
            self.edit_family()
        elif chosen == act_related:
            self.view_related_families()

    def add_family(self):
        try:
            dlg = FamilyForm(self)
            if dlg.exec_() == QDialog.Accepted:
                self.refresh_families()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح نموذج الإضافة:\n{e}")

    def edit_family(self):
        fid = self._selected_family_id()
        if not fid:
            return
        try:
            dlg = FamilyForm(self, family_id=fid)
            if dlg.exec_() == QDialog.Accepted:
                self.refresh_families()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر فتح نموذج التعديل:\n{e}")

    def delete_family(self):
        fid = self._selected_family_id()
        if not fid:
            return
        try:
            fam = family_service.get(fid)
            if not fam:
                return
            reply = QMessageBox.question(self, "تأكيد الحذف",
                f"هل تريد حذف عائلة: {fam['name']}؟\n"
                "لن يُحذف الأشخاص.",
                QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self._show_loading("جارٍ الحذف...")
                try:
                    family_service.delete(fid)
                finally:
                    self._hide_loading()
                self.refresh_families()
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._hide_loading()
            QMessageBox.critical(self, "خطأ",
                f"تعذّر الحذف:\n{e}")

    def view_family_members(self):
        fid = self._selected_family_id()
        if not fid:
            return
        try:
            fam = family_service.get(fid)
            members = family_service.get_members(fid)
            reg_nums = family_service.get_registration_numbers(fid)
        except Exception as e:
            QMessageBox.warning(self, "تنبيه",
                f"تعذّر قراءة الأعضاء:\n{e}")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(f"أعضاء: {fam['name']}")
        dlg.resize(880, 580)
        dlg.setLayoutDirection(Qt.RightToLeft)
        dlg.setStyleSheet(f"background-color: {COLORS['bg']};")
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(15, 15, 15, 15)
        header_txt = f"👥  أعضاء {fam['name']}   ({len(members)})"
        if reg_nums:
            header_txt += f"\n📋 أرقام السجل: {'، '.join(reg_nums)}"
        header = QLabel(header_txt)
        header.setStyleSheet(f"""
            background-color: {COLORS['sidebar']}; color: white;
            font-family: "{FONT_FAMILY}"; font-size: {fs(14)}px;
            font-weight: bold; padding: 14px; border-radius: 10px;""")
        header.setAlignment(Qt.AlignCenter)
        header.setWordWrap(True)
        layout.addWidget(header)
        table = QTableWidget()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(
            ["الاسم", "رقم السجل", "الهاتف", "المنطقة"])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)
        table.setStyleSheet(table_qss() + scrollbar_qss())
        th = table.horizontalHeader()
        th.setSectionResizeMode(0, QHeaderView.Interactive)
        th.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        th.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        th.setSectionResizeMode(3, QHeaderView.Stretch)
        for m in members:
            r = table.rowCount()
            table.insertRow(r)
            try:
                if person_service.is_team_member(m["id"]):
                    name_disp = f"⭐ {m['full_name']}"
                else:
                    name_disp = m["full_name"]
            except Exception:
                name_disp = m["full_name"]
            values = [name_disp,
                m.get("registration_number") or "-",
                m.get("phone") or "-",
                m.get("region") or "-"]
            for c, val in enumerate(values):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(
                    Qt.AlignRight | Qt.AlignVCenter if c == 0
                    else Qt.AlignCenter)
                table.setItem(r, c, item)
        layout.addWidget(table, 1)
        dlg.exec_()

    def view_related_families(self):
        fid = self._selected_family_id()
        if not fid:
            return
        try:
            fam = family_service.get(fid)
            related = family_service.get_related_families(fid)
        except Exception as e:
            QMessageBox.warning(self, "تنبيه",
                f"تعذّر القراءة:\n{e}")
            return
        if not related:
            QMessageBox.information(self, "لا توجد",
                f"لا توجد عائلات مرتبطة بـ {fam['name']}")
            return
        lines = [f"العائلات المرتبطة بـ {fam['name']}:", ""]
        for r in related:
            line = f"• {r['family']['name']}"
            try:
                nums = family_service.get_registration_numbers(
                    r["family"]["id"])
            except Exception:
                nums = []
            if nums:
                line += f"   (📋 {'، '.join(nums[:3])})"
                if len(nums) > 3:
                    line += f"  (+{len(nums) - 3})"
            lines.append(line)
            for link in r["linked_via"]:
                lines.append(
                    f"    عبر زواج {link['member']} من "
                    f"{link['spouse']}")
        QMessageBox.information(self, "العائلات المرتبطة",
                                "\n".join(lines))

    def open_tree_view(self):
        try:
            pid = (self._selected_person_id()
                   if self._current_page == "persons" else None)
            if pid is None:
                text, ok = QInputDialog.getText(
                    self, "شجرة العائلة", "أدخل ID الشخص:")
                if not ok or not text.strip():
                    return
                try:
                    pid = int(text.strip())
                except ValueError:
                    QMessageBox.critical(self, "خطأ",
                        "المعرف يجب أن يكون رقمًا")
                    return
            if not person_service.get(pid):
                QMessageBox.critical(self, "خطأ",
                    "لا يوجد شخص بهذا المعرف")
                return
            self._open_tree_for(pid)
        except Exception:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ",
                "تعذّر عرض الشجرة.")


# ============================================================
# نقطة الدخول
# ============================================================


if __name__ == "__main__":
    QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    try:
        QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QCoreApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    except Exception:
        pass
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")
    w = MainWindow(
        username="admin", role="admin", full_name="المدير العام")
    w.show()
    sys.exit(app.exec_())
