# -*- coding: utf-8 -*-
"""
============================================================
  ui/profile/ — حزمة عرض الملف الشخصي
  ----------------------------------------------------------
  تُقسّم show_person_profile (456 سطراً) إلى 6 وحدات:

      • data_loader      — جلب البيانات من الخدمات
      • header_builder   — رأس النافذة (avatar + name + badges)
      • stats_builder    — بطاقات الإحصاءات
      • sections_builder — أقسام العرض (فريق، مواقع، تواصل، ...)
      • footer_builder   — شريط الأزرار السفلي
      • dialog_builder   — المنسق (QDialog + layout)

  الاستخدام (من main_window.py):
      from ui.profile.dialog_builder import build_profile_dialog
      build_profile_dialog(self, pid)
============================================================
"""

__all__ = [
    "data_loader",
    "header_builder",
    "stats_builder",
    "sections_builder",
    "footer_builder",
    "dialog_builder",
]