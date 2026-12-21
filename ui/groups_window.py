# -*- coding: utf-8 -*-
from ui.daccord_theme import map_color
"""
============================================================
  groups_window.py  (عرض بعواميد طولية — Kanban Style)
  ----------------------------------------------------------
  🆕 التعديلات الأخيرة (إصلاح الألوان):
      • تجميع جميع أنماط البطاقة (بما فيها الأزرار) في النمط الشامل
        للبطاقة باستخدام #ObjectName لضمان التطبيق الفوري.
============================================================
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QMessageBox, QDialog, QLineEdit, QComboBox, QFormLayout,
    QScrollArea, QFrame, QCheckBox, QInputDialog,
    QGraphicsDropShadowEffect, QListWidget, QListWidgetItem,
    QSizePolicy, QApplication,
)

from services.group_service import group_service
from services.person_service import person_service

try:
    from services.team_service import team_service
    HAS_TEAM_SERVICE = True
except ImportError as e:
    HAS_TEAM_SERVICE = False
    team_service = None
    print(f"[groups_window] ⚠️ team_service غير متاح: {e}")

try:
    from ui.main_window_utils import apply_local_style
except ImportError:
    def apply_local_style(widget, css):
        widget.setStyleSheet(css)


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


COLUMN_COLORS = [
    {"header": "#2563EB", "bg": "#EFF6FF", "border": "#3B82F6"},
    {"header": "#10B981", "bg": "#ECFDF5", "border": "#34D399"},
    {"header": "#F59E0B", "bg": "#FFFBEB", "border": "#FBBF24"},
    {"header": "#8B5CF6", "bg": "#F5F3FF", "border": "#A78BFA"},
    {"header": "#EC4899", "bg": "#FDF2F8", "border": "#F9A8D4"},
    {"header": "#14B8A6", "bg": "#F0FDFA", "border": "#5EEAD4"},
    {"header": "#EF4444", "bg": "#FEF2F2", "border": "#FCA5A5"},
    {"header": "#6366F1", "bg": "#EEF2FF", "border": "#A5B4FC"},
    {"header": "#0EA5E9", "bg": "#F0F9FF", "border": "#7DD3FC"},
    {"header": "#84CC16", "bg": "#F7FEE7", "border": "#BEF264"},
]

COLUMN_WIDTH = 300


def _color_for_group(group):
    """يعيد لونًا ثابتًا للمجموعة بناءً على معرّفها."""
    try:
        gid = int(group.get("id"))
    except (TypeError, ValueError):
        gid = abs(hash(str(group.get("name") or ""))) & 0xFFFFFF
    return COLUMN_COLORS[gid % len(COLUMN_COLORS)]


def button_qss(bg, hover, pressed, padding="10px 18px", radius=8, obj_name=None):
    """دالة مساعدة لتوليد أنماط الأزرار (للنوافذ الأخرى)."""
    selector = f"QPushButton#{obj_name}" if obj_name else "QPushButton"
    return f"""
        {selector} {{
            background-color: {bg}; color: white; border: none;
            border-radius: {radius}px; padding: {padding};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        }}
        {selector}:hover {{ background-color: {hover}; }}
        {selector}:pressed {{ background-color: {pressed}; }}
        {selector}:disabled {{
            background-color: #CBD5E1; color: #94A3B8;
        }}
    """


def input_qss():
    return f"""
        QLineEdit, QComboBox {{
            background: white;
            border: 1px solid {COLORS['border']};
            border-radius: 6px;
            padding: 8px 12px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            color: {COLORS['text']};
            min-height: 22px;
        }}
        QLineEdit:focus, QComboBox:focus {{
            border: 2px solid {COLORS['primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 24px; }}
        QComboBox QAbstractItemView {{
            background: white;
            border: 1px solid {COLORS['border']};
            border-radius: 6px;
            selection-background-color: {COLORS['primary']};
            selection-color: white;
            padding: 4px;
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
            outline: none;
        }}
        QHeaderView::section {{
            background: {COLORS['primary']};
            color: white; padding: 10px 6px; border: none;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px; font-weight: bold;
        }}
        QTableWidget::item {{ padding: 6px; }}
        QTableWidget::item:selected {{
            background: {COLORS['primary']};
            color: white;
        }}
        QTableWidget::item:hover {{
            background: {COLORS['primary_light']};
            color: {COLORS['text']};
        }}
    """


# ============================================================
#  نافذة اختيار شخص (للمسؤول عن المجموعة)
# ============================================================
class PersonPickerDialog(QDialog):

    def __init__(self, parent=None, persons=None, current_id=None,
                 title="🔍  اختر المسؤول عن المجموعة"):
        super().__init__(parent)
        self.persons = list(persons or [])
        self.selected_id = current_id

        self.setWindowTitle(title)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")
        self.setMinimumSize(620, 640)
        self.resize(700, 700)

        self._header_title = title
        self._build_ui()
        self._apply_filter()
        self._select_current()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QLabel(self._header_title)
        header.setStyleSheet(f"""
            background-color: {COLORS['primary']};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(15)}px; font-weight: bold;
            padding: 16px 22px;
        """)
        header.setAlignment(Qt.AlignCenter)
        root.addWidget(header)

        body = QWidget()
        body.setStyleSheet(f"background: {COLORS['bg']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(18, 16, 18, 16)
        bl.setSpacing(10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "🔍  اكتب الاسم أو الرقم ID أو رقم السجل أو الهاتف..."
        )
        self.search_input.setStyleSheet(input_qss())
        self.search_input.setMinimumHeight(46)
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._apply_filter)
        self.search_input.returnPressed.connect(self._accept_if_possible)
        bl.addWidget(self.search_input)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            color: {COLORS['text_muted']};
            padding: 0 4px;
        """)
        bl.addWidget(self.status_lbl)

        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                background: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 10px;
                padding: 6px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(12)}px;
                color: {COLORS['text']};
                outline: none;
            }}
            QListWidget::item {{
                padding: 10px 12px;
                border-radius: 8px;
                margin: 2px 0;
            }}
            QListWidget::item:hover {{
                background: {COLORS['primary_light']};
            }}
            QListWidget::item:selected {{
                background: {COLORS['primary']};
                color: white;
            }}
        """)
        self.list_widget.itemDoubleClicked.connect(
            lambda _: self._accept_selection()
        )
        bl.addWidget(self.list_widget, 1)

        root.addWidget(body, 1)

        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background: white;
                border-top: 1px solid {COLORS['border']};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(18, 12, 18, 12)
        fl.setSpacing(10)
        fl.addStretch()

        clear_btn = QPushButton("🧹  بدون مسؤول")
        clear_btn.setObjectName("GroupMutedBtn")
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.setMinimumHeight(42)
        clear_btn.setStyleSheet(button_qss(
            COLORS["slate_400"], COLORS["slate_500"],
            COLORS["slate_700"], padding="10px 22px",
            obj_name="GroupMutedBtn"
        ))
        clear_btn.clicked.connect(self._clear_selection)
        fl.addWidget(clear_btn)

        cancel_btn = QPushButton("❌  إلغاء")
        cancel_btn.setObjectName("GroupCancelBtn")
        cancel_btn.setCursor(Qt.PointingHandCursor)
        cancel_btn.setMinimumHeight(42)
        cancel_btn.setStyleSheet(button_qss(
            COLORS["danger"], COLORS["danger_hover"],
            COLORS["danger_pressed"], padding="10px 22px",
            obj_name="GroupCancelBtn"
        ))
        cancel_btn.clicked.connect(self.reject)
        fl.addWidget(cancel_btn)

        ok_btn = QPushButton("✅  اختيار")
        ok_btn.setObjectName("GroupPrimaryBtn")
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.setMinimumHeight(42)
        ok_btn.setStyleSheet(button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="10px 28px",
            obj_name="GroupPrimaryBtn"
        ))
        ok_btn.clicked.connect(self._accept_selection)
        fl.addWidget(ok_btn)

        root.addWidget(footer)

    def _person_haystack(self, p):
        parts = [
            p.get("full_name") or "",
            str(p.get("id") or ""),
            p.get("registration_number") or "",
            p.get("phone") or "",
            p.get("alt_phone") or "",
            p.get("region") or "",
        ]
        return " ".join(s for s in parts if s).lower()

    def _apply_filter(self):
        term = self.search_input.text().strip().lower()

        self.list_widget.clear()
        shown = 0
        for p in self.persons:
            if term and term not in self._person_haystack(p):
                continue

            try:
                is_team = p.get("_is_team", False)
                name = p.get("full_name") or "-"
                if is_team:
                    name = f"⭐ {name}"
            except Exception:
                name = p.get("full_name") or "-"

            pid = p.get("id")
            phone = p.get("phone") or "-"
            region = p.get("region") or "-"

            txt = f"{name}   •   (#{pid})   •   📞 {phone}   •   📍 {region}"

            item = QListWidgetItem(txt)
            item.setData(Qt.UserRole, pid)
            self.list_widget.addItem(item)
            shown += 1

        total = len(self.persons)
        if term:
            self.status_lbl.setText(
                f"🔎  نتائج البحث: {shown} من {total}"
            )
        else:
            self.status_lbl.setText(f"👥  إجمالي المرشحين: {total}")

    def _select_current(self):
        if self.selected_id is None:
            return
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.UserRole) == self.selected_id:
                self.list_widget.setCurrentRow(i)
                self.list_widget.scrollToItem(item)
                return

    def _accept_if_possible(self):
        if self.list_widget.count() > 0:
            self._accept_selection()

    def _accept_selection(self):
        item = self.list_widget.currentItem()
        if not item:
            QMessageBox.information(self, "تنبيه",
                                    "اختر شخصًا من القائمة أولًا.")
            return
        self.selected_id = item.data(Qt.UserRole)
        self.accept()

    def _clear_selection(self):
        self.selected_id = None
        self.accept()


# ============================================================
#  نافذة إنشاء / تعديل مجموعة
# ============================================================
class GroupForm(QDialog):

    def __init__(self, parent=None, group_id=None):
        super().__init__(parent)
        self.group_id = group_id
        self.is_edit = group_id is not None
        self._original_responsible_id = None

        try:
            self._all_persons_raw = person_service.list_all_with_team_marker()
        except Exception:
            self._all_persons_raw = []

        self._all_persons = []
        self._team_empty = False
        self._team_filter_failed = False

        team_ids = self._load_team_ids_safe()

        if team_ids is None:
            self._team_filter_failed = True
            self._all_persons = list(self._all_persons_raw)
            self._team_empty = False
            print("[GroupForm] ⚠️ تعذّر قراءة الفريق العامل — السماح بكل الأشخاص مؤقتًا")
        else:
            self._all_persons = [
                p for p in self._all_persons_raw if p["id"] in team_ids
            ]
            self._team_empty = (len(self._all_persons) == 0)
            print(f"[GroupForm] 👥 أعضاء الفريق العامل: {len(team_ids)}")

        self.setWindowTitle("✏️  تعديل مجموعة" if self.is_edit else "➕  مجموعة جديدة")
        self.setMinimumSize(600, 520)
        self.resize(660, 560)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {COLORS['bg']};")

        self._build_ui()
        if self.is_edit:
            self._load()

    @staticmethod
    def _load_team_ids_safe():
        if HAS_TEAM_SERVICE and team_service is not None:
            if hasattr(team_service, "get_all_team_person_ids"):
                try:
                    ids = team_service.get_all_team_person_ids() or set()
                    return set(ids)
                except Exception as e:
                    print(f"[GroupForm] ⚠️ فشل استدعاء get_all_team_person_ids: {e}")

        try:
            from database.db_manager import db
            rows = db.fetch_all(
                "SELECT DISTINCT person_id FROM team_assignments "
                "WHERE is_active = 1 AND person_id IS NOT NULL"
            )
            ids = {
                int(r["person_id"]) for r in rows if r.get("person_id") is not None
            }
            return ids
        except Exception as e:
            print(f"[GroupForm] ⚠️ فشل الاستعلام المباشر: {e}")

        return None

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QLabel("✏️  تعديل مجموعة" if self.is_edit else "➕  مجموعة جديدة")
        header.setStyleSheet(f"""
            background-color: {COLORS['sidebar']};
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(16)}px; font-weight: bold;
            padding: 18px 25px;
        """)
        root.addWidget(header)

        body = QFrame()
        body.setStyleSheet(f"background: {COLORS['bg']};")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(25, 20, 25, 20)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)

        self.name_edit = QLineEdit()
        self.name_edit.setStyleSheet(input_qss())
        self.name_edit.setMinimumHeight(42)
        self.name_edit.setPlaceholderText("مثال: الطريق العام   أو   مجموعة محمد")
        form.addRow("اسم المجموعة *:", self.name_edit)

        self.desc_edit = QLineEdit()
        self.desc_edit.setStyleSheet(input_qss())
        self.desc_edit.setMinimumHeight(42)
        self.desc_edit.setPlaceholderText("وصف اختياري...")
        form.addRow("الوصف:", self.desc_edit)

        resp_wrap = QWidget()
        resp_wrap.setStyleSheet("background: transparent;")
        resp_lay = QHBoxLayout(resp_wrap)
        resp_lay.setContentsMargins(0, 0, 0, 0)
        resp_lay.setSpacing(6)

        self.resp_combo = QComboBox()
        self.resp_combo.setStyleSheet(input_qss())
        self.resp_combo.setMinimumHeight(42)

        if self._team_empty:
            self.resp_combo.addItem("⚠️  لا يوجد أعضاء في الفريق العامل حالياً", None)
            self.resp_combo.setEnabled(False)
        else:
            self.resp_combo.addItem("— بدون مسؤول —", None)
            for p in self._all_persons:
                try:
                    label = person_service.display_name_with_id(p)
                except Exception:
                    label = f"{p.get('full_name') or '-'}  (#{p.get('id')})"
                self.resp_combo.addItem(label, p["id"])
        resp_lay.addWidget(self.resp_combo, 1)

        self.pick_btn = QPushButton("🔍")
        self.pick_btn.setObjectName("GroupPickBtn")
        self.pick_btn.setCursor(Qt.PointingHandCursor)
        self.pick_btn.setFixedSize(42, 42)
        self.pick_btn.setToolTip("بحث سريع بالاسم أو الرقم ID")
        self.pick_btn.setStyleSheet(button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="4px", radius=6,
            obj_name="GroupPickBtn"
        ))
        self.pick_btn.clicked.connect(self._pick_responsible)
        if self._team_empty:
            self.pick_btn.setEnabled(False)
        resp_lay.addWidget(self.pick_btn)

        form.addRow("المسؤول عن المجموعة:", resp_wrap)

        if self._team_empty:
            warn = QLabel(
                "⚠️  المسؤول عن المجموعة عليه أن يكون من ضمن «الفريق العامل».\n"
                "لا يوجد حاليًا أي عضو في الفريق العامل.\n"
                "أضف أعضاء أولًا من صفحة «👔 الفريق العامل»."
            )
            warn.setWordWrap(True)
            warn.setStyleSheet(f"""
                background: #FEF2F2;
                color: {COLORS['danger_pressed']};
                border: 1px solid #FCA5A5;
                border-radius: 8px;
                padding: 12px 14px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                font-weight: bold;
            """)
            form.addRow("", warn)

        if self._team_filter_failed:
            warn2 = QLabel(
                "⚠️  تعذّر الوصول إلى «الفريق العامل».\n"
                "يُعرض حاليًا كل الأشخاص مؤقتًا. تحقّق من:\n"
                "  • وجود services/team_service.py\n"
                "  • وجود الدالة get_all_team_person_ids()\n"
                "  • وجود تعيينات نشطة في الفريق العامل"
            )
            warn2.setWordWrap(True)
            warn2.setStyleSheet(f"""
                background: #FEF3C7;
                color: {COLORS['warning_pressed']};
                border: 1px solid #FCD34D;
                border-radius: 8px;
                padding: 12px 14px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
            """)
            form.addRow("", warn2)

        hint = QLabel(
            "💡  المسؤول هو الشخص الذي سيتولّى دعوة أعضاء هذه المجموعة "
            "إلى الفعاليات. المسؤول عليه أن يكون من ضمن «الفريق العامل».\n"
            "⚠️  ملاحظة: كل شخص يمكن إضافته إلى مجموعة واحدة فقط."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(f"""
            background: {COLORS['primary_light']};
            color: {COLORS['primary_pressed']};
            border-radius: 8px;
            padding: 12px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
        """)
        form.addRow(hint)

        bl.addLayout(form)
        bl.addStretch()
        root.addWidget(body, 1)

        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background: {COLORS['card']};
                border-top: 1px solid {COLORS['border']};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 14, 20, 14)
        fl.addStretch()

        cancel = QPushButton("❌  إلغاء")
        cancel.setObjectName("GroupMutedBtn")
        cancel.setCursor(Qt.PointingHandCursor)
        cancel.setMinimumHeight(44)
        cancel.setStyleSheet(button_qss(
            "#94A3B8", "#CBD5E1", "#64748B", padding="10px 28px",
            obj_name="GroupMutedBtn"
        ))
        cancel.clicked.connect(self.reject)
        fl.addWidget(cancel)

        self.save_btn = QPushButton("💾  حفظ")
        self.save_btn.setObjectName("GroupPrimaryBtn")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.setMinimumHeight(44)
        self.save_btn.setStyleSheet(button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="10px 32px",
            obj_name="GroupPrimaryBtn"
        ))
        self.save_btn.clicked.connect(self.save)
        fl.addWidget(self.save_btn)

        root.addWidget(footer)

    def _pick_responsible(self):
        if self._team_empty:
            QMessageBox.information(
                self, "لا يوجد مرشحون",
                "لا يوجد أعضاء في الفريق العامل حالياً.\n"
                "أضف أعضاء من صفحة «👔 الفريق العامل» أولًا."
            )
            return

        current_id = self.resp_combo.currentData()
        dlg = PersonPickerDialog(
            self, persons=self._all_persons, current_id=current_id,
            title="🔍  اختر المسؤول عن المجموعة (من الفريق العامل)",
        )
        if dlg.exec_() != QDialog.Accepted:
            return

        pid = dlg.selected_id
        if pid is None:
            self.resp_combo.setCurrentIndex(0)
            return
        idx = self.resp_combo.findData(pid)
        if idx >= 0:
            self.resp_combo.setCurrentIndex(idx)

    def _load(self):
        g = group_service.get(self.group_id)
        if not g:
            QMessageBox.critical(self, "خطأ", "لم يتم العثور على المجموعة")
            self.reject()
            return
        self.name_edit.setText(g["name"] or "")
        self.desc_edit.setText(g.get("description") or "")

        rid = g.get("responsible_person_id")
        if rid:
            self._original_responsible_id = rid
            idx = self.resp_combo.findData(rid)
            if idx < 0:
                p = None
                for x in self._all_persons_raw:
                    if x["id"] == rid:
                        p = x
                        break
                if p is None:
                    try:
                        p = person_service.get(rid)
                    except Exception:
                        p = None

                if p:
                    label = (
                        f"⚠️  {p.get('full_name')}  (#{rid})  "
                        f"- خارج الفريق العامل حالياً"
                    )
                    self.resp_combo.addItem(label, rid)
                    self.resp_combo.setCurrentIndex(self.resp_combo.count() - 1)
            else:
                self.resp_combo.setCurrentIndex(idx)

    def save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "تنبيه", "اسم المجموعة مطلوب")
            self.name_edit.setFocus()
            return

        rid = self.resp_combo.currentData()

        if rid is not None:
            team_ids = self._load_team_ids_safe()
            if team_ids is not None and rid not in team_ids:
                if not (self.is_edit and self._original_responsible_id == rid):
                    QMessageBox.warning(
                        self, "تنبيه",
                        "المسؤول المختار ليس من ضمن «الفريق العامل».\n"
                        "أضفه إلى الفريق العامل أولًا من صفحة «👔 الفريق العامل»،\n"
                        "ثم أعد المحاولة."
                    )
                    return

        data = {
            "name": name,
            "description": self.desc_edit.text().strip() or None,
            "responsible_person_id": rid,
        }

        try:
            if self.is_edit:
                group_service.update(self.group_id, data)
            else:
                group_service.create(
                    name,
                    data["description"],
                    data["responsible_person_id"],
                )
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
            return

        QMessageBox.information(self, "تم", "✅ تم الحفظ بنجاح")
        self.accept()


# ============================================================
#  عمود مجموعة (Kanban Column)
# ============================================================
class GroupColumn(QFrame):

    def __init__(self, group, color_scheme, on_manage, on_edit,
                 on_delete, parent=None):
        super().__init__(parent)
        self.group = group
        self.colors = color_scheme
        self._on_manage = on_manage
        self._on_edit = on_edit
        self._on_delete = on_delete

        self.setObjectName("GroupColumnFrame")
        self.setFixedWidth(COLUMN_WIDTH)
        self.setMinimumHeight(420)
        self.setAttribute(Qt.WA_StyledBackground, True)

        # 🆕 تجميع جميع الأنماط في مكان واحد لضمان التطبيق الفوري
        apply_local_style(self, f"""
            #GroupColumnFrame {{
                background-color: #FFFFFF;
                border: 2px dashed {color_scheme['border']};
                border-radius: 14px;
            }}
            #GroupColumnHeader {{
                background-color: {color_scheme['header']};
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                border: none;
            }}
            #GroupColumnFooter {{
                background-color: {color_scheme['bg']};
                border: none;
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
            }}
            #GroupColumnName {{
                color: white;
                background: transparent;
                border: none;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(13)}px;
                font-weight: bold;
            }}
            #GroupColumnResp, #GroupColumnCount {{
                color: rgba(255,255,255,0.9);
                background: transparent;
                border: none;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(10)}px;
            }}
            #GroupManageBtn {{
                background-color: {color_scheme['header']};
                color: white; border: none;
                border-radius: 6px; padding: 6px 12px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            }}
            #GroupManageBtn:hover {{ background-color: {color_scheme['header']}; }}
            #GroupManageBtn:pressed {{ background-color: {color_scheme['header']}; }}
            #GroupEditBtn {{
                background-color: {COLORS['primary']};
                color: white; border: none; border-radius: 6px; padding: 4px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            }}
            #GroupEditBtn:hover {{ background-color: {COLORS['primary_hover']}; }}
            #GroupEditBtn:pressed {{ background-color: {COLORS['primary_pressed']}; }}
            #GroupDelBtn {{
                background-color: {COLORS['danger']};
                color: white; border: none; border-radius: 6px; padding: 4px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            }}
            #GroupDelBtn:hover {{ background-color: {COLORS['danger_hover']}; }}
            #GroupDelBtn:pressed {{ background-color: {COLORS['danger_pressed']}; }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── الهيدر ──
        header = QFrame()
        header.setObjectName("GroupColumnHeader")
        header.setAttribute(Qt.WA_StyledBackground, True)
        header.setFixedHeight(96)
        hl = QVBoxLayout(header)
        hl.setContentsMargins(14, 10, 14, 10)
        hl.setSpacing(2)

        name_lbl = QLabel(group.get("name") or "—")
        name_lbl.setObjectName("GroupColumnName")
        name_lbl.setWordWrap(True)
        hl.addWidget(name_lbl)

        resp = group.get("responsible_name") or "—"
        resp_lbl = QLabel(f"👤  {resp}")
        resp_lbl.setObjectName("GroupColumnResp")
        hl.addWidget(resp_lbl)

        count = group.get("members_count", 0)
        count_lbl = QLabel(f"👥  {count} عضو")
        count_lbl.setObjectName("GroupColumnCount")
        hl.addWidget(count_lbl)

        root.addWidget(header)

        # ── قائمة الأعضاء ──
        try:
            members = group_service.get_members(group["id"])
        except Exception:
            members = []

        self.members_list = QListWidget()
        apply_local_style(self.members_list, f"""
            QListWidget {{
                background: transparent;
                border: none;
                padding: 6px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(11)}px;
                outline: none;
            }}
            QListWidget::item {{
                background: {color_scheme['bg']};
                color: {COLORS['text']};
                border-radius: 8px;
                padding: 8px 10px;
                margin: 3px 2px;
            }}
            QListWidget::item:hover {{
                background: {color_scheme['border']};
                color: white;
            }}
        """)

        if not members:
            empty = QListWidgetItem("— لا يوجد أعضاء —")
            empty.setForeground(QColor(map_color(COLORS["text_light"])))
            empty.setTextAlignment(Qt.AlignCenter)
            self.members_list.addItem(empty)
        else:
            for m in members:
                try:
                    if person_service.is_team_member(m["id"]):
                        txt = f"⭐ {m['full_name']}"
                    else:
                        txt = m["full_name"]
                except Exception:
                    txt = m.get("full_name") or "—"

                region = m.get("region")
                if region:
                    txt += f"   •  📍 {region}"

                item = QListWidgetItem(txt)
                item.setData(Qt.UserRole, m["id"])
                self.members_list.addItem(item)

        root.addWidget(self.members_list, 1)

        # ── الفوتر ──
        footer = QFrame()
        footer.setObjectName("GroupColumnFooter")
        footer.setAttribute(Qt.WA_StyledBackground, True)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(8, 8, 8, 8)
        fl.setSpacing(5)

        manage_btn = QPushButton("👥 إدارة")
        manage_btn.setObjectName("GroupManageBtn")
        manage_btn.setCursor(Qt.PointingHandCursor)
        manage_btn.setMinimumHeight(34)
        manage_btn.clicked.connect(
            lambda: self._on_manage(self.group["id"])
        )
        fl.addWidget(manage_btn, 1)

        edit_btn = QPushButton("✏️")
        edit_btn.setObjectName("GroupEditBtn")
        edit_btn.setCursor(Qt.PointingHandCursor)
        edit_btn.setFixedSize(38, 34)
        edit_btn.setToolTip("تعديل بيانات المجموعة")
        edit_btn.clicked.connect(
            lambda: self._on_edit(self.group["id"])
        )
        fl.addWidget(edit_btn)

        del_btn = QPushButton("🗑️")
        del_btn.setObjectName("GroupDelBtn")
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.setFixedSize(38, 34)
        del_btn.setToolTip("حذف المجموعة")
        del_btn.clicked.connect(
            lambda: self._on_delete(self.group["id"])
        )
        fl.addWidget(del_btn)

        root.addWidget(footer)


