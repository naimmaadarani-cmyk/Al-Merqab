# -*- coding: utf-8 -*-
"""
upload_control.py — إيقاف تعاوني لعمليات الرفع عند حدود الصفوف.

الفكرة: زر الإيقاف لا يقطع العملية في منتصف شخص، بل يطلب التوقف؛
تتحقق حلقات الرفع من الطلب قبل الصف التالي، فيُكمل الصف الحالي ثم يتوقف.
"""

import threading

_stop_event = threading.Event()


def clear_stop():
    _stop_event.clear()


def request_stop():
    _stop_event.set()


def stop_requested() -> bool:
    return _stop_event.is_set()


__all__ = ["clear_stop", "request_stop", "stop_requested"]
