-- ============================================================
--  schema.sql  —  نسخة كاملة شاملة (2025-01)
--  ----------------------------------------------------------
--  مخطط قاعدة بيانات نظام إدارة العائلات والعلاقات الاجتماعية
--  ----------------------------------------------------------
--  ملاحظات عامة:
--    * SQLite لا يدعم جميع أنواع SQL القياسية.
--    * التواريخ تُخزَّن كنص (TEXT) بصيغة ISO: YYYY-MM-DD
--    * الأوقات تُخزَّن كنص (TEXT) بصيغة: YYYY-MM-DD HH:MM:SS
--    * Foreign Keys مفعّلة عبر PRAGMA foreign_keys = ON
--
--  فلسفة هذا الملف:
--    * قاعدة بيانات جديدة     → كل الجداول/الأعمدة/الفهارس
--                                تُنشأ دفعة واحدة من هنا.
--    * قاعدة بيانات قديمة    → CREATE TABLE IF NOT EXISTS
--                                لا يلمسها، و db_manager.py
--                                يتولّى ترقيتها (إضافة الأعمدة الناقصة).
--    * كل الترقيات في db_manager.py تتحقق أولًا من وجود
--      العمود/الجدول → لا تكرار ولا تعارض.
--
--  الجداول المُدمَجة حديثًا (كانت في db_manager.py فقط):
--    - groups, group_members           (المجموعات)
--    - person_roles                    (الأدوار والمهام)
--    - link_progress                   (تقدم الربط التلقائي)
--    - person_locations                (عناوين متعددة على الخريطة)
--    - custom_field_definitions        (تعريفات الأعمدة المخصصة)
--    - custom_field_values             (قيم الأعمدة المخصصة)
--
--  الأعمدة المُدمَجة حديثًا:
--    - persons.first_name, father_name, family_name
--    - persons.mother_name
--    - persons.registration_number
--    - persons.is_team_member
--    - families.registration_number
--    - events.responsible_person_id
--    - person_locations.color, group_id
--    - custom_field_definitions.insert_after
--
--  الجداول الجديدة (الفريق العامل):
--    - organizational_structures       (الهياكل التنظيمية)
--    - positions                       (المناصب الديناميكية)
--    - team_assignments                (التعيينات)
-- ============================================================

PRAGMA foreign_keys = ON;


-- ============================================================
-- 1) جدول المستخدمين
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT    NOT NULL UNIQUE,
    password_hash   TEXT    NOT NULL,
    full_name       TEXT,
    role            TEXT    NOT NULL DEFAULT 'viewer'
                            CHECK(role IN ('admin','editor','viewer')),
    is_active       INTEGER NOT NULL DEFAULT 1,
    last_login      TEXT,
    created_at      TEXT    DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 2) جدول الأشخاص (كامل بكل الأعمدة)
