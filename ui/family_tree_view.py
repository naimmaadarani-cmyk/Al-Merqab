# -*- coding: utf-8 -*-
from ui.daccord_theme import map_color
"""
============================================================
  family_tree_view.py  (نسخة 7.0)
  ----------------------------------------------------------
  - الأحفاد منسدلون عموديًا تحت كل ابن.
  - كل فرع (ابن + أحفاده) داخل إطار ملوّن بخط متقطّع.
  - الأحفاد بخط متقطّع + لون باهت + شارة «حفيد».
  - عند النقر على أي شخص → تُبنى شجرته بالكامل.
  - زر «رجوع» للعودة إلى الشخص السابق.
  - ملء الشاشة + تكبير تلقائي.
  - زر تصدير الشجرة كصورة PNG.
  - النقر بزر يمين → قائمة الخيارات.
============================================================
"""

import sys

from PyQt5.QtCore import Qt, QRectF, QTimer
from PyQt5.QtGui import (
    QBrush, QPen, QColor, QFont, QPainter, QFontMetrics,
    QPainterPath, QLinearGradient, QImage
)
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGraphicsScene, QGraphicsView, QGraphicsItem, QGraphicsPathItem,
    QFrame, QMessageBox, QMenu, QFileDialog, QApplication
)

from services.person_service import person_service
from services.relationship_service import relationship_service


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

def fs(s):
    return round(s * FONT_SCALE)


# أبعاد المربعات
BOX_WIDTH = 190
BOX_HEIGHT = 72
BOX_RADIUS = 12
H_GAP = 50
V_GAP = 110
MAX_ANCESTOR_DEPTH = 4
MAX_DESCENDANT_DEPTH = 4

# حدود التكبير
MIN_SCALE = 0.15
MAX_SCALE = 1.0

# ألوان إطارات الفروع
BRANCH_COLORS = [
    QColor(219, 234, 254, 70),
    QColor(237, 233, 254, 70),
    QColor(209, 250, 229, 70),
    QColor(254, 243, 199, 70),
    QColor(252, 231, 243, 70),
    QColor(207, 250, 254, 70),
]

BRANCH_BORDERS = [
    QColor(147, 197, 253, 180),
    QColor(196, 181, 253, 180),
    QColor(110, 231, 183, 180),
    QColor(252, 211, 77, 180),
    QColor(249, 168, 212, 180),
    QColor(103, 232, 249, 180),
]


