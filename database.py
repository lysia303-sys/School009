"""
Database manager for Classroom Management System (ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន)
Using SQLite for lightweight, reliable, zero-configuration local persistence.
"""

import sqlite3
import os
import datetime
import json

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'classroom.db')
BASELINE_TS = "2000-01-01T00:00:00+00:00"

def utc_now_iso():
    """Returns current UTC ISO-8601 timestamp string for conflict resolution."""
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db(force_reset=False):
    """Initializes tables and seeds demo data if empty or forced."""
    if force_reset and os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except Exception:
            pass

    conn = get_connection()
    cur = conn.cursor()

    # Classes table
    cur.execute('''
    CREATE TABLE IF NOT EXISTS classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        grade_level INTEGER DEFAULT 6,
        academic_year TEXT DEFAULT '2025-2026',
        teacher_name TEXT DEFAULT 'លោកគ្រូ សុខ ចិន្តា',
        room TEXT DEFAULT 'បន្ទប់ 102'
    )
    ''')

    # Students table with POB and Parents' info
    cur.execute('''
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_code TEXT UNIQUE NOT NULL,
        khmer_name TEXT NOT NULL,
        latin_name TEXT DEFAULT '',
        gender TEXT NOT NULL,
        dob TEXT DEFAULT '2014-01-01',
        pob TEXT DEFAULT '',
        class_name TEXT NOT NULL,
        phone TEXT DEFAULT '',
        address TEXT DEFAULT '',
        father_name TEXT DEFAULT '',
        father_job TEXT DEFAULT '',
        mother_name TEXT DEFAULT '',
        mother_job TEXT DEFAULT '',
        parent_name TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (class_name) REFERENCES classes(name) ON UPDATE CASCADE ON DELETE CASCADE
    )
    ''')

    # Attendance table
    cur.execute('''
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        class_name TEXT NOT NULL,
        status TEXT NOT NULL, -- 'មានវត្តមាន', 'អវត្តមាន', 'ច្បាប់'
        notes TEXT DEFAULT '',
        UNIQUE(student_id, date),
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
    )
    ''')

    # Scores table
    cur.execute('''
    CREATE TABLE IF NOT EXISTS scores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        class_name TEXT NOT NULL,
        exam_period TEXT NOT NULL, -- 'ខែវិច្ឆិកា', 'ប្រចាំឆមាសទី១', 'ប្រចាំឆមាសទី២'
        khmer_lit REAL DEFAULT 80.0,
        math REAL DEFAULT 85.0,
        physics REAL DEFAULT 82.0,
        chemistry REAL DEFAULT 84.0,
        biology REAL DEFAULT 88.0,
        history REAL DEFAULT 86.0,
        english REAL DEFAULT 89.0,
        total REAL DEFAULT 0.0,
        average REAL DEFAULT 0.0,
        rank INTEGER DEFAULT 0,
        grade TEXT DEFAULT 'B',
        UNIQUE(student_id, exam_period),
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
    )
    ''')

    # Timetable table
    cur.execute('''
    CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_name TEXT NOT NULL,
        day_of_week TEXT NOT NULL, -- 'ច័ន្ទ', 'អង្គារ', 'ពុធ', 'ព្រហស្បតិ៍', 'សុក្រ', 'សៅរ៍'
        time_slot TEXT NOT NULL,
        subject TEXT NOT NULL,
        teacher TEXT DEFAULT '',
        room TEXT DEFAULT '',
        UNIQUE(class_name, day_of_week, time_slot)
    )
    ''')

    # Settings table
    cur.execute('''
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT DEFAULT ''
    )
    ''')

    # Tombstone table for tracking deletions to push to Cloud Sync
    cur.execute('''
    CREATE TABLE IF NOT EXISTS sync_deletes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        table_name TEXT NOT NULL,
        key_json TEXT NOT NULL,
        deleted_at TEXT NOT NULL
    )
    ''')

    # Auto-migration for newly added columns if table already existed
    cur.execute("PRAGMA table_info(students)")
    existing_cols = [r[1] for r in cur.fetchall()]
    new_cols = [
        ('pob', "TEXT DEFAULT ''"),
        ('father_name', "TEXT DEFAULT ''"),
        ('father_job', "TEXT DEFAULT ''"),
        ('mother_name', "TEXT DEFAULT ''"),
        ('mother_job', "TEXT DEFAULT ''")
    ]
    for col_name, col_type in new_cols:
        if col_name not in existing_cols:
            try:
                cur.execute(f"ALTER TABLE students ADD COLUMN {col_name} {col_type}")
            except Exception:
                pass

    # Ensure updated_at column exists on all synced tables
    for tbl in ('classes', 'students', 'attendance', 'scores', 'timetable', 'settings'):
        cur.execute(f"PRAGMA table_info({tbl})")
        cols = [r[1] for r in cur.fetchall()]
        if 'updated_at' not in cols:
            try:
                cur.execute(f"ALTER TABLE {tbl} ADD COLUMN updated_at TEXT DEFAULT ''")
            except Exception:
                pass
        cur.execute(f"UPDATE {tbl} SET updated_at = ? WHERE updated_at IS NULL OR updated_at = ''", (BASELINE_TS,))

    conn.commit()

    # Seed data if first time
    cur.execute("SELECT value FROM settings WHERE key = 'is_initialized'")
    init_row = cur.fetchone()
    if not init_row:
        cur.execute("SELECT COUNT(*) FROM students")
        count = cur.fetchone()[0]
        if count == 0:
            seed_initial_data(conn)
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('is_initialized', '1')")
        conn.commit()

    conn.close()

