"""JWT Authentication and per-lecturer RBAC (NFR01) for QT06 API Gateway."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from services.shared.schemas import UserDTO

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24

_bearer = HTTPBearer(auto_error=False)


def _get_jwt_secret() -> str:
    return os.environ.get("QT06_JWT_SECRET", "qt06-local-dev-jwt-key-32bytes-minimum-hmac")


# Demo lecturer & admin accounts (passwords read/verified locally for demo sandbox)
DEMO_USERS: dict[str, dict] = {
    "gv_cmp6086": {
        "password": os.environ.get("QT06_DEMO_PASS", "demo1234"),
        "full_name": "GV. Bùi Danh Hường (CMP6086)",
        "role": "lecturer",
        "allowed_courses": ["CMP6086"],
    },
    "gv_cmp1048": {
        "password": os.environ.get("QT06_DEMO_PASS", "demo1234"),
        "full_name": "GV. Lê Nhật Tùng (CMP1048)",
        "role": "lecturer",
        "allowed_courses": ["CMP1048"],
    },
    "gv_cos120": {
        "password": os.environ.get("QT06_DEMO_PASS", "demo1234"),
        "full_name": "GV. Bùi Danh Hường (COS120/COS321)",
        "role": "lecturer",
        "allowed_courses": ["COS120", "COS120_CHECKLIST", "COS321"],
    },
    "admin": {
        "password": os.environ.get("QT06_ADMIN_PASS", "admin1234"),
        "full_name": "Quản trị ĐBCL Khoa CNTT",
        "role": "admin",
        "allowed_courses": ["CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"],
    },
}


def authenticate_user(username: str, password: str) -> Optional[UserDTO]:
    rec = DEMO_USERS.get(username.strip())
    if not rec or rec["password"] != password:
        return None
    return UserDTO(
        username=username.strip(),
        full_name=rec["full_name"],
        role=rec["role"],
        allowed_courses=rec["allowed_courses"],
    )


def create_access_token(user: UserDTO) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.username,
        "full_name": user.full_name,
        "role": user.role,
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
        role=payload.get("role", "lecturer"),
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


BUILTIN_LOCKED_COURSES = {"CMP6086", "CMP1048", "COS120", "COS120_CHECKLIST", "COS321"}


def assert_course_access(user: UserDTO, course_code: str) -> None:
    if user.role == "admin":
        return
    code = course_code.strip().upper()
    if not code or code == "AUTO":
        return
    if code in [c.upper() for c in user.allowed_courses]:
        return
    if code not in BUILTIN_LOCKED_COURSES:
        from services.shared.db import is_custom_course_accessible

        if is_custom_course_accessible(code, user.username):
            return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Tài khoản '{user.username}' không có quyền truy cập học phần '{course_code}'.",
    )