-- ============================================================
CREATE TABLE IF NOT EXISTS persons (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name           TEXT    NOT NULL,

    -- ⭐ أعمدة الاسم المركّب
    first_name          TEXT,
    father_name         TEXT,
    family_name         TEXT,
    mother_name         TEXT,   -- ⭐ اسم الأم (للربط التلقائي)

    -- ⭐ رقم السجل (قد يتشارك به عدة أشخاص — ليس فريداً)
    registration_number TEXT,

    gender              TEXT    CHECK(gender IN ('male','female')
                                       OR gender IS NULL),
    birth_date          TEXT,
    father_id           INTEGER,
    mother_id           INTEGER,

    phone               TEXT,
    alt_phone           TEXT,
    address             TEXT,
    region              TEXT,

    marital_status      TEXT    CHECK(marital_status IN
                                     ('single','married','divorced','widowed')
                                     OR marital_status IS NULL),

    education_status    TEXT    CHECK(education_status IN
                                     ('student','employee','graduate','other')
                                     OR education_status IS NULL),
    school_university   TEXT,
    education_major     TEXT,
    education_stage     TEXT,

    occupation          TEXT,
    workplace           TEXT,
    work_field          TEXT,

    preferred_contact   TEXT,
    contact_ease        TEXT    CHECK(contact_ease IN
                                     ('easy','medium','hard')
                                     OR contact_ease IS NULL),
    last_contact        TEXT,

    events_engagement   TEXT    DEFAULT 'unknown'
                                CHECK(events_engagement IN
                                     ('high','medium','low','unknown')),
    invitation_response TEXT    DEFAULT 'unknown'
                                CHECK(invitation_response IN
                                     ('always','sometimes','rarely','unknown')),
    activities_participation TEXT DEFAULT 'unknown'
                                CHECK(activities_participation IN
                                     ('active','medium','limited','unknown')),
    initiatives_contribution TEXT DEFAULT 'unknown'
                                CHECK(initiatives_contribution IN
                                     ('yes','sometimes','no','unknown')),

    notes               TEXT,
    extra_data          TEXT,

    -- ⭐ شارة الفريق (مسؤول عام)
    is_team_member      INTEGER NOT NULL DEFAULT 0,

    created_at          TEXT    DEFAULT CURRENT_TIMESTAMP,
    updated_at          TEXT    DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (father_id) REFERENCES persons(id) ON DELETE SET NULL,
    FOREIGN KEY (mother_id) REFERENCES persons(id) ON DELETE SET NULL
);


-- ============================================================
-- 3) جدول العائلات
-- ============================================================
CREATE TABLE IF NOT EXISTS families (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    name                TEXT    NOT NULL UNIQUE,
    registration_number TEXT    UNIQUE,   -- ⭐ رقم السجل (العائلي)
    description         TEXT,
    origin_region       TEXT,
    created_at          TEXT    DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 4) ربط الأشخاص بالعائلات
-- ============================================================
CREATE TABLE IF NOT EXISTS person_family (
    person_id       INTEGER NOT NULL,
    family_id       INTEGER NOT NULL,
    role            TEXT    DEFAULT 'member',
    joined_at       TEXT    DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (person_id, family_id),
    FOREIGN KEY (person_id) REFERENCES persons(id)  ON DELETE CASCADE,
    FOREIGN KEY (family_id) REFERENCES families(id) ON DELETE CASCADE
);


-- ============================================================
-- 5) جدول العلاقات المباشرة
-- ============================================================
CREATE TABLE IF NOT EXISTS relationships (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id       INTEGER NOT NULL,
    related_id      INTEGER NOT NULL,
    rel_type        TEXT    NOT NULL
                            CHECK(rel_type IN ('parent','spouse','sibling')),
    confirmed       INTEGER NOT NULL DEFAULT 1,
    notes           TEXT,
    created_at      TEXT    DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(person_id, related_id, rel_type),
    CHECK (person_id <> related_id),
    FOREIGN KEY (person_id)  REFERENCES persons(id) ON DELETE CASCADE,
    FOREIGN KEY (related_id) REFERENCES persons(id) ON DELETE CASCADE
);


-- ============================================================
-- 6) جدول الفعاليات
-- ============================================================
CREATE TABLE IF NOT EXISTS events (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    title                   TEXT    NOT NULL,
    event_type              TEXT    CHECK(event_type IN
                                     ('celebration','social','public',
                                      'family','youth','educational',
                                      'initiative','donation','other')
                                     OR event_type IS NULL),
    event_date              TEXT,
    event_time              TEXT,
    location                TEXT,
    description             TEXT,
    status                  TEXT    DEFAULT 'planned'
                                    CHECK(status IN
                                     ('planned','ongoing','done','cancelled')),
    -- ⭐ المسؤول عن الفعالية
    responsible_person_id   INTEGER,
    created_at              TEXT    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (responsible_person_id) REFERENCES persons(id)
                                        ON DELETE SET NULL
);


