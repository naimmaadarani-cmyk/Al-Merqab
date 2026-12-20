import signal
from pathlib import Path
from datetime import datetime, date
from openpyxl import load_workbook
from database.db_manager import db
from services.person_service import person_service
from services.family_service import family_service
from services import upload_control


def _on_sigint(_signum, _frame):
    upload_control.request_stop()
    print("\n⏹ طُلب الإيقاف — سيُكمل الصف الحالي ثم يتوقف.")


signal.signal(signal.SIGINT, _on_sigint)


def _to_date_str(value):
    """تحويل قيمة تاريخ من الإكسل (datetime/date/نص) إلى نص YYYY-MM-DD."""
    if value is None or value == "":
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    return str(value).strip() or None


def upload_excel_with_service(excel_path="data.xlsx"):
    print("=" * 60)
    print(f"📂 جاري قراءة ملف الإكسل: {excel_path}")
    print("=" * 60)

    if not Path(excel_path).exists():
        print(f"❌ لم يتم العثور على الملف: {excel_path}")
        return

    try:
        wb = load_workbook(excel_path)
        ws = wb.active
    except Exception as e:
        print(f"❌ فشل فتح الملف: {e}")
        return

    added_count = 0
    skip_count = 0
    fail_count = 0
    upload_control.clear_stop()

    import database.db_manager as db_module
    db_module._DISABLE_AUTO_SYNC = True

    # الأعمدة: A=الاسم, B=الشهرة, C=اسم الاب, D=اسم الام,
    #          E=تاريخ الولادة, F=فارغ, G=الجنس, H=رقم السجل
    stopped = False
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if upload_control.stop_requested():
            print(f"⏹ توقف بعد الصف {row_idx - 1} — لم يُبدأ الصف {row_idx}")
            stopped = True
            break
        try:
            if not row or not row[0]:
                continue

            def cell(i):
                return row[i] if len(row) > i else None

            first_name   = str(cell(0)).strip() if cell(0) else ""
            family_name  = str(cell(1)).strip() if cell(1) else ""   # الشهرة
            father_name  = str(cell(2)).strip() if cell(2) else ""   # اسم الاب
            mother_name  = str(cell(3)).strip() if cell(3) else ""   # اسم الام
            birth_date   = _to_date_str(cell(4))                     # تاريخ الولادة
            gender_raw   = str(cell(6)).strip() if cell(6) else ""   # الجنس
            record_number = str(cell(7)).strip() if cell(7) else None # رقم السجل

            if not first_name:
                continue

            full_name = f"{first_name} {father_name} {family_name}".strip()

            gender = None
            g = gender_raw.lower()
            if "ذكر" in gender_raw or "male" in g:
                gender = "male"
            elif "أنثى" in gender_raw or "انثى" in gender_raw or "female" in g:
                gender = "female"

            # 1) التحقق من التكرار
            if person_service.get_by_name(full_name):
                skip_count += 1
                continue

            # 2) الإضافة — لاحظ: لا يوجد phone في هذا الملف
            data = {
                "full_name":   full_name,
                "first_name":  first_name,
                "father_name": father_name,
                "family_name": family_name,   # الشهرة
                "mother_name": mother_name,
                "birth_date":  birth_date,
                "gender":      gender,
                "record_number": record_number,
                # "phone": None,  # غير موجود في الملف الحالي
            }
            pid = person_service.create(data)
            added_count += 1

            # 3) ربط العائلة عبر الشهرة
            if family_name:
                fam = family_service.get_by_name(family_name)
                if fam:
                    family_service.add_member(fam["id"], pid)
                else:
                    new_fam_id = family_service.create(family_name)
                    family_service.add_member(new_fam_id, pid)

            if added_count % 10 == 0:
                print(f"⏳ تم إضافة {added_count} شخص...")

        except Exception as e:
            fail_count += 1
            print(f"❌ فشل في الصف {row_idx}: {e}")

    db_module._DISABLE_AUTO_SYNC = False
    print("\n☁️  جاري مزامنة جميع البيانات مع السحابة (مرة واحدة)...")
    db.force_sync()

    print("\n" + "=" * 60)
    print("🎉 اكتملت العملية بنجاح!")
    print(f"✅ تم إضافة {added_count} شخص.")
    print(f"⏭️ تم تجاهل {skip_count} شخص (موجود مسبقاً).")
    if fail_count > 0:
        print(f"⚠️ فشل {fail_count} صف.")
    if stopped:
        print("⏹ توقفت العملية بطلب منك بعد إكمال الصف الحالي.")
    print("=" * 60)


if __name__ == "__main__":
    upload_excel_with_service("data.xlsx")
    try:
        input("\nاضغط Enter للخروج...")
    except Exception:
        pass