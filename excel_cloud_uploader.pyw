# -*- coding: utf-8 -*-
"""
============================================================
  excel_cloud_uploader.pyw
------------------------------------------------------------
  برنامج مستقل لرفع بيانات Excel إلى سحابة Turso الخاصة
  بمشروع إدارة العائلات.

  المزايا:
    • اختيار ملف Excel والورقة وصف العناوين
    • خريطة أعمدة قابلة للتعديل: عنوان العمود بالعربية ↔ المفتاح
      في البرنامج/السحابة (حقول أساسية + حقول إضافية cf_N)
    • تخمين تلقائي للمفتاح من تطابق العنوان العربي
    • إنشاء حقل إضافي جديد من داخل البرنامج
    • معاينة البيانات قبل الرفع
    • وضع معاينة (بدون كتابة) + رفع فعلي عبر defer_sync/commit_sync
    • حفظ/تحميل خريطة الأعمدة بصيغة JSON لإعادة استخدامها

  التشغيل:
      C:\\Naim\\family_app\\venv\\Scripts\\python.exe excel_cloud_uploader.pyw
============================================================
"""

import sys
import json
import traceback
from datetime import datetime, date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QColor, QPen, QPainter
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QSpinBox, QCheckBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog,
    QMessageBox, QProgressDialog, QTextEdit, QDialog, QFormLayout,
    QAbstractItemView, QGroupBox, QProgressBar,
)

import database.db_manager as dbm
from services.person_service import person_service
from services.custom_field_service import custom_field_service
from services.family_service import family_service
from services import upload_control
from ui.classic_light_theme import install_light
from ui.main_window_widgets import LoadingOverlay


# ─── الحقول الأساسية الموجودة فعلاً في البرنامج ───
# (key, العنوان العربي، نوع القيمة)
BASE_FIELDS = [
    ("full_name",            "الاسم الكامل", "text"),
    ("first_name",           "الاسم الأول", "text"),
    ("father_name",          "اسم الأب", "text"),
    ("family_name",          "اسم العائلة", "text"),
    ("mother_name",          "اسم الأم", "text"),
    ("registration_number",  "رقم السجل", "text"),
    ("gender",               "الجنس", "gender"),
    ("birth_date",           "الميلاد", "date"),
    ("phone",                "الهاتف", "text"),
    ("alt_phone",            "هاتف بديل", "text"),
    ("marital_status",       "الحالة الاجتماعية", "text"),
    ("region",               "المنطقة", "text"),
    ("address",              "العنوان", "text"),
    ("occupation",           "المهنة", "text"),
    ("workplace",            "مكان العمل", "text"),
    ("work_field",           "مجال العمل", "text"),
    ("education_status",     "الحالة التعليمية", "text"),
    ("school_university",    "المدرسة/الجامعة", "text"),
    ("education_major",      "الاختصاص", "text"),
    ("education_stage",      "المرحلة الدراسية", "text"),
    ("preferred_contact",    "وسيلة التواصل", "text"),
    ("contact_ease",         "سهولة التواصل", "text"),
    ("last_contact",         "آخر تواصل", "date"),
    ("events_engagement",    "التفاعل", "text"),
    ("invitation_response",  "الاستجابة", "text"),
    ("activities_participation", "المشاركة", "text"),
    ("initiatives_contribution", "المبادرات", "text"),
    ("notes",                "ملاحظات", "text"),
]
BASE_LABELS = {key: label for key, label, _ in BASE_FIELDS}
BASE_KINDS = {key: kind for key, _, kind in BASE_FIELDS}

# بيانات هوية الشخص: تُستخدم للتطابق ولا تُغيّر عند التحديث
IDENTITY_KEYS = {
    "full_name", "first_name", "father_name", "family_name",
    "mother_name", "birth_date", "registration_number",
}

# أسماء أعمدة شائعة في ملف data.xlsx
HEADER_ALIASES = {
    "الاسم": "first_name",
    "الشهرة": "family_name",
    "اسم الاب": "father_name",
    "اسم الام": "mother_name",
    "تاريخ الولادة": "birth_date",
    "الحالة": "marital_status",
    "المهنة": "occupation",
}

MALE = {"ذكر", "ذ", "m", "male", "boy", "رجل", "ولد", "صبي"}
FEMALE = {"أنثى", "انثى", "f", "female", "أ", "ا", "بنت", "امرأة", "فتاة", "سيدة"}

# تصحيح أسماء العائلات التي كُتبت بصيغة مختلفة في الإكسل
FAMILY_ALIASES = {
    "الحمرواي": "الحمراوي",
}


def norm_family(name):
    value = clean(name)
    return FAMILY_ALIASES.get(value, value)

DATE_FORMATS = [
    "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%d/%m/%Y", "%d-%m-%Y",
    "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%d.%m.%y", "%m/%d/%Y",
    "%m-%d-%Y", "%Y%m%d",
]


