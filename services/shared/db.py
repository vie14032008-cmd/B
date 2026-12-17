"""SQLite persistence layer for QT06 Platform (courses, batches, student_scores, reconciliation_decisions)."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from services.shared.course_presets import COURSE_PRESETS
from services.shared.schemas import CoursePreset


DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "qt06_platform.db"
_INIT_LOCK = threading.Lock()
_INITIALIZED_DBS: set[str] = set()


def get_db_path() -> Path:
    env_path = os.environ.get("QT06_DB_PATH")
    path = Path(env_path) if env_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def get_conn(db_path: Optional[Path] = None, *, read_only: bool = False) -> Iterator[sqlite3.Connection]:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 10000;")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA temp_store = MEMORY;")
    conn.execute("PRAGMA cache_size = -16000;")
    try:
        yield conn
        if not read_only:
            conn.commit()
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    path = db_path or get_db_path()
    key = str(path.resolve())
    if key in _INITIALIZED_DBS and path.exists() and path.stat().st_size > 0:
        return
    with _INIT_LOCK:
        if key in _INITIALIZED_DBS and path.exists() and path.stat().st_size > 0:
            return
        with get_conn(path) as conn:
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS courses (
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                version TEXT NOT NULL,
                config_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_code TEXT NOT NULL REFERENCES courses(code),
                class_code TEXT NOT NULL,
                group_code TEXT NOT NULL DEFAULT '01',
                academic_year TEXT NOT NULL DEFAULT '2026-2027',
                semester TEXT NOT NULL DEFAULT '1A',
                lecturer_name TEXT NOT NULL DEFAULT '',
                owner_username TEXT NOT NULL DEFAULT 'admin',
                faculty_code TEXT NOT NULL DEFAULT 'CNTT',
                department_code TEXT NOT NULL DEFAULT 'BM_KHDL',
                status TEXT NOT NULL DEFAULT 'calculated',
                source_filename TEXT NOT NULL DEFAULT '',
                errors_json TEXT NOT NULL DEFAULT '[]',
                warnings_json TEXT NOT NULL DEFAULT '[]',
                anomalies_json TEXT NOT NULL DEFAULT '[]',
                extracted_docs_json TEXT NOT NULL DEFAULT '[]',
                summary_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                email TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'lecturer',
                faculty_code TEXT NOT NULL DEFAULT 'CNTT',
                faculty_name TEXT NOT NULL DEFAULT 'Khoa Công nghệ Thông tin',
                department_code TEXT NOT NULL DEFAULT 'BM_KHDL',
                department_name TEXT NOT NULL DEFAULT 'Bộ môn Khoa học dữ liệu & AI',
                allowed_courses_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS student_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id INTEGER NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
                row_no INTEGER NOT NULL,
                student_id TEXT NOT NULL,
                last_name TEXT NOT NULL,
                first_name TEXT NOT NULL,
                class_name TEXT NOT NULL DEFAULT '',
                raw_scores_json TEXT NOT NULL,
                source_cells_json TEXT NOT NULL,
                absent_fields_json TEXT NOT NULL DEFAULT '[]',
                missing_fields_json TEXT NOT NULL DEFAULT '[]',
                exempt_fields_json TEXT NOT NULL DEFAULT '[]',
                is_absent INTEGER NOT NULL DEFAULT 0,
                excel_qt REAL,
                excel_ck REAL,
                excel_total REAL,
                calc_qt_raw REAL,
                calc_qt REAL,
                calc_ck_raw REAL,
                calc_ck REAL,
                calc_total_raw REAL,
                calc_total REAL,
                calc_total_mround REAL,
                letter_grade TEXT NOT NULL DEFAULT 'F',
                clo_scores_json TEXT NOT NULL,
                clo_passed_json TEXT NOT NULL,
                has_discrepancy INTEGER NOT NULL DEFAULT 0,
                discrepancy_fields_json TEXT NOT NULL DEFAULT '[]',
                missing_excel_fields_json TEXT NOT NULL DEFAULT '[]',
                reconciliation_status TEXT NOT NULL DEFAULT 'full_match',
                reconciliation_label TEXT NOT NULL DEFAULT 'Khớp hoàn toàn',
                UNIQUE(batch_id, student_id)
            );

            CREATE TABLE IF NOT EXISTS reconciliation_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id INTEGER NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
                student_id TEXT NOT NULL,
                field_name TEXT NOT NULL,
                chosen_source TEXT NOT NULL,
                chosen_value REAL NOT NULL,
                reason TEXT NOT NULL,
                decided_by TEXT NOT NULL,
                decided_at TEXT NOT NULL,
                UNIQUE(batch_id, student_id, field_name)
            );

            CREATE TABLE IF NOT EXISTS course_meta (
                code TEXT PRIMARY KEY,
                owner_username TEXT NOT NULL DEFAULT 'admin',
                is_custom INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_batches_owner_updated
                ON batches(owner_username, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_batches_faculty_dept_updated
                ON batches(faculty_code, department_code, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_batches_course
                ON batches(course_code);
            CREATE INDEX IF NOT EXISTS idx_student_scores_batch_row
                ON student_scores(batch_id, row_no);
            CREATE INDEX IF NOT EXISTS idx_reconcile_batch
                ON reconciliation_decisions(batch_id);
            """
            )

            # Safe ALTER TABLE migration for existing DBs lacking newer columns
            existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(batches)").fetchall()}
            if "faculty_code" not in existing_cols:
                conn.execute("ALTER TABLE batches ADD COLUMN faculty_code TEXT NOT NULL DEFAULT 'CNTT'")
            if "department_code" not in existing_cols:
                conn.execute("ALTER TABLE batches ADD COLUMN department_code TEXT NOT NULL DEFAULT 'BM_KHDL'")

            st_cols = {row["name"] for row in conn.execute("PRAGMA table_info(student_scores)").fetchall()}
            for col_name, col_ddl in [
                ("missing_fields_json", "TEXT NOT NULL DEFAULT '[]'"),
                ("exempt_fields_json", "TEXT NOT NULL DEFAULT '[]'"),
                ("calc_total_raw", "REAL"),
                ("missing_excel_fields_json", "TEXT NOT NULL DEFAULT '[]'"),
                ("reconciliation_status", "TEXT NOT NULL DEFAULT 'full_match'"),
                ("reconciliation_label", "TEXT NOT NULL DEFAULT 'Khớp hoàn toàn'"),
            ]:
                if col_name not in st_cols:
                    conn.execute(f"ALTER TABLE student_scores ADD COLUMN {col_name} {col_ddl}")

            now = _now_iso()
            for code, preset in COURSE_PRESETS.items():
                conn.execute(
                    """
                    INSERT INTO courses (code, name, version, config_json, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(code) DO UPDATE SET
                        name = excluded.name,
                        version = excluded.version,
                        config_json = excluded.config_json,
                        updated_at = excluded.updated_at
                    """,
                    (code, preset.name, preset.version, preset.model_dump_json(), now),
                )
        _INITIALIZED_DBS.add(key)


