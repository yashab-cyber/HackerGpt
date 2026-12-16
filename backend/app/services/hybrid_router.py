"""Hybrid AI Routing Engine: selects Local vs Cloud, attaches RAG memory, logs telemetry."""

import json
import time
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import Settings
from ..db.models import ChatMessageRecord, ConversationRecord, MemoryRecord, UsageTelemetryRecord
from ..schemas import ChatRequest, ChatResponse, MemoryCreate, RetrievedMemorySnippet
from .llm_providers import (
    ProviderReply,
    build_rag_system_prompt,
    call_anthropic,
    call_gemini,
    call_ollama_local,
    call_openai_compatible,
    extract_proposed_actions,
    run_offline_nova_core,
)
from .memory_service import create_memory, semantic_search_memories

_COMPLEX_INDICATORS = ("analyze", "compare", "architect", "explain", "write code", "strategy", "plan", "debug", "reason")


def decide_route(request: ChatRequest, settings: Settings) -> Tuple[str, str]:
    """Return ('local' | 'cloud', human-readable route reason)."""
    if request.offline_mode or request.routing_mode == "offline":
        return "local", "Offline mode enabled by user"
    if request.routing_mode == "local_only":
        return "local", "Routing policy set to local_only"
    if request.privacy_sensitive:
        return "local", "Privacy-sensitive context kept strictly on local runtime"

    has_cloud_key = bool(
        request.client_api_keys.get("openai")
        or request.client_api_keys.get("anthropic")
        or request.client_api_keys.get("gemini")
        or settings.openai_api_key
        or settings.anthropic_api_key
        or settings.gemini_api_key
    )
    if not has_cloud_key:
        return "local", "No cloud API credentials configured; using local runtime"

    if request.routing_mode == "cloud_preferred":
        return "cloud", "Routing policy prefers authorized cloud intelligence"

    lower = request.message.lower()
    word_count = len(request.message.split())
    if word_count > 18 or any(ind in lower for ind in _COMPLEX_INDICATORS):
        return "cloud", "Complex reasoning task routed to authorized cloud model"

    return "local", "Fast lightweight query handled locally for speed and privacy"


