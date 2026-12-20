# -*- coding: utf-8 -*-
"""
family_map3d_page.py — صفحة خريطة العائلات والعلاقات ثلاثية الأبعاد.

تعرض بيانات البرنامج الحقيقية داخل QWebEngineView باستخدام Three.js محلي،
وتستدعي نافذة ملف الشخص الموجودة عند الضغط على أي نقطة.
"""

import json
from pathlib import Path

from PyQt5.QtCore import Qt, QObject, QUrl, pyqtSlot
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QMessageBox, QDialog, QGridLayout, QColorDialog, QCheckBox,
)
from PyQt5.QtGui import QColor

try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings
    from PyQt5.QtWebChannel import QWebChannel
    HAS_WEBENGINE = True
except ImportError:
    QWebEngineView = None
    QWebChannel = None
    QWebEngineSettings = None
    HAS_WEBENGINE = False

from ui.main_window_utils import COLORS, apply_local_style
from ui.main_window_styles import button_qss
from services.family_map_adapter import (
    build_scene_data, STATUS_LABELS, RELATION_LABELS,
)

try:
    from services import zahle_local_service as zahle_service
    HAS_ZAHLE = True
except Exception:
    zahle_service = None
    HAS_ZAHLE = False

ASSETS = Path(__file__).resolve().parent / "family_map3d" / "assets"
SETTINGS_PATH = Path(__file__).resolve().parent.parent / "family_map_settings.json"

DEFAULT_PERSON_COLORS = {
    "team": "#F59E0B",
    "single_male": "#3B82F6",     # أعزب — أزرق
    "married_male": "#10B981",    # متزوج — أخضر
    "single_female": "#EC4899",   # عزباء — زهري
    "married_female": "#8B5CF6",  # متزوجة — أرجواني
    "single": "#3B82F6", "married": "#10B981",
    "divorced": "#F97316", "widowed": "#A855F7",
    "male": "#0EA5E9", "female": "#EC4899", "other": "#94A3B8",
}
DEFAULT_RELATION_COLORS = {
    "parent": "#10B981", "father": "#059669", "mother": "#14B8A6",
    "son": "#22C55E", "daughter": "#4ADE80", "brother": "#3B82F6",
    "sister": "#60A5FA", "grandfather": "#0F766E", "grandmother": "#2DD4BF",
    "grandson": "#84CC16", "granddaughter": "#A3E635",
    "uncle": "#F59E0B", "aunt": "#FBBF24", "cousin": "#FB923C",
    "nephew": "#F97316", "niece": "#FDBA74", "sibling": "#3B82F6",
    "spouse": "#EF4444", "influence": "#8B5CF6", "family": "#065F46",
}

DEFAULT_FAMILY_COLORS = [
    "#0EA5E9", "#F59E0B", "#EC4899", "#8B5CF6",
    "#10B981", "#EF4444", "#14B8A6", "#F97316",
]


def load_settings() -> dict:
    data = {
        "person_colors": dict(DEFAULT_PERSON_COLORS),
        "relation_colors": dict(DEFAULT_RELATION_COLORS),
    }
    try:
        if SETTINGS_PATH.exists():
            raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key in ("person_colors", "relation_colors"):
                    if isinstance(raw.get(key), dict):
                        data[key].update(raw[key])
    except Exception as exc:
        print(f"[family_map3d] settings: {exc}")
    return data


def save_settings(data: dict) -> bool:
    try:
        SETTINGS_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except Exception as exc:
        print(f"[family_map3d] save settings: {exc}")
        return False


class _Bridge(QObject):
    """جسر محدود جدًا: لا يسمح بتنفيذ Python عام من JavaScript."""

    def __init__(self, page):
        super().__init__()
        self.page = page

    @pyqtSlot(result=str)
    def getSceneData(self):
        return json.dumps(self.page.scene_data(), ensure_ascii=False)

    @pyqtSlot(int)
    def openPerson(self, person_id):
        self.page.open_person(person_id)


def _contrast_text(hex_color):
    """نص أسود على الألوان الفاتحة وأبيض على الألوان الداكنة."""
    color = QColor(hex_color)
    if not color.isValid():
        return "#FFFFFF"
    lightness = (0.299 * color.red() + 0.587 * color.green()
                 + 0.114 * color.blue())
    return "#000000" if lightness > 150 else "#FFFFFF"