def upsert_user(
    *,
    username: str,
    email: str = "",
    password_hash: str,
    full_name: str,
    role: str = "lecturer",
    faculty_code: str = "CNTT",
    faculty_name: str = "Khoa Công nghệ Thông tin",
    department_code: str = "BM_KHDL",
    department_name: str = "Bộ môn Khoa học dữ liệu & AI",
    allowed_courses: Optional[list[str]] = None,
    db_path: Optional[Path] = None,
) -> dict[str, Any]:
    init_db(db_path)
    now = _now_iso()
    uname = username.strip()
    courses_json = json.dumps(allowed_courses or [], ensure_ascii=False)
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO users (
                username, email, password_hash, full_name, role,
                faculty_code, faculty_name, department_code, department_name,
                allowed_courses_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET
                email = excluded.email,
                password_hash = excluded.password_hash,
                full_name = excluded.full_name,
                role = excluded.role,
                faculty_code = excluded.faculty_code,
                faculty_name = excluded.faculty_name,
                department_code = excluded.department_code,
                department_name = excluded.department_name,
                allowed_courses_json = excluded.allowed_courses_json
            """,
            (
                uname,
                email.strip(),
                password_hash,
                full_name.strip(),
                role,
                faculty_code,
                faculty_name,
                department_code,
                department_name,
                courses_json,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM users WHERE username = ?", (uname,)).fetchone()
        return _row_to_user_dict(row)


def _row_to_user_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "username": row["username"],
        "email": row["email"],
        "password_hash": row["password_hash"],
        "full_name": row["full_name"],
        "role": row["role"],
        "faculty_code": row["faculty_code"],
        "faculty_name": row["faculty_name"],
        "department_code": row["department_code"],
        "department_name": row["department_name"],
        "allowed_courses": json.loads(row["allowed_courses_json"] or "[]"),
        "created_at": row["created_at"],
    }


def get_user_by_username(
    username: str,
    *,
    db_path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
        return _row_to_user_dict(row) if row is not None else None


def list_users(*, db_path: Optional[Path] = None) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY created_at ASC, username ASC").fetchall()
        return [_row_to_user_dict(r) for r in rows]


def upsert_course_preset(
    preset: CoursePreset,
    *,
    owner_username: str = "admin",
    is_custom: bool = True,
    db_path: Optional[Path] = None,
) -> CoursePreset:
    init_db(db_path)
    code = preset.code.strip().upper()
    normalized = preset.model_copy(update={"code": code})
    now = _now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO courses (code, name, version, config_json, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                name = excluded.name,
                version = excluded.version,
                config_json = excluded.config_json,
                updated_at = excluded.updated_at
            """,
            (code, normalized.name, normalized.version, normalized.model_dump_json(), now),
        )
        conn.execute(
            """
            INSERT INTO course_meta (code, owner_username, is_custom, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                owner_username = excluded.owner_username,
                is_custom = excluded.is_custom,
                updated_at = excluded.updated_at
            """,
            (code, owner_username, 1 if is_custom else 0, now),
        )
    return normalized


