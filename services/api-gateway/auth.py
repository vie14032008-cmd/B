"""JWT Authentication, PBKDF2-HMAC-SHA256 User Persistence, and 4-Tier Institutional RBAC (NFR01)."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from services.shared.db import get_user_by_username, is_custom_course_accessible, upsert_user
from services.shared.schemas import RegisterRequest, UserDTO

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24
PBKDF2_ITERATIONS = 100_000

_bearer = HTTPBearer(auto_error=False)
BUILTIN_LOCKED_COURSES = {"CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"}

HUTECH_ORG_UNITS: list[dict[str, Any]] = [
    {
        "faculty_code": "CNTT",
        "faculty_name": "Khoa Công nghệ Thông tin",
        "departments": [
            {"department_code": "BM_KHDL", "department_name": "Bộ môn Khoa học dữ liệu & AI"},
            {"department_code": "BM_KHMT", "department_name": "Bộ môn Khoa học máy tính"},
            {"department_code": "BM_CNPM", "department_name": "Bộ môn Công nghệ phần mềm"},
            {"department_code": "BM_ATTT", "department_name": "Bộ môn An toàn thông tin"},
        ],
    },
    {
        "faculty_code": "KTQT",
        "faculty_name": "Khoa Kinh tế - Quản trị",
        "departments": [
            {"department_code": "BM_QTKD", "department_name": "Bộ môn Quản trị kinh doanh"},
            {"department_code": "BM_TCNH", "department_name": "Bộ môn Tài chính - Ngân hàng"},
        ],
    },
    {
        "faculty_code": "KTXD",
        "faculty_name": "Viện Kỹ thuật & Khoa Xây dựng",
        "departments": [
            {"department_code": "BM_OTO", "department_name": "Bộ môn Công nghệ Kỹ thuật Ô tô"},
            {"department_code": "BM_DDT", "department_name": "Bộ môn Điện - Điện tử - Tự động hóa"},
        ],
    },
    {
        "faculty_code": "LUAT",
        "faculty_name": "Khoa Luật",
        "departments": [
            {"department_code": "BM_LUAT", "department_name": "Bộ môn Luật & Luật kinh tế"},
        ],
    },
]


def _resolve_org_names(faculty_code: str, department_code: str) -> tuple[str, str]:
    f_up = (faculty_code or "CNTT").strip().upper()
    d_up = (department_code or "BM_KHDL").strip().upper()
    if f_up == "HUTECH":
        return "Phòng ĐBCL Trường Đại học Công nghệ TP.HCM", "Toàn trường (DKC)"
    for fac in HUTECH_ORG_UNITS:
        if fac["faculty_code"] == f_up:
            if d_up == "ALL":
                return fac["faculty_name"], "Tất cả Bộ môn thuộc Khoa"
            for dept in fac["departments"]:
                if dept["department_code"] == d_up:
                    return fac["faculty_name"], dept["department_name"]
            return fac["faculty_name"], d_up
    return f_up, d_up


def _get_jwt_secret() -> str:
    return os.environ.get("QT06_JWT_SECRET", "qt06-local-dev-jwt-key-32bytes-minimum-hmac")


def hash_password(password: str, salt: Optional[str] = None) -> str:
    s = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s.encode("utf-8"), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${s}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if stored_hash.startswith("pbkdf2_sha256$"):
        parts = stored_hash.split("$")
        if len(parts) != 3:
            return False
        _, salt, expected_hex = parts
        actual = hash_password(password, salt=salt)
        return hmac.compare_digest(actual, stored_hash)
    return hmac.compare_digest(password, stored_hash)


def _default_seed_accounts() -> list[dict[str, Any]]:
    demo_pw = os.environ.get("QT06_DEMO_PASS", "demo1234")
    admin_pw = os.environ.get("QT06_ADMIN_PASS", "admin1234")
    return [
        {
            "username": "gv_cmp6086",
            "email": "huong.bd@hutech.edu.vn",
            "password": demo_pw,
            "full_name": "GV. Bùi Danh Hường (CMP6086)",
            "role": "lecturer",
            "faculty_code": "CNTT",
            "department_code": "BM_KHDL",
            "allowed_courses": ["CMP6086"],
        },
        {
            "username": "gv_cmp1048",
            "email": "tung.ln@hutech.edu.vn",
            "password": demo_pw,
            "full_name": "GV. Lê Nhật Tùng (CMP1048)",
            "role": "lecturer",
            "faculty_code": "CNTT",
            "department_code": "BM_KHDL",
            "allowed_courses": ["CMP1048"],
        },
        {
            "username": "gv_cos120",
            "email": "huong.bd.khmt@hutech.edu.vn",
            "password": demo_pw,
            "full_name": "GV. Bùi Danh Hường (COS120/COS321)",
            "role": "lecturer",
            "faculty_code": "CNTT",
            "department_code": "BM_KHMT",
            "allowed_courses": ["COS120", "COS120_CHECKLIST", "COS321"],
        },
        {
            "username": "tbm_khdl",
            "email": "tbm.khdl@hutech.edu.vn",
            "password": demo_pw,
            "full_name": "TS. Trưởng Bộ môn KHDL & AI",
            "role": "dept_head",
            "faculty_code": "CNTT",
            "department_code": "BM_KHDL",
            "allowed_courses": ["CMP6086", "CMP1048"],
        },
        {
            "username": "tbm_khmt",
            "email": "tbm.khmt@hutech.edu.vn",
            "password": demo_pw,
            "full_name": "TS. Trưởng Bộ môn KHMT",
            "role": "dept_head",
            "faculty_code": "CNTT",
            "department_code": "BM_KHMT",
            "allowed_courses": ["COS120", "COS120_CHECKLIST", "COS321"],
        },
        {
            "username": "khoa_cntt",
            "email": "bcn.cntt@hutech.edu.vn",
            "password": demo_pw,
            "full_name": "Ban Chủ nhiệm Khoa CNTT",
            "role": "faculty_admin",
            "faculty_code": "CNTT",
            "department_code": "ALL",
            "allowed_courses": ["CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"],
        },
        {
            "username": "admin",
            "email": "dbcl@hutech.edu.vn",
            "password": admin_pw,
            "full_name": "Phòng ĐBCL Trường HUTECH (DKC)",
            "role": "admin",
            "faculty_code": "HUTECH",
            "department_code": "ALL",
            "allowed_courses": ["CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"],
        },
    ]


def ensure_default_users_seeded() -> None:
    for acc in _default_seed_accounts():
        existing = get_user_by_username(acc["username"])
        if existing is not None:
            continue
        fac_name, dept_name = _resolve_org_names(acc["faculty_code"], acc["department_code"])
        upsert_user(
            username=acc["username"],
            email=acc["email"],
            password_hash=hash_password(acc["password"]),
            full_name=acc["full_name"],
            role=acc["role"],
            faculty_code=acc["faculty_code"],
            faculty_name=fac_name,
            department_code=acc["department_code"],
            department_name=dept_name,
            allowed_courses=acc["allowed_courses"],
        )


def _user_dict_to_dto(u: dict[str, Any]) -> UserDTO:
    return UserDTO(
        username=u["username"],
        full_name=u["full_name"],
        email=u.get("email", ""),
        role=u.get("role", "lecturer"),
        faculty_code=u.get("faculty_code", "CNTT"),
        faculty_name=u.get("faculty_name", "Khoa Công nghệ Thông tin"),
        department_code=u.get("department_code", "BM_KHDL"),
        department_name=u.get("department_name", "Bộ môn Khoa học dữ liệu & AI"),
        allowed_courses=u.get("allowed_courses", []),
    )


def authenticate_user(username: str, password: str) -> Optional[UserDTO]:
    ensure_default_users_seeded()
    u = get_user_by_username(username.strip())
    if u is None or not verify_password(password, u["password_hash"]):
        return None
    return _user_dict_to_dto(u)


def register_user(req: RegisterRequest) -> UserDTO:
    ensure_default_users_seeded()
    uname = req.username.strip()
    if get_user_by_username(uname) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Tên đăng nhập '{uname}' đã tồn tại.",
        )
    fac_code = req.faculty_code.strip().upper() or "CNTT"
    dept_code = "ALL" if req.role == "faculty_admin" else (req.department_code.strip().upper() or "BM_KHDL")
    fac_name, dept_name = _resolve_org_names(fac_code, dept_code)
    created = upsert_user(
        username=uname,
        email=req.email.strip(),
        password_hash=hash_password(req.password),
        full_name=req.full_name.strip(),
        role=req.role,
        faculty_code=fac_code,
        faculty_name=fac_name,
        department_code=dept_code,
        department_name=dept_name,
        allowed_courses=[],
    )
    return _user_dict_to_dto(created)


def create_access_token(user: UserDTO) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "faculty_code": user.faculty_code,
        "faculty_name": user.faculty_name,
        "department_code": user.department_code,
        "department_name": user.department_name,
        "allowed_courses": user.allowed_courses,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=JWT_EXPIRE_HOURS)).timestamp()),
    }
    return jwt.encode(payload, _get_jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> UserDTO:
    try:
        payload = jwt.decode(token, _get_jwt_secret(), algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token không hợp lệ hoặc đã hết hạn: {exc}",
        )
    return UserDTO(
        username=payload["sub"],
        full_name=payload.get("full_name", payload["sub"]),
        email=payload.get("email", ""),
        role=payload.get("role", "lecturer"),
        faculty_code=payload.get("faculty_code", "CNTT"),
        faculty_name=payload.get("faculty_name", "Khoa Công nghệ Thông tin"),
        department_code=payload.get("department_code", "BM_KHDL"),
        department_name=payload.get("department_name", "Bộ môn Khoa học dữ liệu & AI"),
        allowed_courses=payload.get("allowed_courses", []),
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> UserDTO:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yêu cầu đăng nhập (Bearer JWT token).",
        )
    return decode_token(credentials.credentials)


def assert_course_access(user: UserDTO, course_code: str) -> None:
    if user.role in ("admin", "qa_admin"):
        return
    code = course_code.strip().upper()
    if not code or code == "AUTO":
        return
    if code in [c.upper() for c in user.allowed_courses]:
        return
    if code not in BUILTIN_LOCKED_COURSES:
        if is_custom_course_accessible(code, user.username):
            return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Tài khoản '{user.username}' không có quyền truy cập học phần '{course_code}'.",
    )


def assert_batch_access(user: UserDTO, batch: dict[str, Any]) -> None:
    """Enforce strict 4-tier institutional scope isolation on batch resources."""
    if user.role in ("admin", "qa_admin"):
        return
    if user.role == "faculty_admin":
        if batch.get("faculty_code") == user.faculty_code:
            return
    elif user.role == "dept_head":
        if batch.get("department_code") == user.department_code:
            return
    elif user.role == "lecturer":
        if batch.get("owner_username") == user.username:
            return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            f"Tài khoản '{user.username}' ({user.role}) không có quyền truy cập "
            f"hồ sơ lớp '{batch.get('course_code')} - {batch.get('class_code')}'."
        ),
    )
