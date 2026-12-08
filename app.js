/* Classroom Management System - Web Edition with Supabase Cloud Sync */
(() => {
  'use strict';

  const STORAGE_DB_KEY = 'cms_local_db_v1';
  const STORAGE_CFG_KEY = 'cms_cloud_cfg_v1';
  const BASELINE_TS = '2000-01-01T00:00:00+00:00';
  const TIME_SLOTS = ['07:00 - 08:00', '08:00 - 09:00', '09:15 - 10:15', '10:15 - 11:15', '13:30 - 14:30', '14:30 - 15:30'];
  const DAYS = ['ច័ន្ទ', 'អង្គារ', 'ពុធ', 'ព្រហស្បតិ៍', 'សុក្រ', 'សៅរ៍'];

  let db = null;
  let syncInProgress = false;
  let syncTimer = null;
  let lastAutoSyncAt = 0;

  const utcNowIso = () => new Date().toISOString().replace(/\.\d{3}Z$/, '+00:00');
  const todayYmd = () => {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  };

  const parseTs = (s) => {
    if (!s) return new Date(BASELINE_TS).getTime();
    const t = Date.parse(String(s));
    return Number.isNaN(t) ? new Date(BASELINE_TS).getTime() : t;
  };

  const escapeHtml = (str) => String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

  function showToast(msg, ms = 2800) {
    const el = document.getElementById('toast');
    el.textContent = msg;
    el.classList.remove('hidden');
    clearTimeout(el._tid);
    el._tid = setTimeout(() => el.classList.add('hidden'), ms);
  }

  /* ======================== INITIAL SEED & LOCAL DB ======================== */
  function createSeedDb() {
    const classes = [
      { name: 'ថ្នាក់ទី 6A', grade_level: 6, academic_year: '2025-2026', teacher_name: 'លោកគ្រូ សុខ ចិន្តា', room: 'បន្ទប់ 102', updated_at: BASELINE_TS },
      { name: 'ថ្នាក់ទី 6B', grade_level: 6, academic_year: '2025-2026', teacher_name: 'អ្នកគ្រូ កែវ សុផល', room: 'បន្ទប់ 103', updated_at: BASELINE_TS },
      { name: 'ថ្នាក់ទី 7A', grade_level: 7, academic_year: '2025-2026', teacher_name: 'លោកគ្រូ ហេង វិបុល', room: 'បន្ទប់ 201', updated_at: BASELINE_TS },
      { name: 'ថ្នាក់ទី 7B', grade_level: 7, academic_year: '2025-2026', teacher_name: 'អ្នកគ្រូ ចាន់ ស្រីមុំ', room: 'បន្ទប់ 202', updated_at: BASELINE_TS },
    ];

    const demoStudents = [
      ['STU-001', 'សុន សូភ័ក្រ', 'Son Sopheak', 'ប្រុស', '2014-03-15', 'ខេត្តកណ្តាល', 'ថ្នាក់ទី 6A', '012 345 678', 'ភ្នំពេញ', 'សុន ចំរើន', 'មន្ត្រីរាជការ', 'ម៉ី សុវណ្ណ', 'គ្រូបង្រៀន'],
      ['STU-002', 'រិន សុធា', 'Rin Sothea', 'ស្រី', '2014-07-22', 'ភ្នំពេញ', 'ថ្នាក់ទី 6A', '010 889 900', 'ភ្នំពេញ', 'រិន ថៃ', 'អាជីវករ', 'កែវ ធីតា', 'អាជីវករ'],
      ['STU-003', 'ម៉ុំ សាវិន្ទ', 'Mom Savinth', 'ប្រុស', '2014-01-10', 'ខេត្តតាកែវ', 'ថ្នាក់ទី 6A', '098 765 432', 'កណ្តាល', 'ម៉ុំ សាន', 'កសិករ', 'ស៊ុំ ផល្លា', 'មេផ្ទះ'],
      ['STU-004', 'ចាន់ សុធី', 'Chan Sothey', 'ស្រី', '2014-11-05', 'ខេត្តកំពង់ចាម', 'ថ្នាក់ទី 6A', '077 123 456', 'ភ្នំពេញ', 'ចាន់ ពិសិដ្ឋ', 'វិស្វករ', 'លឹម ស្រីមុំ', 'បុគ្គលិកធនាគារ'],
      ['STU-005', 'ថន សុគា', 'Thorn Sokea', 'ប្រុស', '2014-05-18', 'ខេត្តព្រៃវែង', 'ថ្នាក់ទី 6A', '089 223 344', 'ភ្នំពេញ', 'ថន គា', 'ជាងសំណង់', 'អ៊ុក គឹមសាន', 'កាត់ដេរ'],
      ['STU-006', 'កែវ ឡី', 'Keo Ley', 'ស្រី', '2014-09-30', 'ខេត្តសៀមរាប', 'ថ្នាក់ទី 6A', '092 334 455', 'ភ្នំពេញ', 'កែវ វិបុល', 'មគ្គុទ្ទេសក៍', 'ជា ណាវី', 'មេផ្ទះ'],
    ].map(r => ({
      student_code: r[0], khmer_name: r[1], latin_name: r[2], gender: r[3], dob: r[4], pob: r[5],
      class_name: r[6], phone: r[7], address: r[8], father_name: r[9], father_job: r[10],
      mother_name: r[11], mother_job: r[12], parent_name: '', updated_at: BASELINE_TS
    }));

    const tDay = todayYmd();
    const attendance = demoStudents.map(s => ({
      student_code: s.student_code,
      date: tDay,
      class_name: s.class_name,
      status: s.student_code === 'STU-004' ? 'អវត្តមាន' : 'មានវត្តមាន',
      notes: s.student_code === 'STU-004' ? 'ឈឺ' : '',
      updated_at: BASELINE_TS,
    }));

    const scores = demoStudents.map((s, idx) => {
      const avg = 88 - idx * 2;
      const tot = Number((avg * 7).toFixed(1));
      return {
        student_code: s.student_code, class_name: s.class_name, exam_period: 'ខែវិច្ឆិកា',
        khmer_lit: avg, math: avg, physics: avg, chemistry: avg, biology: avg, history: avg, english: avg,
        total: tot, average: avg, rank: idx + 1, grade: avg >= 90 ? 'A' : (avg >= 80 ? 'B' : 'C'),
        updated_at: BASELINE_TS
      };
    });

    const timetable = [
      { class_name: 'ថ្នាក់ទី 6A', day_of_week: 'ច័ន្ទ', time_slot: '07:00 - 08:00', subject: 'ភាសាខ្មែរ', teacher: 'លោកគ្រូ សុខ ចិន្តា', room: 'បន្ទប់ 102', updated_at: BASELINE_TS },
      { class_name: 'ថ្នាក់ទី 6A', day_of_week: 'ច័ន្ទ', time_slot: '08:00 - 09:00', subject: 'គណិតវិទ្យា', teacher: 'អ្នកគ្រូ ចាន់ សុធី', room: 'បន្ទប់ 102', updated_at: BASELINE_TS },
      { class_name: 'ថ្នាក់ទី 6A', day_of_week: 'អង្គារ', time_slot: '07:00 - 08:00', subject: 'គណិតវិទ្យា', teacher: 'អ្នកគ្រូ ចាន់ សុធី', room: 'បន្ទប់ 102', updated_at: BASELINE_TS },
    ];

    const settings = [
      { key: 'school_name', value: 'សាលាបឋម និងអនុវិទ្យាល័យ ហ៊ុន សែន', updated_at: BASELINE_TS },
      { key: 'academic_year', value: '2025-2026', updated_at: BASELINE_TS },
      { key: 'teacher_name', value: 'លោកគ្រូ សុខ ចិន្តា', updated_at: BASELINE_TS },
      { key: 'room', value: 'បន្ទប់ 102', updated_at: BASELINE_TS },
    ];

    return { classes, students: demoStudents, attendance, scores, timetable, settings, sync_deletes: [] };
  }

  function loadDb() {
    try {
      const raw = localStorage.getItem(STORAGE_DB_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && Array.isArray(parsed.classes) && Array.isArray(parsed.students)) {
          parsed.attendance = parsed.attendance || [];
          parsed.scores = parsed.scores || [];
          parsed.timetable = parsed.timetable || [];
          parsed.settings = parsed.settings || [];
          parsed.sync_deletes = parsed.sync_deletes || [];
          return parsed;
        }
      }
    } catch (_) {}
    const seed = createSeedDb();
    localStorage.setItem(STORAGE_DB_KEY, JSON.stringify(seed));
    return seed;
  }

  function saveDb() {
    localStorage.setItem(STORAGE_DB_KEY, JSON.stringify(db));
  }

  const DEFAULT_SUPABASE_URL = 'https://gqqqpzbmskghvupntumd.supabase.co';
  // បញ្ចូល Supabase anon / publishable key នៅទីនេះ ប្រសិនបើចង់ឱ្យគ្រប់ឧបករណ៍ (ទូរស័ព្ទ) ភ្ជាប់ដោយស្វ័យប្រវត្តិ (ហាមដាក់ service_role key)
  const DEFAULT_SUPABASE_KEY = '';

  function normalizeSupabaseUrl(url) {
    return (url || '').trim().replace(/\/+$/, '').replace(/\/rest\/v1$/i, '');
  }

  function loadCloudCfg() {
    const def = { supabase_url: DEFAULT_SUPABASE_URL, supabase_key: DEFAULT_SUPABASE_KEY, auto_sync: true, last_sync: '' };
    try {
      const raw = localStorage.getItem(STORAGE_CFG_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        return {
          ...def,
          ...parsed,
          supabase_url: normalizeSupabaseUrl(parsed.supabase_url) || DEFAULT_SUPABASE_URL,
          supabase_key: (parsed.supabase_key || '').trim() || DEFAULT_SUPABASE_KEY,
        };
      }
    } catch (_) {}
    return def;
  }

  function applyCloudCfgFromHash() {
    const hash = window.location.hash || '';
    if (!hash.includes('sb_key=')) return false;
    try {
      const params = new URLSearchParams(hash.slice(1));
      const sbKey = (params.get('sb_key') || '').trim();
      const sbUrl = normalizeSupabaseUrl(params.get('sb_url') || '');
      if (!sbKey) return false;
      const cur = loadCloudCfg();
      saveCloudCfg({
        ...cur,
        supabase_url: sbUrl || cur.supabase_url || DEFAULT_SUPABASE_URL,
        supabase_key: sbKey,
        auto_sync: true,
      });
      if (window.history && window.history.replaceState) {
        window.history.replaceState(null, '', window.location.pathname + window.location.search);
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  function saveCloudCfg(cfg) {
    const clean = {
      supabase_url: normalizeSupabaseUrl(cfg.supabase_url),
      supabase_key: (cfg.supabase_key || '').trim(),
      auto_sync: Boolean(cfg.auto_sync),
      last_sync: cfg.last_sync || '',
    };
    localStorage.setItem(STORAGE_CFG_KEY, JSON.stringify(clean));
    return clean;
  }

  function isCloudConfigured(cfg = loadCloudCfg()) {
    return Boolean(cfg.supabase_url && cfg.supabase_key);
  }

  function calcGrade(avg) {
    if (avg >= 90) return 'A';
    if (avg >= 80) return 'B';
    if (avg >= 70) return 'C';
    if (avg >= 60) return 'D';
    if (avg >= 50) return 'E';
    return 'F';
  }

  function recordDelete(table_name, key_obj, ts = utcNowIso()) {
    db.sync_deletes.push({ table_name, key_obj, deleted_at: ts });
  }

  /* ======================== SUPABASE CLOUD SYNC ======================== */
  function sbHeaders(key, extra = {}) {
    return {
      apikey: key,
      Authorization: `Bearer ${key}`,
      'Content-Type': 'application/json',
      ...extra,
    };
  }

  function rowKey(tbl, r) {
    if (tbl === 'classes') return r.name;
    if (tbl === 'students') return r.student_code;
    if (tbl === 'attendance') return `${r.student_code}||${r.date}`;
    if (tbl === 'scores') return `${r.student_code}||${r.exam_period}`;
    if (tbl === 'timetable') return `${r.class_name}||${r.day_of_week}||${r.time_slot}`;
    if (tbl === 'settings') return r.key;
    throw new Error(tbl);
  }

  function keyObjFromKey(tbl, k) {
    const parts = k.split('||');
    if (tbl === 'classes') return { name: parts[0] };
    if (tbl === 'students') return { student_code: parts[0] };
    if (tbl === 'attendance') return { student_code: parts[0], date: parts[1] };
    if (tbl === 'scores') return { student_code: parts[0], exam_period: parts[1] };
    if (tbl === 'timetable') return { class_name: parts[0], day_of_week: parts[1], time_slot: parts[2] };
    if (tbl === 'settings') return { key: parts[0] };
    throw new Error(tbl);
  }

  async function fetchAllRemote(baseUrl, apiKey, tbl) {
    const rows = [];
    let offset = 0;
    const pageSize = 1000;
    while (true) {
      const resp = await fetch(`${baseUrl}/rest/v1/${tbl}?select=*`, {
        headers: sbHeaders(apiKey, { Range: `${offset}-${offset + pageSize - 1}` }),
      });
      if (!resp.ok) throw new Error(`GET ${tbl} (${resp.status})`);
      const batch = await resp.json();
      if (!batch.length) break;
      rows.push(...batch);
      if (batch.length < pageSize) break;
      offset += pageSize;
    }
    return rows;
  }

  async function upsertRemote(baseUrl, apiKey, tbl, conflictCols, records) {
    if (!records.length) return;
    for (let i = 0; i < records.length; i += 200) {
      const chunk = records.slice(i, i + 200);
      const resp = await fetch(`${baseUrl}/rest/v1/${tbl}?on_conflict=${encodeURIComponent(conflictCols)}`, {
        method: 'POST',
        headers: sbHeaders(apiKey, { Prefer: 'resolution=merge-duplicates' }),
        body: JSON.stringify(chunk),
      });
      if (!resp.ok) {
        const txt = await resp.text();
        throw new Error(`UPSERT ${tbl} (${resp.status}): ${txt.slice(0, 180)}`);
      }
    }
  }

  async function patchRemoteDelete(baseUrl, apiKey, tbl, keyObj, deletedAt) {
    const qs = Object.entries(keyObj)
      .map(([k, v]) => `${encodeURIComponent(k)}=eq.${encodeURIComponent(String(v))}`)
      .join('&');
    const resp = await fetch(`${baseUrl}/rest/v1/${tbl}?${qs}`, {
      method: 'PATCH',
      headers: sbHeaders(apiKey),
      body: JSON.stringify({ is_deleted: true, updated_at: deletedAt }),
    });
    if (!resp.ok) throw new Error(`PATCH ${tbl} (${resp.status})`);
  }

  function setCloudUiState(state, text) {
    const badge = document.getElementById('cloudBadge');
    const footer = document.getElementById('footerStatus');
    badge.className = `cloud-badge ${state}`;
    badge.textContent = text;
    footer.textContent = text;
    renderCloudSettingsInfo();
  }

  async function testCloudConnection() {
    const url = normalizeSupabaseUrl(document.getElementById('sbUrlInput').value);
    const key = document.getElementById('sbKeyInput').value.trim();
    if (!url || !key) {
      alert('សូមបញ្ចូល Supabase URL និង API Key ជាមុនសិន!');
      return;
    }
    try {
      const resp = await fetch(`${url}/rest/v1/classes?select=name&limit=1`, { headers: sbHeaders(key) });
      if (resp.ok) {
        saveCloudCfg({ ...loadCloudCfg(), supabase_url: url, supabase_key: key, auto_sync: document.getElementById('sbAutoSyncChk').checked });
        setCloudUiState('online', '☁ បានភ្ជាប់ Supabase');
        alert('តភ្ជាប់ Supabase Cloud ជោគជ័យ!');
      } else if (resp.status === 404) {
        alert('រកមិនឃើញតារាងក្នុង Supabase ទេ។ សូម Run កូដ supabase_schema.sql ក្នុង SQL Editor ជាមុនសិន!');
      } else {
        alert(`បរាជ័យ (${resp.status}): សូមពិនិត្យ URL និង API Key`);
      }
    } catch (e) {
      alert(`មិនអាចតភ្ជាប់បានទេ:\n${e.message}`);
    }
  }

  async function syncWithCloud(manual = false) {
    const cfg = loadCloudCfg();
    if (!isCloudConfigured(cfg)) {
      if (manual) {
        switchPage('settings');
        showToast('សូមបញ្ចូល Supabase URL និង Key ជាមុនសិន');
      }
      setCloudUiState('offline', 'រក្សាទុកក្នុងម៉ាស៊ីន');
      return;
    }
    if (syncInProgress) return;
    syncInProgress = true;
    setCloudUiState('syncing', '☁ កំពុង Sync...');

    try {
      const tables = ['classes', 'students', 'attendance', 'scores', 'timetable', 'settings'];
      const conflictMap = {
        classes: 'name',
        students: 'student_code',
        attendance: 'student_code,date',
        scores: 'student_code,exam_period',
        timetable: 'class_name,day_of_week,time_slot',
        settings: 'key',
      };

      const remoteData = {};
      for (const tbl of tables) {
        remoteData[tbl] = await fetchAllRemote(cfg.supabase_url, cfg.supabase_key, tbl);
      }

      const isFirstSync = !cfg.last_sync;
      const remoteHasData = tables.some(t => remoteData[t].some(r => !r.is_deleted));
      const baselineMs = parseTs(BASELINE_TS);

      const deletesByTbl = {};
      tables.forEach(t => { deletesByTbl[t] = {}; });
      const processedDeleteCount = db.sync_deletes.length;
      for (const d of db.sync_deletes) {
        if (!deletesByTbl[d.table_name]) continue;
        const k = rowKey(d.table_name, d.key_obj);
        const prev = deletesByTbl[d.table_name][k];
        if (!prev || parseTs(d.deleted_at) > parseTs(prev)) {
          deletesByTbl[d.table_name][k] = d.deleted_at;
        }
      }

      let pushed = 0;
      let pulled = 0;
      const pushUpserts = {};
      const pushDeletes = {};
      const pullUpserts = {};
      const pullDeletes = {};
      tables.forEach(t => {
        pushUpserts[t] = [];
        pushDeletes[t] = [];
        pullUpserts[t] = [];
        pullDeletes[t] = [];
      });

      for (const tbl of tables) {
        const lMap = new Map(db[tbl].filter(r => tbl !== 'settings' || r.key !== 'is_initialized').map(r => [rowKey(tbl, r), r]));
        const rMap = new Map(remoteData[tbl].map(r => [rowKey(tbl, r), r]));
        const dMap = deletesByTbl[tbl];
        const allKeys = new Set([...lMap.keys(), ...rMap.keys(), ...Object.keys(dMap)]);

        for (const k of allKeys) {
          const lRow = lMap.get(k);
          const rRow = rMap.get(k);
          let dStr = dMap[k];
          const lTs = lRow ? parseTs(lRow.updated_at) : null;
          const rTs = rRow ? parseTs(rRow.updated_at) : null;
          let dTs = dStr ? parseTs(dStr) : null;

          if (dTs && lTs && lTs > dTs) {
            dTs = null;
          }

          if (dTs && !lRow) {
            if (rRow && !rRow.is_deleted) {
              if (dTs >= rTs) pushDeletes[tbl].push({ keyObj: keyObjFromKey(tbl, k), deletedAt: dStr });
              else pullUpserts[tbl].push(rRow);
            }
            continue;
          }

          if (lRow && !rRow) {
            if (isFirstSync && remoteHasData && lTs <= baselineMs) {
              pullDeletes[tbl].push(k);
            } else {
              pushUpserts[tbl].push({ ...lRow, is_deleted: false, updated_at: lRow.updated_at || utcNowIso() });
            }
          } else if (rRow && !lRow) {
            if (!rRow.is_deleted) pullUpserts[tbl].push(rRow);
          } else if (lRow && rRow) {
            if (rRow.is_deleted) {
              if (rTs >= lTs) pullDeletes[tbl].push(k);
              else pushUpserts[tbl].push({ ...lRow, is_deleted: false });
            } else if (lTs > rTs) {
              pushUpserts[tbl].push({ ...lRow, is_deleted: false });
            } else if (rTs > lTs) {
              pullUpserts[tbl].push(rRow);
            }
          }
        }
      }

      for (const tbl of ['classes', 'students', 'attendance', 'scores', 'timetable', 'settings']) {
        if (pushUpserts[tbl].length) {
          await upsertRemote(cfg.supabase_url, cfg.supabase_key, tbl, conflictMap[tbl], pushUpserts[tbl]);
          pushed += pushUpserts[tbl].length;
        }
      }
      for (const tbl of ['attendance', 'scores', 'timetable', 'students', 'classes', 'settings']) {
        for (const item of pushDeletes[tbl]) {
          await patchRemoteDelete(cfg.supabase_url, cfg.supabase_key, tbl, item.keyObj, item.deletedAt);
          pushed += 1;
        }
      }

      // Apply pulled updates locally
      for (const tbl of tables) {
        const map = new Map(db[tbl].map(r => [rowKey(tbl, r), r]));
        for (const r of pullUpserts[tbl]) {
          const clean = { ...r };
          delete clean.is_deleted;
          map.set(rowKey(tbl, clean), clean);
          pulled += 1;
        }
        for (const k of pullDeletes[tbl]) {
          if (map.delete(k)) pulled += 1;
        }
        db[tbl] = Array.from(map.values());
      }

      if (processedDeleteCount > 0) {
        db.sync_deletes.splice(0, processedDeleteCount);
      }
      saveDb();

      const nowStr = new Date().toLocaleTimeString('en-GB', { hour12: false });
      lastAutoSyncAt = Date.now();
      saveCloudCfg({ ...cfg, last_sync: `${todayYmd()} ${nowStr}` });
      setCloudUiState('online', `☁ Sync រួចរាល់ (${nowStr})`);

      if (pulled > 0) refreshAllViews();
      if (manual) showToast(`Sync ជោគជ័យ (បញ្ជូន: ${pushed}, ទាញយក: ${pulled})`);
    } catch (e) {
      setCloudUiState('warn', '☁ ក្រៅបណ្តាញ (រក្សាទុកក្នុងម៉ាស៊ីន)');
      if (manual) alert(`កំហុស Cloud Sync:\n${e.message}`);
    } finally {
      syncInProgress = false;
    }
  }

  function scheduleAutoSync() {
    const cfg = loadCloudCfg();
    if (!isCloudConfigured(cfg) || !cfg.auto_sync) return;
    clearTimeout(syncTimer);
    syncTimer = setTimeout(() => syncWithCloud(false), 1200);
  }

  /* ======================== NAVIGATION & HELPERS ======================== */
  function switchPage(pageName) {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.page === pageName));
    document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === `page-${pageName}`));
    document.getElementById('sidebar').classList.remove('open');

    if (pageName === 'dashboard') renderDashboard();
    else if (pageName === 'students') renderStudents();
    else if (pageName === 'attendance') renderAttendance();
    else if (pageName === 'scores') renderScores();
    else if (pageName === 'timetable') renderTimetable();
    else if (pageName === 'reports') renderReports();
    else if (pageName === 'settings') renderSettings();
  }

  function populateClassSelect(selectEl, includeAll = false, preferred = 'ថ្នាក់ទី 6A') {
    const prev = selectEl.value;
    const classes = [...db.classes].sort((a, b) => (a.grade_level - b.grade_level) || a.name.localeCompare(b.name));
    selectEl.innerHTML = '';
    if (includeAll) {
      const opt = document.createElement('option');
      opt.value = 'ទាំងអស់';
      opt.textContent = 'ទាំងអស់';
      selectEl.appendChild(opt);
    }
    for (const c of classes) {
      const opt = document.createElement('option');
      opt.value = c.name;
      opt.textContent = c.name;
      selectEl.appendChild(opt);
    }
    const target = prev && [...selectEl.options].some(o => o.value === prev)
      ? prev
      : ([...selectEl.options].some(o => o.value === preferred) ? preferred : (selectEl.options[0]?.value || ''));
    if (target) selectEl.value = target;
  }

  function downloadCsv(filename, rows) {
    const csv = '\uFEFF' + rows.map(r => r.map(v => `"${String(v ?? '').replace(/"/g, '""')}"`).join(',')).join('\r\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  /* ======================== MODAL ======================== */
  function openModal(title, bodyHtml, footerButtons) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalBody').innerHTML = bodyHtml;
    const footer = document.getElementById('modalFooter');
    footer.innerHTML = '';
    footerButtons.forEach(btnCfg => {
      const btn = document.createElement('button');
      btn.className = `btn ${btnCfg.cls || 'btn-outline'}`;
      btn.textContent = btnCfg.label;
      btn.onclick = btnCfg.onClick;
      footer.appendChild(btn);
    });
    document.getElementById('modalBackdrop').classList.remove('hidden');
  }

  function closeModal() {
    document.getElementById('modalBackdrop').classList.add('hidden');
  }

  /* ======================== 1. DASHBOARD ======================== */
  function getLatestAttDate() {
    const t = todayYmd();
    if (db.attendance.some(a => a.date === t)) return t;
    const dates = db.attendance.map(a => a.date).sort();
    return dates.length ? dates[dates.length - 1] : t;
  }

  function renderDashboard() {
    const sel = document.getElementById('dashClassSelect');
    populateClassSelect(sel, true, 'ថ្នាក់ទី 6A');
    const cls = sel.value || 'ទាំងអស់';
    const isAll = cls === 'ទាំងអស់';
    const dt = getLatestAttDate();

    const students = db.students.filter(s => isAll || s.class_name === cls);
    const attMap = new Map(db.attendance.filter(a => a.date === dt).map(a => [a.student_code, a.status]));
    const rows = students.map(s => ({ ...s, status: attMap.get(s.student_code) || 'មានវត្តមាន' }));

    const present = rows.filter(r => r.status === 'មានវត្តមាន').length;
    const absent = rows.filter(r => r.status === 'អវត្តមាន').length;

    const relScores = db.scores.filter(sc => isAll || sc.class_name === cls);
    const avg = relScores.length
      ? (relScores.reduce((acc, s) => acc + Number(s.average || 0), 0) / relScores.length).toFixed(1)
      : '0.0';

    document.getElementById('dashTotal').textContent = rows.length;
    document.getElementById('dashPresent').textContent = present;
    document.getElementById('dashAbsent').textContent = absent;
    document.getElementById('dashAvg').textContent = avg;
    document.getElementById('dashTableTitle').textContent = `បញ្ជីសិស្ស (${cls})`;

    const tbody = document.getElementById('dashStudentBody');
    tbody.innerHTML = rows.map((r, i) => {
      const pillCls = r.status === 'មានវត្តមាន' ? 'pill-present' : (r.status === 'អវត្តមាន' ? 'pill-absent' : 'pill-perm');
      return `<tr>
        <td>${i + 1}</td>
        <td class="text-left"><strong>${escapeHtml(r.khmer_name)}</strong></td>
        <td>${escapeHtml(r.gender)}</td>
        <td><span class="pill ${pillCls}">${escapeHtml(r.status)}</span></td>
      </tr>`;
    }).join('');

    drawBarChart('dashChart', [
      { label: 'មានវត្តមាន', val: present, color: '#0084ff' },
      { label: 'អវត្តមាន', val: absent, color: '#e53935' },
      { label: 'សរុប', val: rows.length, color: '#2e7d32' },
    ], 'ស្ថិតិវត្តមានសិស្ស');
  }

  function drawBarChart(canvasId, bars, title) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);

    ctx.fillStyle = '#1e293b';
    ctx.font = 'bold 15px Kantumruy Pro, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(title, w / 2, 24);

    const left = 44, right = 20, top = 46, bottom = 38;
    const pw = w - left - right;
    const ph = h - top - bottom;
    const maxVal = Math.max(10, ...bars.map(b => b.val));
    const yMax = Math.max(10, (Math.floor(maxVal / 10) + 1) * 10);
    const step = yMax <= 60 ? 10 : 20;

    ctx.font = '12px sans-serif';
    for (let v = 0; v <= yMax; v += step) {
      const y = top + ph - (v / yMax) * ph;
      ctx.fillStyle = '#475569';
      ctx.textAlign = 'right';
      ctx.fillText(String(v), left - 8, y + 4);
      ctx.strokeStyle = '#e2e8f0';
      ctx.beginPath();
      ctx.moveTo(left, y);
      ctx.lineTo(left + pw, y);
      ctx.stroke();
    }

    const baseY = top + ph;
    ctx.strokeStyle = '#334155';
    ctx.beginPath();
    ctx.moveTo(left, baseY);
    ctx.lineTo(left + pw, baseY);
    ctx.stroke();

    const slotW = pw / bars.length;
    const barW = Math.min(54, slotW * 0.48);
    bars.forEach((b, i) => {
      const cx = left + (i + 0.5) * slotW;
      const bx = cx - barW / 2;
      const bh = (b.val / yMax) * ph;
      const by = baseY - bh;

      ctx.fillStyle = b.color;
      ctx.fillRect(bx, by, barW, bh);

      ctx.fillStyle = '#0f172a';
      ctx.font = 'bold 13px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(String(b.val), cx, by - 6);

      ctx.font = '12.5px Kantumruy Pro, sans-serif';
      ctx.fillText(b.label, cx, baseY + 20);
    });
  }

  /* ======================== 2. STUDENTS ======================== */
  function formatKhmerAddress(village = '', commune = '', district = '', province = '') {
    const v = String(village || '').trim();
    const c = String(commune || '').trim();
    const d = String(district || '').trim();
    const p = String(province || '').trim();
    const parts = [];

    if (v) {
      if (v.startsWith('ភូមិ')) {
        const body = v.slice(4).trimStart();
        if (body) parts.push(`ភូមិ ${body}`);
      } else {
        parts.push(`ភូមិ ${v}`);
      }
    }
    if (c) {
      if (c.startsWith('សង្កាត់')) {
        parts.push(c);
      } else if (c.startsWith('ឃុំ')) {
        const body = c.slice(3).trimStart();
        if (body) parts.push(`ឃុំ ${body}`);
      } else {
        parts.push(`ឃុំ ${c}`);
      }
    }
    if (d) {
      if (d.startsWith('ខណ្ឌ') || d.startsWith('ក្រុង')) {
        parts.push(d);
      } else if (d.startsWith('ស្រុក')) {
        const body = d.slice(5).trimStart();
        if (body) parts.push(`ស្រុក ${body}`);
      } else {
        parts.push(`ស្រុក ${d}`);
      }
    }
    if (p) {
      if (p.startsWith('ខេត្ត') || p.startsWith('រាជធានី')) {
        parts.push(p);
      } else if (p === 'ភ្នំពេញ') {
        parts.push('រាជធានីភ្នំពេញ');
      } else {
        parts.push(`ខេត្ត ${p}`);
      }
    }
    return parts.join(', ');
  }

  function parseKhmerAddress(address = '') {
    const raw = String(address || '').trim();
    if (!raw) return { village: '', commune: '', district: '', province: '' };

    const chunks = raw.split(',').map(s => s.trim()).filter(Boolean);
    let village = '', commune = '', district = '', province = '';
    const unmatched = [];

    for (const part of chunks) {
      if (part.startsWith('ភូមិ')) {
        village = part.slice(4).trimStart();
      } else if (part.startsWith('ឃុំ')) {
        commune = part.slice(3).trimStart();
      } else if (part.startsWith('សង្កាត់')) {
        commune = part;
      } else if (part.startsWith('ស្រុក')) {
        district = part.slice(5).trimStart();
      } else if (part.startsWith('ខណ្ឌ') || part.startsWith('ក្រុង')) {
        district = part;
      } else if (part.startsWith('ខេត្ត')) {
        province = part.slice(5).trimStart();
      } else if (part.startsWith('រាជធានី')) {
        province = part;
      } else {
        unmatched.push(part);
      }
    }

    if (unmatched.length) {
      if (unmatched.length === 4 && !village && !commune && !district && !province) {
        [village, commune, district, province] = unmatched;
      } else if (unmatched.length === 3 && !commune && !district && !province) {
        [commune, district, province] = unmatched;
      } else if (unmatched.length === 2 && !district && !province) {
        [district, province] = unmatched;
      } else if (!province) {
        province = unmatched.join(', ');
      } else if (!village) {
        village = unmatched.join(', ');
      }
    }

    return { village, commune, district, province };
  }

  function nextStudentCode() {
    let max = 0;
    for (const s of db.students) {
      const m = /STU-(\d+)/.exec(s.student_code || '');
      if (m) max = Math.max(max, parseInt(m[1], 10));
    }
    return `STU-${String(max + 1).padStart(3, '0')}`;
  }

  function renderStudents() {
    const clsSel = document.getElementById('stuClassFilter');
    populateClassSelect(clsSel, true, 'ទាំងអស់');
    const q = document.getElementById('stuSearchInput').value.trim().toLowerCase();
    const cls = clsSel.value || 'ទាំងអស់';
    const gender = document.getElementById('stuGenderFilter').value || 'ទាំងអស់';

    const list = db.students.filter(s => {
      if (cls !== 'ទាំងអស់' && s.class_name !== cls) return false;
      if (gender !== 'ទាំងអស់' && s.gender !== gender) return false;
      if (q) {
        const hay = `${s.student_code} ${s.khmer_name} ${s.latin_name} ${s.father_name} ${s.mother_name} ${s.pob} ${s.address}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    document.getElementById('stuCountBadge').textContent = `(សរុប: ${list.length} នាក់)`;
    const tbody = document.getElementById('stuTableBody');
    tbody.innerHTML = list.map((s, i) => {
      const fStr = s.father_name && s.father_job ? `${s.father_name} (${s.father_job})` : (s.father_name || s.father_job || '-');
      const mStr = s.mother_name && s.mother_job ? `${s.mother_name} (${s.mother_job})` : (s.mother_name || s.mother_job || '-');
      return `<tr>
        <td>${i + 1}</td>
        <td>${escapeHtml(s.student_code)}</td>
        <td class="text-left"><strong>${escapeHtml(s.khmer_name)}</strong></td>
        <td class="text-left">${escapeHtml(s.latin_name)}</td>
        <td>${escapeHtml(s.gender)}</td>
        <td>${escapeHtml(s.dob)}</td>
        <td class="text-left">${escapeHtml(s.pob)}</td>
        <td>${escapeHtml(s.class_name)}</td>
        <td>${escapeHtml(s.phone)}</td>
        <td class="text-left">${escapeHtml(fStr)}</td>
        <td class="text-left">${escapeHtml(mStr)}</td>
        <td class="text-left">${escapeHtml(s.address)}</td>
        <td style="white-space:nowrap">
          <button class="btn btn-outline btn-sm" onclick="window.__editStudent('${escapeHtml(s.student_code)}')">កែ</button>
          <button class="btn btn-soft-red btn-sm" onclick="window.__delStudent('${escapeHtml(s.student_code)}')">លុប</button>
        </td>
      </tr>`;
    }).join('');
  }

  function openStudentModal(existing = null) {
    const isEdit = Boolean(existing);
    const s = existing || {
      student_code: nextStudentCode(),
      khmer_name: '', latin_name: '', gender: 'ប្រុស', dob: '2014-01-01', pob: '',
      class_name: document.getElementById('stuClassFilter').value !== 'ទាំងអស់' ? document.getElementById('stuClassFilter').value : (db.classes[0]?.name || 'ថ្នាក់ទី 6A'),
      phone: '', address: '', father_name: '', father_job: '', mother_name: '', mother_job: ''
    };
    const classOpts = db.classes.map(c => `<option value="${escapeHtml(c.name)}" ${c.name === s.class_name ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('');
    const addrParts = parseKhmerAddress(s.address);

    const html = `<div class="form-grid">
      <label>អត្តលេខ *</label><input id="mStuCode" value="${escapeHtml(s.student_code)}" />
      <label>ឈ្មោះខ្មែរ *</label><input id="mStuKhmer" value="${escapeHtml(s.khmer_name)}" />
      <label>ឈ្មោះឡាតាំង</label><input id="mStuLatin" value="${escapeHtml(s.latin_name)}" />
      <label>ភេទ</label>
      <select id="mStuGender">
        <option value="ប្រុស" ${s.gender === 'ប្រុស' ? 'selected' : ''}>ប្រុស</option>
        <option value="ស្រី" ${s.gender === 'ស្រី' ? 'selected' : ''}>ស្រី</option>
      </select>
      <label>ថ្ងៃខែឆ្នាំកំណើត</label><input id="mStuDob" type="date" value="${escapeHtml(s.dob)}" />
      <label>ទីកន្លែងកំណើត</label><input id="mStuPob" value="${escapeHtml(s.pob)}" />
      <label>ថ្នាក់រៀន</label><select id="mStuClass">${classOpts}</select>
      <label>លេខទូរស័ព្ទ</label><input id="mStuPhone" value="${escapeHtml(s.phone)}" />
      <label style="align-self:start;padding-top:6px;">ទីលំនៅបច្ចុប្បន្ន</label>
      <div class="addr-grid">
        <div class="addr-field"><span>ភូមិ</span><input id="mStuVillage" value="${escapeHtml(addrParts.village)}" placeholder="ឈ្មោះភូមិ..." /></div>
        <div class="addr-field"><span>ឃុំ</span><input id="mStuCommune" value="${escapeHtml(addrParts.commune)}" placeholder="ឃុំ / សង្កាត់..." /></div>
        <div class="addr-field"><span>ស្រុក</span><input id="mStuDistrict" value="${escapeHtml(addrParts.district)}" placeholder="ស្រុក / ខណ្ឌ..." /></div>
        <div class="addr-field"><span>ខេត្ត</span><input id="mStuProvince" value="${escapeHtml(addrParts.province)}" placeholder="ខេត្ត / រាជធានី..." /></div>
      </div>
      <label>ឈ្មោះឪពុក</label><input id="mStuFName" value="${escapeHtml(s.father_name)}" />
      <label>មុខរបរឪពុក</label><input id="mStuFJob" value="${escapeHtml(s.father_job)}" />
      <label>ឈ្មោះម្តាយ</label><input id="mStuMName" value="${escapeHtml(s.mother_name)}" />
      <label>មុខរបរម្តាយ</label><input id="mStuMJob" value="${escapeHtml(s.mother_job)}" />
    </div>`;

    openModal(isEdit ? 'កែប្រែព័ត៌មានសិស្ស' : 'បន្ថែមសិស្សថ្មី', html, [
      { label: 'បោះបង់', cls: 'btn-outline', onClick: closeModal },
      {
        label: '💾 រក្សាទុក', cls: 'btn-primary',
        onClick: () => {
          const code = document.getElementById('mStuCode').value.trim();
          const khmer = document.getElementById('mStuKhmer').value.trim();
          if (!code || !khmer) {
            alert('សូមបញ្ចូលអត្តលេខ និងឈ្មោះខ្មែរ!');
            return;
          }
          if ((!isEdit || code !== existing.student_code) && db.students.some(x => x.student_code === code)) {
            alert('អត្តលេខនេះមានរួចហើយ!');
            return;
          }
          const now = utcNowIso();
          const newClass = document.getElementById('mStuClass').value.trim();
          const rec = {
            student_code: code,
            khmer_name: khmer,
            latin_name: document.getElementById('mStuLatin').value.trim(),
            gender: document.getElementById('mStuGender').value,
            dob: document.getElementById('mStuDob').value || '2014-01-01',
            pob: document.getElementById('mStuPob').value.trim(),
            class_name: newClass,
            phone: document.getElementById('mStuPhone').value.trim(),
            address: formatKhmerAddress(
              document.getElementById('mStuVillage').value,
              document.getElementById('mStuCommune').value,
              document.getElementById('mStuDistrict').value,
              document.getElementById('mStuProvince').value
            ),
            father_name: document.getElementById('mStuFName').value.trim(),
            father_job: document.getElementById('mStuFJob').value.trim(),
            mother_name: document.getElementById('mStuMName').value.trim(),
            mother_job: document.getElementById('mStuMJob').value.trim(),
            parent_name: '',
            updated_at: now,
          };
          if (isEdit) {
            if (existing.student_code !== code) {
              db.attendance.forEach(a => {
                if (a.student_code === existing.student_code) {
                  recordDelete('attendance', { student_code: existing.student_code, date: a.date }, now);
                  a.student_code = code;
                  a.updated_at = now;
                }
              });
              db.scores.forEach(sc => {
                if (sc.student_code === existing.student_code) {
                  recordDelete('scores', { student_code: existing.student_code, exam_period: sc.exam_period }, now);
                  sc.student_code = code;
                  sc.updated_at = now;
                }
              });
              recordDelete('students', { student_code: existing.student_code }, now);
            }
            if (existing.class_name !== newClass) {
              db.attendance.forEach(a => { if (a.student_code === code) { a.class_name = newClass; a.updated_at = now; } });
              db.scores.forEach(sc => { if (sc.student_code === code) { sc.class_name = newClass; sc.updated_at = now; } });
            }
            const idx = db.students.findIndex(x => x.student_code === existing.student_code);
            if (idx >= 0) db.students[idx] = rec;
          } else {
            db.students.push(rec);
          }
          saveDb();
          closeModal();
          refreshAllViews();
          scheduleAutoSync();
          showToast(isEdit ? 'បានកែប្រែព័ត៌មានសិស្ស!' : 'បានបន្ថែមសិស្សថ្មី!');
        }
      }
    ]);
  }

  window.__editStudent = (code) => {
    const stu = db.students.find(s => s.student_code === code);
    if (stu) openStudentModal(stu);
  };

  window.__delStudent = (code) => {
    const stu = db.students.find(s => s.student_code === code);
    if (!stu) return;
    const now = utcNowIso();
    db.attendance.filter(a => a.student_code === code).forEach(a => recordDelete('attendance', { student_code: code, date: a.date }, now));
    db.scores.filter(sc => sc.student_code === code).forEach(sc => recordDelete('scores', { student_code: code, exam_period: sc.exam_period }, now));
    recordDelete('students', { student_code: code }, now);
    db.attendance = db.attendance.filter(a => a.student_code !== code);
    db.scores = db.scores.filter(sc => sc.student_code !== code);
    db.students = db.students.filter(s => s.student_code !== code);
    saveDb();
    refreshAllViews();
    scheduleAutoSync();
    showToast('បានលុបសិស្សដោយជោគជ័យ');
  };

  /* ======================== 3. ATTENDANCE ======================== */
  function renderAttendance() {
    const dateInput = document.getElementById('attDateInput');
    if (!dateInput.value) dateInput.value = todayYmd();
    const clsSel = document.getElementById('attClassSelect');
    populateClassSelect(clsSel, false, 'ថ្នាក់ទី 6A');

    const dateStr = dateInput.value;
    const cls = clsSel.value;
    const students = db.students.filter(s => s.class_name === cls);
    const attMap = new Map(db.attendance.filter(a => a.date === dateStr).map(a => [a.student_code, a]));

    const tbody = document.getElementById('attTableBody');
    tbody.innerHTML = students.map((s, i) => {
      const rec = attMap.get(s.student_code) || { status: 'មានវត្តមាន', notes: '' };
      const st = rec.status || 'មានវត្តមាន';
      return `<tr data-code="${escapeHtml(s.student_code)}">
        <td>${i + 1}</td>
        <td>${escapeHtml(s.student_code)}</td>
        <td class="text-left"><strong>${escapeHtml(s.khmer_name)}</strong></td>
        <td>${escapeHtml(s.gender)}</td>
        <td>
          <div class="att-radio-group">
            <label><input type="radio" name="att_${i}" value="មានវត្តមាន" ${st === 'មានវត្តមាន' ? 'checked' : ''} /> មានវត្តមាន</label>
            <label><input type="radio" name="att_${i}" value="អវត្តមាន" ${st === 'អវត្តមាន' ? 'checked' : ''} /> អវត្តមាន</label>
            <label><input type="radio" name="att_${i}" value="ច្បាប់" ${st === 'ច្បាប់' ? 'checked' : ''} /> ច្បាប់</label>
          </div>
        </td>
        <td><input type="text" class="att-note-input" style="width:100%" value="${escapeHtml(rec.notes || '')}" placeholder="ចំណាំ..." /></td>
      </tr>`;
    }).join('');

    tbody.querySelectorAll('input').forEach(inp => inp.addEventListener('change', updateAttendanceCounts));
    updateAttendanceCounts();
  }

  function updateAttendanceCounts() {
    const rows = [...document.querySelectorAll('#attTableBody tr')];
    let p = 0, a = 0, perm = 0;
    rows.forEach(tr => {
      const checked = tr.querySelector('input[type="radio"]:checked')?.value || 'មានវត្តមាន';
      if (checked === 'មានវត្តមាន') p += 1;
      else if (checked === 'អវត្តមាន') a += 1;
      else perm += 1;
    });
    document.getElementById('attTotalStat').textContent = `សរុប: ${rows.length} នាក់`;
    document.getElementById('attPresentStat').textContent = `មានវត្តមាន: ${p} នាក់`;
    document.getElementById('attAbsentStat').textContent = `អវត្តមាន: ${a} នាក់`;
    document.getElementById('attPermStat').textContent = `ច្បាប់: ${perm} នាក់`;
  }

  function saveCurrentAttendance(showMsg = true) {
    const dateStr = document.getElementById('attDateInput').value;
    const cls = document.getElementById('attClassSelect').value;
    const now = utcNowIso();
    const map = new Map(db.attendance.map(a => [`${a.student_code}||${a.date}`, a]));

    document.querySelectorAll('#attTableBody tr').forEach(tr => {
      const code = tr.dataset.code;
      const status = tr.querySelector('input[type="radio"]:checked')?.value || 'មានវត្តមាន';
      const notes = tr.querySelector('.att-note-input').value.trim();
      map.set(`${code}||${dateStr}`, { student_code: code, date: dateStr, class_name: cls, status, notes, updated_at: now });
    });

    db.attendance = Array.from(map.values());
    saveDb();
    document.getElementById('attSaveStatus').textContent = '✓ បានរក្សាទុក';
    renderDashboard();
    scheduleAutoSync();
    if (showMsg) showToast('បានរក្សាទុកវត្តមានដោយជោគជ័យ!');
  }

  /* ======================== 4. SCORES ======================== */
  function getScoresForClass(cls, exam) {
    const students = db.students.filter(s => s.class_name === cls);
    const scMap = new Map(db.scores.filter(sc => sc.exam_period === exam).map(sc => [sc.student_code, sc]));
    const rows = students.map(s => ({ ...s, ...(scMap.get(s.student_code) || {}) }));
    rows.sort((a, b) => (a.rank || 999) - (b.rank || 999));
    return rows;
  }

  function renderScores() {
    const clsSel = document.getElementById('scoreClassSelect');
    populateClassSelect(clsSel, false, 'ថ្នាក់ទី 6A');
    const cls = clsSel.value;
    const exam = document.getElementById('scoreExamSelect').value;
    const rows = getScoresForClass(cls, exam);

    const avgs = rows.filter(r => r.average != null).map(r => Number(r.average));
    if (avgs.length) {
      const clsAvg = avgs.reduce((a, b) => a + b, 0) / avgs.length;
      const top = Math.max(...avgs);
      const pass = (avgs.filter(v => v >= 50).length / avgs.length) * 100;
      document.getElementById('scoreClassAvg').textContent = `មធ្យមភាគថ្នាក់: ${clsAvg.toFixed(1)}`;
      document.getElementById('scoreTopVal').textContent = `ពិន្ទុខ្ពស់បំផុត: ${top.toFixed(1)}`;
      document.getElementById('scorePassRate').textContent = `អត្រាជាប់: ${pass.toFixed(1)}%`;
    } else {
      document.getElementById('scoreClassAvg').textContent = 'មធ្យមភាគថ្នាក់: 0.0';
      document.getElementById('scoreTopVal').textContent = 'ពិន្ទុខ្ពស់បំផុត: 0.0';
      document.getElementById('scorePassRate').textContent = 'អត្រាជាប់: 0.0%';
    }

    const keys = ['khmer_lit', 'math', 'physics', 'chemistry', 'biology', 'history', 'english'];
    document.getElementById('scoreTableBody').innerHTML = rows.map((r, i) => {
      const g = r.grade || '-';
      const gCls = ['A', 'B', 'C', 'D', 'E', 'F'].includes(g) ? `grade-${g}` : '';
      return `<tr>
        <td>${i + 1}</td>
        <td>${escapeHtml(r.student_code)}</td>
        <td class="text-left"><strong>${escapeHtml(r.khmer_name)}</strong></td>
        <td>${escapeHtml(r.gender)}</td>
        ${keys.map(k => `<td>${r[k] != null ? Number(r[k]).toFixed(1) : '-'}</td>`).join('')}
        <td><strong>${r.total != null ? Number(r.total).toFixed(1) : '-'}</strong></td>
        <td><strong>${r.average != null ? Number(r.average).toFixed(1) : '-'}</strong></td>
        <td>${r.rank ? `លេខ ${r.rank}` : '-'}</td>
        <td><span class="pill ${gCls}">${escapeHtml(g)}</span></td>
        <td><button class="btn btn-outline btn-sm" onclick="window.__editScore('${escapeHtml(r.student_code)}')">បញ្ចូល/កែ</button></td>
      </tr>`;
    }).join('');
  }

  window.__editScore = (code) => {
    const cls = document.getElementById('scoreClassSelect').value;
    const exam = document.getElementById('scoreExamSelect').value;
    const stu = db.students.find(s => s.student_code === code);
    if (!stu) return;
    const existing = db.scores.find(sc => sc.student_code === code && sc.exam_period === exam) || {};
    const fields = [
      ['khmer_lit', 'ភាសាខ្មែរ'], ['math', 'គណិតវិទ្យា'], ['physics', 'រូបវិទ្យា'],
      ['chemistry', 'គីមីវិទ្យា'], ['biology', 'ជីវវិទ្យា'], ['history', 'ប្រវត្តិវិទ្យា'], ['english', 'ភាសាអង់គ្លេស']
    ];
    const html = `<p><strong>${escapeHtml(stu.khmer_name)}</strong> | សម័យប្រឡង: ${escapeHtml(exam)}</p>
      <div class="form-grid">
        ${fields.map(([k, lbl]) => `<label>${lbl} (Max 100):</label><input id="sc_${k}" type="number" min="0" max="100" step="0.5" value="${existing[k] ?? 80}" />`).join('')}
      </div>`;

    openModal(`បញ្ចូលពិន្ទុ - ${stu.khmer_name}`, html, [
      { label: 'បោះបង់', cls: 'btn-outline', onClick: closeModal },
      {
        label: '💾 រក្សាទុកពិន្ទុ', cls: 'btn-primary',
        onClick: () => {
          const now = utcNowIso();
          const vals = {};
          let tot = 0;
          fields.forEach(([k]) => {
            const v = Math.max(0, Math.min(100, parseFloat(document.getElementById(`sc_${k}`).value) || 0));
            vals[k] = v;
            tot += v;
          });
          tot = Number(tot.toFixed(1));
          const avg = Number((tot / 7).toFixed(1));
          const idx = db.scores.findIndex(sc => sc.student_code === code && sc.exam_period === exam);
          const rec = { student_code: code, class_name: stu.class_name, exam_period: exam, ...vals, total: tot, average: avg, rank: 0, grade: calcGrade(avg), updated_at: now };
          if (idx >= 0) db.scores[idx] = rec;
          else db.scores.push(rec);

          // Recalculate ranks for class + exam
          const classScores = db.scores.filter(sc => sc.class_name === cls && sc.exam_period === exam).sort((a, b) => b.total - a.total);
          classScores.forEach((sc, i) => {
            sc.rank = i + 1;
            sc.grade = calcGrade(sc.average);
            sc.updated_at = now;
          });
          saveDb();
          closeModal();
          refreshAllViews();
          scheduleAutoSync();
          showToast('បានរក្សាទុកពិន្ទុជោគជ័យ!');
        }
      }
    ]);
  };

  /* ======================== 5. TIMETABLE ======================== */
  function renderTimetable() {
    const clsSel = document.getElementById('ttClassSelect');
    populateClassSelect(clsSel, false, 'ថ្នាក់ទី 6A');
    const cls = clsSel.value;
    const map = new Map(db.timetable.filter(t => t.class_name === cls).map(t => [`${t.time_slot}||${t.day_of_week}`, t]));

    document.getElementById('ttTableBody').innerHTML = TIME_SLOTS.map(slot => {
      const cells = DAYS.map(day => {
        const item = map.get(`${slot}||${day}`);
        if (item && item.subject) {
          return `<td class="tt-cell" onclick="window.__editSlot('${escapeHtml(day)}','${escapeHtml(slot)}')">
            <div class="tt-slot-box">
              <div class="tt-subj">${escapeHtml(item.subject)}</div>
              ${item.teacher ? `<div class="tt-teacher">${escapeHtml(item.teacher)}</div>` : ''}
              ${item.room ? `<div class="tt-room">${escapeHtml(item.room)}</div>` : ''}
            </div>
          </td>`;
        }
        return `<td class="tt-cell" onclick="window.__editSlot('${escapeHtml(day)}','${escapeHtml(slot)}')">-</td>`;
      }).join('');
      return `<tr><td><strong>${slot}</strong></td>${cells}</tr>`;
    }).join('');
  }

  window.__editSlot = (day, slot) => {
    const cls = document.getElementById('ttClassSelect').value;
    const existing = db.timetable.find(t => t.class_name === cls && t.day_of_week === day && t.time_slot === slot) || {};
    const html = `<p><strong>${escapeHtml(cls)} | ${escapeHtml(day)} (${escapeHtml(slot)})</strong></p>
      <div class="form-grid">
        <label>មុខវិជ្ជា :</label><input id="ttSubj" value="${escapeHtml(existing.subject || '')}" />
        <label>គ្រូបង្រៀន :</label><input id="ttTeach" value="${escapeHtml(existing.teacher || '')}" />
        <label>បន្ទប់រៀន :</label><input id="ttRoom" value="${escapeHtml(existing.room || '')}" />
      </div>`;
    openModal(`កែប្រែកាលវិភាគ - ${day}`, html, [
      { label: 'បោះបង់', cls: 'btn-outline', onClick: closeModal },
      {
        label: '💾 រក្សាទុក', cls: 'btn-primary',
        onClick: () => {
          const rec = {
            class_name: cls, day_of_week: day, time_slot: slot,
            subject: document.getElementById('ttSubj').value.trim(),
            teacher: document.getElementById('ttTeach').value.trim(),
            room: document.getElementById('ttRoom').value.trim(),
            updated_at: utcNowIso(),
          };
          const idx = db.timetable.findIndex(t => t.class_name === cls && t.day_of_week === day && t.time_slot === slot);
          if (idx >= 0) db.timetable[idx] = rec;
          else db.timetable.push(rec);
          saveDb();
          closeModal();
          renderTimetable();
          scheduleAutoSync();
          showToast('បានកែប្រែកាលវិភាគជោគជ័យ!');
        }
      }
    ]);
  };

  /* ======================== 6. REPORTS ======================== */
  function renderReports() {
    const clsSel = document.getElementById('repClassSelect');
    populateClassSelect(clsSel, false, 'ថ្នាក់ទី 6A');
    const cls = clsSel.value;
    const exam = document.getElementById('repExamSelect').value;
    const rows = getScoresForClass(cls, exam);

    const grades = { A: 0, B: 0, C: 0, D: 0, E: 0, F: 0 };
    const avgs = [];
    rows.forEach(r => {
      if (r.grade && grades[r.grade] !== undefined) grades[r.grade] += 1;
      if (r.average != null) avgs.push(Number(r.average));
    });

    const dt = getLatestAttDate();
    const stuCodes = new Set(rows.map(r => r.student_code));
    const attRows = db.attendance.filter(a => a.date === dt && stuCodes.has(a.student_code));
    const attPresent = attRows.filter(a => a.status === 'មានវត្តមាន').length;
    const attRate = rows.length ? ((attRows.length ? attPresent / rows.length : 1) * 100).toFixed(1) : '0.0';
    const clsAvg = avgs.length ? (avgs.reduce((a, b) => a + b, 0) / avgs.length).toFixed(1) : '0.0';

    document.getElementById('repTotalStu').textContent = rows.length;
    document.getElementById('repAttRate').textContent = `${attRate}%`;
    document.getElementById('repClassAvg').textContent = clsAvg;
    document.getElementById('repGradeA').textContent = grades.A;

    const top10 = [...rows].sort((a, b) => (b.total || 0) - (a.total || 0)).slice(0, 10);
    document.getElementById('repTopBody').innerHTML = top10.map((r, i) => {
      const rankTxt = i === 0 ? '🥇 លេខ ១' : (i === 1 ? '🥈 លេខ ២' : (i === 2 ? '🥉 លេខ ៣' : `លេខ ${i + 1}`));
      return `<tr>
        <td><strong>${rankTxt}</strong></td>
        <td>${escapeHtml(r.student_code)}</td>
        <td class="text-left"><strong>${escapeHtml(r.khmer_name)}</strong></td>
        <td>${r.average != null ? Number(r.average).toFixed(1) : '-'}</td>
        <td><strong>${escapeHtml(r.grade || '-')}</strong></td>
      </tr>`;
    }).join('');

    drawBarChart('repGradeChart', [
      { label: 'A', val: grades.A, color: '#16a34a' },
      { label: 'B', val: grades.B, color: '#2563eb' },
      { label: 'C', val: grades.C, color: '#0284c7' },
      { label: 'D', val: grades.D, color: '#eab308' },
      { label: 'E', val: grades.E, color: '#f97316' },
      { label: 'F', val: grades.F, color: '#dc2626' },
    ], 'ស្ថិតិនិទ្ទេសសិស្ស');
  }

  /* ======================== 7. SETTINGS ======================== */
  function getSettingVal(k, def = '') {
    return db.settings.find(s => s.key === k)?.value ?? def;
  }

  function renderCloudSettingsInfo() {
    const cfg = loadCloudCfg();
    const el = document.getElementById('sbStatusText');
    if (!el) return;
    if (!isCloudConfigured(cfg)) {
      el.textContent = 'ស្ថានភាព: មិនទាន់បានកំណត់ Supabase URL និង Key ទេ';
      el.style.color = '#64748b';
    } else {
      el.textContent = `ស្ថានភាព: បានភ្ជាប់ Supabase | Sync ចុងក្រោយ: ${cfg.last_sync || 'មិនទាន់ធ្លាប់ Sync'}`;
      el.style.color = '#15803d';
    }
  }

  function renderSettings() {
    document.getElementById('setSchoolName').value = getSettingVal('school_name', 'សាលាបឋម និងអនុវិទ្យាល័យ ហ៊ុន សែន');
    document.getElementById('setAcademicYear').value = getSettingVal('academic_year', '2025-2026');
    document.getElementById('setTeacherName').value = getSettingVal('teacher_name', 'លោកគ្រូ សុខ ចិន្តា');
    document.getElementById('setRoom').value = getSettingVal('room', 'បន្ទប់ 102');

    const classes = [...db.classes].sort((a, b) => (a.grade_level - b.grade_level) || a.name.localeCompare(b.name));
    document.getElementById('setClassList').innerHTML = classes.map(c => {
      const cnt = db.students.filter(s => s.class_name === c.name).length;
      return `<li>
        <span><strong>${escapeHtml(c.name)}</strong> (${cnt} សិស្ស)</span>
        <button class="btn btn-soft-red btn-sm" onclick="window.__delClass('${escapeHtml(c.name)}')">លុប</button>
      </li>`;
    }).join('');

    const cfg = loadCloudCfg();
    document.getElementById('sbUrlInput').value = cfg.supabase_url;
    document.getElementById('sbKeyInput').value = cfg.supabase_key;
    document.getElementById('sbAutoSyncChk').checked = Boolean(cfg.auto_sync);
    renderCloudSettingsInfo();
  }

  window.__delClass = (name) => {
    if (db.classes.length <= 1) {
      showToast('ប្រព័ន្ធត្រូវមានថ្នាក់រៀនយ៉ាងហោចណាស់ ១!');
      return;
    }
    const now = utcNowIso();
    const stuCodes = new Set(db.students.filter(s => s.class_name === name).map(s => s.student_code));
    db.attendance.filter(a => stuCodes.has(a.student_code)).forEach(a => recordDelete('attendance', { student_code: a.student_code, date: a.date }, now));
    db.scores.filter(sc => stuCodes.has(sc.student_code)).forEach(sc => recordDelete('scores', { student_code: sc.student_code, exam_period: sc.exam_period }, now));
    stuCodes.forEach(code => recordDelete('students', { student_code: code }, now));
    db.timetable.filter(t => t.class_name === name).forEach(t => recordDelete('timetable', { class_name: name, day_of_week: t.day_of_week, time_slot: t.time_slot }, now));
    recordDelete('classes', { name }, now);

    db.attendance = db.attendance.filter(a => !stuCodes.has(a.student_code) && a.class_name !== name);
    db.scores = db.scores.filter(sc => !stuCodes.has(sc.student_code) && sc.class_name !== name);
    db.students = db.students.filter(s => s.class_name !== name);
    db.timetable = db.timetable.filter(t => t.class_name !== name);
    db.classes = db.classes.filter(c => c.name !== name);
    saveDb();
    refreshAllViews();
    scheduleAutoSync();
    showToast(`បានលុបថ្នាក់ ${name}`);
  };

  function refreshAllViews() {
    const active = document.querySelector('.page.active')?.id?.replace('page-', '') || 'dashboard';
    if (active === 'dashboard') renderDashboard();
    else if (active === 'students') renderStudents();
    else if (active === 'attendance') renderAttendance();
    else if (active === 'scores') renderScores();
    else if (active === 'timetable') renderTimetable();
    else if (active === 'reports') renderReports();
    else if (active === 'settings') renderSettings();
  }

  /* ======================== INIT & EVENTS ======================== */
  function initClock() {
    const update = () => {
      const d = new Date();
      document.getElementById('liveClock').textContent = `📅 ថ្ងៃនេះ : ${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}   ម៉ោង : ${d.toLocaleTimeString('en-US')}`;
    };
    update();
    setInterval(update, 1000);
  }

  function init() {
    db = loadDb();
    initClock();

    document.getElementById('mobileMenuBtn').onclick = () => document.getElementById('sidebar').classList.toggle('open');
    document.getElementById('modalCloseBtn').onclick = closeModal;
    document.querySelectorAll('.nav-btn').forEach(b => b.onclick = () => switchPage(b.dataset.page));
    document.getElementById('headerSyncBtn').onclick = () => syncWithCloud(true);

    // Dashboard
    document.getElementById('dashClassSelect').onchange = renderDashboard;
    document.getElementById('dashRefreshBtn').onclick = renderDashboard;

    // Students
    document.getElementById('stuSearchInput').oninput = renderStudents;
    document.getElementById('stuClassFilter').onchange = renderStudents;
    document.getElementById('stuGenderFilter').onchange = renderStudents;
    document.getElementById('addStudentBtn').onclick = () => openStudentModal(null);
    document.getElementById('exportStudentsBtn').onclick = () => {
      const cls = document.getElementById('stuClassFilter').value;
      const list = db.students.filter(s => cls === 'ទាំងអស់' || s.class_name === cls);
      downloadCsv('students_list.csv', [
        ['ល.រ', 'អត្តលេខ', 'ឈ្មោះខ្មែរ', 'ឈ្មោះឡាតាំង', 'ភេទ', 'ថ្ងៃកំណើត', 'ទីកន្លែងកំណើត', 'ថ្នាក់', 'ទូរស័ព្ទ', 'ឪពុក', 'មុខរបរឪពុក', 'ម្តាយ', 'មុខរបរម្តាយ', 'ទីលំនៅបច្ចុប្បន្ន'],
        ...list.map((s, i) => [i + 1, s.student_code, s.khmer_name, s.latin_name, s.gender, s.dob, s.pob, s.class_name, s.phone, s.father_name, s.father_job, s.mother_name, s.mother_job, s.address])
      ]);
    };

    // Attendance
    document.getElementById('attDateInput').onchange = renderAttendance;
    document.getElementById('attClassSelect').onchange = renderAttendance;
    document.getElementById('attAllPresentBtn').onclick = () => {
      document.querySelectorAll('#attTableBody input[value="មានវត្តមាន"]').forEach(r => { r.checked = true; });
      updateAttendanceCounts();
    };
    document.getElementById('attAllAbsentBtn').onclick = () => {
      document.querySelectorAll('#attTableBody input[value="អវត្តមាន"]').forEach(r => { r.checked = true; });
      updateAttendanceCounts();
    };
    document.getElementById('attSaveBtn').onclick = () => saveCurrentAttendance(true);
    document.getElementById('attExportBtn').onclick = () => {
      const dt = document.getElementById('attDateInput').value;
      const cls = document.getElementById('attClassSelect').value;
      const rows = [...document.querySelectorAll('#attTableBody tr')].map((tr, i) => [
        i + 1,
        tr.children[1].textContent,
        tr.children[2].textContent,
        tr.children[3].textContent,
        dt, cls,
        tr.querySelector('input[type="radio"]:checked')?.value || 'មានវត្តមាន',
        tr.querySelector('.att-note-input').value.trim(),
      ]);
      downloadCsv(`attendance_${cls}_${dt}.csv`, [['ល.រ', 'អត្តលេខ', 'ឈ្មោះសិស្ស', 'ភេទ', 'កាលបរិច្ឆេទ', 'ថ្នាក់', 'ស្ថានភាព', 'ចំណាំ'], ...rows]);
    };

    // Scores
    document.getElementById('scoreClassSelect').onchange = renderScores;
    document.getElementById('scoreExamSelect').onchange = renderScores;
    document.getElementById('scoreExportBtn').onclick = () => {
      const cls = document.getElementById('scoreClassSelect').value;
      const exam = document.getElementById('scoreExamSelect').value;
      const rows = getScoresForClass(cls, exam);
      downloadCsv(`scores_${cls}_${exam}.csv`, [
        ['ល.រ', 'អត្តលេខ', 'ឈ្មោះសិស្ស', 'ភេទ', 'ខ្មែរ', 'គណិត', 'រូប', 'គីមី', 'ជីវៈ', 'ប្រវត្តិ', 'អង់គ្លេស', 'សរុប', 'មធ្យម', 'ចំណាត់ថ្នាក់', 'និទ្ទេស'],
        ...rows.map((r, i) => [i + 1, r.student_code, r.khmer_name, r.gender, r.khmer_lit, r.math, r.physics, r.chemistry, r.biology, r.history, r.english, r.total, r.average, r.rank, r.grade])
      ]);
    };

    // Timetable
    document.getElementById('ttClassSelect').onchange = renderTimetable;

    // Reports
    document.getElementById('repClassSelect').onchange = renderReports;
    document.getElementById('repExamSelect').onchange = renderReports;
    document.getElementById('repExportBtn').onclick = () => {
      const cls = document.getElementById('repClassSelect').value;
      const exam = document.getElementById('repExamSelect').value;
      const rows = getScoresForClass(cls, exam);
      downloadCsv(`report_${cls}_${exam}.csv`, [
        ['ចំណាត់ថ្នាក់', 'អត្តលេខ', 'ឈ្មោះសិស្ស', 'ភេទ', 'ពិន្ទុសរុប', 'មធ្យមភាគ', 'និទ្ទេស'],
        ...rows.map((r, i) => [i + 1, r.student_code, r.khmer_name, r.gender, r.total, r.average, r.grade])
      ]);
    };

    // Settings
    document.getElementById('saveSchoolBtn').onclick = () => {
      const now = utcNowIso();
      const map = new Map(db.settings.map(s => [s.key, s]));
      [
        ['school_name', document.getElementById('setSchoolName').value.trim()],
        ['academic_year', document.getElementById('setAcademicYear').value.trim()],
        ['teacher_name', document.getElementById('setTeacherName').value.trim()],
        ['room', document.getElementById('setRoom').value.trim()],
      ].forEach(([key, value]) => map.set(key, { key, value, updated_at: now }));
      db.settings = Array.from(map.values());
      saveDb();
      scheduleAutoSync();
      showToast('បានរក្សាទុកព័ត៌មានទូទៅ!');
    };

    document.getElementById('addClassBtn').onclick = () => {
      const name = document.getElementById('newClassInput').value.trim();
      if (!name) return;
      if (db.classes.some(c => c.name === name)) {
        alert('ថ្នាក់នេះមានរួចហើយ!');
        return;
      }
      db.classes.push({ name, grade_level: 6, academic_year: '2025-2026', teacher_name: '', room: '', updated_at: utcNowIso() });
      document.getElementById('newClassInput').value = '';
      saveDb();
      refreshAllViews();
      scheduleAutoSync();
      showToast('បានបន្ថែមថ្នាក់ថ្មី!');
    };

    document.getElementById('saveCloudBtn').onclick = () => {
      const cfg = saveCloudCfg({
        ...loadCloudCfg(),
        supabase_url: document.getElementById('sbUrlInput').value,
        supabase_key: document.getElementById('sbKeyInput').value,
        auto_sync: document.getElementById('sbAutoSyncChk').checked,
      });
      setCloudUiState(isCloudConfigured(cfg) ? 'online' : 'offline', isCloudConfigured(cfg) ? '☁ បានកំណត់ Supabase' : 'រក្សាទុកក្នុងម៉ាស៊ីន');
      showToast('បានរក្សាទុកការកំណត់ Cloud!');
    };
    document.getElementById('testCloudBtn').onclick = testCloudConnection;
    document.getElementById('syncNowBtn').onclick = () => {
      saveCloudCfg({
        ...loadCloudCfg(),
        supabase_url: document.getElementById('sbUrlInput').value,
        supabase_key: document.getElementById('sbKeyInput').value,
        auto_sync: document.getElementById('sbAutoSyncChk').checked,
      });
      syncWithCloud(true);
    };
    document.getElementById('copyPhoneLinkBtn').onclick = async () => {
      const url = normalizeSupabaseUrl(document.getElementById('sbUrlInput').value) || loadCloudCfg().supabase_url;
      const key = (document.getElementById('sbKeyInput').value || '').trim() || loadCloudCfg().supabase_key;
      if (!url || !key) {
        alert('សូមបញ្ចូល Supabase URL និង API Key ជាមុនសិន!');
        return;
      }
      const shareUrl = `${window.location.origin}${window.location.pathname}#sb_url=${encodeURIComponent(url)}&sb_key=${encodeURIComponent(key)}`;
      try {
        await navigator.clipboard.writeText(shareUrl);
        showToast('បានចម្លងតំណភ្ជាប់! បើក Link នេះលើទូរស័ព្ទដើម្បីភ្ជាប់ស្វ័យប្រវត្តិ');
      } catch (_) {
        prompt('ចម្លងតំណភ្ជាប់នេះទៅបើកលើទូរស័ព្ទ:', shareUrl);
      }
    };
    document.getElementById('resetDemoBtn').onclick = () => {
      if (!confirm('តើអ្នកពិតជាចង់ផ្ទុកទិន្នន័យគំរូដើមឡើងវិញមែនឬទេ?')) return;
      db = createSeedDb();
      saveDb();
      refreshAllViews();
      showToast('បានផ្ទុកទិន្នន័យគំរូឡើងវិញ!');
    };

    const configuredFromLink = applyCloudCfgFromHash();
    renderDashboard();
    const cfg = loadCloudCfg();
    if (isCloudConfigured(cfg)) {
      setCloudUiState('online', '☁ បានភ្ជាប់ Supabase');
      if (cfg.auto_sync || configuredFromLink) syncWithCloud(false);
    } else {
      setCloudUiState('offline', 'រក្សាទុកក្នុងម៉ាស៊ីន');
    }

    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState !== 'visible') return;
      const curCfg = loadCloudCfg();
      if (isCloudConfigured(curCfg) && curCfg.auto_sync && Date.now() - lastAutoSyncAt > 15000) {
        syncWithCloud(false);
      }
    });
    window.addEventListener('online', () => {
      const curCfg = loadCloudCfg();
      if (isCloudConfigured(curCfg) && curCfg.auto_sync) {
        syncWithCloud(false);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