def get_course_from_db(
    course_code: str,
    db_path: Optional[Path] = None,
) -> Optional[CoursePreset]:
    code = (course_code or "").strip().upper()
    if not code:
        return None
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        row = conn.execute("SELECT config_json FROM courses WHERE code = ?", (code,)).fetchone()
        if row is None:
            return None
        return CoursePreset.model_validate_json(row["config_json"])


def list_all_courses(db_path: Optional[Path] = None) -> list[CoursePreset]:
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        rows = conn.execute(
            """
            SELECT c.config_json, COALESCE(m.is_custom, 0) AS is_custom
            FROM courses c
            LEFT JOIN course_meta m ON m.code = c.code
            ORDER BY is_custom ASC, c.code ASC
            """
        ).fetchall()
        return [CoursePreset.model_validate_json(r["config_json"]) for r in rows]


def is_custom_course_accessible(
    course_code: str,
    username: str,
    db_path: Optional[Path] = None,
) -> bool:
    code = (course_code or "").strip().upper()
    if code in COURSE_PRESETS:
        return False
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        row = conn.execute("SELECT owner_username FROM course_meta WHERE code = ?", (code,)).fetchone()
        if row is None:
            # New unseen course code not yet persisted — allow lecturer to create/upload it
            return True
        return row["owner_username"] == username


def list_custom_course_codes_for_user(
    username: str,
    db_path: Optional[Path] = None,
) -> list[str]:
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        rows = conn.execute(
            "SELECT code FROM course_meta WHERE owner_username = ?",
            (username,),
        ).fetchall()
        return [r["code"] for r in rows]