# ============================================================
#  عمود «إضافة مجموعة جديدة»
# ============================================================
class AddGroupColumn(QFrame):

    def __init__(self, on_add, parent=None):
        super().__init__(parent)
        self._on_add = on_add

        self.setFixedWidth(COLUMN_WIDTH)
        self.setMinimumHeight(420)
        self.setObjectName("AddGroupColumn")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        btn = QPushButton("➕  مجموعة جديدة")
        btn.setObjectName("AddGroupButton")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        btn.clicked.connect(self._on_add)
        layout.addWidget(btn, 1)


# ============================================================
#  نافذة إدارة أعضاء مجموعة
# ============================================================
class GroupMembersDialog(QDialog):

    def __init__(self, parent=None, group_id=None):
        super().__init__(parent)
        self.group_id = group_id
        self.group = group_service.get(group_id) if group_id else None

        gname = self.group["name"] if self.group else "—"
        self.setWindowTitle(f"أعضاء المجموعة — {gname}")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background: {COLORS['bg']};")
        self.setMinimumSize(1000, 680)
        self.resize(1100, 750)
        try:
            self.showMaximized()
        except Exception:
            pass

        self._available_persons = []
        self._available_checkboxes = {}
        self._member_checkboxes = {}

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['purple']},
                    stop:1 {COLORS['primary']});
            }}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(24, 20, 24, 20)

        gname = self.group["name"] if self.group else "—"
        resp = self.group.get("responsible_name") or "—" if self.group else "—"

        col = QVBoxLayout()
        t = QLabel(f"👥  {gname}")
        t.setStyleSheet(f"""
            color: white; background: transparent;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(16)}px; font-weight: bold;
        """)
        col.addWidget(t)

        s = QLabel(f"المسؤول: {resp}")
        s.setStyleSheet(f"""
            color: rgba(255,255,255,0.85); background: transparent;
            font-family: "{FONT_FAMILY}"; font-size: {fs(11)}px;
        """)
        col.addWidget(s)

        note = QLabel("⚠️  يمكن إضافة كل شخص إلى مجموعة واحدة فقط.")
        note.setStyleSheet(f"""
            color: rgba(255,255,255,0.75); background: transparent;
            font-family: "{FONT_FAMILY}"; font-size: {fs(10)}px;
        """)
        col.addWidget(note)

        hl.addLayout(col, 1)
        root.addWidget(header)

        body = QWidget()
        body.setStyleSheet(f"background: {COLORS['bg']};")
        bl = QHBoxLayout(body)
        bl.setContentsMargins(20, 20, 20, 20)
        bl.setSpacing(16)

        # ── يمين: الأعضاء الحاليون ──
        members_card = QFrame()
        members_card.setStyleSheet(f"""
            QFrame {{
                background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        ml = QVBoxLayout(members_card)
        ml.setContentsMargins(14, 14, 14, 14)
        ml.setSpacing(10)

        m_header = QLabel("✅  أعضاء المجموعة الحاليون")
        m_header.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
            color: {COLORS['success_pressed']};
        """)
        ml.addWidget(m_header)

        m_select_row = QHBoxLayout()
        m_select_row.setSpacing(6)

        m_sel_all = QPushButton("☑️ الكل")
        m_sel_all.setObjectName("GroupMutedBtn")
        m_sel_all.setCursor(Qt.PointingHandCursor)
        m_sel_all.setStyleSheet(button_qss(
            COLORS["slate_400"], COLORS["slate_500"], COLORS["slate_700"],
            padding="7px 14px", radius=8, obj_name="GroupMutedBtn"
        ))
        m_sel_all.clicked.connect(self._select_all_members)
        m_select_row.addWidget(m_sel_all)

        m_unsel = QPushButton("❌ مسح")
        m_unsel.setObjectName("GroupMutedBtn")
        m_unsel.setCursor(Qt.PointingHandCursor)
        m_unsel.setStyleSheet(button_qss(
            COLORS["slate_400"], COLORS["slate_500"], COLORS["slate_700"],
            padding="7px 14px", radius=8, obj_name="GroupMutedBtn"
        ))
        m_unsel.clicked.connect(self._unselect_all_members)
        m_select_row.addWidget(m_unsel)
        m_select_row.addStretch()
        ml.addLayout(m_select_row)

        self.members_table = QTableWidget()
        self.members_table.setColumnCount(4)
        self.members_table.setHorizontalHeaderLabels(
            ["☑️", "الاسم", "الهاتف", "المنطقة"]
        )
        self.members_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.members_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.members_table.setCursor(Qt.PointingHandCursor)
        self.members_table.verticalHeader().setVisible(False)
        self.members_table.setStyleSheet(table_qss())
        mh = self.members_table.horizontalHeader()
        mh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        mh.setSectionResizeMode(1, QHeaderView.Interactive)
        mh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        mh.setSectionResizeMode(3, QHeaderView.Stretch)
        self.members_table.setColumnWidth(1, 200)
        self.members_table.cellClicked.connect(self._on_member_row_clicked)
        ml.addWidget(self.members_table, 1)

        remove_btn = QPushButton("➖  إزالة المحددين من المجموعة")
        remove_btn.setObjectName("GroupDangerBtn")
        remove_btn.setCursor(Qt.PointingHandCursor)
        remove_btn.setMinimumHeight(42)
        remove_btn.setStyleSheet(button_qss(
            COLORS["danger"], COLORS["danger_hover"],
            COLORS["danger_pressed"], padding="10px 20px",
            obj_name="GroupDangerBtn"
        ))
        remove_btn.clicked.connect(self._remove_selected)
        ml.addWidget(remove_btn)

        bl.addWidget(members_card, 3)

        # ── يسار: إضافة أعضاء ──
        add_card = QFrame()
        add_card.setStyleSheet(f"""
            QFrame {{
                background: white;
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
            }}
        """)
        al = QVBoxLayout(add_card)
        al.setContentsMargins(14, 14, 14, 14)
        al.setSpacing(10)

        a_header = QLabel("➕  إضافة أعضاء")
        a_header.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(13)}px; font-weight: bold;
            color: {COLORS['primary_pressed']};
        """)
        al.addWidget(a_header)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍  بحث بالاسم أو المنطقة...")
        self.search_input.setStyleSheet(input_qss())
        self.search_input.textChanged.connect(self._refresh_available)
        al.addWidget(self.search_input)

        a_select_row = QHBoxLayout()
        a_select_row.setSpacing(6)

        a_sel_all = QPushButton("☑️ الكل")
        a_sel_all.setObjectName("GroupMutedBtn")
        a_sel_all.setCursor(Qt.PointingHandCursor)
        a_sel_all.setStyleSheet(button_qss(
            COLORS["slate_400"], COLORS["slate_500"], COLORS["slate_700"],
            padding="7px 14px", radius=8, obj_name="GroupMutedBtn"
        ))
        a_sel_all.clicked.connect(self._select_all_available)
        a_select_row.addWidget(a_sel_all)

        a_unsel = QPushButton("❌ مسح")
        a_unsel.setObjectName("GroupMutedBtn")
        a_unsel.setCursor(Qt.PointingHandCursor)
        a_unsel.setStyleSheet(button_qss(
            COLORS["slate_400"], COLORS["slate_500"], COLORS["slate_700"],
            padding="7px 14px", radius=8, obj_name="GroupMutedBtn"
        ))
        a_unsel.clicked.connect(self._unselect_all_available)
        a_select_row.addWidget(a_unsel)
        a_select_row.addStretch()
        al.addLayout(a_select_row)

        self.available_table = QTableWidget()
        self.available_table.setColumnCount(4)
        self.available_table.setHorizontalHeaderLabels(
            ["☑️", "الاسم", "الهاتف", "المنطقة"]
        )
        self.available_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.available_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.available_table.setCursor(Qt.PointingHandCursor)
        self.available_table.verticalHeader().setVisible(False)
        self.available_table.setStyleSheet(table_qss())
        ah = self.available_table.horizontalHeader()
        ah.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(1, QHeaderView.Interactive)
        ah.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        ah.setSectionResizeMode(3, QHeaderView.Stretch)
        self.available_table.setColumnWidth(1, 200)
        self.available_table.cellClicked.connect(self._on_available_row_clicked)
        al.addWidget(self.available_table, 1)

        add_sel = QPushButton("➕  إضافة المحددين")
        add_sel.setObjectName("GroupPrimaryBtn")
        add_sel.setCursor(Qt.PointingHandCursor)
        add_sel.setMinimumHeight(42)
        add_sel.setStyleSheet(button_qss(
            COLORS["success"], COLORS["success_hover"],
            COLORS["success_pressed"], padding="10px 20px",
            obj_name="GroupPrimaryBtn"
        ))
        add_sel.clicked.connect(self._add_selected)
        al.addWidget(add_sel)

        add_all = QPushButton("➕  إضافة كل المعروضين")
        add_all.setObjectName("GroupPrimaryBtn")
        add_all.setCursor(Qt.PointingHandCursor)
        add_all.setMinimumHeight(42)
        add_all.setStyleSheet(button_qss(
            COLORS["primary"], COLORS["primary_hover"],
            COLORS["primary_pressed"], padding="10px 20px",
            obj_name="GroupPrimaryBtn"
        ))
        add_all.clicked.connect(self._add_all_visible)
        al.addWidget(add_all)

        add_region = QPushButton("🌍  إضافة كل من في منطقة...")
        add_region.setObjectName("GroupPrimaryBtn")
        add_region.setCursor(Qt.PointingHandCursor)
        add_region.setMinimumHeight(42)
        add_region.setStyleSheet(button_qss(
            COLORS["warning"], COLORS["warning_hover"],
            COLORS["warning_pressed"], padding="10px 20px",
            obj_name="GroupPrimaryBtn"
        ))
        add_region.clicked.connect(self._add_region)
        al.addWidget(add_region)

        bl.addWidget(add_card, 2)
        root.addWidget(body, 1)

        footer = QFrame()
        footer.setStyleSheet(f"""
            QFrame {{
                background: white;
                border-top: 1px solid {COLORS['border']};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 12, 20, 12)

        self.selection_lbl = QLabel("")
        self.selection_lbl.setStyleSheet(f"""
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px; font-weight: bold;
            color: {COLORS['primary_pressed']};
            background-color: {COLORS['primary_light']};
            border-radius: 8px; padding: 6px 14px;
        """)
        fl.addWidget(self.selection_lbl)
        fl.addStretch()

        close_btn = QPushButton("إغلاق")
        close_btn.setObjectName("GroupMutedBtn")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setMinimumHeight(42)
        close_btn.setStyleSheet(button_qss(
            "#94A3B8", "#CBD5E1", "#64748B", padding="10px 30px",
            obj_name="GroupMutedBtn"
        ))
        close_btn.clicked.connect(self.accept)
        fl.addWidget(close_btn)

        root.addWidget(footer)

    def refresh(self):
        self._refresh_members()
        self._refresh_available()
        self._update_selection_label()

    def _refresh_members(self):
        try:
            members = group_service.get_members(self.group_id)
        except Exception:
            members = []

        self.members_table.blockSignals(True)
        self.members_table.clearContents()
        self.members_table.setRowCount(0)
        self._member_checkboxes = {}

        for m in members:
            r = self.members_table.rowCount()
            self.members_table.insertRow(r)

            chk = QCheckBox()
            chk.setStyleSheet(
                "QCheckBox::indicator { width: 20px; height: 20px; }"
            )
            chk.stateChanged.connect(self._update_selection_label)

            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setAlignment(Qt.AlignCenter)
            wl.addWidget(chk)
            self.members_table.setCellWidget(r, 0, wrap)
            self._member_checkboxes[r] = (chk, m["id"])

            try:
                if person_service.is_team_member(m["id"]):
                    name_disp = f"⭐ {m['full_name']}"
                else:
                    name_disp = m["full_name"]
            except Exception:
                name_disp = m["full_name"]

            values = [name_disp, m.get("phone") or "—", m.get("region") or "—"]
            for c, val in enumerate(values, start=1):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(
                    Qt.AlignRight | Qt.AlignVCenter if c == 1
                    else Qt.AlignCenter
                )
                item.setData(Qt.UserRole, m["id"])
                self.members_table.setItem(r, c, item)

        self.members_table.blockSignals(False)

    def _refresh_available(self):
        try:
            all_in_groups = group_service.all_member_ids()
        except Exception:
            all_in_groups = set()

        term = self.search_input.text().strip().lower()
        try:
            all_persons = person_service.list_all_with_team_marker()
        except Exception:
            all_persons = []

        filtered = []
        for p in all_persons:
            if p["id"] in all_in_groups:
                continue
            if term:
                name = (p.get("full_name") or "").lower()
                region = (p.get("region") or "").lower()
                phone = (p.get("phone") or "").lower()
                if term not in name and term not in region and term not in phone:
                    continue
            filtered.append(p)

        self._available_persons = filtered

        self.available_table.blockSignals(True)
        self.available_table.clearContents()
        self.available_table.setRowCount(0)
        self._available_checkboxes = {}

        for p in filtered:
            r = self.available_table.rowCount()
            self.available_table.insertRow(r)

            chk = QCheckBox()
            chk.setStyleSheet(
                "QCheckBox::indicator { width: 20px; height: 20px; }"
            )
            chk.stateChanged.connect(self._update_selection_label)

            wrap = QWidget()
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setAlignment(Qt.AlignCenter)
            wl.addWidget(chk)
            self.available_table.setCellWidget(r, 0, wrap)
            self._available_checkboxes[r] = (chk, p["id"])

            try:
                is_team = p.get("_is_team", False)
                name_disp = f"⭐ {p['full_name']}" if is_team else p["full_name"]
            except Exception:
                name_disp = p.get("full_name") or "—"

            values = [name_disp, p.get("phone") or "—", p.get("region") or "—"]
            for c, val in enumerate(values, start=1):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(
                    Qt.AlignRight | Qt.AlignVCenter if c == 1
                    else Qt.AlignCenter
                )
                item.setData(Qt.UserRole, p["id"])
                self.available_table.setItem(r, c, item)

        self.available_table.blockSignals(False)
        self._update_selection_label()

    def _on_available_row_clicked(self, row, col):
        if col == 0:
            return
        if row not in self._available_checkboxes:
            return
        chk, _ = self._available_checkboxes[row]
        chk.setChecked(not chk.isChecked())

    def _on_member_row_clicked(self, row, col):
        if col == 0:
            return
        if row not in self._member_checkboxes:
            return
        chk, _ = self._member_checkboxes[row]
        chk.setChecked(not chk.isChecked())

    def _select_all_available(self):
        for chk, _ in self._available_checkboxes.values():
            chk.setChecked(True)
        self._update_selection_label()

    def _unselect_all_available(self):
        for chk, _ in self._available_checkboxes.values():
            chk.setChecked(False)
        self._update_selection_label()

    def _select_all_members(self):
        for chk, _ in self._member_checkboxes.values():
            chk.setChecked(True)
        self._update_selection_label()

    def _unselect_all_members(self):
        for chk, _ in self._member_checkboxes.values():
            chk.setChecked(False)
        self._update_selection_label()

    def _get_selected_available_ids(self):
        return [pid for chk, pid in self._available_checkboxes.values()
                if chk.isChecked()]

    def _get_selected_member_ids(self):
        return [pid for chk, pid in self._member_checkboxes.values()
                if chk.isChecked()]

    def _update_selection_label(self):
        n_add = len(self._get_selected_available_ids())
        n_rm = len(self._get_selected_member_ids())
        self.selection_lbl.setText(
            f"☑️  للإضافة: {n_add}    |    ✂️  للإزالة: {n_rm}"
        )

    def _remove_selected(self):
        ids = self._get_selected_member_ids()
        if not ids:
            QMessageBox.information(self, "تنبيه", "لم تختر أي عضو للإزالة.")
            return
        if QMessageBox.question(
            self, "تأكيد", f"إزالة {len(ids)} عضوًا من المجموعة؟",
            QMessageBox.Yes | QMessageBox.No
        ) != QMessageBox.Yes:
            return
        for pid in ids:
            try:
                group_service.remove_member(self.group_id, pid)
            except Exception:
                pass
        self.refresh()

    def _add_selected(self):
        ids = self._get_selected_available_ids()
        if not ids:
            QMessageBox.information(self, "تنبيه", "لم تختر أي شخص للإضافة.")
            return

        ok, errors = 0, []
        for pid in ids:
            try:
                group_service.add_member(self.group_id, pid)
                ok += 1
            except Exception as e:
                errors.append(str(e))

        self.refresh()

        msg = f"✅  تمت إضافة {ok} شخصًا."
        if errors:
            msg += "\n\n⚠️  تعذّر إضافة:\n" + "\n".join(errors[:5])
            if len(errors) > 5:
                msg += f"\n... و{len(errors) - 5} خطأ آخر."
        QMessageBox.information(self, "تم", msg)

    def _add_all_visible(self):
        ids = [p["id"] for p in self._available_persons]
        if not ids:
            QMessageBox.information(self, "تنبيه", "لا يوجد أشخاص معروضون.")
            return
        if QMessageBox.question(
            self, "تأكيد", f"إضافة {len(ids)} شخصًا إلى المجموعة؟",
            QMessageBox.Yes | QMessageBox.No
        ) != QMessageBox.Yes:
            return

        ok, fail = group_service.add_members(self.group_id, ids)
        self.refresh()

        msg = f"✅  تمت إضافة {ok}."
        if fail:
            msg += f"\n⚠️  فشل {fail} (قد يكونون في مجموعات أخرى)."
        QMessageBox.information(self, "تم", msg)

    def _add_region(self):
        try:
            all_persons = person_service.list_all()
        except Exception:
            all_persons = []
        regions = sorted({(p.get("region") or "").strip()
                          for p in all_persons if p.get("region")})
        if not regions:
            QMessageBox.information(self, "تنبيه", "لا توجد مناطق مسجّلة.")
            return
        region, ok = QInputDialog.getItem(
            self, "إضافة منطقة", "اختر المنطقة:", regions, 0, False
        )
        if not ok or not region:
            return

        try:
            all_in_groups = group_service.all_member_ids()
        except Exception:
            all_in_groups = set()

        ids = [p["id"] for p in all_persons
               if (p.get("region") or "").strip() == region
               and p["id"] not in all_in_groups]

        if not ids:
            QMessageBox.information(
                self, "تنبيه",
                f"لا يوجد أشخاص غير مرتبطين بمجموعة في «{region}»."
            )
            return

        if QMessageBox.question(
            self, "تأكيد",
            f"إضافة {len(ids)} شخصًا من «{region}» إلى المجموعة؟",
            QMessageBox.Yes | QMessageBox.No
        ) != QMessageBox.Yes:
            return

        ok_n, fail = group_service.add_members(self.group_id, ids)
        self.refresh()
        msg = f"✅  تمت إضافة {ok_n} شخصًا."
        if fail:
            msg += f"\n⚠️  فشل {fail}."
        QMessageBox.information(self, "تم", msg)


# ============================================================
#  الصفحة الرئيسية للمجموعات (Kanban Board)
# ============================================================
class GroupsWindow(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background: {COLORS['bg']};")
        
        # 🆕 أنماط أزرار شريط الأدوات العلوي (جديدة، تحديث)
        apply_local_style(self, f"""
            #GroupNewBtn {{
                background-color: {COLORS['success']};
                color: white; border: none; border-radius: 8px; padding: 12px 22px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            }}
            #GroupNewBtn:hover {{ background-color: {COLORS['success_hover']}; }}
            #GroupNewBtn:pressed {{ background-color: {COLORS['success_pressed']}; }}
            
            #GroupRefreshBtn {{
                background-color: {COLORS['warning']};
                color: white; border: none; border-radius: 8px; padding: 12px 22px;
                font-family: "{FONT_FAMILY}"; font-size: {fs(12)}px; font-weight: bold;
            }}
            #GroupRefreshBtn:hover {{ background-color: {COLORS['warning_hover']}; }}
            #GroupRefreshBtn:pressed {{ background-color: {COLORS['warning_pressed']}; }}
        """)

        self._build_ui()
        self.refresh()
        self._apply_theme_styles()

    def _apply_theme_styles(self):
        """إعادة تلوين أنماط الصفحة حسب الثيم (الأزرق/الداكن)."""
        try:
            from ui import theme_manager
            if theme_manager.current() == "light":
                return
            from ui.themes.core import theme_bridge
            from ui.cmd_theme import _ORIGINAL_SET_STYLE_SHEET
            if _ORIGINAL_SET_STYLE_SHEET is None:
                return
            for widget in self.findChildren(QWidget) + [self]:
                qss = widget.styleSheet()
                if qss:
                    _ORIGINAL_SET_STYLE_SHEET(
                        widget, theme_bridge.remap_style(qss))
        except Exception:
            pass

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        new_btn = QPushButton("➕  مجموعة جديدة")
        new_btn.setObjectName("GroupNewBtn")
        new_btn.setCursor(Qt.PointingHandCursor)
        new_btn.setMinimumHeight(44)
        new_btn.clicked.connect(self.add_group)
        toolbar.addWidget(new_btn)

        refresh_btn = QPushButton("🔄  تحديث")
        refresh_btn.setObjectName("GroupRefreshBtn")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.setMinimumHeight(44)
        refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(refresh_btn)

        toolbar.addStretch()

        self.counter_lbl = QLabel("")
        self.counter_lbl.setStyleSheet(f"""
            background-color: {COLORS['primary_light']};
            color: {COLORS['primary_pressed']};
            border-radius: 8px;
            padding: 8px 18px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(12)}px;
            font-weight: bold;
        """)
        toolbar.addWidget(self.counter_lbl)

        layout.addLayout(toolbar)

        info_card = QFrame()
        info_card.setStyleSheet(f"""
            QFrame {{
                background: {COLORS['primary_light']};
                border-radius: 10px;
            }}
        """)
        il = QHBoxLayout(info_card)
        il.setContentsMargins(18, 10, 18, 10)
        icon = QLabel("💡")
        icon.setStyleSheet(f"font-size: {fs(18)}px; background: transparent;")
        il.addWidget(icon)
        tip = QLabel(
            "كل مجموعة تُعرض كعمود بلون مميز. "
            "استخدم زر «👥 إدارة» لإضافة أعضاء، أو «➕ مجموعة جديدة» لإنشاء عمود آخر. "
            "⚠️  المسؤول عن المجموعة عليه أن يكون من «الفريق العامل». "
            "⚠️  كل شخص يمكن أن يكون في مجموعة واحدة فقط."
        )
        tip.setWordWrap(True)
        tip.setStyleSheet(f"""
            color: {COLORS['primary_pressed']};
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            background: transparent;
        """)
        il.addWidget(tip, 1)
        layout.addWidget(info_card)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background: {COLORS['bg']};
            }}
            QScrollBar:horizontal {{
                background: {COLORS['bg']};
                height: 12px;
                border-radius: 6px;
                margin: 4px;
            }}
            QScrollBar::handle:horizontal {{
                background: {COLORS['text_light']};
                border-radius: 6px;
                min-width: 40px;
            }}
            QScrollBar::handle:horizontal:hover {{
                background: {COLORS['text_muted']};
            }}
            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {{
                width: 0px;
            }}
            QScrollBar:vertical {{
                background: {COLORS['bg']};
                width: 12px;
                border-radius: 6px;
                margin: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {COLORS['text_light']};
                border-radius: 6px;
                min-height: 40px;
            }}
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

        self.container = QWidget()
        self.container.setStyleSheet(f"background: {COLORS['bg']};")
        self.cols_layout = QHBoxLayout(self.container)
        self.cols_layout.setContentsMargins(8, 8, 8, 8)
        self.cols_layout.setSpacing(16)
        self.cols_layout.setAlignment(Qt.AlignLeft | Qt.AlignTop)

        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll, 1)

    def refresh(self):
        try:
            self.container.setUpdatesEnabled(False)
        except Exception:
            pass

        try:
            # ── مسح الأعمدة القديمة ──
            while self.cols_layout.count():
                item = self.cols_layout.takeAt(0)
                w = item.widget()
                if w:
                    w.hide()
                    w.setParent(None)
                    w.deleteLater()

            try:
                groups = group_service.list_all()
            except Exception as e:
                import traceback
                traceback.print_exc()
                QMessageBox.warning(self, "تنبيه", f"تعذّر التحديث:\n{e}")
                return

            # اللون يُشتق من id المجموعة → ثابت مدى حياتها
            for g in groups:
                color = _color_for_group(g)
                col = GroupColumn(
                    g, color,
                    on_manage=self._open_members,
                    on_edit=self._edit_by_id,
                    on_delete=self._delete_by_id,
                )
                self.cols_layout.addWidget(col)

            add_col = AddGroupColumn(on_add=self.add_group)
            self.cols_layout.addWidget(add_col)

            n_cols = len(groups) + 1
            total_w = n_cols * COLUMN_WIDTH + (n_cols + 1) * 16 + 40
            self.container.setMinimumWidth(total_w)

            self.counter_lbl.setText(f"📋  عدد المجموعات: {len(groups)}")
        finally:
            try:
                self.container.setUpdatesEnabled(True)
                self.container.update()
                # إعادة تطبيق الـ stylesheet على الحاوية الرئيسية
                self.setStyleSheet(self.styleSheet())
                QApplication.processEvents()
                self._apply_theme_styles()
            except Exception:
                pass

    def add_group(self):
        dlg = GroupForm(self)
        if dlg.exec_() == QDialog.Accepted:
            self.refresh()

    def _edit_by_id(self, gid):
        dlg = GroupForm(self, group_id=gid)
        if dlg.exec_() == QDialog.Accepted:
            self.refresh()

    def _delete_by_id(self, gid):
        g = group_service.get(gid)
        if not g:
            return
        if QMessageBox.question(
            self, "تأكيد الحذف",
            f"حذف مجموعة «{g['name']}»؟\n"
            "(لن تُحذف بيانات الأشخاص، فقط العضوية)",
            QMessageBox.Yes | QMessageBox.No
        ) != QMessageBox.Yes:
            return
        try:
            group_service.delete(gid)
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))

    def _open_members(self, gid):
        dlg = GroupMembersDialog(self, group_id=gid)
        dlg.exec_()
        self.refresh()