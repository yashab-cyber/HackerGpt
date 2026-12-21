import json
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.collab import AuditLog


async def record_audit(
    db: AsyncSession,
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    organization_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
    status: str = "success",
    ip_address: str = "",
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        status=status,
        ip_address=ip_address,
        details_json=json.dumps(details or {}, default=str),
    )
    db.add(entry)
    await db.flush()
    return entry
