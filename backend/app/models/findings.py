import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Vulnerability(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Reference vulnerability intelligence catalog entry (CVE / CWE / KEV)."""

    __tablename__ = "vulnerabilities"

    cve_id: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True, index=True)
    cwe_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    cvss_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    cvss_vector: Mapped[str | None] = mapped_column(String(120), nullable=True)
    severity: Mapped[str] = mapped_column(String(32), default="informational", nullable=False)
    in_cisa_kev: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    references_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    source: Mapped[str] = mapped_column(String(64), default="nvd", nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Finding(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "findings"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="SET NULL"), nullable=True
    )
    vulnerability_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vulnerabilities.id", ondelete="SET NULL"), nullable=True
    )
    fingerprint: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), default="informational", nullable=False, index=True)
    # critical|high|medium|low|informational
    cvss_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cvss_vector: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    confidence: Mapped[str] = mapped_column(String(32), default="tentative", nullable=False)
    # confirmed|firm|tentative|low
    validation_status: Mapped[str] = mapped_column(String(40), default="unverified", nullable=False, index=True)
    # unverified|confirmed|potential|manual_review_required|false_positive
    remediation_status: Mapped[str] = mapped_column(String(40), default="open", nullable=False, index=True)
    # open|acknowledged|fixed|retest_required|accepted_risk

    affected_asset: Mapped[str] = mapped_column(String(512), nullable=False)
    affected_endpoint: Mapped[str] = mapped_column(String(1024), default="", nullable=False)
    cwe_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    cve_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    in_cisa_kev: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_tool: Mapped[str] = mapped_column(String(80), default="manual", nullable=False)

    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    impact: Mapped[str] = mapped_column(Text, default="", nullable=False)
    safe_reproduction: Mapped[str] = mapped_column(Text, default="", nullable=False)
    remediation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    references_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    evidence_items: Mapped[list["Evidence"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    remediation_tasks: Mapped[list["RemediationTask"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )


class Evidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "evidence"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finding_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("findings.id", ondelete="CASCADE"), nullable=True, index=True
    )
    tool_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tool_executions.id", ondelete="SET NULL"), nullable=True
    )
    evidence_type: Mapped[str] = mapped_column(String(64), default="http_header", nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    artifact_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)

    finding: Mapped["Finding | None"] = relationship(back_populates="evidence_items")


class RemediationTask(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "remediation_tasks"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    finding_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="open", nullable=False)
    # open|acknowledged|fixed|retest_required|accepted_risk
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    finding: Mapped["Finding"] = relationship(back_populates="remediation_tasks")