def seed_initial_data(conn):
    """Seed data matching the reference image: 47 students, 45 present, 2 absent, avg 85.6%"""
    cur = conn.cursor()

    # 1. Default Settings
    default_settings = {
        'school_name': 'សាលាបឋម និងអនុវិទ្យាល័យ ហ៊ុន សែន',
        'academic_year': '2025-2026',
        'default_class': 'ថ្នាក់ទី 6A',
        'teacher_name': 'លោកគ្រូ សុខ ចិន្តា',
        'room': 'បន្ទប់ 102',
        'app_version': '1.0.0'
    }
    for k, v in default_settings.items():
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, v))

    # 2. Classes
    classes = [
        ('ថ្នាក់ទី 6A', 6, '2025-2026', 'លោកគ្រូ សុខ ចិន្តា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6B', 6, '2025-2026', 'អ្នកគ្រូ កែវ សុផល', 'បន្ទប់ 103'),
        ('ថ្នាក់ទី 7A', 7, '2025-2026', 'លោកគ្រូ ហេង វិបុល', 'បន្ទប់ 201'),
        ('ថ្នាក់ទី 7B', 7, '2025-2026', 'អ្នកគ្រូ ចាន់ ស្រីមុំ', 'បន្ទប់ 202'),
    ]
    cur.executemany('''
    INSERT OR IGNORE INTO classes (name, grade_level, academic_year, teacher_name, room)
    VALUES (?, ?, ?, ?, ?)
    ''', classes)

    # 3. 47 Students with POB, Father, Mother Info
    students_data = [
        ("STU-001", "សុន សូភ័ក្រ", "Son Sopheak", "ប្រុស", "2014-03-15", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "012 345 678", "ភ្នំពេញ", "សុន ចំរើន", "មន្ត្រីរាជការ", "ម៉ី សុវណ្ណ", "គ្រូបង្រៀន"),
        ("STU-002", "រិន សុធា", "Rin Sothea", "ស្រី", "2014-07-22", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "010 889 900", "ភ្នំពេញ", "រិន ថៃ", "អាជីវករ", "កែវ ធីតា", "អាជីវករ"),
        ("STU-003", "ម៉ុំ សាវិន្ទ", "Mom Savinth", "ប្រុស", "2014-01-10", "ខេត្តតាកែវ", "ថ្នាក់ទី 6A", "098 765 432", "កណ្តាល", "ម៉ុំ សាន", "កសិករ", "ស៊ុំ ផល្លា", "មេផ្ទះ"),
        ("STU-004", "ចាន់ សុធី", "Chan Sothey", "ស្រី", "2014-11-05", "ខេត្តកំពង់ចាម", "ថ្នាក់ទី 6A", "077 123 456", "ភ្នំពេញ", "ចាន់ ពិសិដ្ឋ", "វិស្វករ", "លឹម ស្រីមុំ", "បុគ្គលិកធនាគារ"), # Absent
        ("STU-005", "ថន សុគា", "Thorn Sokea", "ប្រុស", "2014-05-18", "ខេត្តព្រៃវែង", "ថ្នាក់ទី 6A", "089 223 344", "ភ្នំពេញ", "ថន គា", "ជាងសំណង់", "អ៊ុក គឹមសាន", "កាត់ដេរ"),
        ("STU-006", "កែវ ឡី", "Keo Ley", "ស្រី", "2014-09-30", "ខេត្តសៀមរាប", "ថ្នាក់ទី 6A", "092 334 455", "ភ្នំពេញ", "កែវ វិបុល", "មគ្គុទ្ទេសក៍", "ជា ណាវី", "មេផ្ទះ"),
        ("STU-007", "សាន ណៃល", "San Nail", "ប្រុស", "2014-12-12", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "015 667 788", "កណ្តាល", "សាន វ៉ាន", "កសិករ", "ចេង ពិសី", "កសិករ"),
        ("STU-008", "មាស សុជាតា", "Meas Socheata", "ស្រី", "2014-04-25", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "011 556 677", "ភ្នំពេញ", "មាស សុខ", "អ្នកបើកបរ", "អ៊ុំ សុខា", "អាជីវករ"),
        ("STU-009", "សេង ពិសិដ្ឋ", "Seng Piseth", "ប្រុស", "2014-06-14", "ខេត្តបាត់ដំបង", "ថ្នាក់ទី 6A", "086 445 566", "ភ្នំពេញ", "សេង រតនា", "មន្ត្រីរាជការ", "ម៉ៅ ចរិយា", "គិលានុបដ្ឋាយិកា"),
        ("STU-010", "ហេង ធីតា", "Heng Thida", "ស្រី", "2014-08-08", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "012 998 877", "កណ្តាល", "ហេង ឈាង", "អាជីវករ", "ស៊ុយ ម៉ាលី", "មេផ្ទះ"),
        ("STU-011", "ជា វណ្ណឌី", "Chea Vandy", "ប្រុស", "2014-02-19", "ខេត្តកំពង់ធំ", "ថ្នាក់ទី 6A", "093 112 233", "ភ្នំពេញ", "ជា សំអាត", "កសិករ", "នូ វ៉ាន់នី", "កសិករ"),
        ("STU-012", "គង់ សុផល", "Kong Sophal", "ប្រុស", "2014-10-11", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "078 443 322", "ភ្នំពេញ", "គង់ ម៉េង", "វិស្វករ", "តាន់ សុវណ្ណ", "បុគ្គលិករដ្ឋ"),
        ("STU-013", "អ៊ុក មុនីរត្ន", "Ouk Muniroth", "ស្រី", "2014-03-03", "ខេត្តកំពត", "ថ្នាក់ទី 6A", "095 887 766", "ភ្នំពេញ", "អ៊ុក រតនា", "មេធាវី", "ផន ផល្លី", "គ្រូបង្រៀន"),
        ("STU-014", "វ៉ាន់ សុខុម", "Van Sokhom", "ប្រុស", "2014-07-17", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "016 778 899", "កណ្តាល", "វ៉ាន់ សុភាព", "កសិករ", "ហុង ស្រីអូន", "កសិករ"),
        ("STU-015", "ឡុង ចិន្តា", "Long Chenda", "ស្រី", "2014-05-29", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "099 221 100", "ភ្នំពេញ", "ឡុង វិសាល", "វេជ្ជបណ្ឌិត", "ព្រំ សុខា", "ឱសថការី"),
        ("STU-016", "ស្រី វិចិត្រ", "Srey Vichet", "ប្រុស", "2014-09-04", "ខេត្តតាកែវ", "ថ្នាក់ទី 6A", "012 332 211", "ភ្នំពេញ", "ស្រី សំអុល", "កសិករ", "ម៉ក់ ចិន្តា", "មេផ្ទះ"),
        ("STU-017", "តេង សោភា", "Teng Sophea", "ស្រី", "2014-11-20", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "087 665 544", "កណ្តាល", "តេង ពិសិដ្ឋ", "ជាងម៉ាស៊ីន", "លី ស្រីពៅ", "អាជីវករ"),
        ("STU-018", "ព្រុំ រិទ្ធី", "Proum Rithy", "ប្រុស", "2014-01-28", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "097 554 433", "ភ្នំពេញ", "ព្រុំ ណារ៉េត", "មន្ត្រីយោធា", "ស៊ុំ ធីតា", "បុគ្គលិកឯកជន"),
        ("STU-019", "សំអុល សុភាព", "Sam Ol Sopheap", "ស្រី", "2014-06-06", "ខេត្តស្វាយរៀង", "ថ្នាក់ទី 6A", "010 334 422", "ភ្នំពេញ", "សំអុល សុខ", "កសិករ", "អ៊ុំ សុវណ្ណ", "កសិករ"),
        ("STU-020", "នួន បូរ៉ា", "Noun Bora", "ប្រុស", "2014-08-16", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "089 998 811", "ភ្នំពេញ", "នួន ចំរើន", "អាជីវករ", "កែវ សុខុម", "អាជីវករ"),
        ("STU-021", "យិន ស្រីពៅ", "Yin Sreypov", "ស្រី", "2014-12-01", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "092 776 655", "កណ្តាល", "យិន ណារិទ្ធ", "ជាងឈើ", "ឡុង ធីតា", "មេផ្ទះ"),
        ("STU-022", "ឌី រ៉ូហ្សា", "Dy Rosa", "ស្រី", "2014-04-14", "ខេត្តកំពង់ស្ពឺ", "ថ្នាក់ទី 6A", "077 889 911", "ភ្នំពេញ", "ឌី គឹមសាន", "កសិករ", "រស់ ផល្លី", "កាត់ដេរ"),
        ("STU-023", "ឈឹម វាសនា", "Chhim Veasna", "ប្រុស", "2014-10-23", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "015 443 311", "ភ្នំពេញ", "ឈឹម វិទូ", "គ្រូបង្រៀន", "ជា ចាន់ណា", "គណនេយ្យករ"),
        ("STU-024", "កែវ ស្រីណែត", "Keo Sreynet", "ស្រី", "2014-02-09", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "096 112 244", "ភ្នំពេញ", "កែវ មុនី", "អ្នករចនា", "សេង សុភា", "អាជីវករ"),
        ("STU-025", "សួស ពិសី", "Sous Pisey", "ប្រុស", "2014-07-07", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "011 223 399", "កណ្តាល", "សួស សំអុល", "កសិករ", "ប៉ែន សុជាតា", "កសិករ"),
        ("STU-026", "អាន ធីតា", "Arn Thida", "ស្រី", "2014-03-21", "ខេត្តកំពត", "ថ្នាក់ទី 6A", "086 554 411", "ភ្នំពេញ", "អាន វិសាល", "មន្ត្រីរាជការ", "ម៉ៅ សុភ័ក្ត្រ", "មេផ្ទះ"),
        ("STU-027", "ស៊ុន មុនី", "Sun Mony", "ប្រុស", "2014-09-12", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "098 332 211", "ភ្នំពេញ", "ស៊ុន ចាន់ដារ៉ា", "អាជីវករ", "លី ស្រីមុំ", "អាជីវករ"),
        ("STU-028", "លឹម ស្រីនិច", "Lim Sreynich", "ស្រី", "2014-11-18", "ខេត្តតាកែវ", "ថ្នាក់ទី 6A", "012 445 599", "ភ្នំពេញ", "លឹម ផល្លា", "កសិករ", "ហេង ស្រីពៅ", "មេផ្ទះ"), # Absent
        ("STU-029", "ម៉ៅ ដារ៉ា", "Mao Dara", "ប្រុស", "2014-05-02", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "078 667 711", "កណ្តាល", "ម៉ៅ វិបុល", "ជាងដែក", "ស៊ឹម ផល្លី", "កសិករ"),
        ("STU-030", "ខៀវ សុវណ្ណ", "Khiev Sovann", "ប្រុស", "2014-08-27", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "093 889 922", "ភ្នំពេញ", "ខៀវ គឹមហួរ", "បុគ្គលិកក្រុមហ៊ុន", "ជា សុផាត", "គណនេយ្យករ"),
        ("STU-031", "អៀង ចាន់ឌី", "Ieng Chandy", "ស្រី", "2014-01-15", "ខេត្តកំពង់ចាម", "ថ្នាក់ទី 6A", "087 112 255", "ភ្នំពេញ", "អៀង សុខុម", "កសិករ", "ម៉ម ស្រីអូន", "កសិករ"),
        ("STU-032", "ហុង សុខលី", "Hong Sokly", "ប្រុស", "2014-06-30", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "095 443 388", "ភ្នំពេញ", "ហុង គឹមស្រ៊ុន", "អាជីវករ", "តាន់ ម៉ាលី", "មេផ្ទះ"),
        ("STU-033", "រស់ សុភា", "Ros Sophea", "ស្រី", "2014-10-05", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "010 778 822", "កណ្តាល", "រស់ ណារិន", "កសិករ", "សេង សុផា", "កសិករ"),
        ("STU-034", "ម៉ែន វុទ្ធី", "Men Vuthy", "ប្រុស", "2014-04-09", "ខេត្តពោធិ៍សាត់", "ថ្នាក់ទី 6A", "089 556 611", "ភ្នំពេញ", "ម៉ែន សំអាត", "មន្ត្រីរដ្ឋបាល", "លឹម ធីតា", "គ្រូបង្រៀន"),
        ("STU-035", "សុខ ស្រីលក្ខណ៍", "Sok Sreyleak", "ស្រី", "2014-12-25", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "092 113 344", "ភ្នំពេញ", "សុខ សុវណ្ណា", "អ្នកបើកបរ", "អ៊ុំ ចិន្តា", "អាជីវករ"),
        ("STU-036", "ទាវ វ៉ាន់ដេត", "Teav Vandeth", "ប្រុស", "2014-02-14", "ខេត្តស្វាយរៀង", "ថ្នាក់ទី 6A", "016 998 833", "ភ្នំពេញ", "ទាវ សារ៉េត", "កសិករ", "ព្រុំ ស្រីមុំ", "កសិករ"),
        ("STU-037", "ស៊ាន សុគន្ធា", "Sean Sokunthea", "ស្រី", "2014-07-19", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "077 445 522", "កណ្តាល", "ស៊ាន ពិសិដ្ឋ", "វិស្វករ", "ចេង សោភា", "បុគ្គលិកឯកជន"),
        ("STU-038", "ផាន់ រតនា", "Phan Rathana", "ប្រុស", "2014-09-08", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "015 887 733", "ភ្នំពេញ", "ផាន់ ចំរើន", "អាជីវករ", "កែវ សុខា", "អាជីវករ"),
        ("STU-039", "សោម សុវត្តី", "Som Sovattey", "ស្រី", "2014-11-29", "ខេត្តកំពង់ធំ", "ថ្នាក់ទី 6A", "099 332 288", "ភ្នំពេញ", "សោម វិចិត្រ", "កសិករ", "ឡុង សុភាព", "មេផ្ទះ"),
        ("STU-040", "ជុំ វិបុល", "Chum Vibol", "ប្រុស", "2014-03-11", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "012 776 633", "ភ្នំពេញ", "ជុំ សុផល", "មន្ត្រីរាជការ", "ម៉ី សុវណ្ណ", "គិលានុបដ្ឋាយិកា"),
        ("STU-041", "អ៊ុំ ម៉ាលី", "Oum Maly", "ស្រី", "2014-05-16", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "086 223 377", "កណ្តាល", "អ៊ុំ ថៃ", "កសិករ", "ស៊ុំ ធីតា", "កសិករ"),
        ("STU-042", "ហេង បញ្ញា", "Heng Panha", "ប្រុស", "2014-08-03", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "098 554 488", "ភ្នំពេញ", "ហេង វិសាល", "វេជ្ជបណ្ឌិត", "លឹម ស្រីពៅ", "ឱសថការី"),
        ("STU-043", "គឹម ស្រីអូន", "Kim Srey Oun", "ស្រី", "2014-10-17", "ខេត្តតាកែវ", "ថ្នាក់ទី 6A", "078 112 299", "ភ្នំពេញ", "គឹម សំអុល", "កសិករ", "ផន ផល្លី", "មេផ្ទះ"),
        ("STU-044", "ឡោ វុឌ្ឍ", "Lor Vuddh", "ប្រុស", "2014-01-22", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "093 445 511", "ភ្នំពេញ", "ឡោ វុទ្ធី", "វិស្វករ", "ជា សុខុម", "អាជីវករ"),
        ("STU-045", "សៅ ពិសិដ្ឋ", "Sao Piseth", "ប្រុស", "2014-06-18", "ខេត្តកណ្តាល", "ថ្នាក់ទី 6A", "087 889 944", "កណ្តាល", "សៅ សុខ", "កសិករ", "រស់ សុវណ្ណា", "កសិករ"),
        ("STU-046", "ត្រាំង ចរិយា", "Trang Chariya", "ស្រី", "2014-09-24", "ភ្នំពេញ", "ថ្នាក់ទី 6A", "095 221 166", "ភ្នំពេញ", "ត្រាំង ណារ៉េត", "មន្ត្រីយោធា", "ម៉ៅ ស្រីមុំ", "គ្រូបង្រៀន"),
        ("STU-047", "ប៊ុន ថេង", "Bun Theng", "ប្រុស", "2014-12-08", "ខេត្តកំពត", "ថ្នាក់ទី 6A", "010 667 744", "ភ្នំពេញ", "ប៊ុន ចំរើន", "អាជីវករ", "ស៊ុយ ផល្លា", "អាជីវករ")
    ]

    cur.executemany('''
    INSERT INTO students (
        student_code, khmer_name, latin_name, gender, dob, pob, class_name, phone, address,
        father_name, father_job, mother_name, mother_job
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', students_data)

    # 4. Attendance for Today
    today_str = datetime.date.today().strftime('%Y-%m-%d')
    cur.execute("SELECT id, khmer_name FROM students WHERE class_name = 'ថ្នាក់ទី 6A' ORDER BY id")
    stu_rows = cur.fetchall()

    attendance_records = []
    for row in stu_rows:
        s_id = row['id']
        name = row['khmer_name']
        if name in ["ចាន់ សុធី", "លឹម ស្រីនិច"]:
            status = "អវត្តមាន"
            note = "ឈឺ" if name == "ចាន់ សុធី" else "ការរវល់គ្រួសារ"
        else:
            status = "មានវត្តមាន"
            note = ""
        attendance_records.append((s_id, today_str, 'ថ្នាក់ទី 6A', status, note))

    cur.executemany('''
    INSERT OR REPLACE INTO attendance (student_id, date, class_name, status, notes)
    VALUES (?, ?, ?, ?, ?)
    ''', attendance_records)

    # 5. Scores (Target class average = 85.6)
    import random
    random.seed(42)

    scores_records = []
    exam_period = "ខែវិច្ឆិកា"
    all_scores_temp = []

    for row in stu_rows:
        s_id = row['id']
        base = random.uniform(80.0, 91.0)
        khmer = round(min(100.0, max(65.0, base + random.uniform(-4, 4))), 1)
        math_sc = round(min(100.0, max(65.0, base + random.uniform(-5, 5))), 1)
        phys = round(min(100.0, max(65.0, base + random.uniform(-4, 4))), 1)
        chem = round(min(100.0, max(65.0, base + random.uniform(-4, 4))), 1)
        bio = round(min(100.0, max(65.0, base + random.uniform(-3, 3))), 1)
        hist = round(min(100.0, max(65.0, base + random.uniform(-4, 4))), 1)
        eng = round(min(100.0, max(65.0, base + random.uniform(-4, 4))), 1)
        
        tot = round(khmer + math_sc + phys + chem + bio + hist + eng, 1)
        avg = round(tot / 7.0, 1)
        all_scores_temp.append({
            'student_id': s_id,
            'khmer': khmer, 'math': math_sc, 'phys': phys,
            'chem': chem, 'bio': bio, 'hist': hist, 'eng': eng,
            'total': tot, 'avg': avg
        })

    current_avg = sum(s['avg'] for s in all_scores_temp) / len(all_scores_temp)
    diff = 85.6 - current_avg
    for s in all_scores_temp:
        s['avg'] = round(s['avg'] + diff, 1)
        s['total'] = round(s['avg'] * 7.0, 1)

    all_scores_temp.sort(key=lambda x: x['total'], reverse=True)
    for idx, s in enumerate(all_scores_temp, start=1):
        s['rank'] = idx
        if s['avg'] >= 90:
            s['grade'] = 'A'
        elif s['avg'] >= 80:
            s['grade'] = 'B'
        elif s['avg'] >= 70:
            s['grade'] = 'C'
        elif s['avg'] >= 60:
            s['grade'] = 'D'
        elif s['avg'] >= 50:
            s['grade'] = 'E'
        else:
            s['grade'] = 'F'

        scores_records.append((
            s['student_id'], 'ថ្នាក់ទី 6A', exam_period,
            s['khmer'], s['math'], s['phys'], s['chem'], s['bio'], s['hist'], s['eng'],
            s['total'], s['avg'], s['rank'], s['grade']
        ))

    cur.executemany('''
    INSERT OR REPLACE INTO scores (
        student_id, class_name, exam_period,
        khmer_lit, math, physics, chemistry, biology, history, english,
        total, average, rank, grade
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', scores_records)

    # 6. Default Timetable
    timetable_data = [
        ('ថ្នាក់ទី 6A', 'ច័ន្ទ', '07:00 - 08:00', 'ភាសាខ្មែរ', 'លោកគ្រូ សុខ ចិន្តា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ច័ន្ទ', '08:00 - 09:00', 'គណិតវិទ្យា', 'អ្នកគ្រូ ចាន់ សុធី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ច័ន្ទ', '09:15 - 10:15', 'រូបវិទ្យា', 'លោកគ្រូ ហេង វិបុល', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ច័ន្ទ', '10:15 - 11:15', 'ភាសាអង់គ្លេស', 'អ្នកគ្រូ រ៉ូហ្សា', 'បន្ទប់ 102'),

        ('ថ្នាក់ទី 6A', 'អង្គារ', '07:00 - 08:00', 'គណិតវិទ្យា', 'អ្នកគ្រូ ចាន់ សុធី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'អង្គារ', '08:00 - 09:00', 'ភាសាខ្មែរ', 'លោកគ្រូ សុខ ចិន្តា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'អង្គារ', '09:15 - 10:15', 'គីមីវិទ្យា', 'លោកគ្រូ ជា វណ្ណឌី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'អង្គារ', '10:15 - 11:15', 'ប្រវត្តិវិទ្យា', 'អ្នកគ្រូ សោភា', 'បន្ទប់ 102'),

        ('ថ្នាក់ទី 6A', 'ពុធ', '07:00 - 08:00', 'ជីវវិទ្យា', 'អ្នកគ្រូ កែវ ឡី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ពុធ', '08:00 - 09:00', 'គណិតវិទ្យា', 'អ្នកគ្រូ ចាន់ សុធី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ពុធ', '09:15 - 10:15', 'ភាសាខ្មែរ', 'លោកគ្រូ សុខ ចិន្តា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ពុធ', '10:15 - 11:15', 'កីឡា', 'លោកគ្រូ រិទ្ធី', 'តារាងបាល់'),

        ('ថ្នាក់ទី 6A', 'ព្រហស្បតិ៍', '07:00 - 08:00', 'រូបវិទ្យា', 'លោកគ្រូ ហេង វិបុល', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ព្រហស្បតិ៍', '08:00 - 09:00', 'ភាសាខ្មែរ', 'លោកគ្រូ សុខ ចិន្តា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ព្រហស្បតិ៍', '09:15 - 10:15', 'ភាសាអង់គ្លេស', 'អ្នកគ្រូ រ៉ូហ្សា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'ព្រហស្បតិ៍', '10:15 - 11:15', 'ពលរដ្ឋវិទ្យា', 'លោកគ្រូ សុខុម', 'បន្ទប់ 102'),

        ('ថ្នាក់ទី 6A', 'សុក្រ', '07:00 - 08:00', 'គណិតវិទ្យា', 'អ្នកគ្រូ ចាន់ សុធី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'សុក្រ', '08:00 - 09:00', 'ជីវវិទ្យា', 'អ្នកគ្រូ កែវ ឡី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'សុក្រ', '09:15 - 10:15', 'ភូមិវិទ្យា', 'អ្នកគ្រូ ចិន្តា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'សុក្រ', '10:15 - 11:15', 'គំនូរ និងសិល្បៈ', 'លោកគ្រូ វិចិត្រ', 'បន្ទប់ 102'),

        ('ថ្នាក់ទី 6A', 'សៅរ៍', '07:00 - 08:00', 'ភាសាខ្មែរ', 'លោកគ្រូ សុខ ចិន្តា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'សៅរ៍', '08:00 - 09:00', 'គណិតវិទ្យា', 'អ្នកគ្រូ ចាន់ សុធី', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'សៅរ៍', '09:15 - 10:15', 'ភាសាអង់គ្លេស', 'អ្នកគ្រូ រ៉ូហ្សា', 'បន្ទប់ 102'),
        ('ថ្នាក់ទី 6A', 'សៅរ៍', '10:15 - 11:15', 'សកម្មភាពថ្នាក់', 'លោកគ្រូ សុខ ចិន្តា', 'បន្ទប់ 102'),
    ]
    cur.executemany('''
    INSERT OR REPLACE INTO timetable (class_name, day_of_week, time_slot, subject, teacher, room)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', timetable_data)

    for tbl in ('classes', 'students', 'attendance', 'scores', 'timetable', 'settings'):
        cur.execute(f"UPDATE {tbl} SET updated_at = ? WHERE updated_at IS NULL OR updated_at = ''", (BASELINE_TS,))

    conn.commit()


# ============================================================
# API / Helper Functions for UI
# ============================================================

def get_classes():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM classes ORDER BY grade_level, name")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def _record_delete(cur, table_name, key_dict, deleted_at=None):
    ts = deleted_at or utc_now_iso()
    cur.execute(
        "INSERT INTO sync_deletes (table_name, key_json, deleted_at) VALUES (?, ?, ?)",
        (table_name, json.dumps(key_dict, ensure_ascii=False), ts)
    )

def add_class(name, grade_level=6, academic_year='2025-2026', teacher_name='', room=''):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        cur.execute('''
        INSERT INTO classes (name, grade_level, academic_year, teacher_name, room, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (name, grade_level, academic_year, teacher_name, room, now))
        conn.commit()
        return True, "បានបន្ថែមថ្នាក់រៀនជោគជ័យ"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def get_class_student_count(name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM students WHERE class_name = ?", (name,))
    count = cur.fetchone()[0]
    conn.close()
    return count

def delete_class(name):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        cur.execute("SELECT id, student_code FROM students WHERE class_name = ?", (name,))
        stu_rows = cur.fetchall()
        stu_ids = [r[0] for r in stu_rows]
        stu_codes = {r[0]: r[1] for r in stu_rows}

        if stu_ids:
            ph = ','.join('?' * len(stu_ids))
            cur.execute(f"SELECT student_id, date FROM attendance WHERE student_id IN ({ph})", stu_ids)
            for r in cur.fetchall():
                _record_delete(cur, 'attendance', {'student_code': stu_codes[r[0]], 'date': r[1]}, now)
            cur.execute(f"SELECT student_id, exam_period FROM scores WHERE student_id IN ({ph})", stu_ids)
            for r in cur.fetchall():
                _record_delete(cur, 'scores', {'student_code': stu_codes[r[0]], 'exam_period': r[1]}, now)
            cur.execute(f"DELETE FROM attendance WHERE student_id IN ({ph})", stu_ids)
            cur.execute(f"DELETE FROM scores WHERE student_id IN ({ph})", stu_ids)
            for code in stu_codes.values():
                _record_delete(cur, 'students', {'student_code': code}, now)

        cur.execute("SELECT day_of_week, time_slot FROM timetable WHERE class_name = ?", (name,))
        for r in cur.fetchall():
            _record_delete(cur, 'timetable', {'class_name': name, 'day_of_week': r[0], 'time_slot': r[1]}, now)
        _record_delete(cur, 'classes', {'name': name}, now)

        cur.execute("DELETE FROM attendance WHERE class_name = ?", (name,))
        cur.execute("DELETE FROM scores WHERE class_name = ?", (name,))
        cur.execute("DELETE FROM students WHERE class_name = ?", (name,))
        cur.execute("DELETE FROM timetable WHERE class_name = ?", (name,))
        cur.execute("DELETE FROM classes WHERE name = ?", (name,))
        conn.commit()
        return True, "បានលុបថ្នាក់រៀន និងទិន្នន័យពាក់ព័ន្ធដោយជោគជ័យ"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def get_students(class_name=None, search=None, gender=None):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if class_name and class_name != 'ទាំងអស់':
        query += " AND class_name = ?"
        params.append(class_name)

    if gender and gender != 'ទាំងអស់':
        query += " AND gender = ?"
        params.append(gender)

    if search:
        query += " AND (khmer_name LIKE ? OR latin_name LIKE ? OR student_code LIKE ? OR father_name LIKE ? OR mother_name LIKE ? OR pob LIKE ?)"
        s = f"%{search}%"
        params.extend([s, s, s, s, s, s])

    query += " ORDER BY id"
    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def get_student_by_id(student_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None

def get_next_student_code():
    """Generates the next unique student code, e.g. STU-048, preventing collisions."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT student_code FROM students")
    codes = [r[0] for r in cur.fetchall()]
    conn.close()

    import re
    max_num = 0
    for code in codes:
        match = re.search(r'STU-(\d+)', code)
        if match:
            try:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num
            except ValueError:
                pass
    return f"STU-{max_num + 1:03d}"

def add_student(student_code, khmer_name, latin_name, gender, dob, class_name, phone='', address='', pob='', father_name='', father_job='', mother_name='', mother_job=''):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        # Ensure class exists to prevent Foreign Key constraint error
        if class_name:
            cur.execute("SELECT id FROM classes WHERE name = ?", (class_name,))
            if not cur.fetchone():
                cur.execute("INSERT OR IGNORE INTO classes (name, updated_at) VALUES (?, ?)", (class_name, now))

        cur.execute('''
        INSERT INTO students (
            student_code, khmer_name, latin_name, gender, dob, class_name, phone, address,
            pob, father_name, father_job, mother_name, mother_job, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (student_code, khmer_name, latin_name, gender, dob, class_name, phone, address, pob, father_name, father_job, mother_name, mother_job, now))
        conn.commit()
        new_id = cur.lastrowid
        return True, new_id
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def update_student(student_id, student_code, khmer_name, latin_name, gender, dob, class_name, phone='', address='', pob='', father_name='', father_job='', mother_name='', mother_job=''):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        cur.execute("SELECT student_code, class_name FROM students WHERE id = ?", (student_id,))
        old_row = cur.fetchone()
        old_code = old_row['student_code'] if old_row else None
        old_class = old_row['class_name'] if old_row else None

        # Ensure class exists to prevent Foreign Key constraint error
        if class_name:
            cur.execute("SELECT id FROM classes WHERE name = ?", (class_name,))
            if not cur.fetchone():
                cur.execute("INSERT OR IGNORE INTO classes (name, updated_at) VALUES (?, ?)", (class_name, now))

        cur.execute('''
        UPDATE students
        SET student_code = ?, khmer_name = ?, latin_name = ?, gender = ?, dob = ?,
            class_name = ?, phone = ?, address = ?, pob = ?, father_name = ?, father_job = ?,
            mother_name = ?, mother_job = ?, updated_at = ?
        WHERE id = ?
        ''', (student_code, khmer_name, latin_name, gender, dob, class_name, phone, address, pob, father_name, father_job, mother_name, mother_job, now, student_id))

        if old_code and old_code != student_code:
            cur.execute("SELECT date FROM attendance WHERE student_id = ?", (student_id,))
            for r in cur.fetchall():
                _record_delete(cur, 'attendance', {'student_code': old_code, 'date': r[0]}, now)
            cur.execute("SELECT exam_period FROM scores WHERE student_id = ?", (student_id,))
            for r in cur.fetchall():
                _record_delete(cur, 'scores', {'student_code': old_code, 'exam_period': r[0]}, now)
            _record_delete(cur, 'students', {'student_code': old_code}, now)
            cur.execute("UPDATE attendance SET updated_at = ? WHERE student_id = ?", (now, student_id))
            cur.execute("UPDATE scores SET updated_at = ? WHERE student_id = ?", (now, student_id))

        if old_class and old_class != class_name:
            cur.execute("UPDATE attendance SET class_name = ?, updated_at = ? WHERE student_id = ?", (class_name, now, student_id))
            cur.execute("UPDATE scores SET class_name = ?, updated_at = ? WHERE student_id = ?", (class_name, now, student_id))

        conn.commit()
        return True, "បានកែប្រែទិន្នន័យជោគជ័យ"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def delete_student(student_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        cur.execute("SELECT student_code FROM students WHERE id = ?", (student_id,))
        row = cur.fetchone()
        if row:
            code = row['student_code']
            cur.execute("SELECT date FROM attendance WHERE student_id = ?", (student_id,))
            for r in cur.fetchall():
                _record_delete(cur, 'attendance', {'student_code': code, 'date': r[0]}, now)
            cur.execute("SELECT exam_period FROM scores WHERE student_id = ?", (student_id,))
            for r in cur.fetchall():
                _record_delete(cur, 'scores', {'student_code': code, 'exam_period': r[0]}, now)
            _record_delete(cur, 'students', {'student_code': code}, now)

        cur.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        return True, "បានលុបសិស្សជោគជ័យ"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def get_attendance_for_date(class_name, date_str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
    SELECT s.id, s.student_code, s.khmer_name, s.gender, s.class_name,
           COALESCE(a.status, 'មានវត្តមាន') AS status,
           COALESCE(a.notes, '') AS notes
    FROM students s
    LEFT JOIN attendance a ON s.id = a.student_id AND a.date = ?
    WHERE s.class_name = ?
    ORDER BY s.id
    ''', (date_str, class_name))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def save_attendance_batch(records):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        stamped = [(r[0], r[1], r[2], r[3], r[4], now) for r in records]
        cur.executemany('''
        INSERT OR REPLACE INTO attendance (student_id, date, class_name, status, notes, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', stamped)
        conn.commit()
        return True, "បានរក្សាទុកវត្តមានជោគជ័យ"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def get_dashboard_stats(class_name=None, date_str=None):
    if not class_name:
        class_name = 'ថ្នាក់ទី 6A'

    conn = get_connection()
    cur = conn.cursor()

    if not date_str:
        today = datetime.date.today().strftime('%Y-%m-%d')
        cur.execute("SELECT COUNT(*) FROM attendance WHERE date = ?", (today,))
        if cur.fetchone()[0] > 0:
            date_str = today
        else:
            cur.execute("SELECT date FROM attendance ORDER BY date DESC LIMIT 1")
            latest_row = cur.fetchone()
            date_str = latest_row['date'] if latest_row else today

    is_all = (class_name == 'ទាំងអស់')
    if is_all:
        cur.execute("SELECT COUNT(*) FROM students")
        total = cur.fetchone()[0]
        cur.execute('''
        SELECT s.id, s.student_code, s.khmer_name, s.gender, s.class_name,
               COALESCE(a.status, 'មានវត្តមាន') AS status
        FROM students s
        LEFT JOIN attendance a ON s.id = a.student_id AND a.date = ?
        ORDER BY s.id
        ''', (date_str,))
        rows = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT AVG(average) FROM scores")
        avg_row = cur.fetchone()[0]
    else:
        cur.execute("SELECT COUNT(*) FROM students WHERE class_name = ?", (class_name,))
        total = cur.fetchone()[0]
        cur.execute('''
        SELECT s.id, s.student_code, s.khmer_name, s.gender, s.class_name,
               COALESCE(a.status, 'មានវត្តមាន') AS status
        FROM students s
        LEFT JOIN attendance a ON s.id = a.student_id AND a.date = ?
        WHERE s.class_name = ?
        ORDER BY s.id
        ''', (date_str, class_name))
        rows = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT AVG(average) FROM scores WHERE class_name = ?", (class_name,))
        avg_row = cur.fetchone()[0]

    present = sum(1 for r in rows if r['status'] == 'មានវត្តមាន')
    absent = sum(1 for r in rows if r['status'] == 'អវត្តមាន')
    permission = sum(1 for r in rows if r['status'] == 'ច្បាប់')
    avg_score = round(float(avg_row), 1) if avg_row is not None else 0.0

    conn.close()
    return {
        'total': total,
        'present': present,
        'absent': absent,
        'permission': permission,
        'avg_score': avg_score,
        'students': rows
    }

def get_scores_for_class(class_name, exam_period):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
    SELECT s.id, s.student_code, s.khmer_name, s.gender, s.class_name,
           sc.khmer_lit, sc.math, sc.physics, sc.chemistry, sc.biology, sc.history, sc.english,
           sc.total, sc.average, sc.rank, sc.grade
    FROM students s
    LEFT JOIN scores sc ON s.id = sc.student_id AND sc.exam_period = ?
    WHERE s.class_name = ?
    ORDER BY COALESCE(sc.rank, 999), s.id
    ''', (exam_period, class_name))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def save_scores_batch(records):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        records_to_insert = []
        sorted_records = sorted(records, key=lambda x: x['total'], reverse=True)
        for rank, r in enumerate(sorted_records, start=1):
            avg = r['average']
            if avg >= 90:
                grade = 'A'
            elif avg >= 80:
                grade = 'B'
            elif avg >= 70:
                grade = 'C'
            elif avg >= 60:
                grade = 'D'
            elif avg >= 50:
                grade = 'E'
            else:
                grade = 'F'
            records_to_insert.append((
                r['student_id'], r['class_name'], r['exam_period'],
                r['khmer_lit'], r['math'], r['physics'], r['chemistry'],
                r['biology'], r['history'], r['english'],
                r['total'], avg, rank, grade, now
            ))

        cur.executemany('''
        INSERT OR REPLACE INTO scores (
            student_id, class_name, exam_period,
            khmer_lit, math, physics, chemistry, biology, history, english,
            total, average, rank, grade, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', records_to_insert)
        conn.commit()
        return True, "បានរក្សាទុកពិន្ទុជោគជ័យ"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def save_student_score(student_id, class_name, exam_period, khmer_lit, math, physics, chemistry, biology, history, english):
    """Saves or updates a single student's score and recalculates ranks and grades for the class."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        total = round(khmer_lit + math + physics + chemistry + biology + history + english, 1)
        average = round(total / 7.0, 1)

        # Ensure class exists
        if class_name:
            cur.execute("SELECT id FROM classes WHERE name = ?", (class_name,))
            if not cur.fetchone():
                cur.execute("INSERT OR IGNORE INTO classes (name, updated_at) VALUES (?, ?)", (class_name, now))

        # Check if record exists
        cur.execute('''
        SELECT id FROM scores WHERE student_id = ? AND exam_period = ?
        ''', (student_id, exam_period))
        row = cur.fetchone()

        if row:
            cur.execute('''
            UPDATE scores
            SET class_name = ?, khmer_lit = ?, math = ?, physics = ?,
                chemistry = ?, biology = ?, history = ?, english = ?,
                total = ?, average = ?, updated_at = ?
            WHERE id = ?
            ''', (class_name, khmer_lit, math, physics, chemistry, biology, history, english, total, average, now, row['id']))
        else:
            cur.execute('''
            INSERT INTO scores (
                student_id, class_name, exam_period,
                khmer_lit, math, physics, chemistry, biology, history, english,
                total, average, rank, grade, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, '', ?)
            ''', (student_id, class_name, exam_period, khmer_lit, math, physics, chemistry, biology, history, english, total, average, now))

        # Recalculate ranks and grades for all students in this class and exam_period
        cur.execute('''
        SELECT id, average, total FROM scores
        WHERE class_name = ? AND exam_period = ?
        ORDER BY total DESC
        ''', (class_name, exam_period))
        scores_list = cur.fetchall()
        for rank, r in enumerate(scores_list, start=1):
            avg = r['average']
            if avg >= 90:
                grade = 'A'
            elif avg >= 80:
                grade = 'B'
            elif avg >= 70:
                grade = 'C'
            elif avg >= 60:
                grade = 'D'
            elif avg >= 50:
                grade = 'E'
            else:
                grade = 'F'
            cur.execute("UPDATE scores SET rank = ?, grade = ?, updated_at = ? WHERE id = ?", (rank, grade, now, r['id']))

        conn.commit()
        return True, "បានរក្សាទុកពិន្ទុជោគជ័យ"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def get_timetable_for_class(class_name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM timetable WHERE class_name = ? ORDER BY day_of_week, time_slot", (class_name,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def save_timetable_slot(class_name, day, time_slot, subject, teacher='', room=''):
    conn = get_connection()
    cur = conn.cursor()
    try:
        now = utc_now_iso()
        cur.execute('''
        INSERT OR REPLACE INTO timetable (class_name, day_of_week, time_slot, subject, teacher, room, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (class_name, day, time_slot, subject, teacher, room, now))
        conn.commit()
        return True, "បានកែប្រែកាលវិភាគជោគជ័យ"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

def get_settings():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT key, value FROM settings")
    s = {r['key']: r['value'] for r in cur.fetchall()}
    conn.close()
    return s

def save_setting(key, value):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
        (key, str(value), utc_now_iso())
    )
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database tested and ready!")