# ============================================================
#  مربع شخص
# ============================================================
class PersonBoxItem(QGraphicsItem):

    def __init__(self, person, is_team, is_root, level, on_left_click):
        super().__init__()
        self.person = person
        self.on_left_click = on_left_click
        self.is_root = is_root
        self.is_team = is_team
        self.level = level
        self.is_hovered = False

        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setCursor(Qt.PointingHandCursor)
        self.setAcceptHoverEvents(True)

        self.gender = person.get("gender") or "unknown"
        self.name = person.get("full_name") or "—"

        bd = person.get("birth_date")
        self.birth_year = str(bd)[:4] if bd else ""

        if self.gender == "male":
            self.gender_color = QColor(map_color(COLORS["male"]))
            self.gender_light = QColor(map_color(COLORS["male_light"]))
            self.gender_border = QColor(map_color(COLORS["male_border"]))
        elif self.gender == "female":
            self.gender_color = QColor(map_color(COLORS["female"]))
            self.gender_light = QColor(map_color(COLORS["female_light"]))
            self.gender_border = QColor(map_color(COLORS["female_border"]))
        else:
            self.gender_color = QColor(map_color(COLORS["unknown"]))
            self.gender_light = QColor(map_color(COLORS["unknown_light"]))
            self.gender_border = QColor(map_color(COLORS["unknown_border"]))

    # --------------------------------------------------------
    def boundingRect(self):
        return QRectF(
            -BOX_WIDTH / 2 - 6,
            -BOX_HEIGHT / 2 - 6,
            BOX_WIDTH + 12,
            BOX_HEIGHT + 12
        )

    # --------------------------------------------------------
    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing, True)

        rect = QRectF(
            -BOX_WIDTH / 2,
            -BOX_HEIGHT / 2,
            BOX_WIDTH,
            BOX_HEIGHT
        )

        is_grandchild = (self.level >= 2)

        # ─── ظل ───
        if not is_grandchild:
            shadow_rect = rect.translated(0, 3)
            shadow_path = QPainterPath()
            shadow_path.addRoundedRect(shadow_rect, BOX_RADIUS, BOX_RADIUS)
            painter.fillPath(shadow_path, QColor(15, 23, 42, 25))
        else:
            shadow_rect = rect.translated(0, 2)
            shadow_path = QPainterPath()
            shadow_path.addRoundedRect(shadow_rect, BOX_RADIUS, BOX_RADIUS)
            painter.fillPath(shadow_path, QColor(15, 23, 42, 12))

        # ─── خلفية بتدرج ───
        path = QPainterPath()
        path.addRoundedRect(rect, BOX_RADIUS, BOX_RADIUS)

        if self.is_root:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0, QColor(map_color(COLORS["root_1"])))
            grad.setColorAt(1, QColor(map_color(COLORS["root_2"])))
            painter.fillPath(path, QBrush(grad))
            border_color = QColor(map_color(COLORS["root_border"]))
            border_width = 2.5
            border_style = Qt.SolidLine

        elif self.is_team:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0, QColor("#FFFFFF"))
            grad.setColorAt(1, QColor(map_color(COLORS["star_bg"])))
            painter.fillPath(path, QBrush(grad))
            border_color = QColor(map_color(COLORS["star_border"]))
            border_width = 2.5
            border_style = Qt.SolidLine

        elif is_grandchild:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0, QColor("#FFFFFF"))
            grad.setColorAt(1, self.gender_light.lighter(112))
            painter.fillPath(path, QBrush(grad))
            border_color = self.gender_border.lighter(115)
            border_width = 1.4
            border_style = Qt.DashLine

        else:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0, QColor("#FFFFFF"))
            grad.setColorAt(1, self.gender_light)
            painter.fillPath(path, QBrush(grad))
            border_color = self.gender_border
            border_width = 1.8
            border_style = Qt.SolidLine

        if self.is_hovered:
            border_color = QColor(map_color(COLORS["root_2"]))
            border_width += 1
            border_style = Qt.SolidLine

        # ─── الحدود ───
        pen = QPen(border_color, border_width)
        pen.setStyle(border_style)
        if border_style == Qt.DashLine:
            pen.setDashPattern([5, 3])
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        # ─── شريط جانبي ───
        bar_w = 6 if not is_grandchild else 4
        bar_rect = QRectF(
            rect.left() + 3,
            rect.top() + BOX_RADIUS / 2,
            bar_w,
            BOX_HEIGHT - BOX_RADIUS
        )

        if self.is_root:
            bar_color = QColor(255, 255, 255, 220)
        elif self.is_team:
            bar_color = QColor(map_color(COLORS["star"]))
        elif is_grandchild:
            bar_color = self.gender_color.lighter(125)
        else:
            bar_color = self.gender_color

        bar_path = QPainterPath()
        bar_path.addRoundedRect(bar_rect, 3, 3)
        painter.fillPath(bar_path, bar_color)

        # ─── الاسم ───
        text_left = rect.left() + bar_w + 14
        text_right = rect.right() - 12
        text_width = text_right - text_left

        if self.is_root:
            name_size = fs(11)
        elif self.level == 1:
            name_size = fs(10)
        elif self.level == 2:
            name_size = fs(9)
        else:
            name_size = fs(8)

        f = QFont(FONT_FAMILY)
        f.setPixelSize(name_size)
        f.setBold(True)
        painter.setFont(f)

        if self.is_root:
            painter.setPen(QColor(map_color(COLORS["text_white"])))
        elif self.is_team:
            painter.setPen(QColor(map_color(COLORS["star_border"])))
        elif is_grandchild:
            painter.setPen(QColor(map_color(COLORS["text_muted"])))
        else:
            painter.setPen(QColor(map_color(COLORS["text"])))

        fm = QFontMetrics(f)
        name_display = self.name
        if fm.horizontalAdvance(name_display) > text_width:
            while (len(name_display) > 3
                   and fm.horizontalAdvance(name_display + "…") > text_width):
                name_display = name_display[:-1]
            name_display += "…"

        name_rect = QRectF(
            text_left,
            rect.top() + 8,
            text_width,
            BOX_HEIGHT / 2
        )
        painter.drawText(
            name_rect, Qt.AlignRight | Qt.AlignVCenter, name_display
        )

        # ─── السنة ───
        if self.birth_year:
            f2 = QFont(FONT_FAMILY)
            f2.setPixelSize(fs(8) if not is_grandchild else fs(7))
            painter.setFont(f2)
            if self.is_root:
                painter.setPen(QColor(255, 255, 255, 200))
            else:
                painter.setPen(QColor(map_color(COLORS["text_muted"])))

            year_rect = QRectF(
                text_left,
                rect.top() + BOX_HEIGHT / 2 + 2,
                text_width,
                20
            )
            painter.drawText(
                year_rect, Qt.AlignRight | Qt.AlignVCenter,
                f"📅 {self.birth_year}"
            )

        # ─── نجمة المسؤول ───
        if self.is_team and not self.is_root:
            star_size = 18
            star_rect = QRectF(
                rect.left() + bar_w + 6,
                rect.top() + 5,
                star_size,
                star_size
            )
            painter.setBrush(QColor(map_color(COLORS["star"])))
            painter.setPen(QPen(QColor("white"), 1.5))
            painter.drawEllipse(star_rect)

            f3 = QFont(FONT_FAMILY)
            f3.setPixelSize(fs(9))
            f3.setBold(True)
            painter.setFont(f3)
            painter.setPen(QColor("white"))
            painter.drawText(star_rect, Qt.AlignCenter, "★")

        # ═══ شارة «حفيد» ═══
        if is_grandchild:
            if self.level == 2:
                badge_text = "حفيد"
                badge_color = QColor(219, 234, 254, 230)
                badge_border = QColor(147, 197, 253)
                badge_fg = QColor(29, 78, 216)
            else:
                badge_text = "حفيد الأحفاد"
                badge_color = QColor(237, 233, 254, 230)
                badge_border = QColor(196, 181, 253)
                badge_fg = QColor(109, 40, 217)

            badge_w = 60 if self.level == 2 else 100
            badge_h = 16
            badge_rect = QRectF(
                rect.right() - badge_w - 6,
                rect.bottom() - badge_h - 6,
                badge_w,
                badge_h
            )
            painter.setBrush(badge_color)
            painter.setPen(QPen(badge_border, 1))
            painter.drawRoundedRect(badge_rect, 8, 8)

            fb = QFont(FONT_FAMILY)
            fb.setPixelSize(fs(7))
            fb.setBold(True)
            painter.setFont(fb)
            painter.setPen(badge_fg)
            painter.drawText(badge_rect, Qt.AlignCenter, badge_text)

    # --------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.on_left_click:
            self.on_left_click(self.person["id"])
        super().mousePressEvent(event)

    def hoverEnterEvent(self, event):
        self.is_hovered = True
        self.update()
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self.is_hovered = False
        self.update()
        super().hoverLeaveEvent(event)


