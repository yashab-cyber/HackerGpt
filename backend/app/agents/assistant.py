"""HackerGPT context-aware AI assistant backed by real assessment data and tool cards."""

import json
import uuid
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.llm import LLMClient, resolve_llm_config
from app.models.assessment import Assessment
from app.models.attack_surface import Asset, Service, Technology
from app.models.collab import ApprovalRequest, Conversation, Message
from app.models.execution import ToolExecution
from app.models.findings import Finding
from app.models.identity import Integration
from app.security.prompt_guard import detect_prompt_injection, wrap_untrusted_content


async def handle_chat(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    message_text: str,
    conversation_id: uuid.UUID | None = None,
    assessment_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    if conversation_id is not None:
        c_res = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.organization_id == organization_id,
            )
        )
        conv = c_res.scalar_one_or_none()
        if conv is None:
            raise ValueError("Conversation not found.")
    else:
        conv = Conversation(
            organization_id=organization_id,
            user_id=user_id,
            assessment_id=assessment_id,
            title=message_text.strip()[:80] or "New Security Consultation",
        )
        db.add(conv)
        await db.flush()

    effective_assessment_id = assessment_id or conv.assessment_id
    if effective_assessment_id and conv.assessment_id is None:
        conv.assessment_id = effective_assessment_id

    user_msg = Message(
        organization_id=organization_id,
        conversation_id=conv.id,
        role="user",
        content=message_text,
    )
    db.add(user_msg)
    await db.flush()

    # Load real assessment context (strictly org-scoped)
    context_lines: list[str] = []
    tool_cards: list[dict[str, Any]] = []
    pending_approvals: list[dict[str, Any]] = []
    assessment: Assessment | None = None

    if effective_assessment_id is not None:
        a_res = await db.execute(
            select(Assessment).where(
                Assessment.id == effective_assessment_id,
                Assessment.organization_id == organization_id,
                Assessment.deleted_at.is_(None),
            )
        )
        assessment = a_res.scalar_one_or_none()
        if assessment is not None:
            assets = list((await db.execute(select(Asset).where(Asset.assessment_id == assessment.id))).scalars().all())
            techs = list((await db.execute(select(Technology).where(Technology.assessment_id == assessment.id))).scalars().all())
            svcs = list((await db.execute(select(Service).where(Service.assessment_id == assessment.id))).scalars().all())
            findings = list(
                (await db.execute(
                    select(Finding)
                    .where(Finding.assessment_id == assessment.id, Finding.deleted_at.is_(None))
                    .limit(30)
                )).scalars().all()
            )
            execs = list(
                (await db.execute(
                    select(ToolExecution)
                    .where(ToolExecution.assessment_id == assessment.id)
                    .order_by(desc(ToolExecution.created_at))
                    .limit(8)
                )).scalars().all()
            )
            apps = list(
                (await db.execute(
                    select(ApprovalRequest).where(
                        ApprovalRequest.assessment_id == assessment.id,
                        ApprovalRequest.status == "pending",
                    )
                )).scalars().all()
            )
            tool_cards = [
                {
                    "execution_id": str(e.id),
                    "tool_id": e.tool_id,
                    "target": e.target,
                    "status": e.status,
                    "duration_ms": e.duration_ms,
                    "error_message": e.error_message,
                }
                for e in execs
            ]
            pending_approvals = [
                {
                    "id": str(ap.id),
                    "title": ap.title,
                    "risk_level": ap.risk_level,
                    "action_type": ap.action_type,
                }
                for ap in apps
            ]
            context_lines = [
                f"Assessment: {assessment.name} | Target: {assessment.primary_target} | Stage: {assessment.stage} | Status: {assessment.status}",
                f"Authorization Confirmed: {assessment.authorization_confirmed}",
                f"Discovered Assets ({len(assets)}): " + ", ".join(a.hostname for a in assets[:10]),
                f"Technologies ({len(techs)}): " + ", ".join(f"{t.name} {t.version}".strip() for t in techs[:15]),
                f"Open Services ({len(svcs)}): " + ", ".join(f"{s.port}/{s.protocol} {s.service_name}" for s in svcs[:15]),
                f"Findings ({len(findings)}): " + "; ".join(f"[{f.severity}] {f.title} ({f.validation_status})" for f in findings[:15]),
            ]

    int_res = await db.execute(select(Integration).where(Integration.organization_id == organization_id))
    llm = LLMClient(resolve_llm_config(list(int_res.scalars().all())))

    injection_hits = detect_prompt_injection(message_text)
    mode = "local_deterministic"
    llm_error = ""

    if llm.configured:
        hist_res = await db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at)
            .limit(20)
        )
        history = [
            {"role": m.role, "content": m.content}
            for m in hist_res.scalars().all()
            if m.role in ("user", "assistant")
        ]
        if context_lines:
            ctx_block = wrap_untrusted_content("assessment_context", "\n".join(context_lines))
            history = [{"role": "user", "content": f"Current authorized assessment context:\n{ctx_block}"}, *history]
        resp = await llm.complete(history)
        if resp.get("ok"):
            mode = f"llm:{resp['provider']}:{resp['model']}"
            reply_text = resp["content"]
        else:
            llm_error = resp.get("error", "LLM call failed.")
            reply_text = _deterministic_reply(message_text, assessment, context_lines, tool_cards, pending_approvals, llm_error)
    else:
        reply_text = _deterministic_reply(message_text, assessment, context_lines, tool_cards, pending_approvals)

    meta = {
        "mode": mode,
        "llm_configured": llm.configured,
        "llm_error": llm_error,
        "tool_cards": tool_cards,
        "pending_approvals": pending_approvals,
        "injection_signals": injection_hits,
    }
    asst_msg = Message(
        organization_id=organization_id,
        conversation_id=conv.id,
        role="assistant",
        content=reply_text,
        metadata_json=json.dumps(meta),
    )
    db.add(asst_msg)
    await db.commit()

    return {
        "conversation_id": str(conv.id),
        "message": {
            "id": str(asst_msg.id),
            "role": "assistant",
            "content": reply_text,
            "metadata": meta,
            "created_at": asst_msg.created_at.isoformat(),
        },
        "user_message_id": str(user_msg.id),
    }