-- ============================================================
-- 7) جدول الدعوات
-- ============================================================
CREATE TABLE IF NOT EXISTS invitations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id        INTEGER NOT NULL,
    person_id       INTEGER NOT NULL,
    invite_date     TEXT    DEFAULT CURRENT_TIMESTAMP,
    invited         INTEGER NOT NULL DEFAULT 0,
    invite_method   TEXT,
    responded       INTEGER DEFAULT 0,
    attended        INTEGER DEFAULT 0,
    priority        TEXT    DEFAULT 'normal'
                            CHECK(priority IN ('normal','important','high')),
    suitability     TEXT,
    notes           TEXT,
    UNIQUE(event_id, person_id),
    FOREIGN KEY (event_id)  REFERENCES events(id)  ON DELETE CASCADE,
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
);


-- ============================================================
-- 8) جدول التبرعات والمساهمات
-- ============================================================
CREATE TABLE IF NOT EXISTS contributions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id           INTEGER NOT NULL,
    event_id            INTEGER,
    contribution_type   TEXT,
    amount              REAL,
    currency            TEXT    DEFAULT 'USD',
    contribution_date   TEXT    DEFAULT CURRENT_TIMESTAMP,
    notes               TEXT,
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id)  REFERENCES events(id)  ON DELETE SET NULL
);


-- ============================================================
-- 9) جدول الملاحظات
-- ============================================================
CREATE TABLE IF NOT EXISTS person_notes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id       INTEGER NOT NULL,
    content         TEXT    NOT NULL,
    category        TEXT    DEFAULT 'general',
    created_at      TEXT    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
);


-- ============================================================
-- 10) سجل التعديلات
-- ============================================================
CREATE TABLE IF NOT EXISTS audit_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER,
    action          TEXT    NOT NULL,
    table_name      TEXT    NOT NULL,
    record_id       INTEGER,
    old_value       TEXT,
    new_value       TEXT,
    created_at      TEXT    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);


-- ============================================================
-- 11) جدول المجموعات
-- ============================================================
CREATE TABLE IF NOT EXISTS groups (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    name                    TEXT    NOT NULL UNIQUE,
    description             TEXT,
    responsible_person_id   INTEGER,
    created_at              TEXT    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (responsible_person_id) REFERENCES persons(id)
                                        ON DELETE SET NULL
);


-- ============================================================
-- 12) أعضاء المجموعات
-- ============================================================
CREATE TABLE IF NOT EXISTS group_members (
    group_id    INTEGER NOT NULL,
    person_id   INTEGER NOT NULL,
    added_at    TEXT    DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (group_id, person_id),
    FOREIGN KEY (group_id)  REFERENCES groups(id)  ON DELETE CASCADE,
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
);


-- ============================================================
-- 13) جدول الأدوار والمهام الإضافية
-- ============================================================
CREATE TABLE IF NOT EXISTS person_roles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id   INTEGER NOT NULL,
    role_name   TEXT    NOT NULL,
    event_id    INTEGER,
    notes       TEXT,
    created_at  TEXT    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id)  REFERENCES events(id)  ON DELETE CASCADE
);


-- ============================================================
-- 14) جدول تقدم الربط التلقائي
-- ============================================================
CREATE TABLE IF NOT EXISTS link_progress (
    person_id       INTEGER PRIMARY KEY,
    status          TEXT    DEFAULT 'done',
    father_id       INTEGER,
    mother_id       INTEGER,
    confidence      INTEGER DEFAULT 0,
    processed_at    TEXT    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
);


-- ============================================================
-- 15) جدول العناوين/المواقع المتعددة لكل شخص
-- ------------------------------------------------------------
--  كل صف = موقع واحد لشخص (منزل/عمل/مطعم/...).
--  يُستخدم للعرض على الخريطة في تبويب «🗺️ الخريطة».
-- ============================================================
CREATE TABLE IF NOT EXISTS person_locations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id   INTEGER NOT NULL,
    label       TEXT,          -- نوع الموقع (منزل، عمل، ...)
    address     TEXT    NOT NULL,
    latitude    REAL,
    longitude   REAL,
    color       TEXT    DEFAULT '#2563EB',  -- لون الدبوس (HEX)
    group_id    INTEGER,       -- ربط اختياري بمجموعة
    created_at  TEXT    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE,
    FOREIGN KEY (group_id)  REFERENCES groups(id)  ON DELETE SET NULL
);


