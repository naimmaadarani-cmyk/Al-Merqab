# -*- coding: utf-8 -*-
"""
============================================================
  profile_theme.py — v5 النهائي
------------------------------------------------------------
  ✅ بطاقتان شبه شفافتان + حاوية تفاصيل معتمة
  ✅ ألوان أوضح للجنس (ذكر أزرق / أنثى زهري)
  ✅ حدود متقطعة للأحفاد
  ✅ خطوط مكبّرة للبطاقات
  ✅ ثيمان: داكن فخم / فاتح أنيق
============================================================
"""


def build_profile_qss(dark: bool, colors: dict = None) -> str:
    c = colors or {}

    # ═══════════════════════════════════════════════════════
    #  لوحة الألوان حسب الثيم
    # ═══════════════════════════════════════════════════════
    if dark:
        bg0, bg1 = "#0A0A0A", "#121212"
        card_bg = "rgba(22, 22, 22, 0.85)"       # 🆕 شبه شفاف
        panel, panel2 = "rgba(10,10,10,55)", "rgba(20,20,20,45)"
        border = "#3F3F3F"
        title, sub = "#D6D6D6", "#9AA0A6"
        accent = c.get("accent", "#4ADE80")
        link = c.get("link", "#6AB7C3")
        ok = c.get("ok", "#22C55E")
        alert = c.get("alert", "#E06C6C")
        field_bg = c.get("field_bg", "rgba(0,0,0,60)")
        field_hover = c.get("field_hover", "rgba(30,30,30,80)")
        sidebar = c.get("sidebar", "rgba(0,0,0,70)")
        avatar_text = "#0B0D10"
        band_end = "#1F2937"
    else:
        bg0, bg1 = "#FFFFFF", "#F4F6F9"
        card_bg = "rgba(255, 255, 255, 0.88)"    # 🆕 شبه شفاف
        panel, panel2 = "rgba(255,255,255,45)", "rgba(255,255,255,35)"
        border = "#E2E8F0"
        title, sub = "#1E2A3A", "#64748B"
        accent = c.get("accent", "#065F46")
        link = c.get("link", "#2563EB")
        ok = c.get("ok", "#10B981")
        alert = c.get("alert", "#EF4444")
        field_bg = c.get("field_bg", "rgba(255,255,255,50)")
        field_hover = c.get("field_hover", "rgba(255,255,255,75)")
        sidebar = c.get("sidebar", "rgba(255,255,255,40)")
        avatar_text = "#FFFFFF"
        band_end = "#0F766E"

    # ═══════════════════════════════════════════════════════
    #  🆕 ألوان الجنس — أوضح بكثير
    # ═══════════════════════════════════════════════════════
    # ذكر: أزرق واضح
    male_bg1 = "#0F1E33" if dark else "#EFF6FF"
    male_bg2 = "#1E4A7D" if dark else "#BFDBFE"
    male_border = "#60A5FA" if dark else "#2563EB"

    # أنثى: زهري واضح
    female_bg1 = "#2A0F1A" if dark else "#FFF1F2"
    female_bg2 = "#7D2550" if dark else "#FBCFE8"
    female_border = "#F472B6" if dark else "#DB2777"

    sidebar_green = c.get("sidebar_green", "#059669" if dark else "#065F46")

    return f"""
/* ═══════════════════════════════════════════════════════
   الخلفية العامة
   ═══════════════════════════════════════════════════════ */
QDialog#ProfileDialog {{
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 {bg0}, stop:1 {bg1});
    color: {sub};
    font-family: "Segoe UI";
    font-size: 15px;
}}
QDialog#ProfileDialog QLabel {{ text-align: left; }}
QWidget#ProfileContent, QScrollArea#ProfileScroll,
QSplitter#ProfileSplitter, QWidget#ProfileSectionBody,
QWidget#ProfileTreeBody, QWidget#ProfileSideBody {{
    background: transparent; border: none;
}}

/* ═══════════════════════════════════════════════════════
   🆔 البطاقة الرئيسية — شبه شفافة
   ═══════════════════════════════════════════════════════ */
QFrame#ProfileCard {{
    background: {card_bg};
    border: 2px solid {accent};
    border-radius: 20px;
    min-width: 480px;
    max-width: 640px;
}}

/* ═══════════════════════════════════════════════════════
   🏛️ رأس البطاقة (تدرّج أخضر)
   ═══════════════════════════════════════════════════════ */
QFrame#ProfileHeader {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {sidebar_green}, stop:1 {band_end});
    border: none;
    border-top-left-radius: 18px;
    border-top-right-radius: 18px;
}}

/* شريط المؤسسة */
QWidget#ProfileOrgBand {{ background: transparent; }}
QLabel#ProfileOrgLogo {{ font-size: 22px; background: transparent; }}
QLabel#ProfileOrgName {{
    color: rgba(255,255,255,0.95);
    font-size: 14px; font-weight: 700;
    background: transparent;
}}
QLabel#ProfileSeal {{
    color: white;
    background: {alert};
    border: 1px solid rgba(255,255,255,0.4);
    border-radius: 6px;
    padding: 3px 10px;
    font-family: Consolas, monospace;
    font-size: 12px; font-weight: 700;
    letter-spacing: 1px;
}}

/* صف الهوية */
QWidget#ProfileIdentity {{ background: transparent; }}
QLabel#ProfileAvatar {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 {accent}, stop:1 {link});
    color: {avatar_text};
    border: 2px solid rgba(255,255,255,0.9);
    border-radius: 14px;
    font-size: 52px; font-weight: 900;
}}
QLabel#ProfileName {{
    color: {'white' if dark else '#065F46'};
    font-size: 32px; font-weight: 800;
    background: transparent;
}}
QLabel#ProfileTechLine {{
    color: rgba(255,255,255,0.85);
    font-family: Consolas, "Courier New", monospace;
    font-size: 14px;
    background: transparent;
}}
QLabel#ProfileBadge {{
    background: rgba(255,255,255,0.2);
    color: white;
    border: 1px solid rgba(255,255,255,0.35);
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 12px; font-weight: 700;
}}
QPushButton#ProfileClose {{
    background: rgba(255,255,255,0.15);
    color: white;
    border: 1px solid rgba(255,255,255,0.3);
    border-radius: 18px;
    font-size: 18px; font-weight: bold;
}}
QPushButton#ProfileClose:hover {{
    background: {alert}; border-color: {alert};
}}

/* ═══════════════════════════════════════════════════════
   📊 حبوب الإحصاء
   ═══════════════════════════════════════════════════════ */
QWidget#ProfileStatsRow {{ background: transparent; }}
QFrame#ProfileStatPill {{
    background: {field_bg};
    border: 1px solid {border};
    border-radius: 14px;
    padding: 2px 4px;
}}
QFrame#ProfileStatPill:hover {{
    border-color: {accent};
    background: {field_hover};
}}
QLabel#ProfileStatIcon {{ font-size: 14px; background: transparent; }}
QLabel#ProfileStatValue {{
    color: {accent};
    font-family: Consolas, monospace;
    font-size: 15px; font-weight: 800;
    background: transparent;
}}
QLabel#ProfileStatLabel {{
    color: {sub};
    font-size: 12px; font-weight: 600;
    background: transparent;
}}

/* بطاقات إحصاء قديمة (توافق) */
QFrame#ProfileStatCard {{
    background: {field_bg};
    border: 1px solid {border};
    border-radius: 10px;
}}

/* ═══════════════════════════════════════════════════════
   🗂️ حاوية التفاصيل — معتمة تماماً
   ═══════════════════════════════════════════════════════ */
QFrame#ProfileDetailsFrame {{
    background-color: {'#0F0F0F' if dark else '#F8FAFC'};
    border: 2px solid {'#3F3F3F' if dark else '#CBD5E1'};
    border-radius: 16px;
}}

/* الأقسام داخل الحاوية فقط تصبح معتمة */
QFrame#ProfileDetailsFrame QFrame#ProfileSection {{
    background-color: {'#1E1E1E' if dark else '#FFFFFF'};
    border: 1px solid {'#3F3F3F' if dark else '#E2E8F0'};
    border-radius: 12px;
}}
QFrame#ProfileDetailsFrame QFrame#ProfileSectionHeader {{
    background-color: {'#0A0A0A' if dark else '#F1F5F9'};
    border: none;
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    border-bottom: 1px solid {'#3F3F3F' if dark else '#E2E8F0'};
}}
QFrame#ProfileDetailsFrame QFrame#ProfileField {{
    background-color: {'#1E1E1E' if dark else '#FFFFFF'};
    border: 1px solid {'#3F3F3F' if dark else '#E2E8F0'};
    border-radius: 6px;
}}
QFrame#ProfileDetailsFrame QFrame#ProfileTimelineItem {{
    background-color: {'#1E1E1E' if dark else '#FFFFFF'};
    border: 1px solid {'#3F3F3F' if dark else '#E2E8F0'};
    border-radius: 6px;
}}

/* ═══════════════════════════════════════════════════════
   📋 الأقسام الافتراضية (خارج الحاوية)
   ═══════════════════════════════════════════════════════ */
QFrame#ProfileSection {{
    background: {field_bg};
    border: 1px solid {border};
    border-radius: 10px;
}}
QFrame#ProfileSectionHeader {{
    background: {panel2}; border: none;
    border-top-left-radius: 10px; border-top-right-radius: 10px;
    border-bottom: 1px solid {border};
}}
QLabel#ProfileSectionTitle {{
    color: {title}; font-size: 15px; font-weight: 800;
    background: transparent;
}}
QLabel#ProfileSectionIcon {{
    color: {accent}; font-size: 17px; background: transparent;
}}
QLabel#ProfileSectionCount {{
    color: {accent}; font-family: Consolas, monospace;
    font-size: 13px; font-weight: bold; background: transparent;
}}
QFrame#ProfileField {{
    background: {card_bg};
    border: 1px solid {border};
    border-radius: 6px;
}}
QFrame#ProfileField:hover {{ background: {field_hover}; }}
QLabel#ProfileFieldLabel {{
    color: {sub}; font-size: 13px;
    background: transparent; text-align: center;
}}
QLabel#ProfileFieldValue {{
    color: {title}; font-size: 14px; font-weight: 700;
    background: transparent; text-align: center;
}}
QFrame#ProfileRowSep {{ background: {border}; border: none; }}

/* ═══════════════════════════════════════════════════════
   🔘 الفوتر
   ═══════════════════════════════════════════════════════ */
QFrame#ProfileFooter {{
    background: {panel};
    border: none;
    border-top: 1px solid {border};
    border-bottom-left-radius: 18px;
    border-bottom-right-radius: 18px;
}}
QPushButton#ProfileAction {{
    background: {field_bg};
    color: {title};
    border: 1px solid {border};
    border-radius: 9px;
    padding: 8px 18px;
    font-size: 13px; font-weight: 700;
}}
QPushButton#ProfileAction:hover {{
    background: {ok}; color: {avatar_text}; border-color: {ok};
}}
QPushButton#ProfileDanger {{
    background: {alert}; color: white;
    border: 1px solid {alert};
    border-radius: 9px; padding: 8px 18px;
    font-size: 13px; font-weight: 700;
}}
QPushButton#ProfileDanger:hover {{
    background: {link}; border-color: {link};
}}

/* ═══════════════════════════════════════════════════════
   🪟 شريط العنوان
   ═══════════════════════════════════════════════════════ */
QFrame#TitleBar {{
    background: {bg0};
    border: none; border-bottom: 1px solid {border};
}}
QLabel#ProfileTitleBarLogo {{ background: transparent; border: none; }}
QLabel#BarTitle {{
    color: {title}; font-size: 15px; font-weight: 700; background: transparent;
}}
QLabel#ProfileTitleBarInfo {{
    color: {sub}; font-family: Consolas, monospace; font-size: 11px;
    background: transparent;
}}
QLabel#ProfileTitleBarSep {{
    color: {border}; font-size: 15px; background: transparent; padding: 0 4px;
}}
QLabel#ProfileTitleBarClock {{
    color: {sub}; font-size: 13px; font-weight: 700;
    background: transparent; padding: 0 6px;
}}

/* ═══════════════════════════════════════════════════════
   🖨️ زر PDF
   ═══════════════════════════════════════════════════════ */
QPushButton#ProfileToolButton {{
    background: {accent};
    color: {avatar_text};
    border: none; border-radius: 9px;
    padding: 8px 20px;
    font-size: 13px; font-weight: 700;
}}
QPushButton#ProfileToolButton:hover {{ background: {ok}; }}

/* ═══════════════════════════════════════════════════════
   📌 اللوحة الجانبية
   ═══════════════════════════════════════════════════════ */
QFrame#ProfileSidebar {{
    background: {sidebar};
    border: 1px solid {border};
    border-radius: 12px;
}}
QFrame#ProfileSideBlock {{
    background: {field_bg};
    border: 1px solid {border};
    border-radius: 10px;
}}
QLabel#ProfileSideTitle {{
    color: {accent}; font-size: 13px; font-weight: 800; padding-bottom: 4px;
}}
QFrame#ProfileTimelineItem {{
    background: {field_bg}; border: 1px solid {border}; border-radius: 6px;
}}

/* ═══════════════════════════════════════════════════════
   🌳 شجرة العائلة — ألوان الأجناس
   ═══════════════════════════════════════════════════════ */
QFrame#ProfileTreeCard {{
    background: {panel2}; border: none;
    border-right: 3px solid {border}; border-radius: 10px;
}}

/* ═══ ذكر: أزرق ═══ */
QFrame#ProfileTreeCard[gender="male"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 {male_bg1}, stop:1 {male_bg2});
    border: 2px solid {male_border};
    border-radius: 10px;
}}

/* ═══ أنثى: زهري ═══ */
QFrame#ProfileTreeCard[gender="female"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 {female_bg1}, stop:1 {female_bg2});
    border: 2px solid {female_border};
    border-radius: 10px;
}}

/* ═══ غير محدد ═══ */
QFrame#ProfileTreeCard[gender="unknown"] {{
    background: {field_hover};
    border: 2px solid {border};
    border-radius: 10px;
}}

/* ═══ الجذر (الشخص الحالي) ═══ */
QFrame#ProfileTreeCard[root="true"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 {accent}, stop:1 #8B5CF6);
    border: 2px solid {accent};
    border-radius: 10px;
}}

/* ═══ 🆕 الأحفاد: حدود متقطعة ═══ */
QFrame#ProfileTreeCard[is_grandchild="true"][gender="male"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 {male_bg1}, stop:1 {male_bg2});
    border: 2px dashed {male_border};
    border-radius: 10px;
}}
QFrame#ProfileTreeCard[is_grandchild="true"][gender="female"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 {female_bg1}, stop:1 {female_bg2});
    border: 2px dashed {female_border};
    border-radius: 10px;
}}
QFrame#ProfileTreeCard[is_grandchild="true"][gender="unknown"] {{
    background: {field_hover};
    border: 2px dashed {border};
    border-radius: 10px;
}}

QFrame#ProfileTreeCard:hover {{ border-width: 3px; }}

/* نصوص الجذر */
QFrame#ProfileTreeCard[root="true"] QLabel#ProfileTreeName,
QFrame#ProfileTreeCard[root="true"] QLabel#ProfileTreeMeta,
QFrame#ProfileTreeCard[root="true"] QLabel#ProfileTreeIcon {{
    color: #FFFFFF;
}}

/* نصوص الذكر (خلفية فاتحة = نص داكن، خلفية داكنة = نص فاتح) */
QFrame#ProfileTreeCard[gender="male"] QLabel#ProfileTreeName {{
    color: {'#DBEAFE' if dark else '#1E3A8A'};
}}
QFrame#ProfileTreeCard[gender="male"] QLabel#ProfileTreeMeta {{
    color: {'#93C5FD' if dark else '#3B82F6'};
}}

/* نصوص الأنثى */
QFrame#ProfileTreeCard[gender="female"] QLabel#ProfileTreeName {{
    color: {'#FBCFE8' if dark else '#831843'};
}}
QFrame#ProfileTreeCard[gender="female"] QLabel#ProfileTreeMeta {{
    color: {'#F9A8D4' if dark else '#DB2777'};
}}

/* أيقونة الشخص */
QLabel#ProfileTreeIcon {{ color: {accent}; font-size: 20px; background: transparent; }}
QLabel#ProfileTreeStar {{ color: #F59E0B; font-size: 12px; background: transparent; }}
QLabel#ProfileTreeName {{
    color: {title}; font-size: 15px; font-weight: 700;
    background: transparent;
}}
QLabel#ProfileTreeMeta {{
    color: {sub}; font-family: Consolas, monospace; font-size: 13px;
    background: transparent;
}}
QLabel#ProfileTreeLabel {{
    color: {accent}; font-size: 14px; font-weight: 700;
    background: transparent;
}}
QScrollArea#ProfileTreeScroll {{ background: transparent; border: none; }}
QFrame#ProfileTreeConnector {{ background: transparent; }}
QFrame#ProfileTreeLine {{ background: {accent}; border: none; border-radius: 2px; }}
QPushButton#ProfileTreeButton {{
    background: {panel2}; color: {accent}; border: none;
    border-radius: 6px; padding: 4px 12px; font-weight: bold;
}}
QPushButton#ProfileTreeButton:hover {{ background: {field_hover}; }}

/* ═══════════════════════════════════════════════════════
   محاذاة النصوص
   ═══════════════════════════════════════════════════════ */
QLabel#ProfileFieldLabel, QLabel#ProfileFieldValue,
QLabel#ProfileSideTitle, QLabel#ProfileSectionTitle,
QLabel#ProfileName, QLabel#ProfileTechLine,
QLabel#BarTitle, QLabel#ProfileTitleBarInfo,
QLabel#ProfileOrgName {{
    qproperty-alignment: AlignLeft; text-align: left;
}}
QLabel#ProfileTreeName, QLabel#ProfileTreeMeta,
QLabel#ProfileTreeLabel, QLabel#ProfileTreeIcon,
QLabel#ProfileTreeStar {{
    qproperty-alignment: AlignCenter; text-align: center;
}}

/* ═══════════════════════════════════════════════════════
   📜 ScrollBar
   ═══════════════════════════════════════════════════════ */
QScrollBar:vertical {{ background: transparent; width: 9px; }}
QScrollBar::handle:vertical {{
    background: {border}; border-radius: 4px; min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{ background: {accent}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""


__all__ = ["build_profile_qss"]