async def process_chat(
    db: AsyncSession,
    request: ChatRequest,
    settings: Settings,
) -> ChatResponse:
    started = time.perf_counter()

    # 1. Load or create conversation
    conv: Optional[ConversationRecord] = None
    if request.conversation_id:
        conv = (
            await db.execute(
                select(ConversationRecord).where(ConversationRecord.id == request.conversation_id)
            )
        ).scalar_one_or_none()
    if conv is None:
        conv = ConversationRecord(
            title=request.message[:60].strip() or "New Conversation",
            routing_mode=request.routing_mode,
        )
        db.add(conv)
        await db.flush()

    # 2. Retrieve short-term conversation history
    hist_rows = (
        await db.execute(
            select(ChatMessageRecord)
            .where(ChatMessageRecord.conversation_id == conv.id)
            .order_by(ChatMessageRecord.created_at.desc())
            .limit(10)
        )
    ).scalars().all()
    history = [
        {"role": m.role, "content": m.content}
        for m in reversed(hist_rows)
        if m.role in ("user", "assistant")
    ]

    # 3. Check relevant memories + Knowledge Graph links (RAG)
    retrieved_snippets: List[RetrievedMemorySnippet] = []
    knowledge_links: List[str] = []
    if request.use_memory_rag:
        search_hits = await semantic_search_memories(db, request.message, limit=5, include_graph_neighbors=True)
        for hit in search_hits:
            retrieved_snippets.append(
                RetrievedMemorySnippet(
                    id=hit.memory.id,
                    title=hit.memory.title,
                    summary=hit.memory.summary,
                    layer=hit.memory.layer,  # type: ignore[arg-type]
                    category=hit.memory.category,
                    score=hit.score,
                )
            )
            knowledge_links.extend(hit.graph_neighbors)
    knowledge_links = list(dict.fromkeys(knowledge_links))[:8]

    # 4. Extract candidate Android automation intents (confirmation-gated)
    proposed_actions = extract_proposed_actions(request.message)

    # 5. Route between local and cloud AI
    target, reason = decide_route(request, settings)
    system_prompt = build_rag_system_prompt(retrieved_snippets, knowledge_links, request.device_context)

    reply: Optional[ProviderReply] = None
    if target == "cloud":
        openai_key = request.client_api_keys.get("openai") or settings.openai_api_key
        anthropic_key = request.client_api_keys.get("anthropic") or settings.anthropic_api_key
        gemini_key = request.client_api_keys.get("gemini") or settings.gemini_api_key
        pref = (request.preferred_cloud_provider or "").lower()
        try:
            if (pref == "anthropic" or (not openai_key and not gemini_key)) and anthropic_key:
                reply = await call_anthropic(
                    anthropic_key,
                    request.preferred_model or settings.anthropic_default_model,
                    system_prompt,
                    history,
                    request.message,
                )
            elif (pref == "gemini" or (not openai_key and gemini_key)) and gemini_key:
                reply = await call_gemini(
                    gemini_key,
                    request.preferred_model or settings.gemini_default_model,
                    system_prompt,
                    request.message,
                )
            elif openai_key:
                reply = await call_openai_compatible(
                    openai_key,
                    settings.openai_base_url,
                    request.preferred_model or settings.openai_default_model,
                    system_prompt,
                    history,
                    request.message,
                )
        except Exception as exc:
            target = "local"
            reason = f"Cloud provider unavailable ({type(exc).__name__}); safely fell back to local runtime"

    if reply is None:
        if not request.offline_mode and request.routing_mode != "offline":
            reply = await call_ollama_local(
                settings.ollama_base_url,
                request.preferred_model or settings.local_default_model,
                system_prompt,
                history,
                request.message,
            )
        if reply is None:
            reply = run_offline_nova_core(
                request.message,
                retrieved_snippets,
                knowledge_links,
                proposed_actions,
                reason,
            )

    latency_ms = max(1, int((time.perf_counter() - started) * 1000))
    total_tokens = reply.prompt_tokens + reply.completion_tokens

    # 6. Persist user + assistant messages & short-term working memory
    user_msg = ChatMessageRecord(
        conversation_id=conv.id,
        role="user",
        content=request.message,
        model_used=reply.model_used,
        route_target=target,
    )
    assistant_msg = ChatMessageRecord(
        conversation_id=conv.id,
        role="assistant",
        content=reply.text,
        model_used=reply.model_used,
        route_target=target,
        memory_ids_json=json.dumps([m.id for m in retrieved_snippets]),
        proposed_actions_json=json.dumps([a.model_dump() for a in proposed_actions]),
        latency_ms=latency_ms,
        tokens_used=total_tokens,
    )
    db.add(user_msg)
    db.add(assistant_msg)
    db.add(
        UsageTelemetryRecord(
            provider=reply.provider_used,
            model_id=reply.model_used,
            route_target=target,
            prompt_tokens=reply.prompt_tokens,
            completion_tokens=reply.completion_tokens,
            latency_ms=latency_ms,
            offline_fallback=reply.offline_fallback,
        )
    )
    await db.commit()

    # Keep short-term working memory updated with salient user notes
    if len(request.message.split()) >= 5 and "remember" in request.message.lower():
        await create_memory(
            db,
            MemoryCreate(
                layer="long_term",
                category="user_note",
                title=request.message[:64],
                content=request.message,
                source_type="conversation",
                importance=0.8,
                tags=["chat", "remembered"],
            ),
        )

    return ChatResponse(
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        reply=reply.text,
        model_used=reply.model_used,
        provider_used=reply.provider_used,
        route_target="cloud" if target == "cloud" else "local",
        route_reason=reason,
        retrieved_memories=retrieved_snippets,
        knowledge_links=knowledge_links,
        proposed_actions=proposed_actions,
        latency_ms=latency_ms,
        tokens_used=total_tokens,
    )