# ============================================================
#  TreeView
# ============================================================
class TreeView(QGraphicsView):

    def __init__(self, scene, parent_window):
        super().__init__(scene)
        self.parent_window = parent_window
        self.setRenderHints(
            QPainter.Antialiasing | QPainter.TextAntialiasing |
            QPainter.SmoothPixmapTransform
        )
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(factor, factor)

    def _show_context_menu(self, pos):
        scene_pos = self.mapToScene(pos)
        item = self.scene().itemAt(scene_pos, self.transform())
        if not isinstance(item, PersonBoxItem):
            return

        person_id = item.person["id"]
        person_name = item.person.get("full_name") or "—"

        menu = QMenu(self)
        menu.setLayoutDirection(Qt.RightToLeft)
        menu.setStyleSheet(f"""
            QMenu {{
                background: white;
                border: 1px solid {COLORS['grid']};
                border-radius: 10px;
                padding: 6px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(9)}px;
                color: {COLORS['text']};
            }}
            QMenu::item {{
                padding: 8px 20px;
                border-radius: 6px;
                min-width: 180px;
            }}
            QMenu::item:selected {{
                background-color: #EEF2FF;
                color: {COLORS['root_border']};
            }}
            QMenu::separator {{
                height: 1px;
                background: {COLORS['grid']};
                margin: 4px 10px;
            }}
        """)

        title = menu.addAction(f"👤  {person_name}")
        title.setEnabled(False)
        menu.addSeparator()

        act_profile = menu.addAction("📋  إظهار الملف")
        act_center = menu.addAction("🎯  توسيط الشجرة عليه")

        chosen = menu.exec_(self.mapToGlobal(pos))
        if chosen == act_profile:
            self.parent_window._show_profile(person_id)
        elif chosen == act_center:
            self.parent_window._on_person_left_click(person_id)


