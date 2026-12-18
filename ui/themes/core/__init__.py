# ui/themes/core/__init__.py
# -*- coding: utf-8 -*-

"""
حزمة المحرك الأساسية للثيمات.
تسهل استدعاء الدوال من أي مكان في البرنامج.
"""

from .theme_manager import apply, toggle, current, current_data
from .theme_loader import load_theme, get_available_themes
from .theme_saver import save_theme, delete_theme
from .theme_backup import create_backup, list_backups, restore_backup
from .theme_applier import (
    applier, apply_theme, register_dynamic_widget, register_theme_callback,
)
from .theme_validator import validate_theme
from .theme_schema import THEME_SCHEMA, get_default_theme

__all__ = [
    "apply", "toggle", "current", "current_data",
    "load_theme", "get_available_themes",
    "save_theme", "delete_theme",
    "create_backup", "list_backups", "restore_backup",
    "applier", "apply_theme", "register_dynamic_widget",
    "validate_theme",
    "THEME_SCHEMA", "get_default_theme"
]