def clean(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def norm_date(value):
    if value is None or value == "":
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    s = clean(value)
    if len(s) == 4 and s.isdigit():
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except Exception:
            pass
    return s or None


def norm_gender(value):
    s = clean(value).lower()
    if not s:
        return None
    if s in MALE or "ذكر" in s or "ذكور" in s:
        return "male"
    if s in FEMALE or "انثى" in s or "إناث" in s or "اناث" in s:
        return "female"
    return None


class CircularProgress(QWidget):
    """شريط تقدم دائري بسيط يرسم قوساً ونسبة داخل الدائرة."""

    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.title = title
        self._min = 0
        self._max = 100
        self._value = 0
        self.setFixedSize(76, 92)

    def setRange(self, lo, hi):
        self._min, self._max = lo, hi

    def setValue(self, value):
        self._value = max(self._min, min(int(value), self._max))
        self.update()

    def value(self):
        return self._value

    def reset(self):
        self._value = self._min
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = self.rect().adjusted(10, 6, -10, -24)
        p.setPen(QPen(QColor("#E2E8F0"), 6))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(rect)
        if self._max > self._min:
            span = int(360 * (self._value - self._min)
                       / (self._max - self._min))
            if span > 0:
                p.setPen(QPen(QColor("#10B981"), 6,
                              Qt.SolidLine, Qt.RoundCap))
                p.drawArc(rect, -90 * 16, -span * 16)
        p.setPen(QColor("#065F46"))
        font = QFont("Segoe UI", 9)
        font.setBold(True)
        p.setFont(font)
        p.drawText(self.rect().adjusted(0, 6, 0, -20),
                   Qt.AlignCenter, str(self._value))
        p.setPen(QColor("#64748B"))
        font.setPointSize(8)
        font.setBold(False)
        p.setFont(font)
        p.drawText(self.rect().adjusted(0, 62, 0, 0),
                   Qt.AlignCenter, self.title)


class NewCustomFieldDialog(QDialog):
    """إنشاء حقل إضافي جديد داخل البرنامج المستقل."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("➕ حقل إضافي جديد")
        self.setMinimumWidth(520)
        self.setLayoutDirection(Qt.RightToLeft)
        form = QFormLayout(self)

        self.label = QLineEdit()
        self.label.setPlaceholderText("مثال: رقم الضمان")
        form.addRow("اسم العمود (عربي):", self.label)

        self.key = QLineEdit()
        self.key.setPlaceholderText("مثال: guarantee_no (اتركه فارغاً لتوليد cf_N)")
        form.addRow("المفتاح (للسحابة):", self.key)

        self.ftype = QComboBox()
        self.ftype.addItems(["text", "number", "date", "code"])
        form.addRow("النوع:", self.ftype)

        self.after = QComboBox()
        self.after.addItem("", "في النهاية")
        for key, label in BASE_FIELDS:
            self.after.addItem(key, label)
        form.addRow("بعد العمود:", self.after)

        self.notes = QLineEdit()
        self.notes.setPlaceholderText("للنوع code: اكتب الرمز=المعنى، كل سطر رمز")
        form.addRow("رموز/معانٍ (اختياري):", self.notes)

        row = QHBoxLayout()
        cancel = QPushButton("إلغاء")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("💾 إنشاء")
        ok.clicked.connect(self._save)
        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(ok)
        form.addRow(row)

    def _save(self):
        label = self.label.text().strip()
        if not label:
            QMessageBox.warning(self, "تنبيه", "اكتب اسم العمود أولاً.")
            return
        options = None
        if self.ftype.currentText() == "code":
            options = []
            for line in self.notes.text().splitlines():
                if "=" in line:
                    code, meaning = line.split("=", 1)
                    if code.strip() and meaning.strip():
                        options.append({
                            "code": code.strip(),
                            "meaning": meaning.strip(),
                        })
            if not options:
                QMessageBox.warning(
                    self, "تنبيه",
                    "للنوع code يجب كتابة رمز=معنى في سطر واحد على الأقل.")
                return
        try:
            custom_field_service.create_definition(
                field_label=label,
                field_key=self.key.text().strip(),
                field_type=self.ftype.currentText(),
                insert_after=self.after.currentData() or "",
                options=options,
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر إنشاء الحقل:\n{e}")


# مجموعات الجداول القابلة للمسح الانتقائي
CLEAR_GROUPS = [
    ("الأشخاص وعلاقاتهم", ["persons", "relationships", "person_notes",
                            "person_family", "person_locations",
                            "person_roles", "link_progress"]),
    ("العائلات", ["families", "person_family"]),
    ("الحقول الإضافية وقيمها", ["custom_field_values",
                                "custom_field_definitions"]),
    ("الفعاليات والدعوات", ["events", "invitations"]),
    ("المواقع والخرائط", ["person_locations"]),
    ("المجموعات", ["group_members", "groups"]),
    ("التبرعات", ["contributions"]),
    ("الأدوار والمناصب", ["positions", "organizational_structures",
                          "team_assignments", "person_roles"]),
    ("السجلات والملاحظات", ["audit_log", "person_notes"]),
]


class PendingDialog(QDialog):
    """عرض الصفوف التي لم تكتمل بسبب انقطاع الاتصال."""

    def __init__(self, pending, parent=None):
        super().__init__(parent)
        self.action = "close"
        self.setWindowTitle("⏳ البيانات المعلقة للاستكمال")
        self.setMinimumSize(560, 380)
        self.setLayoutDirection(Qt.RightToLeft)
        root = QVBoxLayout(self)
        view = QTextEdit()
        view.setReadOnly(True)
        lines = []
        if pending.get("sync_failed"):
            lines.append(f"☁️ مزامنة غير مكتملة: {pending['sync_failed']}")
        for entry in pending.get("rows", []):
            lines.append(f"❌ صف {entry.get('n')}: {entry.get('error')}")
        view.setPlainText("\n".join(lines) or "لا توجد بيانات معلقة.")
        root.addWidget(view)
        row = QHBoxLayout()
        retry = QPushButton("🔄 إعادة المحاولة")
        retry.setObjectName("GroupPrimaryBtn")
        retry.clicked.connect(lambda: self._done("retry"))
        delete = QPushButton("🗑️ حذف المعلق")
        delete.setObjectName("GroupDangerBtn")
        delete.clicked.connect(lambda: self._done("delete"))
        close = QPushButton("إغلاق")
        close.clicked.connect(lambda: self._done("close"))
        row.addStretch()
        row.addWidget(retry)
        row.addWidget(delete)
        row.addWidget(close)
        root.addLayout(row)

    def _done(self, action):
        self.action = action
        self.accept()


class ClearCloudDialog(QDialog):
    """يحدد المستخدم ما يريد مسحه من السحابة بالتحديد."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🗑️ تحديد بيانات السحابة المراد مسحها")
        self.setMinimumWidth(440)
        self.setLayoutDirection(Qt.RightToLeft)
        root = QVBoxLayout(self)
        root.addWidget(QLabel("اختر ما تريد حذفه (المستخدمون لا يُحذفون):"))
        self.checks = []
        for label, _tables in CLEAR_GROUPS:
            cb = QCheckBox(label)
            root.addWidget(cb)
            self.checks.append(cb)
        row = QHBoxLayout()
        all_btn = QPushButton("☑️ تحديد الكل")
        none_btn = QPushButton("❌ إلغاء الكل")
        all_btn.clicked.connect(lambda: self._set_all(True))
        none_btn.clicked.connect(lambda: self._set_all(False))
        row.addWidget(all_btn)
        row.addWidget(none_btn)
        root.addLayout(row)
        footer = QHBoxLayout()
        cancel = QPushButton("إلغاء")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("🗑️ مسح المحدد")
        ok.setObjectName("GroupDangerBtn")
        ok.clicked.connect(self.accept)
        footer.addStretch()
        footer.addWidget(cancel)
        footer.addWidget(ok)
        root.addLayout(footer)

    def _set_all(self, value):
        for cb in self.checks:
            cb.setChecked(value)

    def selected_tables(self):
        tables = []
        for cb, (_label, group_tables) in zip(self.checks, CLEAR_GROUPS):
            if cb.isChecked():
                tables.extend(group_tables)
        return list(dict.fromkeys(tables))


class UploaderWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("☁️ رفع بيانات Excel إلى السحابة — Turso")
        self.resize(1200, 820)
        self.setMinimumSize(950, 650)

        self.wb = None
        self.ws = None
        self.rows = []
        self.headers = []
        self.profile_path = ROOT / "excel_upload_mapping.json"
        self.pending_path = ROOT / "excel_upload_pending.json"

        self._build_ui()
        self._update_pending_btn()

        # الملف المعتمد افتراضياً داخل مجلد البرنامج
        default_file = ROOT / "data.xlsx"
        if default_file.exists():
            self.file_input.setText(str(default_file))
            try:
                import openpyxl
                book = openpyxl.load_workbook(
                    default_file, data_only=True, read_only=True)
                self.sheet_combo.clear()
                for name in book.sheetnames:
                    self.sheet_combo.addItem(name)
                book.close()
                self._log(f"الملف المعتمد: {default_file}")
                from PyQt5.QtCore import QTimer
                QTimer.singleShot(200, self._load_columns)
            except Exception as e:
                self._log(f"[default file] {e}")
        else:
            self._log("جاهز. اختر ملف Excel ثم اضغط «تحميل الأعمدة».")

    # ───────────────────────── الواجهة ─────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        title = QLabel("☁️ رفع بيانات Excel إلى سحابة Turso")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        # ── الملف والورقة ──
        file_box = QGroupBox("1) ملف Excel")
        fl = QHBoxLayout(file_box)
        self.file_input = QLineEdit()
        self.file_input.setPlaceholderText("مسار ملف .xlsx ...")
        browse = QPushButton("📂 استعراض")
        browse.clicked.connect(self._browse)
        load = QPushButton("🔄 تحميل الأعمدة")
        load.setObjectName("GroupPrimaryBtn")
        load.clicked.connect(self._load_columns)
        fl.addWidget(self.file_input, 1)
        fl.addWidget(browse)
        fl.addWidget(load)
        root.addWidget(file_box)

        opt = QHBoxLayout()
        opt.addWidget(QLabel("الورقة:"))
        self.sheet_combo = QComboBox()
        self.sheet_combo.setMinimumWidth(220)
        opt.addWidget(self.sheet_combo)
        opt.addWidget(QLabel("صف العناوين:"))
        self.header_spin = QSpinBox()
        self.header_spin.setRange(1, 50)
        self.header_spin.setValue(1)
        opt.addWidget(self.header_spin)
        opt.addWidget(QLabel("من صف:"))
        self.start_spin = QSpinBox()
        self.start_spin.setRange(2, 100000)
        self.start_spin.setValue(2)
        opt.addWidget(self.start_spin)
        opt.addWidget(QLabel("إلى صف (0 = الكل):"))
        self.end_spin = QSpinBox()
        self.end_spin.setRange(0, 100000)
        self.end_spin.setValue(0)
        opt.addWidget(self.end_spin)
        opt.addStretch()
        root.addLayout(opt)

        # ── خريطة الأعمدة ──
        pair = QHBoxLayout()
        pair.setSpacing(10)

        left_box = QGroupBox("2) أعمدة ملف الإكسل")
        ll = QVBoxLayout(left_box)
        self.excel_table = QTableWidget()
        self.excel_table.setColumnCount(2)
        self.excel_table.setHorizontalHeaderLabels(
            ["العنوان في الإكسل", "مثال من البيانات"])
        self.excel_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch)
        self.excel_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeToContents)
        self.excel_table.verticalHeader().setVisible(False)
        self.excel_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.excel_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        ll.addWidget(self.excel_table)
        pair.addWidget(left_box, 1)

        right_box = QGroupBox("3) الربط بالحقل في البرنامج والسحابة")
        ml = QVBoxLayout(right_box)
        self.map_table = QTableWidget()
        self.map_table.setColumnCount(3)
        self.map_table.setHorizontalHeaderLabels([
            "تضمين", "الحقل في البرنامج", "المفتاح (سحابة)"])
        self.map_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeToContents)
        self.map_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.Stretch)
        self.map_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeToContents)
        self.map_table.setColumnWidth(2, 170)
        self.map_table.verticalHeader().setVisible(False)
        self.map_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.map_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        ml.addWidget(self.map_table)

        btns = QHBoxLayout()
        add_cf = QPushButton("➕ حقل إضافي جديد")
        add_cf.clicked.connect(self._new_custom_field)
        open_cf = QPushButton("🧩 إدارة الحقول الإضافية")
        open_cf.clicked.connect(self._open_custom_fields)
        save_map = QPushButton("💾 حفظ الخريطة")
        save_map.clicked.connect(self._save_mapping)
        load_map = QPushButton("📂 تحميل الخريطة")
        load_map.clicked.connect(self._load_mapping)
        for b in (add_cf, open_cf, save_map, load_map):
            btns.addWidget(b)
        btns.addStretch()
        ml.addLayout(btns)
        pair.addWidget(right_box, 1)
        root.addLayout(pair, 2)

        # مزامنة اختيار الصف بين الجدولين
        self.excel_table.currentCellChanged.connect(
            lambda row, *_: self._sync_selection(row, self.map_table))
        self.map_table.currentCellChanged.connect(
            lambda row, *_: self._sync_selection(row, self.excel_table))

        # ── المعاينة ──
        prev_box = QGroupBox("4) معاينة البيانات (أول 50 صفاً)")
        pl = QVBoxLayout(prev_box)
        self.preview = QTableWidget()
        self.preview.verticalHeader().setVisible(False)
        pl.addWidget(self.preview)
        root.addWidget(prev_box, 1)

        # ── خيارات الرفع ──
        upl = QHBoxLayout()
        upl.addWidget(QLabel("الوضع:"))
        self.mode = QComboBox()
        self.mode.addItem("إنشاء فقط", "create")
        self.mode.addItem("تحديث حسب رقم السجل", "update")
        self.mode.addItem("إنشاء أو تحديث", "upsert")
        self.mode.setCurrentIndex(2)
        upl.addWidget(self.mode)
        self.dry = QCheckBox("معاينة فقط (بدون كتابة)")
        self.dry.setChecked(False)
        upl.addWidget(self.dry)
        upl.addStretch()
        self.upload_btn = QPushButton("☁️ رفع إلى السحابة")
        self.upload_btn.setObjectName("GroupPrimaryBtn")
        self.upload_btn.clicked.connect(self._upload)
        upl.addWidget(self.upload_btn)

        self.stop_btn = QPushButton("⏹ إيقاف بعد الصف الحالي")
        self.stop_btn.setObjectName("GroupDangerBtn")
        self.stop_btn.setEnabled(False)
        self.stop_btn.setToolTip(
            "لا يوقف العملية فورًا؛ يُكمل بيانات الشخص الحالي ثم يتوقف.")
        self.stop_btn.clicked.connect(self._request_stop)
        upl.addWidget(self.stop_btn)
        root.addLayout(upl)

        clear_row = QHBoxLayout()
        self.pending_btn = QPushButton("⏳ المعلقة (0)")
        self.pending_btn.clicked.connect(self._open_pending)
        clear_row.addWidget(self.pending_btn)
        clear_row.addStretch()
        hint = QLabel("⚠️ اختر البيانات المحددة مسحها (المستخدمون لا يُمسحون)")
        clear_row.addWidget(hint)
        clear_cloud = QPushButton("🗑️ مسح بيانات السحابة")
        clear_cloud.setObjectName("GroupDangerBtn")
        clear_cloud.clicked.connect(self._clear_cloud)
        clear_row.addWidget(clear_cloud)
        root.addLayout(clear_row)

        prog_row = QHBoxLayout()
        prog_row.addStretch()
        self.scan_progress = CircularProgress("قراءة الصفوف")
        self.upload_progress = CircularProgress("الرفع")
        prog_row.addWidget(self.scan_progress)
        prog_row.addWidget(self.upload_progress)
        prog_row.addStretch()
        root.addLayout(prog_row)
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(260)
        self.log_view.setToolTip("البيانات والرسائل أثناء الرفع — تكبير تلقائي")
        root.addWidget(self.log_view, 2)
        self._overlay = LoadingOverlay(self)

    def _request_stop(self):
        upload_control.request_stop()
        self.stop_btn.setEnabled(False)
        self.stop_btn.setText("⏳ سيُوقف بعد الصف الحالي")
        self._log("⏹ طُلب الإيقاف — سيُكمل الصف الحالي ثم يتوقف.")

    def _log(self, msg):
        self.log_view.append(msg)

    # ───────────────────────── البيانات المعلقة ─────────────────────────
    def _load_pending(self):
        try:
            if self.pending_path.exists():
                data = json.loads(
                    self.pending_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {"rows": [], "sync_failed": None}

    def _save_pending(self, pending):
        try:
            if pending.get("rows") or pending.get("sync_failed"):
                self.pending_path.write_text(
                    json.dumps(pending, ensure_ascii=False, indent=2),
                    encoding="utf-8")
            elif self.pending_path.exists():
                self.pending_path.unlink()
        except Exception as e:
            self._log(f"[pending] {e}")
        self._update_pending_btn()

    def _update_pending_btn(self):
        pending = self._load_pending()
        count = len(pending.get("rows", []))
        if pending.get("sync_failed"):
            count += 1
        self.pending_btn.setText(f"⏳ المعلقة ({count})")

    # ───────────────────────── الملف ─────────────────────────
    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "اختر ملف Excel", str(ROOT), "Excel (*.xlsx *.xlsm)")
        if path:
            self.file_input.setText(path)
            try:
                import openpyxl
                wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
                self.sheet_combo.clear()
                for name in wb.sheetnames:
                    self.sheet_combo.addItem(name)
                wb.close()
                self._log(f"تم تحميل الملف: {path}")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"تعذّر فتح الملف:\n{e}")

    def _load_columns(self):
        path = self.file_input.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(self, "تنبيه", "اختر ملف Excel أولاً.")
            return
        try:
            import openpyxl
            wb = openpyxl.load_workbook(path, data_only=True)
            self.wb = wb
            name = self.sheet_combo.currentText()
            self.ws = wb[name] if name else wb.active
            hrow = self.header_spin.value()
            self.headers = [
                clean(c.value) for c in self.ws[hrow]
            ]
            while self.headers and not self.headers[-1]:
                self.headers.pop()
            all_rows = []
            max_row = self.ws.max_row or 1
            self.scan_progress.setRange(0, max(1, max_row - hrow))
            for excel_row, row in enumerate(
                    self.ws.iter_rows(min_row=hrow + 1, values_only=True),
                    start=hrow + 1):
                if any(v not in (None, "") for v in row):
                    all_rows.append(list(row))
                if excel_row % 10 == 0:
                    self.scan_progress.setValue(excel_row - hrow)
                    QApplication.processEvents()
            self.scan_progress.setValue(self.scan_progress._max)

            # تحديد نطاق الصفوف المطلوب رفعها
            first = max(1, self.start_spin.value() - hrow)
            last = self.end_spin.value()
            last = max(0, last - hrow) if last else len(all_rows)
            self.rows = all_rows[first - 1:last]
            self._log(
                f"الورقة: {self.ws.title} — الأعمدة: {len(self.headers)} "
                f"— الصفوف المحددة: {len(self.rows)} "
                f"(من {self.start_spin.value()}"
                f"{' إلى ' + str(self.end_spin.value()) if last and self.end_spin.value() else ' إلى النهاية'})")
            self._build_mapping()
            self._preview()
        except Exception:
            self._log(traceback.format_exc())
            QMessageBox.critical(self, "خطأ", "تعذّر قراءة الأعمدة — راجع السجل.")

    # ───────────────────────── الخريطة ─────────────────────────
    def _custom_fields(self):
        try:
            return custom_field_service.list_definitions(only_active=True)
        except Exception as e:
            self._log(f"[cf] {e}")
            return []

    def _key_options(self):
        opts = [("", "— لا يستخدم —"),
                ("__auto__", "➕ إنشاء حقل جديد تلقائياً (cf_N)")]
        opts += [(key, label) for key, label, _ in BASE_FIELDS]
        for cf in self._custom_fields():
            key = cf.get("field_key") or f"cf_{cf['id']}"
            opts.append((key, f"🧩 {cf['field_label']}  [{key}]"))
        return opts

    def _guess(self, header):
        norm = header.replace("ـ", "").strip().lower()
        # 1) تطابق تام مع حقل أساسي
        for key, label in BASE_LABELS.items():
            if norm == label.replace("ـ", "").strip().lower():
                return key
        # 2) تطابق تام مع حقل إضافي (مفتاحه أو اسمه)
        for cf in self._custom_fields():
            lab = str(cf["field_label"]).replace("ـ", "").strip().lower()
            key = str(cf.get("field_key") or f"cf_{cf['id']}").lower()
            if norm and (norm == lab or norm == key):
                return key
        # 3) أسماء أعمدة data.xlsx الشائعة
        if norm in HEADER_ALIASES:
            return HEADER_ALIASES[norm]
        # 4) تطابق جزئي مع حقل إضافي
        for cf in self._custom_fields():
            lab = str(cf["field_label"]).replace("ـ", "").strip().lower()
            key = str(cf.get("field_key") or f"cf_{cf['id']}").lower()
            if norm and (norm in lab or lab in norm):
                return key
        # 5) تطابق جزئي مع حقل أساسي
        for key, label in BASE_LABELS.items():
            l = label.replace("ـ", "").strip().lower()
            if norm and (norm in l or l in norm):
                return key
        return ""

    def _build_mapping(self, saved=None):
        opts = self._key_options()
        self.map_table.blockSignals(True)
        self.excel_table.blockSignals(True)
        self.map_table.setRowCount(0)
        self.excel_table.setRowCount(0)
        for i, header in enumerate(self.headers):
            self.excel_table.insertRow(i)
            self.map_table.insertRow(i)

            self.excel_table.setItem(
                i, 0, QTableWidgetItem(header or f"(عمود {i + 1})"))
            sample = self.rows[0][i] if self.rows and i < len(self.rows[0]) else ""
            self.excel_table.setItem(
                i, 1, QTableWidgetItem(clean(sample)[:80]))

            inc = QTableWidgetItem()
            inc.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            inc.setCheckState(Qt.Unchecked if not header else Qt.Checked)
            self.map_table.setItem(i, 0, inc)

            combo = QComboBox()
            for key, label in opts:
                combo.addItem(label, key)
            key = (saved or {}).get(header, self._guess(header))
            if saved and header in saved:
                pass
            elif not key and header:
                key = "__auto__"
            idx = combo.findData(key)
            if idx >= 0:
                combo.setCurrentIndex(idx)
                combo.setItemData(idx, f"المفتاح: {key}", Qt.ToolTipRole)
            self.map_table.setCellWidget(i, 1, combo)
            combo.currentIndexChanged.connect(
                lambda _idx, row=i: self._show_key(row))
            shown_key = ("سيُنشأ تلقائياً" if key == "__auto__"
                         else (key or "—"))
            self.map_table.setItem(i, 2, QTableWidgetItem(shown_key))
            self.map_table.item(i, 2).setForeground(
                QColor("#065F46") if key else QColor("#94A3B8"))
        self.map_table.blockSignals(False)
        self.excel_table.blockSignals(False)
        if self.excel_table.rowCount():
            self.excel_table.setCurrentCell(0, 0)
            self.map_table.setCurrentCell(0, 0)

    def _sync_selection(self, row, target):
        """عند اختيار صف في أحد الجدولين يُختار نفس الصف في الآخر."""
        if row < 0 or row >= target.rowCount():
            return
        if target.currentIndex().row() == row:
            return
        target.blockSignals(True)
        target.setCurrentCell(row, 0)
        target.blockSignals(False)

    def _show_key(self, row):
        """تحديث عمود المفتاح الظاهر عند تغيير الاختيار."""
        combo = self.map_table.cellWidget(row, 1)
        if combo is None:
            return
        key = combo.currentData() or "—"
        shown = "سيُنشأ تلقائياً" if key == "__auto__" else key
        item = self.map_table.item(row, 2)
        if item is None:
            item = QTableWidgetItem(shown)
            self.map_table.setItem(row, 2, item)
        item.setText(shown)
        item.setForeground(
            QColor("#065F46") if key not in ("", "—") else QColor("#94A3B8"))

    def _mapping(self):
        out = []
        for r in range(self.map_table.rowCount()):
            inc = self.map_table.item(r, 0)
            header_item = self.excel_table.item(r, 0)
            header = header_item.text().strip() if header_item else ""
            combo = self.map_table.cellWidget(r, 1)
            key = combo.currentData() if combo else ""
            include = bool(inc and inc.checkState() == Qt.Checked)
            out.append((header, key, include))
        return out

    def _save_mapping(self):
        data = {h: k for h, k, inc in self._mapping() if inc and k}
        try:
            self.profile_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self._log(f"تم حفظ الخريطة: {self.profile_path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))

    def _load_mapping(self):
        if not self.profile_path.exists():
            QMessageBox.information(self, "تنبيه", "لا توجد خريطة محفوظة.")
            return
        try:
            saved = json.loads(self.profile_path.read_text(encoding="utf-8"))
            self._build_mapping(saved)
            self._log("تم تحميل الخريطة المحفوظة.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))

    # ───────────────────────── حقول إضافية ─────────────────────────
    def _new_custom_field(self):
        dlg = NewCustomFieldDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            self._build_mapping()
            self._log("تم إنشاء حقل إضافي جديد.")

    def _open_custom_fields(self):
        try:
            from ui.main_window_custom_fields import CustomFieldsManagerDialog
            dlg = CustomFieldsManagerDialog(self)
            dlg.exec_()
            self._build_mapping()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر فتح مدير الحقول:\n{e}")

    # ───────────────────────── المعاينة ─────────────────────────
    def _preview(self):
        mapping = [(i, h, k, inc) for i, (h, k, inc) in enumerate(self._mapping())
                   if inc and k]
        self.preview.setColumnCount(len(mapping))
        self.preview.setHorizontalHeaderLabels([h for _, h, _, _ in mapping])
        self.preview.setRowCount(min(50, len(self.rows)))
        for r, row in enumerate(self.rows[:50]):
            for c, (idx, _, _, _) in enumerate(mapping):
                val = row[idx] if idx < len(row) else ""
                self.preview.setItem(r, c, QTableWidgetItem(clean(val)[:120]))
        self.preview.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)

    # ───────────────────────── الرفع ─────────────────────────
    def _convert(self, key, value):
        kind = BASE_KINDS.get(key, "text")
        if kind == "date":
            return norm_date(value)
        if kind == "gender":
            return norm_gender(value)
        return clean(value) or None

    def _available_reg(self, reg):
        """يعيد رقم سجل غير مستخدم (يضيف لاحقة -2، -3 ... عند التكرار)."""
        if not reg:
            return None
        candidate, i = reg, 2
        while person_service.exists_by_registration_number(candidate):
            candidate = f"{reg}-{i}"
            i += 1
            if i > 500:
                return None
        return candidate

    def _find_identity(self, data):
        """الهوية = الاسم + الأب + الشهرة + الأم + الميلاد (رقم السجل مشترك لا يُحتسب)."""
        ident = {}
        for key in IDENTITY_KEYS - {"registration_number"}:
            val = clean(data.get(key))
            if val:
                ident[key] = val
        if not ident:
            return None
        try:
            rows = dbm.db.fetch_all("SELECT * FROM persons")
        except Exception:
            return None
        best, best_score = None, 0
        for person in rows:
            # الأم والميلاد فاصلان: إذا اختلف أي منهما فليسا نفس الشخص
            inc_mother = ident.get("mother_name", "")
            old_mother = clean(person.get("mother_name"))
            if inc_mother and old_mother and inc_mother != old_mother:
                continue
            inc_birth = ident.get("birth_date", "")
            old_birth = clean(person.get("birth_date"))
            if inc_birth and old_birth and inc_birth != old_birth:
                continue

            score, name_hit = 0, False
            for key, val in ident.items():
                old = clean(person.get(key))
                if not old:
                    continue
                if key in ("full_name", "first_name"):
                    if old == val:          # تطابق تام — لا تطابق جزئي
                        score += 2
                        name_hit = True
                elif old == val:
                    score += 1              # الأب/الشهرة/الأم/الميلاد
            # اسم مطابق + حقلان آخران على الأقل (المجموع 4)
            if name_hit and score >= 4 and score > best_score:
                best, best_score = person, score
        return best

    def _infer_type(self, idx):
        vals = [
            r[idx] for r in self.rows[:40]
            if idx < len(r) and r[idx] not in (None, "")
        ]
        if not vals:
            return "text"
        if all(isinstance(v, (int, float)) and not isinstance(v, bool)
               for v in vals):
            return "number"
        if all(norm_date(v) for v in vals):
            return "date"
        return "text"

    def _ensure_auto_field(self, idx):
        """ينشئ حقلًا إضافياً جديداً للعمود الذي ليس له مفتاح بعد."""
        label = (self.headers[idx] if idx < len(self.headers) else "") \
            or f"عمود_{idx + 1}"
        fid = custom_field_service.create_definition(
            field_label=label,
            field_type=self._infer_type(idx),
            insert_after="",
        )
        info = custom_field_service.get_definition(fid) or {}
        key = info.get("field_key") or f"cf_{fid}"
        self._log(f"➕ عمود جديد: «{label}» ← {key}")
        return key, fid

    def _process_row(self, n, row, mapping, cf_defs, mode):
        """يعالج صفاً واحداً ويعيد (النوع، رسالة الخطأ)."""
        data, custom = {}, {}
        for idx, key, _ in mapping:
            value = row[idx] if idx < len(row) else None
            if key in cf_defs:
                custom[cf_defs[key]] = clean(value) or None
            else:
                data[key] = self._convert(key, value)
        if data.get("family_name"):
            data["family_name"] = norm_family(data["family_name"])
        if not data.get("full_name"):
            parts = [data.get("first_name"), data.get("father_name"),
                     data.get("family_name")]
            data["full_name"] = " ".join(p for p in parts if p)
        try:
            reg = data.get("registration_number")
            found = self._find_identity(data)
            if found is not None:
                pid = found["id"]
                existing = person_service.get(pid) or {}
                diff = {}
                for key, value in data.items():
                    if key in IDENTITY_KEYS or value in (None, ""):
                        continue
                    old = existing.get(key)
                    if old is None or str(old).strip() == "":
                        diff[key] = value
                if diff:
                    person_service.update(pid, diff)
                    self._log(
                        f"➕ صف {n}: أُضيفت {len(diff)} حقول ناقصة "
                        f"للشخص الموجود #{pid}")
                kind = "updated"
            else:
                pid = person_service.create(data)
                kind = "created"

            existing_cf = {}
            if kind == "updated":
                try:
                    existing_cf = custom_field_service.get_values_for_person(pid) or {}
                except Exception:
                    existing_cf = {}
            cf_added = 0
            for fid, val in custom.items():
                if val is None:
                    continue
                old = existing_cf.get(fid)
                if kind == "updated" and old is not None and str(old).strip():
                    continue
                custom_field_service.set_value(pid, fid, val)
                cf_added += 1
            if cf_added:
                self._log(f"🧩 صف {n}: أُضيفت {cf_added} قيم حقول إضافية")

            if data.get("family_name"):
                fname = data["family_name"].strip()
                fam = family_service.get_by_name(fname)
                if not fam:
                    family_id = family_service.create(fname)
                else:
                    family_id = (fam["id"] if isinstance(fam, dict)
                                 else fam[0]["id"])
                family_service.add_member(family_id, pid)
            return kind, ""
        except Exception as e:
            self._log(f"❌ صف {n}: {e}")
            return "error", str(e)

    def _upload(self):
        if not self.rows:
            QMessageBox.warning(self, "تنبيه", "لا توجد بيانات للرفع.")
            return
        mapping = [(i, k, inc) for i, (h, k, inc) in enumerate(self._mapping())
                   if inc and k]
        if not mapping:
            QMessageBox.warning(self, "تنبيه", "حدد مفتاحاً واحداً على الأقل.")
            return

        mode = self.mode.currentData()
        dry = self.dry.isChecked()
        upload_control.clear_stop()
        self.upload_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.stop_btn.setText("⏹ إيقاف بعد الصف الحالي")
        total = len(self.rows)
        self.upload_progress.setRange(0, total)
        self.upload_progress.setValue(0)
        created = updated = failed = 0
        cf_defs = {
            (c.get("field_key") or f"cf_{c['id']}"): c["id"]
            for c in self._custom_fields()
        }

        # الأعمدة غير المعروفة تُنشأ كحقول إضافية جديدة (cf_1, cf_2 ...)
        auto_keys = {}
        for idx, k, inc in mapping:
            if k != "__auto__" or not inc:
                continue
            if dry:
                self._log(
                    f"[معاينة] سيُنشأ حقل جديد للعمود: "
                    f"{self.headers[idx] if idx < len(self.headers) else idx}")
                continue
            akey, afid = self._ensure_auto_field(idx)
            auto_keys[idx] = akey
            cf_defs[akey] = afid
            combo = self.map_table.cellWidget(idx, 1)
            if combo is not None:
                combo.addItem(
                    f"🧩 {self.headers[idx]}  [{akey}]", akey)
                combo.setCurrentIndex(combo.count() - 1)
                self._show_key(idx)

        mapping = [(idx, auto_keys.get(idx, k) if not dry else k, inc)
                   for idx, k, inc in mapping]
        mapping = [(idx, k, inc) for idx, k, inc in mapping if k and k != "__auto__"]

        if not dry:
            dbm.defer_sync()

        pending = {"rows": [], "sync_failed": None}
        self._overlay.start(
            "☁️ جارٍ معالجة صفوف Excel ورفعها إلى السحابة...")
        try:
            for n, row in enumerate(self.rows, 1):
                if upload_control.stop_requested():
                    self._log(f"⏹ توقف بعد الصف {n - 1} — لم يُبدأ الصف {n}")
                    break
                if dry:
                    preview_data = {}
                    for idx, key, _ in mapping:
                        preview_data[key] = clean(
                            row[idx] if idx < len(row) else None)
                    self._log(
                        f"[معاينة {n}] {preview_data.get('full_name')} "
                        f"| مفاتيح: {len(preview_data)}")
                else:
                    kind, err = self._process_row(n, row, mapping, cf_defs, mode)
                    if kind == "created":
                        created += 1
                    elif kind == "updated":
                        updated += 1
                    else:
                        failed += 1
                        pending["rows"].append({
                            "n": n, "row": row, "error": err})

                self.upload_progress.setValue(n)
                QApplication.processEvents()

            if not dry:
                local_people = person_service.count()
                try:
                    cf_values = dbm.db.fetch_value(
                        "SELECT COUNT(*) FROM custom_field_values") or 0
                except Exception:
                    cf_values = -1
                self._log(
                    f"📊 محلياً: أشخاص {local_people}، "
                    f"قيم حقول إضافية {cf_values}")
                result = dbm.commit_sync()
                self._log(
                    f"☁️ المزامنة: {'نجحت' if result.get('ok') else 'فشلت'} "
                    f"({result.get('duration')}s) {result.get('error') or ''}")
                if not result.get("ok"):
                    pending["sync_failed"] = (
                        result.get("error") or "تعذّر الاتصال بالسحابة")
        finally:
            if not dry and dbm.is_deferred():
                retry = dbm.commit_sync()
                if not retry.get("ok"):
                    pending["sync_failed"] = (
                        retry.get("error") or "تعذّر الاتصال بالسحابة")
            if not dry:
                self._save_pending(pending)
            self.upload_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.stop_btn.setText("⏹ إيقاف بعد الصف الحالي")
            upload_control.clear_stop()
            self._overlay.stop()

        msg = (f"معاينة فقط — {total} صف" if dry else
               f"تم: إنشاء {created}، تحديث {updated}، فشل {failed}")
        if pending["rows"] or pending["sync_failed"]:
            msg += f"  ⏳ معلقة: {len(pending['rows']) + (1 if pending['sync_failed'] else 0)}"
        self._log("✅ " + msg)
        QMessageBox.information(self, "النتيجة", msg)


    def _open_pending(self):
        pending = self._load_pending()
        if not pending.get("rows") and not pending.get("sync_failed"):
            QMessageBox.information(
                self, "المعلقة", "لا توجد بيانات معلقة حالياً.")
            return
        dlg = PendingDialog(pending, self)
        dlg.exec_()
        if dlg.action == "delete":
            self._save_pending({"rows": [], "sync_failed": None})
            self._log("🗑️ تم حذف قائمة البيانات المعلقة.")
        elif dlg.action == "retry":
            self._retry_pending(pending)

    def _retry_pending(self, pending):
        """إعادة محاولة الرفع/المزامنة للبيانات التي لم تكتمل."""
        upload_control.clear_stop()
        self.upload_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self._overlay.start("🔄 جارٍ إعادة محاولة رفع البيانات المعلقة...")
        if pending.get("sync_failed"):
            result = dbm.force_sync()
            self._log(
                f"☁️ إعادة المزامنة: "
                f"{'نجحت' if result.get('ok') else 'فشلت'} — "
                f"{result.get('error') or ''}")
            if result.get("ok"):
                pending["sync_failed"] = None

        rows = pending.get("rows", [])
        if rows:
            mapping = [(i, k, inc) for i, (h, k, inc)
                       in enumerate(self._mapping()) if inc and k
                       and k != "__auto__"]
            cf_defs = {
                (c.get("field_key") or f"cf_{c['id']}"): c["id"]
                for c in self._custom_fields()
            }
            dbm.defer_sync()
            remaining = []
            for index, entry in enumerate(rows):
                if upload_control.stop_requested():
                    self._log(
                        f"⏹ توقف بعد الصف {index} — بقي {len(rows) - index} معلقة")
                    remaining.extend(rows[index:])
                    break
                kind, err = self._process_row(
                    entry.get("n", 0), entry.get("row", []),
                    mapping, cf_defs, self.mode.currentData())
                if kind == "error":
                    remaining.append(entry)
            result = dbm.commit_sync()
            if not result.get("ok"):
                pending["sync_failed"] = (
                    result.get("error") or "تعذّر الاتصال بالسحابة")
            pending["rows"] = remaining
            self._log(
                f"🔄 أُعيدت محاولة {len(rows) - len(remaining)} صف "
                f"وبقي {len(remaining)} معلقة.")
        self._save_pending(pending)
        self.upload_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setText("⏹ إيقاف بعد الصف الحالي")
        upload_control.clear_stop()
        self._overlay.stop()
        QMessageBox.information(self, "الاستكمال", "تمت إعادة المحاولة.")

    def _clear_cloud(self):
        """مسح انتقائي لما يحدده المستخدم من بيانات السحابة."""
        dlg = ClearCloudDialog(self)
        if dlg.exec_() != QDialog.Accepted:
            return
        tables = dlg.selected_tables()
        if not tables:
            QMessageBox.information(self, "تنبيه", "لم تختر أي بيانات للمسح.")
            return
        reply = QMessageBox.question(
            self, "تأكيد المسح",
            f"سيتم حذف البيانات من الجداول التالية فقط:\n"
            f"{', '.join(tables)}\n\n"
            "المستخدمون وسائر البيانات لا تتأثر. لا يمكن التراجع. "
            "هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        try:
            dbm.defer_sync()
            with dbm.db.connect() as conn:
                conn.execute("PRAGMA foreign_keys = OFF")
                for table in tables:
                    try:
                        conn.execute(f"DELETE FROM {table}")
                    except Exception:
                        pass
                for table in tables:
                    try:
                        conn.execute(
                            "DELETE FROM sqlite_sequence WHERE name=?",
                            (table,))
                    except Exception:
                        pass
                conn.execute("PRAGMA foreign_keys = ON")
            result = dbm.commit_sync()
            self._log(f"🗑️ تم مسح المحدد: {', '.join(tables)} — {result}")
            QMessageBox.information(self, "تم", "تم مسح البيانات المحددة.")
        except Exception:
            self._log(traceback.format_exc())
            QMessageBox.critical(self, "خطأ", "تعذّر مسح البيانات المحددة.")


def main():
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setApplicationName("Excel Cloud Uploader")
    install_light(app)
    win = UploaderWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        input("\nPress Enter to exit...")