# ============================================================
#  النافذة الرئيسية
# ============================================================
class FamilyTreeView(QDialog):

    def __init__(self, parent=None, person_id=None):
        super().__init__(parent)

        self.person_id = person_id
        self.nav_stack = []

        self.setWindowTitle("شجرة العائلة")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(f"background-color: {COLORS['bg_1']};")

        self.setWindowState(Qt.WindowMaximized)
        self.setMinimumSize(1000, 700)
        self.resize(1600, 900)

        self._build_ui()
        self.rebuild()

        QTimer.singleShot(300, self._fit_view)
        QTimer.singleShot(600, self._fit_view)

    # ========================================================
    def showEvent(self, event):
        super().showEvent(event)
        self.setWindowState(Qt.WindowMaximized)
        QTimer.singleShot(150, self._fit_view)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            if hasattr(self, "scene") and self.scene and self.scene.items():
                QTimer.singleShot(80, self._fit_view)
        except Exception:
            pass

    # ========================================================
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ───── الترويسة ─────
        header = QFrame()
        header.setFixedHeight(66)
        header.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['header_1']},
                    stop:0.5 {COLORS['header_2']},
                    stop:1 {COLORS['header_1']}
                );
            }}
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(22, 0, 22, 0)
        hl.setSpacing(12)

        icon = QLabel("🌳")
        icon.setStyleSheet("font-size: 26px; background: transparent;")
        hl.addWidget(icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(0)

        self.title_lbl = QLabel("شجرة العائلة")
        self.title_lbl.setStyleSheet(f"""
            color: white;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(11)}px;
            font-weight: bold;
            background: transparent;
        """)
        text_col.addWidget(self.title_lbl)

        self.subtitle_lbl = QLabel("")
        self.subtitle_lbl.setStyleSheet(f"""
            color: rgba(255,255,255,0.7);
            font-family: "{FONT_FAMILY}";
            font-size: {fs(8)}px;
            background: transparent;
        """)
        text_col.addWidget(self.subtitle_lbl)

        hl.addLayout(text_col)
        hl.addStretch()

        self.selected_lbl = QLabel("")
        self.selected_lbl.setStyleSheet(f"""
            color: white;
            background-color: rgba(255,255,255,0.15);
            border: 1px solid rgba(255,255,255,0.25);
            border-radius: 8px;
            padding: 6px 16px;
            font-family: "{FONT_FAMILY}";
            font-size: {fs(9)}px;
            font-weight: bold;
        """)
        self.selected_lbl.setVisible(False)
        hl.addWidget(self.selected_lbl)

        export_btn = self._header_btn("📷  طباعة كصورة", self._export_image)
        hl.addWidget(export_btn)

        fit_btn = self._header_btn("🔍  ملء الشاشة", self._fit_view)
        hl.addWidget(fit_btn)

        self.back_btn = self._header_btn("←  رجوع", self._go_back)
        self.back_btn.setEnabled(False)
        hl.addWidget(self.back_btn)

        close_btn = self._header_btn("✕  إغلاق", self.reject)
        hl.addWidget(close_btn)

        root.addWidget(header)

        # ───── منطقة الرسم ─────
        self.scene = QGraphicsScene(self)
        self.scene.setBackgroundBrush(QBrush(QColor(map_color(COLORS['bg_1']))))

        self.view = TreeView(self.scene, self)
        self.view.setStyleSheet(f"""
            QGraphicsView {{
                background-color: {COLORS['bg_1']};
                border: none;
            }}
        """)

        root.addWidget(self.view, 1)

        # ───── تلميح ─────
        hint = QFrame()
        hint.setFixedHeight(42)
        hint.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border-top: 1px solid {COLORS['grid']};
            }}
        """)
        hl2 = QHBoxLayout(hint)
        hl2.setContentsMargins(20, 0, 20, 0)
        hl2.setSpacing(16)

        for icon_txt, txt in [
            ("👆", "يسار: عرض شجرة الشخص"),
            ("🖱️", "يمين: المزيد"),
            ("✋", "اسحب للتنقل"),
            ("🔍", "العجلة للتكبير"),
        ]:
            it = QLabel(f"{icon_txt}  {txt}")
            it.setStyleSheet(f"""
                color: {COLORS['text_muted']};
                font-family: "{FONT_FAMILY}";
                font-size: {fs(8)}px;
                background: transparent;
            """)
            hl2.addWidget(it)

        hl2.addStretch()

        for color, label in [
            (COLORS["male"], "ذكر"),
            (COLORS["female"], "أنثى"),
            (COLORS["star"], "مسؤول"),
        ]:
            dot = QLabel()
            dot.setFixedSize(10, 10)
            dot.setStyleSheet(
                f"background-color: {color}; border-radius: 5px;"
            )
            hl2.addWidget(dot)

            lbl = QLabel(label)
            lbl.setStyleSheet(f"""
                color: {COLORS['text_muted']};
                font-family: "{FONT_FAMILY}";
                font-size: {fs(8)}px;
            """)
            hl2.addWidget(lbl)

        root.addWidget(hint)

    # ========================================================
    def _header_btn(self, text, slot):
        btn = QPushButton(text)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(38)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba(255, 255, 255, 0.12);
                color: white;
                border: 1px solid rgba(255, 255, 255, 0.25);
                border-radius: 8px;
                padding: 8px 18px;
                font-family: "{FONT_FAMILY}";
                font-size: {fs(9)}px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: rgba(255, 255, 255, 0.25);
            }}
            QPushButton:disabled {{
                background-color: rgba(255, 255, 255, 0.05);
                color: rgba(255, 255, 255, 0.35);
            }}
        """)
        btn.clicked.connect(slot)
        return btn

    # ========================================================
    def _export_image(self):
        if not self.scene.items():
            QMessageBox.information(self, "تنبيه", "لا توجد شجرة لتصديرها.")
            return

        person = person_service.get(self.person_id)
        default_name = "family_tree"
        if person:
            safe = person.get("full_name", "person").replace(" ", "_")
            default_name = f"tree_{safe}"

        path, _ = QFileDialog.getSaveFileName(
            self,
            "حفظ الشجرة كصورة",
            f"{default_name}.png",
            "PNG (*.png);;JPEG (*.jpg)"
        )
        if not path:
            return

        try:
            rect = self.scene.itemsBoundingRect()
            margin = 60
            rect = rect.adjusted(-margin, -margin, margin, margin)

            width = int(rect.width())
            height = int(rect.height())

            image = QImage(width, height, QImage.Format_ARGB32)
            image.fill(QColor(map_color(COLORS["bg_1"])))

            painter = QPainter(image)
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setRenderHint(QPainter.TextAntialiasing, True)
            painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
            self.scene.render(
                painter,
                target=QRectF(0, 0, width, height),
                source=rect
            )
            painter.end()

            if image.save(path):
                QMessageBox.information(
                    self, "تم",
                    f"✅ تم حفظ الصورة بنجاح.\n\n{path}"
                )
            else:
                QMessageBox.critical(self, "خطأ", "تعذّر حفظ الصورة.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذّر التصدير:\n{e}")

    # ========================================================
    def _fit_view(self):
        try:
            self.view.resetTransform()
            rect = self.scene.itemsBoundingRect()
            if rect.isNull():
                return
            rect = rect.adjusted(-40, -40, 40, 40)

            vp_size = self.view.viewport().size()
            if vp_size.width() <= 0 or vp_size.height() <= 0:
                return

            w_ratio = vp_size.width() / rect.width()
            h_ratio = vp_size.height() / rect.height()
            scale_factor = min(w_ratio, h_ratio)

            if scale_factor > MAX_SCALE:
                scale_factor = MAX_SCALE
            if scale_factor < MIN_SCALE:
                scale_factor = MIN_SCALE

            self.view.scale(scale_factor, scale_factor)
            self.view.centerOn(rect.center())
        except Exception as e:
            print(f"[_fit_view] {e}")

    # ========================================================
    #  التنقل
    # ========================================================
    def _go_back(self):
        if not self.nav_stack:
            return
        self.person_id = self.nav_stack.pop()
        self.back_btn.setEnabled(bool(self.nav_stack))
        self.rebuild()

    def _on_person_left_click(self, pid):
        """عند النقر على أي شخص → إعادة بناء الشجرة حوله."""
        if pid == self.person_id:
            return
        # حفظ الحالي في السجل
        self.nav_stack.append(self.person_id)
        # تعيين الشخص الجديد
        self.person_id = pid
        # تفعيل زر الرجوع
        self.back_btn.setEnabled(True)
        # إعادة بناء الشجرة بالكامل
        self.rebuild()

    def _show_profile(self, pid):
        try:
            parent = self.parent()
            if parent and hasattr(parent, "show_person_profile"):
                parent.show_person_profile(pid)
                return
        except Exception:
            pass

        p = person_service.get(pid)
        if not p:
            return
        QMessageBox.information(
            self, f"ملف: {p['full_name']}",
            f"👤  {p['full_name']}\n\n"
            f"📞  {p.get('phone') or '—'}\n"
            f"🎂  {p.get('birth_date') or '—'}\n"
            f"💼  {p.get('occupation') or '—'}"
        )

    # ========================================================
    def rebuild(self):
        """إعادة بناء الشجرة بالكامل حول self.person_id."""
        self.scene.clear()

        root_person = person_service.get(self.person_id)
        if not root_person:
            QMessageBox.critical(self, "خطأ", "لم يتم العثور على الشخص")
            self.reject()
            return

        # تحديث الترويسة
        self.title_lbl.setText(f"شجرة عائلة: {root_person['full_name']}")
        self.selected_lbl.setText(f"👤  {root_person['full_name']}")
        self.selected_lbl.setVisible(True)

        ancestors = self._collect_ancestors(self.person_id)
        siblings = relationship_service.get_siblings(self.person_id)
        spouses = relationship_service.get_spouses(self.person_id)
        descendants = self._count_descendants(self.person_id)

        self.subtitle_lbl.setText(
            f"الأسلاف: {sum(len(v) for v in ancestors.values())}   •   "
            f"الإخوة: {len(siblings)}   •   "
            f"الزوج/الزوجة: {len(spouses)}   •   "
            f"الأبناء والأحفاد: {descendants}"
        )

        # حساب المواضع
        positions = self._compute_positions(self.person_id)
        if not positions:
            return

        # مستويات الأجيال
        levels = self._get_descendant_levels(self.person_id)

        # 1) إطارات الفروع
        self._draw_branch_containers(positions)

        # 2) خطوط الاتصال
        self._draw_connections(positions)

        # 3) مربعات الأشخاص
        self._draw_boxes(positions, levels)

        # تحديث scene rect
        rect = self.scene.itemsBoundingRect()
        self.scene.setSceneRect(rect.adjusted(-80, -80, 80, 80))

        # ملاءمة
        QTimer.singleShot(50, self._fit_view)

    # ========================================================
    #  إطارات الفروع
    # ========================================================
    def _draw_branch_containers(self, positions):
        root_children = relationship_service.get_children(self.person_id)
        if not root_children:
            return

        padding = 16

        for i, child in enumerate(root_children):
            column_ids = [child["id"]]
            self._collect_column(child["id"], column_ids)

            valid = [pid for pid in column_ids if pid in positions]
            if not valid:
                continue

            xs = [positions[pid][0] for pid in valid]
            ys = [positions[pid][1] for pid in valid]

            min_x = min(xs) - BOX_WIDTH / 2 - padding
            max_x = max(xs) + BOX_WIDTH / 2 + padding
            min_y = min(ys) - BOX_HEIGHT / 2 - padding
            max_y = max(ys) + BOX_HEIGHT / 2 + padding

            w = max_x - min_x
            h = max_y - min_y

            rect = QRectF(min_x, min_y, w, h)

            bg_color = BRANCH_COLORS[i % len(BRANCH_COLORS)]
            border_color = BRANCH_BORDERS[i % len(BRANCH_BORDERS)]

            container = QGraphicsPathItem()
            path = QPainterPath()
            path.addRoundedRect(rect, 18, 18)
            container.setPath(path)
            container.setBrush(QBrush(bg_color))

            pen = QPen(border_color, 1.5)
            pen.setStyle(Qt.DashLine)
            pen.setDashPattern([6, 4])
            container.setPen(pen)
            container.setZValue(0)

            self.scene.addItem(container)

    def _collect_column(self, pid, result):
        for c in relationship_service.get_children(pid):
            result.append(c["id"])
            self._collect_column(c["id"], result)

    # ========================================================
    #  مستويات الأجيال
    # ========================================================
    def _get_descendant_levels(self, root_id):
        levels = {root_id: 0}

        def go(pid, lvl):
            for c in relationship_service.get_children(pid):
                levels[c["id"]] = lvl
                go(c["id"], lvl + 1)

        go(root_id, 1)
        return levels

    # ========================================================
    #  توزيع المواضع
    # ========================================================
    def _compute_positions(self, root_id):
        positions = {}
        root = person_service.get(root_id)
        if not root:
            return {}

        positions[root_id] = (0.0, 0.0)
        self._layout_descendants(positions, root_id, 0.0, 0.0)

        # ─── الزوج/الزوجة بجانب الشخص في نفس المستوى ───
        spouse_ids = []
        for spouse in relationship_service.get_spouses(root_id):
            sid = spouse["id"]
            if sid == root_id or sid in positions:
                continue
            spouse_ids.append(sid)
            positions[sid] = (float(BOX_WIDTH + H_GAP), 0.0)
            break   # زوج واحد ظاهر في الشجرة

        siblings = relationship_service.get_siblings(root_id)
        base = 2 if spouse_ids else 1
        for i, s in enumerate(siblings):
            if s["id"] in positions:
                continue
            offset = (i // 2 + base) * (BOX_WIDTH + H_GAP)
            x = -offset if i % 2 == 0 else offset
            positions[s["id"]] = (float(x), 0.0)

        ancestors_by_gen = self._collect_ancestors(root_id)

        for g in range(-1, -MAX_ANCESTOR_DEPTH - 1, -1):
            if g not in ancestors_by_gen:
                break
            people = ancestors_by_gen[g]
            people_ids = {p["id"] for p in people}
            y = float(g * V_GAP)

            if g == -1:
                children_pool = [root]
            else:
                children_pool = ancestors_by_gen.get(g + 1, [])

            groups = {}
            for c in children_pool:
                f = relationship_service.get_father(c["id"])
                m = relationship_service.get_mother(c["id"])
                pids = []
                if f and f["id"] in people_ids:
                    pids.append(f["id"])
                if m and m["id"] in people_ids:
                    pids.append(m["id"])
                if not pids:
                    continue
                key = tuple(pids)
                groups.setdefault(key, []).append(c["id"])

            sorted_groups = []
            for key, cids in groups.items():
                xs = [positions[cid][0] for cid in cids
                      if cid in positions]
                if xs:
                    cx = sum(xs) / len(xs)
                    sorted_groups.append((key, cids, cx))
            sorted_groups.sort(key=lambda t: t[2])

            prev_right = None
            for key, cids, cx in sorted_groups:
                if len(key) == 2:
                    half = (BOX_WIDTH + H_GAP) / 2
                    left_edge = cx - half - BOX_WIDTH / 2
                    right_edge = cx + half + BOX_WIDTH / 2
                else:
                    left_edge = cx - BOX_WIDTH / 2
                    right_edge = cx + BOX_WIDTH / 2

                if prev_right is not None and \
                        left_edge < prev_right + H_GAP:
                    shift = prev_right + H_GAP - left_edge
                    cx += shift
                    left_edge += shift
                    right_edge += shift

                if len(key) == 1:
                    positions[key[0]] = (cx, y)
                else:
                    half = (BOX_WIDTH + H_GAP) / 2
                    positions[key[0]] = (cx - half, y)
                    positions[key[1]] = (cx + half, y)

                prev_right = right_edge

        return positions

    def _layout_descendants(self, positions, root_id, x, y):
        children = relationship_service.get_children(root_id)
        if not children:
            return

        n = len(children)
        total_w = n * BOX_WIDTH + (n - 1) * H_GAP
        cur_x = x - total_w / 2 + BOX_WIDTH / 2

        for child in children:
            child_y = y + V_GAP
            positions[child["id"]] = (float(cur_x), float(child_y))
            self._stack_column(positions, child["id"],
                               float(cur_x), child_y, depth=1)
            cur_x += BOX_WIDTH + H_GAP

    def _stack_column(self, positions, pid, x, parent_y, depth):
        if depth >= MAX_DESCENDANT_DEPTH:
            return
        children = relationship_service.get_children(pid)
        if not children:
            return
        cur_y = parent_y + V_GAP
        for c in children:
            positions[c["id"]] = (float(x), float(cur_y))
            self._stack_column(positions, c["id"], float(x),
                               cur_y, depth + 1)
            cur_y += V_GAP

    def _count_descendants(self, pid, depth=0):
        if depth >= MAX_DESCENDANT_DEPTH:
            return 0
        n = 0
        for c in relationship_service.get_children(pid):
            n += 1
            n += self._count_descendants(c["id"], depth + 1)
        return n

    def _collect_ancestors(self, root_id):
        result = {}
        seen = {root_id}
        current = [person_service.get(root_id)]

        for g in range(1, MAX_ANCESTOR_DEPTH + 1):
            next_people = []
            for p in current:
                if not p:
                    continue
                f = relationship_service.get_father(p["id"])
                m = relationship_service.get_mother(p["id"])
                for parent in (f, m):
                    if parent and parent["id"] not in seen:
                        next_people.append(parent)
                        seen.add(parent["id"])
            if not next_people:
                break
            result[-g] = next_people
            current = next_people

        return result

    # ========================================================
    def _draw_boxes(self, positions, levels):
        team_ids = person_service.get_team_member_ids()
        for pid, (x, y) in positions.items():
            person = person_service.get(pid)
            if not person:
                continue
            is_team = pid in team_ids
            is_root = (pid == self.person_id)
            level = levels.get(pid, 1)

            box = PersonBoxItem(person, is_team, is_root, level,
                                self._on_person_left_click)
            box.setPos(x, y)
            box.setZValue(10)
            self.scene.addItem(box)

    # ========================================================
    def _draw_connections(self, positions):
        groups = {}
        for pid in positions:
            f = relationship_service.get_father(pid)
            m = relationship_service.get_mother(pid)
            pids = []
            if f and f["id"] in positions:
                pids.append(f["id"])
            if m and m["id"] in positions:
                pids.append(m["id"])
            if not pids:
                continue
            key = tuple(sorted(pids))
            groups.setdefault(key, []).append(pid)

        couple_pen = QPen(QColor(map_color(COLORS["line_couple"])), 2.5)
        couple_pen.setCapStyle(Qt.RoundCap)

        # ─── خط الزوجية بين الشخص وزوجته/زوجه ───
        drawn_couples = set()
        for pid in list(positions):
            for spouse in relationship_service.get_spouses(pid):
                sid = spouse["id"]
                if sid not in positions or sid == pid:
                    continue
                key = frozenset((pid, sid))
                if key in drawn_couples:
                    continue
                drawn_couples.add(key)
                left_id, right_id = sorted(
                    (pid, sid), key=lambda p: positions[p][0])
                lx, ly = positions[left_id]
                rx, ry = positions[right_id]
                self.scene.addLine(
                    lx + BOX_WIDTH / 2, ly,
                    rx - BOX_WIDTH / 2, ry,
                    couple_pen
                ).setZValue(2)

        conn_pen = QPen(QColor(map_color(COLORS["line_parent"])), 1.8)
        conn_pen.setCapStyle(Qt.RoundCap)
        conn_pen.setJoinStyle(Qt.RoundJoin)

        for pids in groups:
            if len(pids) == 2:
                x1, y1 = positions[pids[0]]
                x2, y2 = positions[pids[1]]
                self.scene.addLine(
                    min(x1, x2), y1, max(x1, x2), y2, couple_pen
                ).setZValue(2)

        for pids, child_ids in groups.items():
            parent_xs = [positions[p][0] for p in pids]
            parent_ys = [positions[p][1] for p in pids]
            parent_cx = sum(parent_xs) / len(parent_xs)
            parent_bottom = max(parent_ys) + BOX_HEIGHT / 2

            child_xs = [positions[c][0] for c in child_ids]
            child_top = min(
                positions[c][1] - BOX_HEIGHT / 2
                for c in child_ids
            )

            mid_y = (parent_bottom + child_top) / 2

            self.scene.addLine(
                parent_cx, parent_bottom, parent_cx, mid_y, conn_pen
            ).setZValue(2)

            left = min(child_xs + [parent_cx])
            right = max(child_xs + [parent_cx])
            self.scene.addLine(
                left, mid_y, right, mid_y, conn_pen
            ).setZValue(2)

            for cid in child_ids:
                cx, cy = positions[cid]
                ct = cy - BOX_HEIGHT / 2
                self.scene.addLine(cx, mid_y, cx, ct, conn_pen).setZValue(2)


# ============================================================
#  للتشغيل المباشر
# ============================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")

    pid = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if pid is None:
        persons = person_service.list_all()
        if not persons:
            print("لا يوجد أشخاص")
            sys.exit(1)
        pid = persons[0]["id"]

    w = FamilyTreeView(person_id=pid)
    w.show()
    sys.exit(app.exec_())