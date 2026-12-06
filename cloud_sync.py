"""
Supabase Cloud Sync Manager for Classroom Management System.
Provides offline-first bidirectional sync between local SQLite (classroom.db)
and Supabase PostgREST API using natural unique keys and UTC updated_at timestamps.
"""

import datetime
import json
import os
import threading
import urllib.parse

import requests

import database

CLOUD_CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud_config.json")
_SYNC_LOCK = threading.Lock()
_BATCH_SIZE = 200
_PAGE_SIZE = 1000


def load_cloud_config():
    default = {
        "supabase_url": "",
        "supabase_key": "",
        "auto_sync": True,
        "last_sync": "",
    }
    if not os.path.exists(CLOUD_CONFIG_PATH):
        return default
    try:
        with open(CLOUD_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            default.update(data)
    except Exception:
        pass
    return default


def save_cloud_config(cfg):
    data = {
        "supabase_url": (cfg.get("supabase_url") or "").strip().rstrip("/"),
        "supabase_key": (cfg.get("supabase_key") or "").strip(),
        "auto_sync": bool(cfg.get("auto_sync", True)),
        "last_sync": cfg.get("last_sync") or "",
    }
    with open(CLOUD_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def is_configured(cfg=None):
    cfg = cfg or load_cloud_config()
    return bool((cfg.get("supabase_url") or "").strip() and (cfg.get("supabase_key") or "").strip())


def _parse_ts(ts_str):
    if not ts_str:
        return datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)
    try:
        norm = str(ts_str).strip().replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(norm)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except Exception:
        return datetime.datetime(2000, 1, 1, tzinfo=datetime.timezone.utc)


def _headers(api_key, extra=None):
    h = {
        "apikey": api_key,
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if extra:
        h.update(extra)
    return h


def test_connection(url, key):
    """Tests connectivity and table existence on Supabase."""
    url = (url or "").strip().rstrip("/")
    key = (key or "").strip()
    if not url or not key:
        return False, "សូមបញ្ចូល Supabase URL និង API Key ជាមុនសិន!"
    if not url.startswith("http://") and not url.startswith("https://"):
        return False, "Supabase URL ត្រូវតែចាប់ផ្តើមដោយ https://"

    try:
        resp = requests.get(
            f"{url}/rest/v1/classes?select=name&limit=1",
            headers=_headers(key),
            timeout=10,
        )
        if resp.status_code == 200:
            return True, "តភ្ជាប់ Supabase Cloud ជោគជ័យ!"
        if resp.status_code in (401, 403):
            return False, "API Key មិនត្រឹមត្រូវ ឬគ្មានសិទ្ធិចូលប្រើ (401/403)"
        if resp.status_code == 404:
            return False, "រកមិនឃើញតារាងក្នុង Supabase ទេ។ សូមយកកូដក្នុង supabase_schema.sql ទៅដំណើរការក្នុង SQL Editor ជាមុនសិន!"
        return False, f"មានបញ្ហាពី Server ({resp.status_code}): {resp.text[:200]}"
    except requests.exceptions.RequestException as e:
        return False, f"មិនអាចតភ្ជាប់អ៊ីនធឺណិត ឬ Supabase បានទេ:\n{e}"


def _fetch_all_remote(base_url, key, table_name):
    rows = []
    offset = 0
    while True:
        headers = _headers(key, {"Range": f"{offset}-{offset + _PAGE_SIZE - 1}"})
        resp = requests.get(f"{base_url}/rest/v1/{table_name}?select=*", headers=headers, timeout=20)
        if resp.status_code not in (200, 206):
            raise RuntimeError(f"GET {table_name} failed ({resp.status_code}): {resp.text[:200]}")
        batch = resp.json()
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < _PAGE_SIZE:
            break
        offset += _PAGE_SIZE
    return rows


def _upsert_remote(base_url, key, table_name, conflict_cols, records):
    if not records:
        return
    headers = _headers(key, {"Prefer": "resolution=merge-duplicates"})
    endpoint = f"{base_url}/rest/v1/{table_name}?on_conflict={conflict_cols}"
    for i in range(0, len(records), _BATCH_SIZE):
        chunk = records[i : i + _BATCH_SIZE]
        resp = requests.post(endpoint, headers=headers, json=chunk, timeout=25)
        if resp.status_code not in (200, 201, 204):
            raise RuntimeError(f"UPSERT {table_name} failed ({resp.status_code}): {resp.text[:250]}")


def _patch_remote_delete(base_url, key, table_name, key_dict, deleted_at):
    params = "&".join(
        f"{col}=eq.{urllib.parse.quote(str(val), safe='')}" for col, val in key_dict.items()
    )
    endpoint = f"{base_url}/rest/v1/{table_name}?{params}"
    resp = requests.patch(
        endpoint,
        headers=_headers(key),
        json={"is_deleted": True, "updated_at": deleted_at},
        timeout=15,
    )
    if resp.status_code not in (200, 204):
        raise RuntimeError(f"DELETE patch {table_name} failed ({resp.status_code}): {resp.text[:200]}")


def _row_key(table_name, row):
    if table_name == "classes":
        return (row["name"],)
    if table_name == "students":
        return (row["student_code"],)
    if table_name == "attendance":
        return (row["student_code"], row["date"])
    if table_name == "scores":
        return (row["student_code"], row["exam_period"])
    if table_name == "timetable":
        return (row["class_name"], row["day_of_week"], row["time_slot"])
    if table_name == "settings":
        return (row["key"],)
    raise ValueError(table_name)


def _key_dict_from_tuple(table_name, k_tuple):
    if table_name == "classes":
        return {"name": k_tuple[0]}
    if table_name == "students":
        return {"student_code": k_tuple[0]}
    if table_name == "attendance":
        return {"student_code": k_tuple[0], "date": k_tuple[1]}
    if table_name == "scores":
        return {"student_code": k_tuple[0], "exam_period": k_tuple[1]}
    if table_name == "timetable":
        return {"class_name": k_tuple[0], "day_of_week": k_tuple[1], "time_slot": k_tuple[2]}
    if table_name == "settings":
        return {"key": k_tuple[0]}
    raise ValueError(table_name)


def _load_local_snapshot(conn):
    cur = conn.cursor()
    snapshot = {}

    cur.execute("SELECT name, grade_level, academic_year, teacher_name, room, updated_at FROM classes")
    snapshot["classes"] = [dict(r) for r in cur.fetchall()]

    cur.execute("""
        SELECT student_code, khmer_name, latin_name, gender, dob, pob, class_name,
               phone, address, father_name, father_job, mother_name, mother_job,
               parent_name, updated_at
        FROM students
    """)
    snapshot["students"] = [dict(r) for r in cur.fetchall()]

    cur.execute("""
        SELECT s.student_code, a.date, a.class_name, a.status, a.notes, a.updated_at
        FROM attendance a
        JOIN students s ON s.id = a.student_id
    """)
    snapshot["attendance"] = [dict(r) for r in cur.fetchall()]

    cur.execute("""
        SELECT s.student_code, sc.class_name, sc.exam_period,
               sc.khmer_lit, sc.math, sc.physics, sc.chemistry,
               sc.biology, sc.history, sc.english,
               sc.total, sc.average, sc.rank, sc.grade, sc.updated_at
        FROM scores sc
        JOIN students s ON s.id = sc.student_id
    """)
    snapshot["scores"] = [dict(r) for r in cur.fetchall()]

    cur.execute("SELECT class_name, day_of_week, time_slot, subject, teacher, room, updated_at FROM timetable")
    snapshot["timetable"] = [dict(r) for r in cur.fetchall()]

    cur.execute("SELECT key, value, updated_at FROM settings WHERE key != 'is_initialized'")
    snapshot["settings"] = [dict(r) for r in cur.fetchall()]

    cur.execute("SELECT id, table_name, key_json, deleted_at FROM sync_deletes ORDER BY id")
    deletes = [dict(r) for r in cur.fetchall()]

    return snapshot, deletes


def _apply_local_upsert(cur, table_name, r):
    ts = r.get("updated_at") or database.utc_now_iso()
    if table_name == "classes":
        cur.execute(
            """
            INSERT INTO classes (name, grade_level, academic_year, teacher_name, room, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                grade_level = excluded.grade_level,
                academic_year = excluded.academic_year,
                teacher_name = excluded.teacher_name,
                room = excluded.room,
                updated_at = excluded.updated_at
            """,
            (
                r["name"],
                r.get("grade_level", 6),
                r.get("academic_year", "2025-2026"),
                r.get("teacher_name", ""),
                r.get("room", ""),
                ts,
            ),
        )
    elif table_name == "students":
        cur.execute(
            """
            INSERT INTO students (
                student_code, khmer_name, latin_name, gender, dob, pob, class_name,
                phone, address, father_name, father_job, mother_name, mother_job,
                parent_name, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_code) DO UPDATE SET
                khmer_name = excluded.khmer_name,
                latin_name = excluded.latin_name,
                gender = excluded.gender,
                dob = excluded.dob,
                pob = excluded.pob,
                class_name = excluded.class_name,
                phone = excluded.phone,
                address = excluded.address,
                father_name = excluded.father_name,
                father_job = excluded.father_job,
                mother_name = excluded.mother_name,
                mother_job = excluded.mother_job,
                parent_name = excluded.parent_name,
                updated_at = excluded.updated_at
            """,
            (
                r["student_code"],
                r["khmer_name"],
                r.get("latin_name", ""),
                r["gender"],
                r.get("dob", "2014-01-01"),
                r.get("pob", ""),
                r["class_name"],
                r.get("phone", ""),
                r.get("address", ""),
                r.get("father_name", ""),
                r.get("father_job", ""),
                r.get("mother_name", ""),
                r.get("mother_job", ""),
                r.get("parent_name", ""),
                ts,
            ),
        )
    elif table_name == "attendance":
        cur.execute("SELECT id FROM students WHERE student_code = ?", (r["student_code"],))
        stu = cur.fetchone()
        if not stu:
            return
        cur.execute(
            """
            INSERT INTO attendance (student_id, date, class_name, status, notes, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id, date) DO UPDATE SET
                class_name = excluded.class_name,
                status = excluded.status,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (stu[0], r["date"], r["class_name"], r["status"], r.get("notes", ""), ts),
        )
    elif table_name == "scores":
        cur.execute("SELECT id FROM students WHERE student_code = ?", (r["student_code"],))
        stu = cur.fetchone()
        if not stu:
            return
        cur.execute(
            """
            INSERT INTO scores (
                student_id, class_name, exam_period,
                khmer_lit, math, physics, chemistry, biology, history, english,
                total, average, rank, grade, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id, exam_period) DO UPDATE SET
                class_name = excluded.class_name,
                khmer_lit = excluded.khmer_lit,
                math = excluded.math,
                physics = excluded.physics,
                chemistry = excluded.chemistry,
                biology = excluded.biology,
                history = excluded.history,
                english = excluded.english,
                total = excluded.total,
                average = excluded.average,
                rank = excluded.rank,
                grade = excluded.grade,
                updated_at = excluded.updated_at
            """,
            (
                stu[0],
                r["class_name"],
                r["exam_period"],
                r.get("khmer_lit", 80.0),
                r.get("math", 85.0),
                r.get("physics", 82.0),
                r.get("chemistry", 84.0),
                r.get("biology", 88.0),
                r.get("history", 86.0),
                r.get("english", 89.0),
                r.get("total", 0.0),
                r.get("average", 0.0),
                r.get("rank", 0),
                r.get("grade", "B"),
                ts,
            ),
        )
    elif table_name == "timetable":
        cur.execute(
            """
            INSERT INTO timetable (class_name, day_of_week, time_slot, subject, teacher, room, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(class_name, day_of_week, time_slot) DO UPDATE SET
                subject = excluded.subject,
                teacher = excluded.teacher,
                room = excluded.room,
                updated_at = excluded.updated_at
            """,
            (
                r["class_name"],
                r["day_of_week"],
                r["time_slot"],
                r.get("subject", ""),
                r.get("teacher", ""),
                r.get("room", ""),
                ts,
            ),
        )
    elif table_name == "settings":
        if r["key"] == "is_initialized":
            return
        cur.execute(
            """
            INSERT INTO settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (r["key"], r["value"], ts),
        )


def _apply_local_delete(cur, table_name, k_tuple):
    if table_name == "classes":
        cur.execute("DELETE FROM classes WHERE name = ?", (k_tuple[0],))
    elif table_name == "students":
        cur.execute("DELETE FROM students WHERE student_code = ?", (k_tuple[0],))
    elif table_name == "attendance":
        cur.execute(
            "DELETE FROM attendance WHERE student_id = (SELECT id FROM students WHERE student_code = ?) AND date = ?",
            (k_tuple[0], k_tuple[1]),
        )
    elif table_name == "scores":
        cur.execute(
            "DELETE FROM scores WHERE student_id = (SELECT id FROM students WHERE student_code = ?) AND exam_period = ?",
            (k_tuple[0], k_tuple[1]),
        )
    elif table_name == "timetable":
        cur.execute(
            "DELETE FROM timetable WHERE class_name = ? AND day_of_week = ? AND time_slot = ?",
            (k_tuple[0], k_tuple[1], k_tuple[2]),
        )
    elif table_name == "settings":
        if k_tuple[0] != "is_initialized":
            cur.execute("DELETE FROM settings WHERE key = ?", (k_tuple[0],))


def sync_now():
    """
    Performs bidirectional sync between local SQLite and Supabase Cloud.
    Returns (success: bool, message: str, changed_local: bool).
    """
    cfg = load_cloud_config()
    if not is_configured(cfg):
        return False, "មិនទាន់បានកំណត់ Supabase Cloud ទេ", False

    base_url = cfg["supabase_url"].strip().rstrip("/")
    api_key = cfg["supabase_key"].strip()

    if not _SYNC_LOCK.acquire(blocking=False):
        return False, "កំពុង Sync ទិន្នន័យ...", False

    try:
        tables = ("classes", "students", "attendance", "scores", "timetable", "settings")
        conflict_map = {
            "classes": "name",
            "students": "student_code",
            "attendance": "student_code,date",
            "scores": "student_code,exam_period",
            "timetable": "class_name,day_of_week,time_slot",
            "settings": "key",
        }

        remote_data = {}
        for tbl in tables:
            remote_data[tbl] = _fetch_all_remote(base_url, api_key, tbl)

        conn = database.get_connection()
        try:
            local_snapshot, deletes_list = _load_local_snapshot(conn)
            cur = conn.cursor()

            deletes_by_table = {tbl: {} for tbl in tables}
            max_delete_id = 0
            for d in deletes_list:
                max_delete_id = max(max_delete_id, d["id"])
                tbl = d["table_name"]
                if tbl not in deletes_by_table:
                    continue
                kd = json.loads(d["key_json"])
                kt = _key_dict_to_tuple(tbl, kd)
                prev_ts = deletes_by_table[tbl].get(kt)
                if not prev_ts or _parse_ts(d["deleted_at"]) > _parse_ts(prev_ts):
                    deletes_by_table[tbl][kt] = d["deleted_at"]

            push_upserts = {tbl: [] for tbl in tables}
            push_deletes = {tbl: [] for tbl in tables}
            pull_upserts = {tbl: [] for tbl in tables}
            pull_deletes = {tbl: [] for tbl in tables}

            for tbl in tables:
                local_map = {_row_key(tbl, r): r for r in local_snapshot[tbl]}
                remote_map = {_row_key(tbl, r): r for r in remote_data[tbl]}
                del_map = deletes_by_table[tbl]

                all_keys = set(local_map.keys()) | set(remote_map.keys()) | set(del_map.keys())
                for kt in all_keys:
                    l_row = local_map.get(kt)
                    r_row = remote_map.get(kt)
                    d_ts_str = del_map.get(kt)

                    l_ts = _parse_ts(l_row.get("updated_at")) if l_row else None
                    r_ts = _parse_ts(r_row.get("updated_at")) if r_row else None
                    d_ts = _parse_ts(d_ts_str) if d_ts_str else None

                    # Ignore stale delete if record was re-created locally afterwards
                    if d_ts and l_ts and l_ts > d_ts:
                        d_ts = None

                    if d_ts and not l_row:
                        if r_row:
                            if not r_row.get("is_deleted"):
                                if d_ts >= r_ts:
                                    push_deletes[tbl].append((_key_dict_from_tuple(tbl, kt), d_ts_str))
                                else:
                                    pull_upserts[tbl].append(r_row)
                        continue

                    if l_row and not r_row:
                        rec = dict(l_row)
                        rec["is_deleted"] = False
                        rec["updated_at"] = rec.get("updated_at") or database.utc_now_iso()
                        push_upserts[tbl].append(rec)
                    elif r_row and not l_row:
                        if not r_row.get("is_deleted"):
                            pull_upserts[tbl].append(r_row)
                    elif l_row and r_row:
                        if r_row.get("is_deleted"):
                            if r_ts >= l_ts:
                                pull_deletes[tbl].append(kt)
                            else:
                                rec = dict(l_row)
                                rec["is_deleted"] = False
                                push_upserts[tbl].append(rec)
                        else:
                            if l_ts > r_ts:
                                rec = dict(l_row)
                                rec["is_deleted"] = False
                                push_upserts[tbl].append(rec)
                            elif r_ts > l_ts:
                                pull_upserts[tbl].append(r_row)

            # 1. Push upserts in parent-first order
            pushed_count = 0
            for tbl in ("classes", "students", "attendance", "scores", "timetable", "settings"):
                if push_upserts[tbl]:
                    _upsert_remote(base_url, api_key, tbl, conflict_map[tbl], push_upserts[tbl])
                    pushed_count += len(push_upserts[tbl])

            # 2. Push deletes in child-first order
            for tbl in ("attendance", "scores", "timetable", "students", "classes", "settings"):
                for key_dict, d_ts_str in push_deletes[tbl]:
                    _patch_remote_delete(base_url, api_key, tbl, key_dict, d_ts_str)
                    pushed_count += 1

            # 3. Apply pulls to local SQLite
            pulled_count = 0
            for tbl in ("classes", "students", "attendance", "scores", "timetable", "settings"):
                for r in pull_upserts[tbl]:
                    _apply_local_upsert(cur, tbl, r)
                    pulled_count += 1

            for tbl in ("attendance", "scores", "timetable", "students", "classes", "settings"):
                for kt in pull_deletes[tbl]:
                    _apply_local_delete(cur, tbl, kt)
                    pulled_count += 1

            if max_delete_id > 0:
                cur.execute("DELETE FROM sync_deletes WHERE id <= ?", (max_delete_id,))

            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        cfg["last_sync"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_cloud_config(cfg)

        changed_local = pulled_count > 0
        msg = f"Sync ជោគជ័យ (បញ្ជូន: {pushed_count}, ទាញយក: {pulled_count})"
        return True, msg, changed_local

    except requests.exceptions.RequestException as e:
        return False, f"ក្រៅបណ្តាញ / មិនអាចភ្ជាប់ Cloud: {e}", False
    except Exception as e:
        return False, f"កំហុស Cloud Sync: {e}", False
    finally:
        _SYNC_LOCK.release()


def _key_dict_to_tuple(table_name, kd):
    if table_name == "classes":
        return (kd["name"],)
    if table_name == "students":
        return (kd["student_code"],)
    if table_name == "attendance":
        return (kd["student_code"], kd["date"])
    if table_name == "scores":
        return (kd["student_code"], kd["exam_period"])
    if table_name == "timetable":
        return (kd["class_name"], kd["day_of_week"], kd["time_slot"])
    if table_name == "settings":
        return (kd["key"],)
    raise ValueError(table_name)
