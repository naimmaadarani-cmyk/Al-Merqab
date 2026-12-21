# -*- coding: utf-8 -*-
from ui.daccord_theme import map_color
"""
============================================================
  link_window.py  (نسخة محسّنة — ماتريكس مزدوج + رفع يدوي)
  ----------------------------------------------------------
  الميزات:
      ⚡ زر «معالجة الكل (100%)» — دفعة واحدة بضغطة زر
      🎨 ProgressMatrix   : حالة الدفعة أثناء الفحص
      🎯 ConfirmationMatrix: حالة التأكيد في الجدول
      ⏳ شريط تقدم حي
      🔍 زر إعادة فحص الفاشلين
      👨‍👩‍👧‍👦 زر ربط الأخوة والأمهات
      ☁️ زر رفع النتائج إلى السحابة
      📊 مؤشر حالة الرفع + عدّاد التغييرات المعلّقة
      ⚠️ تنبيه في closeEvent عند وجود تغييرات غير مرفوعة

  🆕 تنظيم شريط الأدوات على صفّين لتجنّب الازدحام:
      • الصف 1: أزرار المعالجة الرئيسية (4) + إحصائيات
      • الصف 2: أزرار متقدمة (2) + مؤشر الرفع + زر الرفع
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QMessageBox, QDialog, QComboBox, QFrame,
    QProgressBar, QCheckBox, QApplication
)

from services.link_service import (
    link_service, MIN_AGE_DIFF, DEFAULT_BATCH_PERCENT
)
from services.person_service import person_service
from services import upload_control

# ⭐ استيراد آمن لدوال التحكم بالمزامنة
try:
    from database.db_manager import (
        is_deferred as _is_deferred,
        commit_sync as _commit_sync,
    )
    HAS_SYNC_CONTROL = True
except ImportError:
    HAS_SYNC_CONTROL = False
    def _is_deferred(): return False
    def _commit_sync(): return {
        "ok": False,
        "error": "دوال المزامنة غير متوفرة في db_manager.py",
        "duration": 0,
    }


# ============================================================
#  الثيم
# ============================================================
# استيراد الألوان من الملف المركزي
try:
    from ui.main_window_utils import COLORS
except ImportError:
    from main_window_utils import COLORS


FONT_FAMILY = "Segoe UI"
FONT_SCALE = 1.5
def fs(s): return round(s * FONT_SCALE)


def button_qss(bg, hover, pressed, padding="10px 18px", radius=8):
    return f"""
        QPushButton {{
            background-color: {bg}; color: white; border: none;
            border-radius: {radius}px; padding: {padding};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {pressed}; }}
        QPushButton:disabled {{
            background-color: #CBD5E1; color: #94A3B8;
        }}
    """


def table_qss():
    return f"""
        QTableWidget {{
            background: {COLORS['card']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            gridline-color: {COLORS['border']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            selection-background-color: {COLORS['primary']};
            selection-color: white;
        }}
        QHeaderView::section {{
            background: {COLORS['primary']};
            color: white; padding: 10px 6px; border: none;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        }}
        QTableWidget::item {{ padding: 6px; }}
    """


# ============================================================
#  🎨 Matrix 1 — حالة الفحص الحيّ
# ============================================================
class ProgressMatrix(QWidget):

    STATE_COLORS = {
        "unprocessed": "#E2E8F0",
        "processing":  "#3B82F6",
        "linked":      "#10B981",
        "pending":     "#F59E0B",
        "skipped":     "#94A3B8",
        "error":       "#EF4444",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._total = 0
        self._states = []
        self._cell = 10
        self._gap = 2
        self._cols = 40
        self._current_idx = -1
        self.setMinimumHeight(60)
        self.setStyleSheet("background: white;")

    def setup(self, total: int):
        self._total = total
        self._states = ["unprocessed"] * total
        self._current_idx = -1
        self._adjust_size()
        self.update()

    def clear(self):
        self._total = 0
        self._states = []
        self._current_idx = -1
        self._adjust_size()
        self.update()

    def set_state(self, index: int, state: str):
        if 0 <= index < self._total:
            self._states[index] = state
            if state != "processing":
                for i in range(self._total):
                    if self._states[i] == "processing":
                        self._states[i] = "unprocessed"
            self._current_idx = index if state == "processing" else -1
            self.update()

    def _adjust_size(self):
        if self._total == 0:
            self.setMinimumHeight(60)
            self.setMaximumHeight(60)
            return
        cols = min(self._cols, self._total)
        rows = (self._total + cols - 1) // cols
        h = rows * (self._cell + self._gap) + 10
        self.setMinimumHeight(max(60, h))
        self.setMaximumHeight(max(60, h))

    def paintEvent(self, event):
        if self._total == 0:
            painter = QPainter(self)
            painter.setPen(QColor(map_color(COLORS["text_light"])))
            painter.setFont(self.font())
            painter.drawText(self.rect(), Qt.AlignCenter,
                             "— لم تبدأ المعالجة بعد —")
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)

        cols = min(self._cols, self._total)

        for i, state in enumerate(self._states):
            row = i // cols
            col = i % cols
            x = col * (self._cell + self._gap) + 5
            y = row * (self._cell + self._gap) + 5

            color = QColor(self.STATE_COLORS.get(state, "#E2E8F0"))
            painter.fillRect(x, y, self._cell, self._cell, color)

        if self._current_idx >= 0 and self._current_idx < self._total:
            i = self._current_idx
            row = i // cols
            col = i % cols
            x = col * (self._cell + self._gap) + 5
            y = row * (self._cell + self._gap) + 5
            painter.setPen(QPen(QColor("#1D4ED8"), 2))
            painter.drawRect(x, y, self._cell, self._cell)


# ============================================================
#  🎯 Matrix 2 — حالة التأكيد (لكل صف في الجدول)
# ============================================================
class ConfirmationMatrix(QWidget):

    STATE_COLORS = {
        "pending":     "#F59E0B",
        "linked":      "#10B981",
        "skipped":     "#94A3B8",
        "error":       "#EF4444",
        "unprocessed": "#E2E8F0",
    }

    STATE_AR = {
        "pending":     "بانتظار التأكيد",
        "linked":      "تم الربط",
        "skipped":     "تم التجاوز",
        "error":       "خطأ",
        "unprocessed": "غير محدد",
    }

    MAX_HEIGHT = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self._total = 0
        self._states = []
        self._cell = 12
        self._gap = 2
        self._cols = 30
        self._hover_idx = -1
        self.setMouseTracking(True)
        self.setStyleSheet("background: white;")
        self._adjust_size()

    def setup(self, total: int):
        self._total = total
        self._states = ["unprocessed"] * total
        self._hover_idx = -1
        self._adjust_size()
        self.update()

    def clear(self):
        self._total = 0
        self._states = []
        self._hover_idx = -1
        self._adjust_size()
        self.update()

    def set_state(self, index: int, state: str):
        if 0 <= index < self._total:
            if self._states[index] != state:
                self._states[index] = state
                self.update()

    def get_state(self, index: int) -> str:
        if 0 <= index < self._total:
            return self._states[index]
        return ""

    def _adjust_size(self):
        n = self._total
        if n == 0:
            self._cell, self._gap, self._cols = 12, 2, 30
            self.setMinimumHeight(50)
            self.setMaximumHeight(50)
            return

        candidates = [
            (30, 20, 4),
            (30, 14, 3),
            (40, 10, 2),
            (50, 8,  2),
            (60, 6,  1),
            (80, 5,  1),
        ]
        chosen = candidates[-1]
        for cols, cell, gap in candidates:
            rows = (n + cols - 1) // cols
            h = rows * (cell + gap) + 12
            if h <= self.MAX_HEIGHT:
                chosen = (cols, cell, gap)
                break
        cols, cell, gap = chosen

        self._cols = cols
        self._cell = cell
        self._gap = gap

        rows = (n + cols - 1) // cols
        h = min(self.MAX_HEIGHT, rows * (cell + gap) + 12)
        h = max(50, h)
        self.setMinimumHeight(h)
        self.setMaximumHeight(h)

    def _index_at(self, pos):
        if self._total == 0:
            return -1
        cols = min(self._cols, self._total)
        if cols <= 0:
            return -1

        x, y = pos.x(), pos.y()
        col = (x - 6) // (self._cell + self._gap)
        row = (y - 6) // (self._cell + self._gap)

        if col < 0 or col >= cols or row < 0:
            return -1
        idx = row * cols + col
        if idx < 0 or idx >= self._total:
            return -1

        cx = col * (self._cell + self._gap) + 6
        cy = row * (self._cell + self._gap) + 6
        if not (cx <= x <= cx + self._cell):
            return -1
        if not (cy <= y <= cy + self._cell):
            return -1
        return idx

    def mouseMoveEvent(self, event):
        idx = self._index_at(event.pos())
        if idx != self._hover_idx:
            self._hover_idx = idx
            if 0 <= idx < self._total:
                st = self._states[idx]
                self.setToolTip(
                    f"#{idx + 1}  —  {self.STATE_AR.get(st, st)}"
                )
            else:
                self.setToolTip("")
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hover_idx = -1
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)

        if self._total == 0:
            painter.setPen(QColor(map_color(COLORS["text_light"])))
            painter.setFont(self.font())
            painter.drawText(
                self.rect(), Qt.AlignCenter,
                "— لا توجد دفعة للتأكيد —"
            )
            return

        cols = min(self._cols, self._total)

        for i, state in enumerate(self._states):
            row = i // cols
            col = i % cols
            x = col * (self._cell + self._gap) + 6
            y = row * (self._cell + self._gap) + 6

            color = QColor(self.STATE_COLORS.get(state, "#E2E8F0"))
            painter.fillRect(x, y, self._cell, self._cell, color)

            if i == self._hover_idx:
                painter.setPen(QPen(QColor("#1D4ED8"), 2))
                painter.drawRect(x, y, self._cell, self._cell)


# ============================================================
#  نافذة تعديل الربط يدويًا
# ============================================================
class EditLinkDialog(QDialog):
    def __init__(self, parent=None, result: dict = None):
        super().__init__(parent)
        self.result = result
        self.person = result["person"]

        self.setWindowTitle(
            f"تعديل الربط — {self.person.get('full_name', '')}"
        )
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background: {COLORS['bg']};")
        self.setMinimumSize(600, 560)
        self.resize(650, 600)

        self._build_ui()
        self._load_candidates()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QLabel(
            f"✏️  تعديل الربط — {self.person.get('full_name', '')}"
        )
        header.setStyleSheet(f"""
            background-color: {COLORS['sidebar']};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(15)}px; font-weight: bold;
            padding: 16px 24px;
        """)
        root.addWidget(header)

        body = QFrame()
        body.setStyleSheet(f"background: {COLORS['bg']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(25, 20, 25, 20)
        bl.setSpacing(14)

        info = QLabel(
            f"📌 اسم الأب: <b>{self.person.get('father_name') or '—'}</b>"
            f"&nbsp;&nbsp;•&nbsp;&nbsp;"
            f"اسم الأم: <b>{self.person.get('mother_name') or '—'}</b>"
        )
        info.setWordWrap(True)
        info.setStyleSheet(f"""
            background: {COLORS['primary_light']};
            color: {COLORS['primary_pressed']};
            border-radius: 8px; padding: 10px 14px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
        """)
        bl.addWidget(info)

        lbl1 = QLabel("👨  الأب:")
        lbl1.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: {fs(12)}px; font-weight: bold;")
        bl.addWidget(lbl1)

        self.father_combo = QComboBox()
        self.father_combo.setStyleSheet(f"""
            QComboBox {{
                background: white; border: 1px solid {COLORS['border']};
                border-radius: 8px; padding: 10px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px;
                min-height: 30px;
            }}
        """)
        bl.addWidget(self.father_combo)

        lbl2 = QLabel("👩  الأم:")
        lbl2.setStyleSheet(f"font-family: '{FONT_FAMILY}'; font-size: {fs(12)}px; font-weight: bold;")
        bl.addWidget(lbl2)

        self.mother_combo = QComboBox()
        self.mother_combo.setStyleSheet(self.father_combo.styleSheet())
        bl.addWidget(self.mother_combo)

        self.detail_lbl = QLabel("")
        self.detail_lbl.setWordWrap(True)
        self.detail_lbl.setStyleSheet(f"""
            background: {COLORS['warning_light']};
            color: {COLORS['warning_pressed']};
            border-radius: 8px; padding: 10px 14px;
            font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
        """)
        bl.addWidget(self.detail_lbl)

        self.father_combo.currentIndexChanged.connect(self._update_detail)
        self.mother_combo.currentIndexChanged.connect(self._update_detail)

        bl.addStretch()
        root.addWidget(body, 1)

        footer = QFrame()
        footer.setStyleSheet(f"QFrame {{ background: white; border-top: 1px solid {COLORS['border']}; }}")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 12, 20, 12)
        fl.addStretch()

        cancel = QPushButton("إلغاء")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(42)
        cancel.setStyleSheet(button_qss("#94A3B8", "#CBD5E1", "#64748B", padding="10px 26px"))
        cancel.clicked.connect(self.reject)
        fl.addWidget(cancel)

        save = QPushButton("💾 حفظ التعديل")
        save.setCursor(Qt.PointingHandCursor)
        save.setMinimumHeight(42)
        save.setStyleSheet(button_qss(COLORS["success"], COLORS["success_hover"],
                                      COLORS["success_pressed"], padding="10px 28px"))
        save.clicked.connect(self.accept)
        fl.addWidget(save)

        root.addWidget(footer)

    def _load_candidates(self):
        self.father_combo.addItem("— بدون أب —", None)
        for c in self.result.get("father_candidates", []):
            p = c["person"]
            label = f"{p.get('full_name') or '—'}"
            if c.get("age_diff") is not None:
                label += f"   (فارق: {c['age_diff']} سنة)"
            label += f"   •  ثقة: {c['score']}%"
            self.father_combo.addItem(label, p["id"])

        if self.result.get("father_candidate"):
            fid = self.result["father_candidate"]["person"]["id"]
            idx = self.father_combo.findData(fid)
            if idx >= 0:
                self.father_combo.setCurrentIndex(idx)

        self.mother_combo.addItem("— بدون أم —", None)
        for c in self.result.get("mother_candidates", []):
            p = c["person"]
            label = f"{p.get('full_name') or '—'}"
            if c.get("age_diff") is not None:
                label += f"   (فارق: {c['age_diff']} سنة)"
            if c.get("from_spouse"):
                label += "   [زوجة الأب]"
            label += f"   •  ثقة: {c['score']}%"
            self.mother_combo.addItem(label, p["id"])

        if self.result.get("mother_candidate"):
            mid = self.result["mother_candidate"]["person"]["id"]
            idx = self.mother_combo.findData(mid)
            if idx >= 0:
                self.mother_combo.setCurrentIndex(idx)

        self._update_detail()

    def _update_detail(self):
        parts = []
        fid = self.father_combo.currentData()
        if fid:
            for c in self.result.get("father_candidates", []):
                if c["person"]["id"] == fid:
                    parts.append("👨 " + "، ".join(c["reasons"]))
                    break
        mid = self.mother_combo.currentData()
        if mid:
            for c in self.result.get("mother_candidates", []):
                if c["person"]["id"] == mid:
                    parts.append("👩 " + "، ".join(c["reasons"]))
                    break
        self.detail_lbl.setText("  •  ".join(parts) if parts
                                else "لم يتم اختيار أي مرشح.")

    def get_selection(self):
        return self.father_combo.currentData(), self.mother_combo.currentData()


# ============================================================
#  صفحة الربط
# ============================================================
class LinkWindow(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background: {COLORS['bg']};")

        self._current_batch = []
        self._last_batch_size = -1
        self._pending_ops_count = 0     # ⭐ عدّاد التغييرات المعلّقة
        self._build_ui()
        self._update_progress()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # ═══════════════════════════════════════════════════════
        #  الصف الأول: أزرار المعالجة الرئيسية + الإحصائيات
        # ═══════════════════════════════════════════════════════
        toolbar_row1 = QHBoxLayout()
        toolbar_row1.setSpacing(8)

        self.start_btn = QPushButton("🚀  معالجة الكل (100%)")
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setMinimumHeight(44)
        self.start_btn.setStyleSheet(button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="12px 24px"
        ))
        self.start_btn.clicked.connect(self._start_scan)
        toolbar_row1.addWidget(self.start_btn)

        self.stop_btn = QPushButton("⏹ إيقاف بعد الصف الحالي")
        self.stop_btn.setCursor(Qt.PointingHandCursor)
        self.stop_btn.setMinimumHeight(44)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setToolTip(
            "يُكمل الشخص الحالي ثم يتوقف قبل الصف التالي.")
        self.stop_btn.setStyleSheet(button_qss(
            COLORS["danger"], COLORS["danger_hover"],
            COLORS["danger_pressed"], padding="12px 20px"
        ))
        self.stop_btn.clicked.connect(self._request_stop)
        toolbar_row1.addWidget(self.stop_btn)

        confirm_all_btn = QPushButton("✅  تأكيد كل ما في الجدول")
        confirm_all_btn.setCursor(Qt.PointingHandCursor)
        confirm_all_btn.setMinimumHeight(44)
        confirm_all_btn.setStyleSheet(button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="12px 24px"
        ))
        confirm_all_btn.clicked.connect(self._confirm_all)
        toolbar_row1.addWidget(confirm_all_btn)

        skip_all_btn = QPushButton("⏭️  تجاوز الكل")
        skip_all_btn.setCursor(Qt.PointingHandCursor)
        skip_all_btn.setMinimumHeight(44)
        skip_all_btn.setStyleSheet(button_qss(
            COLORS["slate_400"], COLORS["slate_500"],
            COLORS["slate_700"], padding="12px 24px"
        ))
        skip_all_btn.clicked.connect(self._skip_all)
        toolbar_row1.addWidget(skip_all_btn)

        recheck_btn = QPushButton("🔍  إعادة فحص الفاشلين")
        recheck_btn.setCursor(Qt.PointingHandCursor)
        recheck_btn.setMinimumHeight(44)
        recheck_btn.setStyleSheet(button_qss(
            COLORS["warning"], COLORS["warning_hover"],
            COLORS["warning_pressed"], padding="12px 24px"
        ))
        recheck_btn.setToolTip(
            "أعِد فحص كل من فشل سابقًا (بعد إضافة أشخاص جدد)"
        )
        recheck_btn.clicked.connect(self._recheck_skipped)
        toolbar_row1.addWidget(recheck_btn)

        toolbar_row1.addStretch()

        self.stats_lbl = QLabel("")
        self.stats_lbl.setStyleSheet(f"""
            background-color: {COLORS['primary_light']};
            color: {COLORS['primary_pressed']};
            border-radius: 8px; padding: 8px 18px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        """)
        toolbar_row1.addWidget(self.stats_lbl)

        layout.addLayout(toolbar_row1)

        # ═══════════════════════════════════════════════════════
        #  الصف الثاني: أزرار متقدمة + مؤشر الرفع + زر الرفع
        # ═══════════════════════════════════════════════════════
        toolbar_row2 = QHBoxLayout()
        toolbar_row2.setSpacing(8)

        relatives_btn = QPushButton("👨‍👩‍👧‍👦  ربط الأخوة والأمهات")
        relatives_btn.setCursor(Qt.PointingHandCursor)
        relatives_btn.setMinimumHeight(44)
        relatives_btn.setStyleSheet(button_qss(
            COLORS["purple"], COLORS["purple_hover"],
            COLORS["purple_pressed"], padding="12px 24px"
        ))
        relatives_btn.setToolTip(
            "① يجمع الأخوة حسب الأب المشترك\n"
            "② ينشر اسم الأم بينهم (إن كان واحدًا فقط)\n"
            "③ لا ينشر إذا تعددت أسماء الأمهات (تعدد زوجات)\n"
            "④ يحصي الأجداد والأحفاد"
        )
        relatives_btn.clicked.connect(self._auto_link_relatives)
        toolbar_row2.addWidget(relatives_btn)

        reset_btn = QPushButton("🔄  إعادة تعيين التقدم")
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.setMinimumHeight(44)
        reset_btn.setStyleSheet(button_qss(
            COLORS["danger"], COLORS["danger_hover"],
            COLORS["danger_pressed"], padding="12px 24px"
        ))
        reset_btn.clicked.connect(self._reset_progress)
        toolbar_row2.addWidget(reset_btn)

        toolbar_row2.addStretch()

        # ⭐ مؤشر حالة الرفع
        self.upload_status_lbl = QLabel("")
        self.upload_status_lbl.setStyleSheet(f"""
            background-color: {COLORS['purple']}22;
            color: {COLORS['purple_pressed']};
            border-radius: 8px; padding: 6px 14px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
        """)
        toolbar_row2.addWidget(self.upload_status_lbl)

        # ⭐ زر الرفع إلى السحابة
        self.upload_btn = QPushButton("☁️  رفع النتائج إلى السحابة")
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.setMinimumHeight(44)
        self.upload_btn.setStyleSheet(button_qss(
            COLORS["purple"], COLORS["purple_hover"],
            COLORS["purple_pressed"], padding="12px 24px"
        ))
        self.upload_btn.setToolTip(
            "ارفع كل التغييرات المعلّقة إلى Turso دفعة واحدة.\n"
            "لا تعمل هذه العملية إلا بعد انتهاء المعالجة."
        )
        self.upload_btn.clicked.connect(self._upload_to_cloud)
        self.upload_btn.setEnabled(False)   # معطّل في البداية
        toolbar_row2.addWidget(self.upload_btn)

        layout.addLayout(toolbar_row2)

        # ─── بطاقة شريط التقدم + Matrix 1 ───
        prog_card = QFrame()
        prog_card.setStyleSheet(f"""
            QFrame {{
                background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 10px;
            }}
        """)
        pl = QVBoxLayout(prog_card)
        pl.setContentsMargins(18, 12, 18, 12)
        pl.setSpacing(8)

        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setMinimumHeight(26)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background: {COLORS['bg']};
                border-radius: 6px;
                text-align: center;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px; font-weight: bold;
                color: {COLORS['text']};
            }}
            QProgressBar::chunk {{
                background-color: {COLORS['success']};
                border-radius: 6px;
            }}
        """)
        pl.addWidget(self.progress_bar)

        matrix_header = QHBoxLayout()
        matrix_lbl = QLabel("🎨  خريطة حالة الدفعة الحالية (الفحص)")
        matrix_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
            color: {COLORS['text']};
        """)
        matrix_header.addWidget(matrix_lbl)
        matrix_header.addStretch()

        legend = QLabel(
            "⬜ لم يُعالَج   🔵 الحالي   🟢 تم الربط   "
            "🟡 بانتظار   ⚫ متجاوَز   🔴 خطأ"
        )
        legend.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(9)}px;
            color: {COLORS['text_muted']};
        """)
        matrix_header.addWidget(legend)
        pl.addLayout(matrix_header)

        self.matrix = ProgressMatrix()
        pl.addWidget(self.matrix)

        layout.addWidget(prog_card)

        # ─── تلميح ───
        tip = QLabel(
            "⚡  بضغطة زر واحدة: تُعالَج كل الأسماء المتبقية (100%) "
            "في دفعة واحدة. "
            "الأسماء ذات الثقة 100% تُربط تلقائيًا. "
            "الباقي يظهر في الجدول للتأكيد. "
            "⚠️  المعالجة محلية 100% — اضغط «☁️ رفع» لاحقًا للمزامنة."
        )
        tip.setWordWrap(True)
        tip.setStyleSheet(f"""
            background: {COLORS['warning_light']};
            color: {COLORS['warning_pressed']};
            border-radius: 8px; padding: 10px 14px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        layout.addWidget(tip)

        # ─── بطاقة Matrix 2 (التأكيد) ───
        confirm_card = QFrame()
        confirm_card.setStyleSheet(f"""
            QFrame {{
                background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 10px;
            }}
        """)
        ccl = QVBoxLayout(confirm_card)
        ccl.setContentsMargins(18, 12, 18, 12)
        ccl.setSpacing(8)

        confirm_header = QHBoxLayout()
        confirm_title = QLabel("🎯  خريطة حالة التأكيد في الجدول")
        confirm_title.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
            color: {COLORS['text']};
        """)
        confirm_header.addWidget(confirm_title)
        confirm_header.addStretch()

        confirm_legend = QLabel(
            "🟡 بانتظار   🟢 تم الربط   ⚫ متجاوَز   🔴 خطأ"
        )
        confirm_legend.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(9)}px;
            color: {COLORS['text_muted']};
        """)
        confirm_header.addWidget(confirm_legend)
        ccl.addLayout(confirm_header)

        self.confirm_matrix = ConfirmationMatrix()
        ccl.addWidget(self.confirm_matrix)

        layout.addWidget(confirm_card)

        # ─── الجدول ───
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(3, 3, 3, 3)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "#", "اسم الشخص", "الأب المقترح", "الأم المقترحة",
            "الثقة", "الحالة", "الإجراءات"
        ])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet(table_qss())
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Interactive)
        h.setSectionResizeMode(2, QHeaderView.Interactive)
        h.setSectionResizeMode(3, QHeaderView.Interactive)
        h.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.setColumnWidth(1, 200)
        self.table.setColumnWidth(2, 220)
        self.table.setColumnWidth(3, 220)
        cl.addWidget(self.table)

        layout.addWidget(card, 1)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet(f"""
            color: {COLORS['text_muted']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; padding: 4px 0;
        """)
        layout.addWidget(self.status_lbl)

    # --------------------------------------------------------
    #  ⭐⭐ مؤشر زر الرفع — يقرأ حالة التأجيل الحيّة
    # --------------------------------------------------------
    def _update_upload_ui(self):
        """يُحدّث زر الرفع ومؤشره بناءً على حالة التأجيل/التغييرات."""
        if not hasattr(self, "upload_btn"):
            return

        deferred = _is_deferred()
        has_pending = (self._pending_ops_count > 0)

        if not deferred and not has_pending:
            self.upload_btn.setEnabled(False)
            self.upload_status_lbl.setText("")
            return

        self.upload_btn.setEnabled(True)
        if has_pending:
            self.upload_status_lbl.setText(
                f"⏳ {self._pending_ops_count} تغيير معلّق — "
                f"اضغط «☁️ رفع» للمزامنة"
            )
        else:
            self.upload_status_lbl.setText(
                "⏳ تغييرات معلّقة — اضغط «☁️ رفع» للمزامنة"
            )

    # --------------------------------------------------------
    def _update_progress(self):
        try:
            st = link_service.progress_stats()
        except Exception:
            st = {"total": 0, "done": 0, "remaining": 0,
                  "linked": 0, "skipped": 0}

        total = st["total"]
        done = st["done"]
        pct = int((done / total) * 100) if total else 0

        self.progress_bar.setMaximum(max(1, total))
        self.progress_bar.setValue(done)
        self.progress_bar.setFormat(f"{done} / {total}   ({pct}%)")

        self.stats_lbl.setText(
            f"✅ رُبط: {st['linked']}   •   "
            f"⏭️ بالانتظار: {st['skipped']}   •   "
            f"⏳ متبقٍ: {st['remaining']}"
        )

        try:
            pending = link_service.get_pending_count()
            if hasattr(self, "start_btn"):
                if pending > 0:
                    self.start_btn.setToolTip(
                        f"المتبقي: {pending}\n"
                        f"سيُعالَجون جميعًا (100%) في هذه الضغطة"
                    )
                else:
                    self.start_btn.setToolTip("لا يوجد أشخاص للمعالجة")
        except Exception:
            pass

        # ⭐ مزامنة زر الرفع مع الحالة الفعلية
        self._update_upload_ui()

    # --------------------------------------------------------
    def _busy_show(self, text):
        window = self.window()
        if hasattr(window, "_show_loading"):
            window._show_loading(text)

    def _busy_hide(self):
        window = self.window()
        if hasattr(window, "_hide_loading"):
            window._hide_loading()

    def _request_stop(self):
        upload_control.request_stop()
        self.stop_btn.setEnabled(False)
        self.stop_btn.setText("⏳ سيُوقف بعد الصف الحالي")

    def _start_scan(self):
        upload_control.clear_stop()
        self.stop_btn.setEnabled(True)
        self.stop_btn.setText("⏹ إيقاف بعد الصف الحالي")
        self.start_btn.setEnabled(False)
        self.start_btn.setText("⏳  جاري الفحص...")
        QApplication.processEvents()

        self.matrix.clear()
        self.confirm_matrix.clear()
        self.table.clearContents()
        self.table.setRowCount(0)
        self._current_batch = []
        self._last_batch_size = -1

        expected = link_service.compute_batch_size(
            percent=DEFAULT_BATCH_PERCENT
        )
        if expected == 0:
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            upload_control.clear_stop()
            self.start_btn.setText("🚀  معالجة الكل (100%)")
            QMessageBox.information(
                self, "انتهى",
                "لا يوجد أشخاص مؤهلون للمعالجة."
            )
            return
        self.matrix.setup(expected)

        def on_progress(index, state, stats):
            self.matrix.set_state(index, state)
            self.progress_bar.setMaximum(max(1, expected))
            self.progress_bar.setValue(index + 1)
            self.progress_bar.setFormat(
                f"{index + 1} / {expected}   "
                f"(✅ {stats['auto_linked']}  "
                f"🟡 {stats['pending']}  "
                f"⚫ {stats['skipped']})"
            )
            self.status_lbl.setText(
                f"⚡ معالجة #{index + 1} / {expected}   •   "
                f"✅ ربط تلقائي: {stats['auto_linked']}   •   "
                f"🟡 بانتظار: {stats['pending']}   •   "
                f"⚫ بالانتظار: {stats['skipped']}"
            )
            QApplication.processEvents()

        self._busy_show("🧲 جارٍ الربط التلقائي للأشخاص...")
        try:
            report = link_service.process_batch(
                percent=DEFAULT_BATCH_PERCENT,
                progress_callback=on_progress,
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._busy_hide()
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            upload_control.clear_stop()
            self.start_btn.setText("🚀  معالجة الكل (100%)")
            QMessageBox.critical(self, "خطأ", f"تعذّرت المعالجة:\n{e}")
            return

        self._busy_hide()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        upload_control.clear_stop()
        self.start_btn.setText("🚀  معالجة الكل (100%)")

        self._current_batch = report.get("pending", [])
        auto_linked = report.get("auto_linked", 0)
        skipped_count = report.get("skipped", 0)
        total = report.get("total", 0)

        if total == 0:
            QMessageBox.information(
                self, "انتهى",
                "لا توجد أسماء معالَجة في هذه الدفعة."
            )
            self._update_progress()
            return

        self._render_batch()
        self._update_progress()

        # ⭐⭐ تفعيل زر الرفع + تحديث عدّاد التغييرات
        self._pending_ops_count += total
        self._update_upload_ui()

        msg = (
            f"✅  اكتملت المعالجة (محليًا)!\n\n"
            f"📊  الدفعة: {total}\n"
            f"✅  ربط تلقائي: {auto_linked}\n"
            f"🟡  بانتظار التأكيد: {len(self._current_batch)}\n"
            f"⚫  بالانتظار (لا مرشح): {skipped_count}\n\n"
            f"⚠️  التغييرات محفوظة محليًا فقط.\n"
            f"اضغط «☁️ رفع النتائج إلى السحابة» لمزامنتها."
        )
        QMessageBox.information(self, "تمت المعالجة", msg)

    # --------------------------------------------------------
    def _sync_confirm_matrix(self):
        """مزامنة ConfirmationMatrix مع _current_batch الحالي."""
        n = len(self._current_batch)
        if n != self._last_batch_size:
            self.confirm_matrix.setup(n)
            self._last_batch_size = n
        for i, res in enumerate(self._current_batch):
            self.confirm_matrix.set_state(
                i, res.get("_status", "pending")
            )

    # --------------------------------------------------------
    def _render_batch(self):
        self.table.clearContents()
        self.table.setRowCount(0)

        for i, res in enumerate(self._current_batch, 1):
            row = self.table.rowCount()
            self.table.insertRow(row)

            p = res["person"]
            confidence = res["confidence"]
            status = res.get("_status", "pending")

            item = QTableWidgetItem(str(i))
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 0, item)

            item = QTableWidgetItem(p.get("full_name") or "—")
            item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            item.setData(Qt.UserRole, p["id"])
            self.table.setItem(row, 1, item)

            if res["father_candidate"]:
                f = res["father_candidate"]
                txt = f["person"].get("full_name") or "—"
                if f.get("age_diff") is not None:
                    txt += f"  (فارق: {f['age_diff']})"
            else:
                txt = "—"
            item = QTableWidgetItem(txt)
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 2, item)

            if res["mother_candidate"]:
                m = res["mother_candidate"]
                txt = m["person"].get("full_name") or "—"
                if m.get("from_spouse"):
                    txt += "  [زوجة الأب]"
            else:
                txt = "—"
            item = QTableWidgetItem(txt)
            item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 3, item)

            item = QTableWidgetItem(f"{confidence}%")
            item.setTextAlignment(Qt.AlignCenter)
            if confidence == 100:
                item.setForeground(QColor(map_color(COLORS["success"])))
            elif confidence >= 70:
                item.setForeground(QColor(map_color(COLORS["warning"])))
            else:
                item.setForeground(QColor(map_color(COLORS["danger"])))
            self.table.setItem(row, 4, item)

            if status == "linked":
                txt, color = "✅ تم الربط", COLORS["success"]
            elif status == "error":
                txt, color = "⚠️ خطأ", COLORS["danger"]
            elif status == "skipped":
                txt, color = "⏭️ تم التجاوز", COLORS["slate_500"]
            else:
                txt, color = "⏳ بانتظار", COLORS["warning"]
            item = QTableWidgetItem(txt)
            item.setTextAlignment(Qt.AlignCenter)
            item.setForeground(QColor(color))
            self.table.setItem(row, 5, item)

            self._set_row_actions(row, i - 1, res)

        self._sync_confirm_matrix()

    def _set_row_actions(self, row, idx, res):
        wrap = QWidget()
        wl = QHBoxLayout(wrap)
        wl.setContentsMargins(4, 2, 4, 2)
        wl.setSpacing(4)
        wl.setAlignment(Qt.AlignCenter)

        status = res.get("_status", "pending")
        if status in ("pending", "error"):
            if res["confidence"] < 100:
                cfm = QPushButton("✅")
                cfm.setToolTip("تأكيد الربط")
                cfm.setCursor(Qt.PointingHandCursor)
                cfm.setFixedSize(34, 30)
                cfm.setStyleSheet(button_qss(
                    COLORS["success"], COLORS["success_hover"],
                    COLORS["success_pressed"], padding="2px", radius=6
                ))
                cfm.clicked.connect(lambda _, i=idx: self._confirm_one(i))
                wl.addWidget(cfm)

            edt = QPushButton("✏️")
            edt.setToolTip("تعديل المرشحين")
            edt.setCursor(Qt.PointingHandCursor)
            edt.setFixedSize(34, 30)
            edt.setStyleSheet(button_qss(
                COLORS["primary"], COLORS["primary_hover"],
                COLORS["primary_pressed"], padding="2px", radius=6
            ))
            edt.clicked.connect(lambda _, i=idx: self._edit_one(i))
            wl.addWidget(edt)

            skp = QPushButton("⏭️")
            skp.setToolTip("تجاوز هذا الشخص")
            skp.setCursor(Qt.PointingHandCursor)
            skp.setFixedSize(34, 30)
            skp.setStyleSheet(button_qss(
                COLORS["slate_400"], COLORS["slate_500"],
                COLORS["slate_700"], padding="2px", radius=6
            ))
            skp.clicked.connect(lambda _, i=idx: self._skip_one(i))
            wl.addWidget(skp)

        self.table.setCellWidget(row, 6, wrap)

    # --------------------------------------------------------
    def _confirm_one(self, idx):
        if idx < 0 or idx >= len(self._current_batch):
            return
        res = self._current_batch[idx]
        p = res["person"]
        fid = (res["father_candidate"]["person"]["id"]
               if res["father_candidate"] else None)
        mid = (res["mother_candidate"]["person"]["id"]
               if res["mother_candidate"] else None)
        if not fid and not mid:
            QMessageBox.warning(self, "تنبيه", "لا يوجد مرشح لتأكيده.")
            return

        ok, msg = link_service.apply_link(p["id"], fid, mid)
        if not ok:
            QMessageBox.critical(self, "خطأ", msg)
            return

        link_service.mark_processed(p["id"], "linked", fid, mid, res["confidence"])
        res["_status"] = "linked"
        self.matrix.set_state(idx, "linked")

        self._render_batch()
        self._update_progress()

        # ⭐ تحديث عدّاد التغييرات
        self._pending_ops_count += 1
        self._update_upload_ui()

    def _edit_one(self, idx):
        if idx < 0 or idx >= len(self._current_batch):
            return
        res = self._current_batch[idx]
        dlg = EditLinkDialog(self, res)
        if dlg.exec_() != QDialog.Accepted:
            return
        fid, mid = dlg.get_selection()
        p = res["person"]

        try:
            from database.db_manager import db
            db.execute("UPDATE persons SET father_id=NULL WHERE id=?", (p["id"],))
            db.execute("UPDATE persons SET mother_id=NULL WHERE id=?", (p["id"],))
        except Exception:
            pass

        ok, msg = link_service.apply_link(p["id"], fid, mid)
        if not ok:
            QMessageBox.critical(self, "خطأ", msg)
            return

        link_service.mark_processed(p["id"], "linked", fid, mid, 100)
        res["_status"] = "linked"
        res["confidence"] = 100
        self.matrix.set_state(idx, "linked")

        self._render_batch()
        self._update_progress()

        # ⭐ تحديث عدّاد التغييرات
        self._pending_ops_count += 1
        self._update_upload_ui()

    def _skip_one(self, idx):
        if idx < 0 or idx >= len(self._current_batch):
            return
        res = self._current_batch[idx]
        link_service.mark_processed(res["person"]["id"], "skipped",
                                    confidence=res["confidence"])
        res["_status"] = "skipped"
        self.matrix.set_state(idx, "skipped")
        self._render_batch()
        self._update_progress()

        # ⭐ تحديث عدّاد التغييرات
        self._pending_ops_count += 1
        self._update_upload_ui()

    def _confirm_all(self):
        pending = [r for r in self._current_batch
                   if r.get("_status") in ("pending", "error")]
        if not pending:
            QMessageBox.information(self, "تنبيه",
                                    "لا توجد صفوف بانتظار التأكيد.")
            return
        reply = QMessageBox.question(
            self, "تأكيد الكل",
            f"سيتم تأكيد {len(pending)} ربطًا.\n\nهل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        ok_count = fail_count = no_cand = 0
        for res in pending:
            p = res["person"]
            fid = (res["father_candidate"]["person"]["id"]
                   if res["father_candidate"] else None)
            mid = (res["mother_candidate"]["person"]["id"]
                   if res["mother_candidate"] else None)
            if not fid and not mid:
                no_cand += 1
                continue
            success, _ = link_service.apply_link(p["id"], fid, mid)
            if success:
                link_service.mark_processed(p["id"], "linked", fid, mid,
                                            res["confidence"])
                res["_status"] = "linked"
                ok_count += 1
            else:
                fail_count += 1

        self._render_batch()
        self._update_progress()

        # ⭐ تحديث عدّاد التغييرات
        self._pending_ops_count += ok_count
        self._update_upload_ui()

        msg = f"✅  تم تأكيد {ok_count}."
        if fail_count:
            msg += f"\n⚠️  فشل {fail_count}."
        if no_cand:
            msg += f"\nℹ️  تم تخطي {no_cand} بدون مرشحين."
        QMessageBox.information(self, "تم", msg)

    def _skip_all(self):
        pending = [r for r in self._current_batch
                   if r.get("_status") in ("pending", "error")]
        if not pending:
            QMessageBox.information(self, "تنبيه",
                                    "لا توجد صفوف بانتظار الإجراء.")
            return
        reply = QMessageBox.question(
            self, "تجاوز الكل",
            f"سيتم تجاوز {len(pending)} شخصًا.\n\nهل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        for res in pending:
            link_service.mark_processed(res["person"]["id"], "skipped",
                                        confidence=res["confidence"])
            res["_status"] = "skipped"

        self._render_batch()
        self._update_progress()

        # ⭐ تحديث عدّاد التغييرات
        self._pending_ops_count += len(pending)
        self._update_upload_ui()

        QMessageBox.information(self, "تم",
                                f"✅ تم تجاوز {len(pending)}.")

    def _recheck_skipped(self):
        try:
            count = link_service.invalidate_all_skipped()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
            return

        if count == 0:
            QMessageBox.information(
                self, "لا شيء",
                "لا يوجد من فشل سابقًا — كل المعالجات ناجحة."
            )
            return

        self._update_progress()
        QMessageBox.information(
            self, "تم",
            f"✅  سيُعاد فحص {count} شخصًا.\n\n"
            "اضغط «🚀 معالجة الكل (100%)» للبدء."
        )

    # --------------------------------------------------------
    #  ⭐ ربط الأخوة والأمهات تلقائيًا
    # --------------------------------------------------------
    def _auto_link_relatives(self):
        """زر جديد: يربط الأخوة وينشر اسم الأم تلقائيًا."""
        reply = QMessageBox.question(
            self, "ربط الأخوة والأمهات",
            "سيتم:\n\n"
            "① تجميع الأشقاء حسب الأب المشترك.\n"
            "② نشر اسم الأم بينهم إن كان واحدًا فقط معروفًا.\n"
            "③ عدم النشر عند تعدد أسماء الأمهات (الأب تزوج أكثر من مرة).\n"
            "④ إحصاء الأجداد والأحفاد.\n\n"
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            stats = link_service.auto_link_relatives()
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "خطأ", f"تعذّرت العملية:\n{e}")
            return

        if "error" in stats:
            QMessageBox.critical(self, "خطأ", stats["error"])
            return

        # ⭐ تحديث عدّاد التغييرات
        self._pending_ops_count += stats.get("persons_updated", 0)
        self._update_upload_ui()

        # ─── بناء التقرير ───
        lines = [
            "✅  اكتمل ربط الأخوة والأمهات (محليًا)\n",
            f"👥  مجموعات الأشقاء المكتشفة: {stats['sibling_groups']}",
            f"👩  أسماء أمّهات نُشرت: {stats['mothers_propagated']}",
            f"💾  عدد الأشخاص المحدَّثين: {stats['persons_updated']}",
            f"🚫  آباء تعددت زوجاتهم (لم يُنشر): "
            f"{stats['fathers_with_multiple_wives']}",
            f"👴  صلات أجداد (تقديري): {stats['grandparents_pairs']}",
        ]

        details = stats.get("details_propagated", [])
        if details:
            lines.append("\n──────────────")
            lines.append("📋  تفاصيل أسماء الأمهات المنشورة:")
            for d in details[:10]:
                lines.append(
                    f"  • الأب: {d['father_name']}  →  "
                    f"الأم: {d['mother_name']}  "
                    f"({d['applied_to']}/{d['total_siblings']} شقيق)"
                )
            if len(details) > 10:
                lines.append(f"  ... و {len(details) - 10} حالة أخرى.")

        multi = stats.get("details_multi_wives", [])
        if multi:
            lines.append("\n──────────────")
            lines.append("⚠️  آباء بأكثر من زوجة (لم يُنشر):")
            for d in multi[:10]:
                names = "، ".join(d["mother_names"])
                lines.append(
                    f"  • {d['father_name']}  "
                    f"({len(d['mother_names'])} زوجة: {names})"
                )
            if len(multi) > 10:
                lines.append(f"  ... و {len(multi) - 10} حالة أخرى.")

        if stats.get("persons_updated", 0) > 0:
            lines.append("\n⚠️  التغييرات محفوظة محليًا فقط.")
            lines.append("اضغط «☁️ رفع النتائج إلى السحابة» لمزامنتها.")

        QMessageBox.information(self, "تم", "\n".join(lines))
        self.status_lbl.setText(
            f"👨‍👩‍👧‍👦  ربط الأخوة: "
            f"{stats['sibling_groups']} مجموعة، "
            f"{stats['persons_updated']} شخص مُحدَّث"
        )

    def _reset_progress(self):
        reply = QMessageBox.question(
            self, "إعادة التعيين",
            "سيتم مسح كل سجل التقدم.\n\n"
            "⚠️  الروابط المُضافة لن تُحذف — فقط سجل «من عولج».\n\n"
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return
        try:
            link_service.reset_progress()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
            return

        self._current_batch = []
        self._last_batch_size = -1
        self.table.clearContents()
        self.table.setRowCount(0)
        self.matrix.clear()
        self.confirm_matrix.clear()
        self._update_progress()
        self.status_lbl.setText("✅ تم إعادة التعيين.")

        # ⭐ إعادة التعيين أيضًا تغيير يحتاج مزامنة
        self._pending_ops_count += 1
        self._update_upload_ui()

    # --------------------------------------------------------
    #  ⭐⭐ رفع النتائج إلى السحابة (زر «☁️ رفع»)
    # --------------------------------------------------------
    def _upload_to_cloud(self):
        """يرفع كل التغييرات المعلّقة عبر commit_sync() بمزامنة واحدة."""
        reply = QMessageBox.question(
            self, "رفع إلى السحابة",
            "سيتم رفع كل التغييرات المعلّقة إلى Turso.\n\n"
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return

        # تعطيل الأزرار أثناء الرفع
        self.upload_btn.setEnabled(False)
        self.upload_btn.setText("⏳  جارٍ الرفع...")
        self.upload_status_lbl.setText("📤 جارٍ الرفع...")
        self._busy_show("☁️ جارٍ رفع نتائج الربط إلى السحابة...")
        QApplication.processEvents()

        try:
            result = _commit_sync()
        except Exception as e:
            import traceback
            traceback.print_exc()
            result = {
                "ok": False,
                "duration": 0,
                "error": str(e),
            }

        # استعادة النص
        self._busy_hide()
        self.upload_btn.setText("☁️  رفع النتائج إلى السحابة")

        if result.get("ok"):
            self._pending_ops_count = 0
            self.upload_status_lbl.setText(
                f"✅ رُفعت التغييرات في {result['duration']} ثانية"
            )
            self._update_upload_ui()   # سيعطّل الزر تلقائيًا
            QMessageBox.information(
                self, "تم الرفع",
                f"✅ تم رفع كل التغييرات بنجاح.\n\n"
                f"⏱️ المدة: {result['duration']} ثانية"
            )
        else:
            err = result.get("error") or "خطأ غير معروف"
            self.upload_status_lbl.setText(f"❌ فشل الرفع: {err}")
            QMessageBox.critical(
                self, "فشل الرفع",
                f"لم يتم الرفع:\n{err}\n\n"
                f"⚠️ التغييرات محفوظة محليًا. يمكنك إعادة المحاولة."
            )
            # إعادة تفعيل الزر للمحاولة مرة أخرى
            self.upload_btn.setEnabled(True)

    # --------------------------------------------------------
    #  ⭐⭐ تنبيه عند الإغلاق إن كان هناك تغييرات غير مرفوعة
    # --------------------------------------------------------
    def closeEvent(self, event):
        """
        عند إغلاق النافذة — إذا كان هناك تغييرات محلية غير مرفوعة،
        نسأل المستخدم: رفع / تجاهل / إلغاء.
        """
        if not _is_deferred() and self._pending_ops_count == 0:
            super().closeEvent(event)
            return

        reply = QMessageBox.question(
            self, "تغييرات غير مرفوعة",
            "لديك تغييرات محلية لم تُرفع إلى السحابة.\n\n"
            "هل تريد رفعها الآن قبل الإغلاق؟",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )

        if reply == QMessageBox.Save:
            try:
                result = _commit_sync()
            except Exception as e:
                result = {"ok": False, "error": str(e)}

            if result.get("ok"):
                self._pending_ops_count = 0
                QMessageBox.information(
                    self, "تم الرفع",
                    f"✅ رُفعت التغييرات في "
                    f"{result.get('duration', 0)} ثانية."
                )
            else:
                err = result.get("error") or "خطأ غير معروف"
                confirm_close = QMessageBox.question(
                    self, "فشل الرفع",
                    f"تعذّر رفع التغييرات:\n{err}\n\n"
                    f"⚠️ التغييرات محفوظة محليًا.\n\n"
                    f"هل تريد الإغلاق على أي حال؟",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                if confirm_close != QMessageBox.Yes:
                    event.ignore()
                    return
        elif reply == QMessageBox.Cancel:
            event.ignore()
            return
        # في حالة Discard — نكمل الإغلاق بدون رفع

        super().closeEvent(event)