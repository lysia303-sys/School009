-- ============================================================================
-- Supabase Schema for Classroom Management System (ប្រព័ន្ធគ្រប់គ្រងថ្នាក់រៀន)
-- Run this script once in your Supabase Dashboard -> SQL Editor.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.classes (
    name TEXT PRIMARY KEY,
    grade_level INTEGER DEFAULT 6,
    academic_year TEXT DEFAULT '2025-2026',
    teacher_name TEXT DEFAULT '',
    room TEXT DEFAULT '',
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.students (
    student_code TEXT PRIMARY KEY,
    khmer_name TEXT NOT NULL,
    latin_name TEXT DEFAULT '',
    gender TEXT NOT NULL,
    dob TEXT DEFAULT '2014-01-01',
    pob TEXT DEFAULT '',
    class_name TEXT NOT NULL REFERENCES public.classes(name) ON UPDATE CASCADE ON DELETE CASCADE,
    phone TEXT DEFAULT '',
    address TEXT DEFAULT '',
    father_name TEXT DEFAULT '',
    father_job TEXT DEFAULT '',
    mother_name TEXT DEFAULT '',
    mother_job TEXT DEFAULT '',
    parent_name TEXT DEFAULT '',
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.attendance (
    student_code TEXT NOT NULL REFERENCES public.students(student_code) ON UPDATE CASCADE ON DELETE CASCADE,
    date TEXT NOT NULL,
    class_name TEXT NOT NULL,
    status TEXT NOT NULL,
    notes TEXT DEFAULT '',
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (student_code, date)
);

CREATE TABLE IF NOT EXISTS public.scores (
    student_code TEXT NOT NULL REFERENCES public.students(student_code) ON UPDATE CASCADE ON DELETE CASCADE,
    class_name TEXT NOT NULL,
    exam_period TEXT NOT NULL,
    khmer_lit DOUBLE PRECISION DEFAULT 80.0,
    math DOUBLE PRECISION DEFAULT 85.0,
    physics DOUBLE PRECISION DEFAULT 82.0,
    chemistry DOUBLE PRECISION DEFAULT 84.0,
    biology DOUBLE PRECISION DEFAULT 88.0,
    history DOUBLE PRECISION DEFAULT 86.0,
    english DOUBLE PRECISION DEFAULT 89.0,
    total DOUBLE PRECISION DEFAULT 0.0,
    average DOUBLE PRECISION DEFAULT 0.0,
    rank INTEGER DEFAULT 0,
    grade TEXT DEFAULT 'B',
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (student_code, exam_period)
);

CREATE TABLE IF NOT EXISTS public.timetable (
    class_name TEXT NOT NULL,
    day_of_week TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    subject TEXT NOT NULL DEFAULT '',
    teacher TEXT DEFAULT '',
    room TEXT DEFAULT '',
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (class_name, day_of_week, time_slot)
);

CREATE TABLE IF NOT EXISTS public.settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Disable RLS so the desktop app can sync directly with your project API key.
-- (If you enable RLS later, add policies permitting SELECT/INSERT/UPDATE/DELETE.)
ALTER TABLE public.classes DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.students DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.attendance DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.scores DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.timetable DISABLE ROW LEVEL SECURITY;
ALTER TABLE public.settings DISABLE ROW LEVEL SECURITY;