class ColorsDialog(QDialog):
    """تعديل ألوان تصنيفات الأشخاص وأنواع العلاقات: 4 ألوان في كل صف."""

    COLUMNS = 4

    def __init__(self, parent, settings):
        super().__init__(parent)
        self.setWindowTitle("🎨 ألوان الخريطة")
        try:
            from ui import theme_manager
            dark = theme_manager.current() in ("dark", "daccord")
        except Exception:
            dark = False
        text_color = "#FFFFFF" if dark else "#111827"
        panel = "#1F2937" if dark else "#FFFFFF"
        border = "#4B5563" if dark else "#CBD5E1"
        self.setStyleSheet(f"""
            QDialog {{ background:{panel}; color:{text_color}; }}
            QLabel {{ color:{text_color}; font-weight:bold; }}
            QPushButton {{
                color:{text_color}; background:transparent;
                border:1px solid {border}; border-radius:6px; padding:5px;
            }}
        """)
        self.settings = {
            "person_colors": dict(settings["person_colors"]),
            "relation_colors": dict(settings["relation_colors"]),
        }
        grid = QGridLayout(self)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        row = self._add_group(
            grid, 0, "تصنيف الشخص", STATUS_LABELS,
            self.settings["person_colors"], "person_colors", "#10B981")
        row = self._add_group(
            grid, row + 1, "نوع العلاقة", RELATION_LABELS,
            self.settings["relation_colors"], "relation_colors", "#F59E0B")
        save = QPushButton("💾 حفظ")
        save.clicked.connect(self.accept)
        grid.addWidget(save, row + 1, 0, 1, self.COLUMNS * 2)

    def _add_group(self, grid, start_row, heading, labels, values,
                   group, fallback):
        title = QLabel(heading)
        grid.addWidget(title, start_row, 0, 1, self.COLUMNS * 2)
        row = start_row + 1
        for index, (key, label) in enumerate(labels.items()):
            column = (index % self.COLUMNS) * 2
            if index and index % self.COLUMNS == 0:
                row += 1
            grid.addWidget(QLabel(label), row, column)
            value = values.get(key, fallback)
            button = QPushButton(value)
            button.setStyleSheet(
                f"background:{value};color:{_contrast_text(value)};"
                "border-radius:6px;padding:5px;")
            button.clicked.connect(
                lambda _, k=key, b=button: self._pick(group, k, b))
            grid.addWidget(button, row, column + 1)
        return row + 1

    def _pick(self, group, key, button):
        color = QColorDialog.getColor(
            QColor(self.settings[group].get(key, "#10B981")), self)
        if color.isValid():
            value = color.name()
            self.settings[group][key] = value
            button.setText(value)
            button.setStyleSheet(
                f"background:{value};color:{_contrast_text(value)};"
                "border-radius:6px;padding:5px;")

    def values(self):
        return self.settings