-- ============================================================
-- 16) جدول الحقول المخصصة (النظام القديم — للتوافق فقط)
-- ============================================================
CREATE TABLE IF NOT EXISTS custom_fields (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type     TEXT    NOT NULL,
    field_name      TEXT    NOT NULL,
    field_label     TEXT    NOT NULL,
    field_type      TEXT    DEFAULT 'text',
    options         TEXT,
    is_required     INTEGER DEFAULT 0,
    created_at      TEXT    DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(entity_type, field_name)
);


-- ============================================================
-- 17) 🆕 الأعمدة المخصصة — التعريفات (Definitions)
-- ------------------------------------------------------------
--  كل صف هنا = عمود مخصص واحد يظهر في «📊 وضع إيكسل».
--  الحقول:
--    field_key    : مفتاح داخلي إنجليزي فريد (cf_1، cf_2 ...)
--    field_label  : التسمية العربية التي تظهر كرأس عمود
--    field_type   : نوع البيانات:
--                     text   → نص حر (قائمة قابلة للكتابة)
--                     number → رقم
--                     date   → تاريخ بصيغة YYYY-MM-DD
--                     code   → ترميز: رمز ↔ معنى
--                              (يُخزَّن في options كـ JSON)
--                     combo  → قائمة خيارات محددة (للتوافق)
--    options      : JSON array. أمثلة:
--                     code : [{"code":"A1","meaning":"منطقة 1"}, ...]
--                     combo: ["خيار1", "خيار2"]
--    insert_after : مفتاح العمود الأساسي الذي يُدرج العمود المخصص بعده
--                   (مثال: 'region' → يظهر بعد «المنطقة»)
--                   القيمة '' تعني: يُدرج في النهاية.
--    is_active    : 1 = مفعّل، 0 = معطّل (مخفي)
--    sort_order   : ترتيب الظهور بين الأعمدة المخصصة
-- ============================================================
CREATE TABLE IF NOT EXISTS custom_field_definitions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    field_key    TEXT    NOT NULL UNIQUE,
    field_label  TEXT    NOT NULL,
    field_type   TEXT    NOT NULL DEFAULT 'text'
                         CHECK(field_type IN
                             ('text','number','date','code','combo')),
    options      TEXT,
    insert_after TEXT    DEFAULT '',
    is_active    INTEGER NOT NULL DEFAULT 1,
    sort_order   INTEGER DEFAULT 0,
    created_at   TEXT    DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 18) 🆕 الأعمدة المخصصة — القيم (Values)
-- ------------------------------------------------------------
--  تخزين قيمة عمود مخصص لكل شخص (علاقة Many-to-Many).
--  المفتاح المركّب (person_id, field_id) يضمن قيمة واحدة فقط
--  لكل شخص لكل عمود.
--  عند حذف الشخص أو العمود → تُحذف القيم تلقائيًا (CASCADE).
-- ============================================================
CREATE TABLE IF NOT EXISTS custom_field_values (
    person_id   INTEGER NOT NULL,
    field_id    INTEGER NOT NULL,
    value       TEXT,
    updated_at  TEXT    DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (person_id, field_id),
    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE,
    FOREIGN KEY (field_id)  REFERENCES custom_field_definitions(id)
                            ON DELETE CASCADE
);


-- ============================================================
-- 19) 🆕 الهياكل التنظيمية — organizational_structures
-- ------------------------------------------------------------
--  كل صف = هيكل تنظيمي مستقل (مثال: الإدارة 2025، لجنة الشباب).
-- ============================================================
CREATE TABLE IF NOT EXISTS organizational_structures (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    description TEXT,
    is_active   INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT    DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 20) 🆕 المناصب الديناميكية — positions
