# المِرقاب Al-Merqab 1.0.0

## بالعربية

**نظام إدارة الأفراد والفعاليات** — تطبيق سطح مكتب مبني بـ **Python + PyQt5**
لإدارة الأفراد، العائلات، العلاقات، المجموعات، الفعاليات، الدعوات، التقارير، والخرائط.

**التصميم:** الأستاذ نعيم المعدراني  
**الهاتف:** `0096170052360`  
**البريد الإلكتروني:** `naimmaadarani@gmail.com` أو `naimmaadarani@proton.me`

من قائمة **🏠 دليل العائلات** يمكن فتح **🌐 خريطة العائلات ثلاثية الأبعاد**:
مشهد تفاعلي بـ Three.js محلي يعرض العائلة ← أرقام السجلات ← الأشخاص في مدارات،
والعلاقات المسجّلة بخطوط ملوّنة، مع بحث وتصفية وتحكم بالكاميرا والحركة.
الضغط على أي شخص يفتح ملفه الأصلي. لا تحتاج الميزة إلى إنترنت.

### تشغيل سريع على أي جهاز

يلزم وجود **Python 3.9+**.

**Windows:** انقر مرتين على `run.bat` — سيُنشئ البيئة ويثبّت المتطلبات تلقائيًا
عند أول تشغيل. (`setup.bat` متاح لإعادة التثبيت يدويًا.)

**macOS / Linux:**
```bash
chmod +x setup.sh run.sh
./setup.sh
./run.sh
```

أو يدويًا:
```powershell
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe main.pyw
```

عند التشغيل الأول تُنشأ قاعدة محلية `local_family.db` تلقائيًا من
`database/schema.sql`، ويُنشأ المستخدم الافتراضي `admin / admin`،
**دون أي اتصال سحابي مسبق**. يُنصح بتغيير كلمة مرور `admin` فورًا من
**⚙️ الإعدادات ← 👤 الحسابات**.

### الثيمات

ثلاث ثيمات: **فاتح**، **أزرق**، **داكن**. التبديل من زر الثيمات في الشريط العلوي.
يمكن تعديل ألوان الثيمات من «🎨 محرر الثيمات».

### الإعدادات

من زر **⚙️ الإعدادات** في الشريط العلوي:

- تبويب **السحابة**: إدارة الاتصالات مع مزوّدي السحابة. الوضع الافتراضي
  **محلي فقط**؛ أي اتصال يُضاف اختياريًا ويُحفظ في `cloud_config.json`
  (مستبعد من Git). لا توجد بيانات اعتماد مضمّنة في الكود.
- عند تفعيل **Turso** تُنزَّل البيانات عبر واجهة HTTP الرسمية (`/v2/pipeline`)
  باستخدام المكتبة القياسية فقط، دون أي حزمة إضافية، وتعمل على أي إصدار
  Python بما فيه 3.14. السحب يتم تلقائيًا عند التشغيل وبعد الحفظ، ويمكن
  رفع/سحب التغييرات يدويًا بزر «☁️ مزامنة الآن». وفي الشريط العلوي زر «☁️ رفع»:
  يبقى رماديًا فقط عندما لا توجد تغييرات، ويُفعّل تلقائيًا بعد أي إضافة أو
  تعديل لم يُرفع بعد، ليُرفع بضغطة واحدة دون انتظار.
- تبويب **البرنامج**: اسم البرنامج، عنوانا الشريطين، والشعار. تُحفظ في
  `app_settings.json` (مستبعد من Git). وفيه بطاقة التحديثات: «🔄 التحقق من
  التحديث» و«⬆️ تحديث الآن» الذي يثبّت الإصدار الجديد في نفس مجلد البرنامج
  مع الحفاظ على قاعدة البيانات والإعدادات والبيئة الافتراضية، ثم يعيد تشغيل
  التطبيق تلقائيًا. أزرار «⬇️ فتح صفحة التحميل» متاحة أيضًا للتنزيل اليدوي.
- تبويب **الحسابات**: إنشاء الحسابات، اختيار القوالب الجاهزة (Admin / محرر /
  مشاهد / مخصص)، تحديد الصفحات التي تظهر لكل حساب، الوصول للقراءة فقط أو
  الإدخال، وتغيير كلمة المرور. حساب المدير العام `admin` محمي من الحذف
  والتعطيل وإعادة التسمية.