_STUDENT_SCORE_INSERT_SQL = """
    INSERT INTO student_scores (
        batch_id, row_no, student_id, last_name, first_name, class_name,
        raw_scores_json, source_cells_json,
        absent_fields_json, missing_fields_json, exempt_fields_json, is_absent,
        excel_qt, excel_ck, excel_total,
        calc_qt_raw, calc_qt, calc_ck_raw, calc_ck,
        calc_total_raw, calc_total, calc_total_mround, letter_grade,
        clo_scores_json, clo_passed_json, has_discrepancy, discrepancy_fields_json,
        missing_excel_fields_json, reconciliation_status, reconciliation_label
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def _build_student_score_rows(batch_id: int, students: list[dict[str, Any]]) -> list[tuple[Any, ...]]:
    return [
        (
            batch_id,
            st["row_no"],
            st["student_id"],
            st["last_name"],
            st["first_name"],
            st.get("class_name", ""),
            json.dumps(st.get("raw_scores", {}), ensure_ascii=False),
            json.dumps(st.get("source_cells", {}), ensure_ascii=False),
            json.dumps(st.get("absent_fields", []), ensure_ascii=False),
            json.dumps(st.get("missing_fields", []), ensure_ascii=False),
            json.dumps(st.get("exempt_fields", []), ensure_ascii=False),
            1 if st.get("is_absent") else 0,
            st.get("excel_qt"),
            st.get("excel_ck"),
            st.get("excel_total"),
            st.get("calc_qt_raw"),
            st.get("calc_qt"),
            st.get("calc_ck_raw"),
            st.get("calc_ck"),
            st.get("calc_total_raw"),
            st.get("calc_total"),
            st.get("calc_total_mround"),
            st.get("letter_grade", "F"),
            json.dumps(st.get("clo_scores", {}), ensure_ascii=False),
            json.dumps(st.get("clo_passed", {}), ensure_ascii=False),
            1 if st.get("has_discrepancy") else 0,
            json.dumps(st.get("discrepancy_fields", []), ensure_ascii=False),
            json.dumps(st.get("missing_excel_fields", []), ensure_ascii=False),
            st.get("reconciliation_status", "full_match"),
            st.get("reconciliation_label", "Khớp hoàn toàn"),
        )
        for st in students
    ]


def replace_batch_recalculation(
    *,
    batch_id: int,
    summary: dict[str, Any],
    students: list[dict[str, Any]],
    status: str,
    db_path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    init_db(db_path)
    now = _now_iso()
    rows = _build_student_score_rows(batch_id, students)
    with get_conn(db_path) as conn:
        conn.execute("DELETE FROM student_scores WHERE batch_id = ?", (batch_id,))
        if rows:
            conn.executemany(_STUDENT_SCORE_INSERT_SQL, rows)
        conn.execute(
            "UPDATE batches SET summary_json = ?, status = ?, updated_at = ? WHERE id = ?",
            (json.dumps(summary, ensure_ascii=False), status, now, batch_id),
        )
    return get_batch_detail(batch_id, db_path=db_path)


def create_batch(
    *,
    course_code: str,
    class_code: str,
    group_code: str,
    academic_year: str,
    semester: str,
    lecturer_name: str,
    owner_username: str,
    faculty_code: str = "CNTT",
    department_code: str = "BM_KHDL",
    status: str,
    source_filename: str,
    errors: list[str],
    warnings: list[str],
    anomalies: list[dict[str, Any]],
    extracted_docs: list[dict[str, Any]],
    summary: dict[str, Any],
    students: list[dict[str, Any]],
    db_path: Optional[Path] = None,
) -> int:
    init_db(db_path)
    now = _now_iso()
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO batches (
                course_code, class_code, group_code, academic_year, semester,
                lecturer_name, owner_username, faculty_code, department_code,
                status, source_filename,
                errors_json, warnings_json, anomalies_json, extracted_docs_json,
                summary_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                course_code,
                class_code,
                group_code,
                academic_year,
                semester,
                lecturer_name,
                owner_username,
                faculty_code,
                department_code,
                status,
                source_filename,
                json.dumps(errors, ensure_ascii=False),
                json.dumps(warnings, ensure_ascii=False),
                json.dumps(anomalies, ensure_ascii=False),
                json.dumps(extracted_docs, ensure_ascii=False),
                json.dumps(summary, ensure_ascii=False),
                now,
                now,
            ),
        )
        batch_id = int(cur.lastrowid)
        rows = _build_student_score_rows(batch_id, students)
        if rows:
            conn.executemany(_STUDENT_SCORE_INSERT_SQL, rows)
        return batch_id


def list_batches(
    *,
    allowed_courses: Optional[list[str]] = None,
    owner_username: Optional[str] = None,
    department_code: Optional[str] = None,
    faculty_code: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        query = """
            SELECT b.*, c.name AS course_name,
                   (SELECT COUNT(*) FROM student_scores s WHERE s.batch_id = b.id) AS student_count,
                   (SELECT COUNT(*) FROM student_scores s WHERE s.batch_id = b.id AND s.has_discrepancy = 1) AS discrepancy_count
            FROM batches b
            JOIN courses c ON c.code = b.course_code
        """
        clauses: list[str] = []
        params: list[Any] = []
        if allowed_courses is not None:
            if not allowed_courses:
                return []
            placeholders = ",".join("?" for _ in allowed_courses)
            clauses.append(f"b.course_code IN ({placeholders})")
            params.extend(allowed_courses)
        if owner_username is not None:
            clauses.append("b.owner_username = ?")
            params.append(owner_username)
        if department_code is not None:
            clauses.append("b.department_code = ?")
            params.append(department_code)
        if faculty_code is not None:
            clauses.append("b.faculty_code = ?")
            params.append(faculty_code)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY b.id DESC"
        rows = conn.execute(query, params).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            anomalies = json.loads(r["anomalies_json"] or "[]")
            out.append(
                {
                    "id": r["id"],
                    "course_code": r["course_code"],
                    "course_name": r["course_name"],
                    "class_code": r["class_code"],
                    "group_code": r["group_code"],
                    "academic_year": r["academic_year"],
                    "semester": r["semester"],
                    "lecturer_name": r["lecturer_name"],
                    "owner_username": r["owner_username"],
                    "faculty_code": r["faculty_code"],
                    "department_code": r["department_code"],
                    "status": r["status"],
                    "source_filename": r["source_filename"],
                    "student_count": r["student_count"],
                    "discrepancy_count": r["discrepancy_count"],
                    "anomaly_count": len(anomalies),
                    "created_at": r["created_at"],
                    "updated_at": r["updated_at"],
                }
            )
        return out


def get_batch_detail(
    batch_id: int,
    *,
    only_discrepancy: bool = False,
    db_path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    init_db(db_path)
    with get_conn(db_path, read_only=True) as conn:
        b = conn.execute(
            """
            SELECT b.*, c.name AS course_name
            FROM batches b
            JOIN courses c ON c.code = b.course_code
            WHERE b.id = ?
            """,
            (batch_id,),
        ).fetchone()
        if b is None:
            return None

        dec_rows = conn.execute(
            "SELECT * FROM reconciliation_decisions WHERE batch_id = ? ORDER BY id ASC",
            (batch_id,),
        ).fetchall()
        decisions: list[dict[str, Any]] = []
        dec_by_sid: dict[str, dict[str, float]] = {}
        for d in dec_rows:
            item = {
                "id": d["id"],
                "batch_id": d["batch_id"],
                "student_id": d["student_id"],
                "field_name": d["field_name"],
                "chosen_source": d["chosen_source"],
                "chosen_value": d["chosen_value"],
                "reason": d["reason"],
                "decided_by": d["decided_by"],
                "decided_at": d["decided_at"],
            }
            decisions.append(item)
            dec_by_sid.setdefault(d["student_id"], {})[d["field_name"]] = float(d["chosen_value"])

        st_query = "SELECT * FROM student_scores WHERE batch_id = ?"
        if only_discrepancy:
            st_query += " AND has_discrepancy = 1"
        st_query += " ORDER BY row_no ASC"
        st_rows = conn.execute(st_query, (batch_id,)).fetchall()
        all_count_row = conn.execute(
            "SELECT COUNT(*) AS cnt, SUM(has_discrepancy) AS dcnt FROM student_scores WHERE batch_id = ?",
            (batch_id,),
        ).fetchone()

        summary_obj = json.loads(b["summary_json"] or "{}")
        summary_clos = summary_obj.get("clos") or {}

        students: list[dict[str, Any]] = []
        for s in st_rows:
            sid = s["student_id"]
            clo_scores = json.loads(s["clo_scores_json"])
            clo_passed = json.loads(s["clo_passed_json"])
            discrepancy_fields = json.loads(s["discrepancy_fields_json"])
            reconciled_values = dec_by_sid.get(sid, {})
            has_disc = bool(s["has_discrepancy"])
            missing_excel_fields = json.loads(s["missing_excel_fields_json"] or "[]")
            rec_status = s["reconciliation_status"] or "full_match"
            rec_label = s["reconciliation_label"] or "Khớp hoàn toàn"
            if has_disc and discrepancy_fields and all(f in reconciled_values for f in discrepancy_fields):
                rec_status = "reconciled"
                rec_label = "Đã đối soát"

            clo_details: dict[str, dict[str, Any]] = {}
            for clo_code, c_meta in summary_clos.items():
                earned = round(float(clo_scores.get(clo_code, 0.0)), 4)
                max_pt = float(c_meta.get("max_point", 0.0))
                thresh_pt = float(c_meta.get("threshold_point", 0.0))
                pct = round((earned / max_pt) * 100.0, 1) if max_pt > 0 else 0.0
                passed = bool(clo_passed.get(clo_code, False))
                clo_details[clo_code] = {
                    "clo_code": clo_code,
                    "earned": earned,
                    "max_point": max_pt,
                    "pct": pct,
                    "threshold_point": thresh_pt,
                    "passed": passed,
                    "status_label": "Đạt" if passed else "Chưa đạt",
                }

            students.append(
                {
                    "row_no": s["row_no"],
                    "student_id": sid,
                    "last_name": s["last_name"],
                    "first_name": s["first_name"],
                    "full_name": f"{s['last_name']} {s['first_name']}".strip(),
                    "class_name": s["class_name"],
                    "raw_scores": json.loads(s["raw_scores_json"]),
                    "source_cells": json.loads(s["source_cells_json"]),
                    "absent_fields": json.loads(s["absent_fields_json"]),
                    "missing_fields": json.loads(s["missing_fields_json"] or "[]"),
                    "exempt_fields": json.loads(s["exempt_fields_json"] or "[]"),
                    "is_absent": bool(s["is_absent"]),
                    "excel_qt": s["excel_qt"],
                    "excel_ck": s["excel_ck"],
                    "excel_total": s["excel_total"],
                    "calc_qt_raw": s["calc_qt_raw"],
                    "calc_qt": s["calc_qt"],
                    "calc_ck_raw": s["calc_ck_raw"],
                    "calc_ck": s["calc_ck"],
                    "calc_total_raw": s["calc_total_raw"],
                    "calc_total": s["calc_total"],
                    "calc_total_mround": s["calc_total_mround"],
                    "letter_grade": s["letter_grade"],
                    "clo_scores": clo_scores,
                    "clo_passed": clo_passed,
                    "clo_details": clo_details,
                    "has_discrepancy": has_disc,
                    "discrepancy_fields": discrepancy_fields,
                    "missing_excel_fields": missing_excel_fields,
                    "reconciliation_status": rec_status,
                    "reconciliation_label": rec_label,
                    "reconciled_values": reconciled_values,
                }
            )

        anomalies = json.loads(b["anomalies_json"] or "[]")
        return {
            "id": b["id"],
            "course_code": b["course_code"],
            "course_name": b["course_name"],
            "class_code": b["class_code"],
            "group_code": b["group_code"],
            "academic_year": b["academic_year"],
            "semester": b["semester"],
            "lecturer_name": b["lecturer_name"],
            "owner_username": b["owner_username"],
            "faculty_code": b["faculty_code"],
            "department_code": b["department_code"],
            "status": b["status"],
            "source_filename": b["source_filename"],
            "student_count": int(all_count_row["cnt"] or 0),
            "discrepancy_count": int(all_count_row["dcnt"] or 0),
            "anomaly_count": len(anomalies),
            "created_at": b["created_at"],
            "updated_at": b["updated_at"],
            "errors": json.loads(b["errors_json"] or "[]"),
            "warnings": json.loads(b["warnings_json"] or "[]"),
            "anomalies": anomalies,
            "extracted_documents": json.loads(b["extracted_docs_json"] or "[]"),
            "summary": summary_obj,
            "students": students,
            "decisions": decisions,
        }


def save_reconciliation_decision(
    *,
    batch_id: int,
    student_id: str,
    field_name: str,
    chosen_source: str,
    custom_value: Optional[float],
    reason: str,
    decided_by: str,
    db_path: Optional[Path] = None,
) -> dict[str, Any]:
    reason_clean = (reason or "").strip()
    if not reason_clean:
        raise ValueError("Lý do đối soát (reason) là bắt buộc và không được để trống.")

    init_db(db_path)
    with get_conn(db_path) as conn:
        st = conn.execute(
            "SELECT * FROM student_scores WHERE batch_id = ? AND student_id = ?",
            (batch_id, student_id),
        ).fetchone()
        if st is None:
            raise LookupError(f"Không tìm thấy sinh viên '{student_id}' trong batch {batch_id}.")

        if chosen_source == "app":
            val = {"QT": st["calc_qt"], "CK": st["calc_ck"], "HP": st["calc_total"]}.get(field_name)
        elif chosen_source == "excel":
            val = {"QT": st["excel_qt"], "CK": st["excel_ck"], "HP": st["excel_total"]}.get(field_name)
        elif chosen_source == "custom":
            if custom_value is None:
                raise ValueError("custom_value là bắt buộc khi chosen_source='custom'.")
            val = float(custom_value)
        else:
            raise ValueError(f"chosen_source không hợp lệ: {chosen_source}")

        if val is None:
            raise ValueError(f"Nguồn '{chosen_source}' không có giá trị cho trường '{field_name}'.")

        now = _now_iso()
        conn.execute(
            """
            INSERT INTO reconciliation_decisions (
                batch_id, student_id, field_name, chosen_source, chosen_value, reason, decided_by, decided_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(batch_id, student_id, field_name) DO UPDATE SET
                chosen_source = excluded.chosen_source,
                chosen_value = excluded.chosen_value,
                reason = excluded.reason,
                decided_by = excluded.decided_by,
                decided_at = excluded.decided_at
            """,
            (batch_id, student_id, field_name, chosen_source, float(val), reason_clean, decided_by, now),
        )
        conn.execute(
            "UPDATE batches SET status = CASE WHEN status = 'calculated' THEN 'reconciling' ELSE status END, updated_at = ? WHERE id = ?",
            (now, batch_id),
        )
        row = conn.execute(
            "SELECT * FROM reconciliation_decisions WHERE batch_id = ? AND student_id = ? AND field_name = ?",
            (batch_id, student_id, field_name),
        ).fetchone()
        return dict(row)


def finalize_batch(
    batch_id: int,
    *,
    confirm_missing_scores: bool = False,
    missing_score_rule: str = "",
    confirmed_by: str = "",
    db_path: Optional[Path] = None,
) -> dict[str, Any]:
    detail = get_batch_detail(batch_id, db_path=db_path)
    if detail is None:
        raise LookupError(f"Batch {batch_id} không tồn tại.")

    # Ensure every discrepancy student/field has a recorded decision
    decided_keys = {(d["student_id"], d["field_name"]) for d in detail["decisions"]}
    missing: list[str] = []
    for st in detail["students"]:
        if st["has_discrepancy"]:
            for fld in st["discrepancy_fields"]:
                if (st["student_id"], fld) not in decided_keys:
                    missing.append(f"{st['student_id']} ({fld})")

    if missing:
        raise ValueError(
            "Còn sinh viên có chênh lệch chưa được đối soát: " + ", ".join(missing[:10])
        )

    # Require explicit lecturer confirmation when blank ("Thiếu điểm") or exempt ("Miễn (M)") cells remain
    unconfirmed_missing: list[str] = []
    for st in detail["students"]:
        mf = list(st.get("missing_fields") or [])
        ef = list(st.get("exempt_fields") or [])
        if mf:
            unconfirmed_missing.append(f"{st['student_id']} (Thiếu điểm: {', '.join(mf)})")
        if ef:
            unconfirmed_missing.append(f"{st['student_id']} (Miễn (M): {', '.join(ef)})")

    if unconfirmed_missing and not confirm_missing_scores:
        raise ValueError(
            "Còn sinh viên có ô 'Thiếu điểm' hoặc 'Miễn (M)' chưa có quy tắc xử lý được xác nhận trước khi chốt: "
            + "; ".join(unconfirmed_missing[:10])
            + ". Vui lòng bổ sung điểm hoặc xác nhận quy tắc xử lý (confirm_missing_scores=true)."
        )

    now = _now_iso()
    with get_conn(db_path) as conn:
        if unconfirmed_missing and confirm_missing_scores:
            warnings = list(detail.get("warnings") or [])
            rule_txt = (missing_score_rule or "Giảng viên xác nhận giữ nguyên xử lý hiện hành cho ô Thiếu điểm / Miễn (M).").strip()
            actor = f" ({confirmed_by})" if confirmed_by else ""
            warnings.append(f"Xác nhận chốt sổ{actor}: {rule_txt}")
            conn.execute(
                "UPDATE batches SET status = 'finalized', warnings_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(warnings, ensure_ascii=False), now, batch_id),
            )
        else:
            conn.execute(
                "UPDATE batches SET status = 'finalized', updated_at = ? WHERE id = ?",
                (now, batch_id),
            )
    return get_batch_detail(batch_id, db_path=db_path)  # type: ignore[return-value]
