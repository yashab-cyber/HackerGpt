import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Project(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "projects"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    environment: Mapped[str] = mapped_column(String(40), default="staging", nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    assessments: Mapped[list["Assessment"]] = relationship(back_populates="project")


class Assessment(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "assessments"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    objective: Mapped[str] = mapped_column(Text, default="", nullable=False)
    primary_target: Mapped[str] = mapped_column(String(512), nullable=False)

    stage: Mapped[str] = mapped_column(String(64), default="initialized", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), default="draft", nullable=False, index=True)
    # draft | running | awaiting_approval | paused | completed | cancelled | failed | interrupted
    intensity: Mapped[str] = mapped_column(String(40), default="passive", nullable=False)  # passive|balanced|thorough
    schedule_cron: Mapped[str | None] = mapped_column(String(120), nullable=True)

    authorization_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    authorization_statement: Mapped[str] = mapped_column(Text, default="", nullable=False)
    authorized_by: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    authorized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    plan_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    analysis_summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="assessments")
    scope: Mapped["AssessmentScope | None"] = relationship(back_populates="assessment", uselist=False)


class AssessmentScope(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "assessment_scopes"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assessments.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    exclusions_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    allowed_ports_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    max_requests_per_min: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    allow_active_scanning: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_subdomains: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    allow_local_targets: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    validated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    validation_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    assessment: Mapped["Assessment"] = relationship(back_populates="scope")
    targets: Mapped[list["AuthorizedTarget"]] = relationship(
        back_populates="scope", cascade="all, delete-orphan"
    )


class AuthorizedTarget(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "authorized_targets"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scope_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assessment_scopes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)  # domain|wildcard_domain|url|ip|cidr
    value: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_detail: Mapped[str] = mapped_column(Text, default="", nullable=False)

    scope: Mapped["AssessmentScope"] = relationship(back_populates="targets")