def _deterministic_reply(
    query: str,
    assessment: Assessment | None,
    context_lines: list[str],
    tool_cards: list[dict[str, Any]],
    pending_approvals: list[dict[str, Any]],
    llm_error: str = "",
) -> str:
    prefix = (
        f"*[Local Deterministic Engine — LLM provider error: {llm_error}]*\n\n"
        if llm_error
        else "*[Local Deterministic Engine — No LLM API key configured. Configure OpenAI, Anthropic, or an OpenAI-compatible endpoint under **Integrations** for full natural-language reasoning.]*\n\n"
    )
    q = query.lower()

    if assessment is None:
        return (
            prefix
            + "No assessment is linked to this conversation yet. To run a real authorized security assessment:\n"
            + "1. Create or open an assessment in **Assessments** and confirm target authorization & scope.\n"
            + "2. Run **Scope Validation** and **Passive Reconnaissance** (DNS, HTTP headers, TLS).\n"
            + "3. Generate an **Assessment Plan** and approve any active checks before execution.\n\n"
            + "I have **not** executed any tools from this message."
        )

    if "tech" in q or "stack" in q or "framework" in q:
        tech_line = next((ln for ln in context_lines if ln.startswith("Technologies")), "Technologies (0):")
        return (
            prefix
            + f"From actual tool executions recorded for **{assessment.name}** (`{assessment.primary_target}`):\n\n"
            + f"- {tech_line}\n"
            + (f"- Executed tools shown separately below ({len(tool_cards)} recent)." if tool_cards else "- No reconnaissance tools have run yet. Run Passive Reconnaissance from the assessment workspace.")
        )

    if "finding" in q or "vuln" in q or "risk" in q or "config" in q or "security" in q:
        find_line = next((ln for ln in context_lines if ln.startswith("Findings")), "Findings (0):")
        approval_note = (
            f"\n\n**Pending Approval Required:** {len(pending_approvals)} active testing approval request(s) await your sign-off."
            if pending_approvals
            else ""
        )
        return (
            prefix
            + f"Current security posture recorded for **{assessment.name}** (`{assessment.primary_target}`):\n\n"
            + f"- Stage: `{assessment.stage}` | Status: `{assessment.status}`\n"
            + f"- Authorization confirmed: `{assessment.authorization_confirmed}`\n"
            + f"- {find_line}\n"
            + approval_note
            + "\n\nUse the assessment workspace to run **Plan**, **Approve**, **Validate Findings**, or **Generate Report**. I have not claimed any unexecuted scan."
        )

    summary = "\n".join(f"- {ln}" for ln in context_lines)
    return (
        prefix
        + f"Live status for **{assessment.name}** (`{assessment.primary_target}`):\n\n"
        + summary
        + "\n\n**Recommended next step:** "
        + (
            "Review and decide pending approval request(s) before active testing runs."
            if pending_approvals
            else "Validate scope, run passive reconnaissance, or review findings and generate a report."
        )
    )