### خادم الخريطة (اختياري)

يُشغّل التطبيق خادم `map_server` تلقائيًا على **المنفذ 8766** (مختلف عن المنفذ
8765 الخاص بنسخة التطوير القديمة، حتى لا يُعاد استخدام خادم قديم باسم آخر).
واجهته في `map_frontend`، والنسخة المبنية `dist/` مضمّنة في المستودع وتعرض اسم
«المِرقاب»، فلا تحتاج إلى `npm` على الجهاز الجديد.
لتطوير الواجهة أو إعادة بنائها:

```powershell
cd map_frontend
npm install
npm run dev      # للتطوير
npm run build    # لتوليد dist/ من جديد
```

### ملاحظات

- المشروع لا يحوي أي بيانات شخصية أو قواعد بيانات جاهزة أو اتصالًا سحابيًا.
- كل بيانات المستخدم محلية حتى يقرر تفعيل مزامنة سحابية بنفسه.

---

## In English

**Al-Merqab — Individuals & Events Management System** — a desktop application
built with **Python + PyQt5** for managing individuals, families, relationships,
groups, events, invitations, reports, and maps.

**Designed by:** Mr. Naim Maadarani  
**Phone:** `0096170052360`  
**Email:** `naimmaadarani@gmail.com` or `naimmaadarani@proton.me`

From the **🏠 Families Directory** menu you can open the **🌐 3D Family Map**:
a local interactive Three.js scene showing families → registry numbers →
individuals in circular orbits, with recorded kinship lines, search, filters,
and camera/movement controls. Clicking a person opens their original record.
No internet connection is required for this feature.

### Quick Start

**Python 3.9+** is required.

**Windows:** Double-click `run.bat` — it creates the virtual environment and
installs dependencies automatically on first run. (`setup.bat` is available
for manual setup.)

**macOS / Linux:**
```bash
chmod +x setup.sh run.sh
./setup.sh
./run.sh
```

Or manually:
```powershell
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe main.pyw
```

On first launch, an empty local database `local_family.db` is created from
`database/schema.sql` along with the default user `admin / admin`, **with no
cloud connection configured**. Change the `admin` password immediately from
**⚙️ Settings → 👤 Accounts**.

### Themes

Three themes: **Light**, **Blue**, and **Dark**. Switch from the theme button
in the top bar, or customize colors in the **🎨 Theme Editor**.

### Settings

From the **⚙️ Settings** button in the top bar:

- **Cloud tab:** manage cloud provider connections. Default is **local only**;
  any connection is added optionally and saved to `cloud_config.json`
  (excluded from Git). No credentials are embedded in the code.
- When **Turso** is enabled, sync runs over the official HTTP API
  (`/v2/pipeline`) using the Python standard library only, with no extra
  packages, on any Python version including 3.14. Pull runs on startup and
  after saves; manual sync is available via **☁️ Sync Now**, and the top-bar
  **☁️ Upload** button activates automatically when local changes are pending.
- **Program tab:** app name, title bar/header titles, and logo, stored in
  `app_settings.json` (excluded from Git). Includes **🔄 Check for Updates**
  and **⬆️ Update Now**, which installs the new version in place while
  preserving the database, settings, and virtual environment, then restarts
  the app automatically.
- **Accounts tab:** create accounts, choose ready-made templates
  (Admin / Editor / Viewer / Custom), pick visible pages per account, set
  read-only or data-entry access, and change passwords. The default `admin`
  account is protected from deletion, deactivation, and renaming.

### Optional Map Server

The app starts `map_server` automatically on **port 8766** (distinct from the
legacy development port 8765). Its frontend lives in `map_frontend`, and the
built `dist/` is bundled in the repository showing the "Al-Merqab" name, so
`npm` is not needed on a new machine. To develop or rebuild the frontend:

```powershell
cd map_frontend
npm install
npm run dev      # development
npm run build    # rebuild dist/
```

### Notes

- This repository contains no personal data, no ready-made databases, and no
  cloud credentials.
- All user data stays local until the user explicitly configures cloud sync.