-- ------------------------------------------------------------
--  كل صف = منصب داخل هيكل معين (رئيس، نائب، منسق، ...).
--  level يحدد المستوى الهرمي (1 = قمة).
--  sort_order للترتيب بين مناصب نفس المستوى.
-- ============================================================
CREATE TABLE IF NOT EXISTS positions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    structure_id INTEGER NOT NULL,
    title        TEXT    NOT NULL,
    level        INTEGER NOT NULL,
    sort_order   INTEGER DEFAULT 0,
    color        TEXT,
    icon         TEXT,
    is_active    INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT    DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(structure_id, title),
    FOREIGN KEY (structure_id) REFERENCES organizational_structures(id)
                               ON DELETE CASCADE
);


-- ============================================================
-- 21) 🆕 التعيينات — team_assignments
-- ------------------------------------------------------------
--  كل صف = تعيين شخص في منصب داخل هيكل.
--  reports_to_id : يشير إلى تعيين آخر (المسؤول المباشر).
--                  NULL = قمة الهرم.
--  UNIQUE يمنع تعيين نفس الشخص مرتين في نفس المنصب بنفس الهيكل.
-- ============================================================
CREATE TABLE IF NOT EXISTS team_assignments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    structure_id    INTEGER NOT NULL,
    person_id       INTEGER NOT NULL,
    position_id     INTEGER NOT NULL,
    reports_to_id   INTEGER,
    start_date      TEXT,
    end_date        TEXT,
    is_active       INTEGER NOT NULL DEFAULT 1,
    notes           TEXT,
    created_at      TEXT    DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(structure_id, person_id, position_id),
    FOREIGN KEY (structure_id)  REFERENCES organizational_structures(id)
                                ON DELETE CASCADE,
    FOREIGN KEY (person_id)     REFERENCES persons(id)
                                ON DELETE CASCADE,
    FOREIGN KEY (position_id)   REFERENCES positions(id)
                                ON DELETE CASCADE,
    FOREIGN KEY (reports_to_id) REFERENCES team_assignments(id)
                                ON DELETE SET NULL
);


-- ============================================================
--  الفهارس
-- ============================================================

-- ── فهارس الأشخاص ──
CREATE INDEX IF NOT EXISTS idx_persons_name
    ON persons(full_name);
CREATE INDEX IF NOT EXISTS idx_persons_first_name
    ON persons(first_name);
CREATE INDEX IF NOT EXISTS idx_persons_family_name
    ON persons(family_name);
CREATE INDEX IF NOT EXISTS idx_persons_mother_name
    ON persons(mother_name);
CREATE INDEX IF NOT EXISTS idx_persons_phone
    ON persons(phone);
CREATE INDEX IF NOT EXISTS idx_persons_father
    ON persons(father_id);
CREATE INDEX IF NOT EXISTS idx_persons_mother
    ON persons(mother_id);
CREATE INDEX IF NOT EXISTS idx_persons_education
    ON persons(education_status);
CREATE INDEX IF NOT EXISTS idx_persons_occupation
    ON persons(occupation);
CREATE INDEX IF NOT EXISTS idx_persons_region
    ON persons(region);
CREATE INDEX IF NOT EXISTS idx_persons_work_field
    ON persons(work_field);
CREATE INDEX IF NOT EXISTS idx_persons_education_major
    ON persons(education_major);
CREATE INDEX IF NOT EXISTS idx_persons_education_stage
    ON persons(education_stage);
CREATE INDEX IF NOT EXISTS idx_persons_preferred_contact
    ON persons(preferred_contact);
CREATE INDEX IF NOT EXISTS idx_persons_is_team
    ON persons(is_team_member);

-- ── فهرس رقم السجل للأشخاص ──
CREATE INDEX IF NOT EXISTS idx_persons_reg_number
    ON persons(registration_number);

-- ── فهرس رقم السجل للعائلات ──
CREATE INDEX IF NOT EXISTS idx_families_reg_number
    ON families(registration_number);

-- ── فهارس العلاقات ──
CREATE INDEX IF NOT EXISTS idx_rel_person
    ON relationships(person_id);
CREATE INDEX IF NOT EXISTS idx_rel_related
    ON relationships(related_id);
CREATE INDEX IF NOT EXISTS idx_rel_type
    ON relationships(rel_type);

