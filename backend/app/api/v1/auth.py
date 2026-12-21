import re
import uuid
from datetime import UTC, datetime

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import client_ip, get_current_user
from app.core.config import get_settings
from app.core.crypto import decrypt_str, encrypt_str
from app.core.database import get_db
from app.core.security import (
    create_token,
    decode_token,
    generate_api_key,
    hash_password,
    verify_password,
)
from app.core.totp import build_otpauth_uri, generate_totp_secret, verify_totp
from app.models.identity import APIKey, Organization, User
from app.schemas.common import (
    APIKeyCreateRequest,
    LoginRequest,
    MFACodeRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.security.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60] or "org"
    return f"{base}-{uuid.uuid4().hex[:6]}"


def _serialize_user(user: User, org_name: str = "") -> UserResponse:
    return UserResponse(
        id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        mfa_enabled=user.mfa_enabled,
        is_active=user.is_active,
        created_at=user.created_at,
        organization_name=org_name,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    if not settings.ALLOW_REGISTRATION:
        raise HTTPException(status_code=403, detail="Public registration is disabled.")

    email_norm = body.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == email_norm))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    org = Organization(name=body.organization_name.strip(), slug=_slugify(body.organization_name))
    db.add(org)
    await db.flush()

    user = User(
        organization_id=org.id,
        email=email_norm,
        full_name=body.full_name.strip(),
        password_hash=hash_password(body.password),
        role="owner",
        is_active=True,
        last_login_at=datetime.now(UTC),
    )
    db.add(user)
    await db.flush()

    await record_audit(
        db,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
        organization_id=org.id,
        user_id=user.id,
        ip_address=client_ip(request),
        details={"email": email_norm},
    )
    await db.commit()

    access, exp = create_token(str(user.id), str(org.id), user.role, user.token_version, "access")
    refresh, _ = create_token(str(user.id), str(org.id), user.role, user.token_version, "refresh")
    return TokenResponse(access_token=access, refresh_token=refresh, expires_at=exp, user=_serialize_user(user, org.name))


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    email_norm = body.email.strip().lower()
    res = await db.execute(select(User).where(User.email == email_norm, User.deleted_at.is_(None)))
    user = res.scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        await record_audit(
            db, action="auth.login_failed", resource_type="user", resource_id=email_norm,
            status="denied", ip_address=client_ip(request),
        )
        await db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if user.mfa_enabled:
        if not body.mfa_code:
            raise HTTPException(status_code=401, detail="MFA_REQUIRED")
        secret = decrypt_str(user.mfa_secret_encrypted or "")
        if not verify_totp(secret, body.mfa_code.strip()):
            raise HTTPException(status_code=401, detail="Invalid MFA verification code.")

    user.last_login_at = datetime.now(UTC)
    org = await db.get(Organization, user.organization_id)
    await record_audit(
        db, action="auth.login", resource_type="user", resource_id=str(user.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()

    access, exp = create_token(str(user.id), str(user.organization_id), user.role, user.token_version, "access")
    refresh, _ = create_token(str(user.id), str(user.organization_id), user.role, user.token_version, "refresh")
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_at=exp,
        user=_serialize_user(user, org.name if org else ""),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        payload = decode_token(body.refresh_token, expected_type="refresh")
        user_id = uuid.UUID(str(payload["sub"]))
        ver = int(payload["ver"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.") from None

    user = await db.get(User, user_id)
    if user is None or not user.is_active or user.deleted_at is not None or user.token_version != ver:
        raise HTTPException(status_code=401, detail="Session expired or revoked.")
    org = await db.get(Organization, user.organization_id)
    access, exp = create_token(str(user.id), str(user.organization_id), user.role, user.token_version, "access")
    new_refresh, _ = create_token(str(user.id), str(user.organization_id), user.role, user.token_version, "refresh")
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        expires_at=exp,
        user=_serialize_user(user, org.name if org else ""),
    )


@router.post("/logout")
async def logout(request: Request, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user.token_version += 1
    await record_audit(
        db, action="auth.logout", resource_type="user", resource_id=str(user.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"ok": True, "message": "Logged out and active tokens revoked."}


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    org = await db.get(Organization, user.organization_id)
    return _serialize_user(user, org.name if org else "")


@router.post("/mfa/setup")
async def mfa_setup(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    secret = generate_totp_secret()
    user.mfa_secret_encrypted = encrypt_str(secret)
    user.mfa_enabled = False
    await db.commit()
    return {
        "secret": secret,
        "otpauth_uri": build_otpauth_uri(secret, user.email),
        "mfa_enabled": False,
    }


@router.post("/mfa/enable")
async def mfa_enable(
    body: MFACodeRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.mfa_secret_encrypted:
        raise HTTPException(status_code=400, detail="Call /auth/mfa/setup first.")
    secret = decrypt_str(user.mfa_secret_encrypted)
    if not verify_totp(secret, body.code):
        raise HTTPException(status_code=400, detail="Invalid TOTP verification code.")
    user.mfa_enabled = True
    await record_audit(
        db, action="auth.mfa_enabled", resource_type="user", resource_id=str(user.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"ok": True, "mfa_enabled": True}


@router.post("/mfa/disable")
async def mfa_disable(
    body: MFACodeRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.mfa_enabled or not user.mfa_secret_encrypted:
        raise HTTPException(status_code=400, detail="MFA is not enabled.")
    secret = decrypt_str(user.mfa_secret_encrypted)
    if not verify_totp(secret, body.code):
        raise HTTPException(status_code=400, detail="Invalid TOTP verification code.")
    user.mfa_enabled = False
    user.mfa_secret_encrypted = None
    await record_audit(
        db, action="auth.mfa_disabled", resource_type="user", resource_id=str(user.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"ok": True, "mfa_enabled": False}


@router.get("/api-keys")
async def list_api_keys(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(APIKey).where(APIKey.organization_id == user.organization_id, APIKey.user_id == user.id)
    )
    return [
        {
            "id": str(k.id),
            "name": k.name,
            "key_prefix": k.key_prefix,
            "scopes": k.scopes,
            "is_active": k.is_active,
            "last_used_at": k.last_used_at,
            "created_at": k.created_at,
        }
        for k in res.scalars().all()
    ]


@router.post("/api-keys", status_code=201)
async def create_api_key(
    body: APIKeyCreateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    full_key, prefix, key_hash = generate_api_key()
    ak = APIKey(
        organization_id=user.organization_id,
        user_id=user.id,
        name=body.name.strip(),
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=body.scopes,
    )
    db.add(ak)
    await record_audit(
        db, action="auth.api_key_created", resource_type="api_key", resource_id=prefix,
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"id": str(ak.id), "name": ak.name, "key_prefix": prefix, "api_key": full_key}


@router.delete("/api-keys/{key_id}")
async def revoke_api_key(
    key_id: uuid.UUID,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(APIKey).where(APIKey.id == key_id, APIKey.organization_id == user.organization_id)
    )
    ak = res.scalar_one_or_none()
    if ak is None:
        raise HTTPException(status_code=404, detail="API key not found.")
    ak.is_active = False
    await record_audit(
        db, action="auth.api_key_revoked", resource_type="api_key", resource_id=str(ak.id),
        organization_id=user.organization_id, user_id=user.id, ip_address=client_ip(request),
    )
    await db.commit()
    return {"ok": True}