class FamilyMap3DPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.data = build_scene_data()
        self.person_ids = set()
        for family in self.data["families"]:
            for registry in family["registries"]:
                for person in registry["people"]:
                    self.person_ids.add(person["id"])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        bar = QWidget()
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(10, 6, 10, 6)
        bar_layout.setSpacing(8)
        self.info_lbl = QLabel(
            f"🌐 العائلات: {self.data['stats']['families']} | "
            f"الأشخاص: {self.data['stats']['people']} | "
            f"العلاقات: {self.data['stats']['relationships']}")
        apply_local_style(self.info_lbl, f"""
            font-family: "{COLORS.get('font_family', 'Segoe UI')}";
            font-size: 12px; font-weight: bold; color: {COLORS['text']};
        """)
        bar_layout.addWidget(self.info_lbl)

        reload_btn = QPushButton("🔄 تحديث البيانات")
        reload_btn.setCursor(Qt.PointingHandCursor)
        reload_btn.clicked.connect(self.reload_data)
        colors_btn = QPushButton("🎨 ألوان الخريطة")
        colors_btn.setCursor(Qt.PointingHandCursor)
        colors_btn.clicked.connect(self._edit_colors)
        for button, color in ((reload_btn, "primary"), (colors_btn, "purple")):
            apply_local_style(button, button_qss(
                COLORS[color], COLORS[color + "_hover"],
                COLORS[color + "_pressed"], padding="7px 12px"))
            bar_layout.addWidget(button)
        if HAS_ZAHLE:
            self.zahle_chk = QCheckBox("📄 إظهار زحلة")
            self.zahle_chk.setCursor(Qt.PointingHandCursor)
            self.zahle_chk.setToolTip("إظهار صفوف صفحة بيانات زحلة في المشهد")
            self.zahle_chk.stateChanged.connect(self._on_zahle_toggle)
            apply_local_style(
                self.zahle_chk, f"color:{COLORS['text']};font-weight:bold;")
            bar_layout.addWidget(self.zahle_chk)
        bar_layout.addStretch()
        layout.addWidget(bar)

        if HAS_WEBENGINE:
            self.web = QWebEngineView()
            try:
                self.web.settings().setAttribute(
                    QWebEngineSettings.LocalContentCanAccessFileUrls, True)
                self.web.settings().setAttribute(
                    QWebEngineSettings.LocalContentCanAccessRemoteUrls, False)
            except Exception:
                pass
            self._channel = QWebChannel()
            self._bridge = _Bridge(self)
            self._channel.registerObject("bridge", self._bridge)
            self.web.page().setWebChannel(self._channel)
            self.web.loadFinished.connect(self._inject_scene_data)
            self.web.setUrl(QUrl.fromLocalFile(str(ASSETS / "index.html")))
            layout.addWidget(self.web, 1)
        else:
            self.web = None
            fallback = QLabel("⚠️ QtWebEngine غير متاح — لا يمكن عرض الخريطة ثلاثية الأبعاد.")
            apply_local_style(fallback, f"color: {COLORS['danger']}; padding: 20px;")
            layout.addWidget(fallback, 1)

    def _on_zahle_toggle(self):
        if self.web is not None:
            self.web.reload()

    def _inject_scene_data(self, ok=True):
        """حقن البيانات مباشرة في الصفحة (يتجنب تحويلات QWebChannel)."""
        if not ok or self.web is None:
            return
        try:
            payload = json.dumps(self.scene_data(), ensure_ascii=False)
            script = (
                "window.SCENE_DATA = " + payload + ";"
                "if (window.startScene) { window.startScene(); }"
            )
            self.web.page().runJavaScript(script)
        except Exception as exc:
            print(f"[family_map3d] inject data failed: {exc}")

    def scene_data(self) -> dict:
        settings = load_settings()
        try:
            from ui import theme_manager
            dark = theme_manager.current() in ("dark", "daccord")
        except Exception:
            dark = False
        theme = {
            "panel": COLORS.get("card", "#FFFFFF"),
            "text": COLORS.get("text", "#1E2A3A"),
            "border": COLORS.get("border", "#CBD5E1"),
            "bg": COLORS.get("bg", "#F1F5F9"),
            "accent": COLORS.get("primary", "#065F46"),
        }
        theme["legend_title"] = "#FFFFFF" if dark else "#000000"
        theme["legend_border"] = "rgba(212,175,55,.6)"
        theme["legend_bg"] = (
            "linear-gradient(135deg, rgba(17,24,39,.9), rgba(6,78,59,.75))"
            if dark else
            "linear-gradient(135deg, rgba(255,255,255,.93), rgba(241,245,249,.85))"
        )
        if dark:
            theme.update({
                "panel": "#111827", "text": "#F9FAFB",
                "border": "#374151", "bg": "#0B1220",
                "accent": "#34D399",
            })
        result = dict(self.data)
        person_colors = settings["person_colors"]
        result["config"] = {
            "person_colors": person_colors,
            "relation_colors": settings["relation_colors"],
            "family_colors": DEFAULT_FAMILY_COLORS,
            "zahle_color": "#FBBF24",
            "theme": theme,
        }
        if HAS_ZAHLE and getattr(self, "zahle_chk", None) and \
                self.zahle_chk.isChecked():
            try:
                rows = zahle_service.map_rows(500)
            except Exception as exc:
                print(f"[family_map3d] zahle rows: {exc}")
                rows = []
            result["zahle_people"] = [
                {
                    "id": f"z{row['id']}",
                    "name": f"{row['c1'] or ''} {row['c2'] or ''}".strip(),
                    "region": row["c10"] or "",
                    "status": "zahle",
                    "status_label": "بيانات زحلة",
                }
                for row in rows
            ]
            result["status_labels"] = dict(result.get("status_labels") or {})
            result["status_labels"]["zahle"] = "بيانات زحلة"
            person_colors["zahle"] = "#FBBF24"
        return result

    def reload_data(self):
        self.data = build_scene_data()
        self.person_ids = set()
        for family in self.data["families"]:
            for registry in family["registries"]:
                for person in registry["people"]:
                    self.person_ids.add(person["id"])
        self.info_lbl.setText(
            f"🌐 العائلات: {self.data['stats']['families']} | "
            f"الأشخاص: {self.data['stats']['people']} | "
            f"العلاقات: {self.data['stats']['relationships']}")
        if self.web is not None:
            self.web.reload()

    def open_person(self, person_id):
        """فتح ملف الشخص بالنافذة الموجودة في البرنامج."""
        if person_id not in self.person_ids:
            QMessageBox.warning(self, "تنبيه", "لم يعد هذا الشخص موجودًا في البيانات.")
            return
        try:
            self.main_window.show_person_profile(int(person_id))
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذّر فتح ملف الشخص:\n{exc}")

    def _edit_colors(self):
        dialog = ColorsDialog(self, load_settings())
        if dialog.exec_() == QDialog.Accepted:
            if save_settings(dialog.values()) and self.web is not None:
                self.web.reload()


__all__ = ["FamilyMap3DPage", "HAS_WEBENGINE"]