-- ── فهارس ربط الأشخاص بالعائلات ──
CREATE INDEX IF NOT EXISTS idx_pf_person
    ON person_family(person_id);
CREATE INDEX IF NOT EXISTS idx_pf_family
    ON person_family(family_id);

-- ── فهارس الدعوات ──
CREATE INDEX IF NOT EXISTS idx_inv_event
    ON invitations(event_id);
CREATE INDEX IF NOT EXISTS idx_inv_person
    ON invitations(person_id);
CREATE INDEX IF NOT EXISTS idx_inv_attended
    ON invitations(attended);

-- ── فهارس التبرعات ──
CREATE INDEX IF NOT EXISTS idx_contrib_person
    ON contributions(person_id);
CREATE INDEX IF NOT EXISTS idx_contrib_event
    ON contributions(event_id);

-- ── فهارس الفعاليات ──
CREATE INDEX IF NOT EXISTS idx_events_date
    ON events(event_date);
CREATE INDEX IF NOT EXISTS idx_events_type
    ON events(event_type);
CREATE INDEX IF NOT EXISTS idx_events_responsible
    ON events(responsible_person_id);

-- ── فهارس المجموعات ──
CREATE INDEX IF NOT EXISTS idx_group_members_group
    ON group_members(group_id);
CREATE INDEX IF NOT EXISTS idx_group_members_person
    ON group_members(person_id);

-- ── فهارس الأدوار ──
CREATE INDEX IF NOT EXISTS idx_person_roles_person
    ON person_roles(person_id);
CREATE INDEX IF NOT EXISTS idx_person_roles_event
    ON person_roles(event_id);

-- ── فهارس الربط التلقائي ──
CREATE INDEX IF NOT EXISTS idx_link_progress_status
    ON link_progress(status);

-- ── فهارس العناوين/المواقع ──
CREATE INDEX IF NOT EXISTS idx_person_locations_person
    ON person_locations(person_id);

-- ── فهارس الأعمدة المخصصة ──
CREATE INDEX IF NOT EXISTS idx_cf_values_person
    ON custom_field_values(person_id);
CREATE INDEX IF NOT EXISTS idx_cf_values_field
    ON custom_field_values(field_id);
CREATE INDEX IF NOT EXISTS idx_cf_defs_active
    ON custom_field_definitions(is_active);

-- ── فهارس الهياكل التنظيمية ──
CREATE INDEX IF NOT EXISTS idx_org_structures_active
    ON organizational_structures(is_active);

-- ── فهارس المناصب ──
CREATE INDEX IF NOT EXISTS idx_positions_structure
    ON positions(structure_id);
CREATE INDEX IF NOT EXISTS idx_positions_level
    ON positions(structure_id, level);
CREATE INDEX IF NOT EXISTS idx_positions_active
    ON positions(is_active);

-- ── فهارس التعيينات ──
CREATE INDEX IF NOT EXISTS idx_team_assign_structure
    ON team_assignments(structure_id);
CREATE INDEX IF NOT EXISTS idx_team_assign_person
    ON team_assignments(person_id);
CREATE INDEX IF NOT EXISTS idx_team_assign_position
    ON team_assignments(position_id);
CREATE INDEX IF NOT EXISTS idx_team_assign_reports_to
    ON team_assignments(reports_to_id);
CREATE INDEX IF NOT EXISTS idx_team_assign_active
    ON team_assignments(is_active);


-- ============================================================
--  المشغّلات
-- ============================================================
DROP TRIGGER IF EXISTS trg_persons_updated_at;
CREATE TRIGGER trg_persons_updated_at
AFTER UPDATE ON persons
FOR EACH ROW
BEGIN
    UPDATE persons
    SET updated_at = CURRENT_TIMESTAMP
    WHERE id = OLD.id;
END;


-- ============================================================
--  البيانات الافتراضية
-- ============================================================
INSERT OR IGNORE INTO users (username, password_hash, full_name, role)
VALUES ('admin', 'CHANGE_ME_LATER', 'المدير العام', 'admin');