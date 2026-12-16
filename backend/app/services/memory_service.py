"""Multi-layer memory service (short-term, long-term, knowledge graph, RAG retrieval)."""

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import (
    AutomationAuditRecord,
    ChatMessageRecord,
    ConversationRecord,
    KnowledgeEdgeRecord,
    KnowledgeNodeRecord,
    MemoryRecord,
    ProjectRecord,
    ProjectTaskRecord,
    ScreenAnalysisRecord,
    UsageTelemetryRecord,
)
from ..schemas import (
    KnowledgeEdgeOut,
    KnowledgeGraphOut,
    KnowledgeNodeOut,
    MemoryCreate,
    MemoryOut,
    MemorySearchResult,
    MemoryUpdate,
)
from .embeddings import cosine_similarity, embed_text, lexical_overlap_score, tokenize

_ENTITY_PATTERNS = [
    ("person", re.compile(r"\b(?:meet(?:ing)? with|call|email|from|with)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b")),
    ("project", re.compile(r"\b(?:project|repo|app)\s+([A-Z][A-Za-z0-9_-]{2,})\b")),
    ("url", re.compile(r"https?://[^\s]+")),
]


def _memory_to_out(rec: MemoryRecord) -> MemoryOut:
    return MemoryOut(
        id=rec.id,
        layer=rec.layer,
        category=rec.category,
        title=rec.title,
        content=rec.content,
        summary=rec.summary or rec.content[:180],
        source_type=rec.source_type,
        importance=rec.importance,
        pinned=rec.pinned,
        encrypted_at_rest=rec.encrypted_at_rest,
        consent_verified=rec.consent_verified,
        tags=json.loads(rec.tags_json or "[]"),
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


def _extract_entities(title: str, content: str, tags: List[str], category: str) -> List[Tuple[str, str]]:
    entities: List[Tuple[str, str]] = []
    seen = set()

    def add_entity(label: str, ntype: str) -> None:
        cleaned = label.strip(".,:;!?\"' ")
        key = (cleaned.lower(), ntype)
        if len(cleaned) >= 2 and key not in seen:
            seen.add(key)
            entities.append((cleaned[:80], ntype))

    add_entity(title, "project" if category == "project" else "topic")
    for tag in tags:
        add_entity(tag, "topic")

    combined = f"{title}. {content}"
    for ntype, pattern in _ENTITY_PATTERNS:
        for match in pattern.findall(combined):
            add_entity(match, ntype)

    return entities[:10]


async def _upsert_knowledge_links(
    db: AsyncSession,
    memory: MemoryRecord,
    tags: List[str],
) -> None:
    entities = _extract_entities(memory.title, memory.content, tags, memory.category)
    if not entities:
        return

    nodes: List[KnowledgeNodeRecord] = []
    for label, ntype in entities:
        stmt = select(KnowledgeNodeRecord).where(
            func.lower(KnowledgeNodeRecord.label) == label.lower(),
            KnowledgeNodeRecord.node_type == ntype,
        )
        node = (await db.execute(stmt)).scalar_one_or_none()
        if node is None:
            node = KnowledgeNodeRecord(
                label=label,
                node_type=ntype,
                memory_id=memory.id,
                properties_json=json.dumps({"category": memory.category}),
            )
            db.add(node)
            await db.flush()
        nodes.append(node)

    anchor = nodes[0]
    for other in nodes[1:]:
        existing_edge = (
            await db.execute(
                select(KnowledgeEdgeRecord).where(
                    KnowledgeEdgeRecord.source_node_id == anchor.id,
                    KnowledgeEdgeRecord.target_node_id == other.id,
                )
            )
        ).scalar_one_or_none()
        if existing_edge is None:
            relation = "involves" if other.node_type == "person" else "related_to"
            db.add(
                KnowledgeEdgeRecord(
                    source_node_id=anchor.id,
                    target_node_id=other.id,
                    relation=relation,
                    weight=round(max(0.4, memory.importance), 2),
                )
            )
        else:
            existing_edge.weight = round(min(5.0, existing_edge.weight + 0.25), 2)


async def create_memory(db: AsyncSession, payload: MemoryCreate) -> MemoryOut:
    summary = payload.summary.strip() or payload.content.strip().splitlines()[0][:200]
    embedding = embed_text(f"{payload.title}\n{payload.content}\n{' '.join(payload.tags)}")
    expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=24)
        if payload.layer == "short_term"
        else None
    )
    record = MemoryRecord(
        layer=payload.layer,
        category=payload.category,
        title=payload.title.strip(),
        content=payload.content.strip(),
        summary=summary,
        source_type=payload.source_type,
        importance=payload.importance,
        pinned=payload.pinned,
        encrypted_at_rest=payload.encrypted_at_rest,
        consent_verified=payload.consent_verified,
        embedding_json=json.dumps(embedding),
        tags_json=json.dumps(payload.tags),
        expires_at=expires_at,
    )
    db.add(record)
    await db.flush()
    await _upsert_knowledge_links(db, record, payload.tags)
    await db.commit()
    await db.refresh(record)
    return _memory_to_out(record)


async def list_memories(
    db: AsyncSession,
    layer: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 100,
) -> List[MemoryOut]:
    stmt = select(MemoryRecord).order_by(MemoryRecord.pinned.desc(), MemoryRecord.updated_at.desc())
    if layer:
        stmt = stmt.where(MemoryRecord.layer == layer)
    if category:
        stmt = stmt.where(MemoryRecord.category == category)
    stmt = stmt.limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [_memory_to_out(r) for r in rows]


async def update_memory(
    db: AsyncSession,
    memory_id: str,
    payload: MemoryUpdate,
) -> Optional[MemoryOut]:
    record = (
        await db.execute(select(MemoryRecord).where(MemoryRecord.id == memory_id))
    ).scalar_one_or_none()
    if record is None:
        return None

    if payload.layer is not None:
        record.layer = payload.layer
        record.expires_at = (
            datetime.now(timezone.utc) + timedelta(hours=24)
            if payload.layer == "short_term"
            else None
        )
    if payload.category is not None:
        record.category = payload.category
    if payload.title is not None:
        record.title = payload.title.strip()
    if payload.content is not None:
        record.content = payload.content.strip()
    if payload.summary is not None:
        record.summary = payload.summary.strip()
    if payload.importance is not None:
        record.importance = payload.importance
    if payload.pinned is not None:
        record.pinned = payload.pinned
    if payload.tags is not None:
        record.tags_json = json.dumps(payload.tags)

    tags = json.loads(record.tags_json or "[]")
    record.embedding_json = json.dumps(
        embed_text(f"{record.title}\n{record.content}\n{' '.join(tags)}")
    )
    await _upsert_knowledge_links(db, record, tags)
    await db.commit()
    await db.refresh(record)
    return _memory_to_out(record)


async def delete_memory(db: AsyncSession, memory_id: str) -> bool:
    record = (
        await db.execute(select(MemoryRecord).where(MemoryRecord.id == memory_id))
    ).scalar_one_or_none()
    if record is None:
        return False
    await db.delete(record)
    await db.commit()
    return True


async def semantic_search_memories(
    db: AsyncSession,
    query: str,
    layer: Optional[str] = None,
    limit: int = 8,
    include_graph_neighbors: bool = True,
) -> List[MemorySearchResult]:
    stmt = select(MemoryRecord)
    if layer:
        stmt = stmt.where(MemoryRecord.layer == layer)
    records = (await db.execute(stmt)).scalars().all()
    if not records:
        return []

    q_vec = embed_text(query)
    q_tokens = tokenize(query)

    scored: List[Tuple[float, MemoryRecord]] = []
    for rec in records:
        rec_vec = json.loads(rec.embedding_json or "[]")
        vec_sim = cosine_similarity(q_vec, rec_vec)
        tags = json.loads(rec.tags_json or "[]")
        lex_sim = lexical_overlap_score(q_tokens, f"{rec.title} {rec.content} {' '.join(tags)}")
        layer_boost = 0.05 if rec.layer == "long_term" else 0.02
        pin_boost = 0.08 if rec.pinned else 0.0
        combined = 0.55 * vec_sim + 0.35 * lex_sim + 0.10 * rec.importance + layer_boost + pin_boost
        if vec_sim > 0.08 or lex_sim > 0.0 or rec.pinned:
            scored.append((round(min(1.0, combined), 4), rec))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    top_hits = scored[:limit]

    neighbor_map: Dict[str, List[str]] = {}
    if include_graph_neighbors and top_hits:
        nodes = (await db.execute(select(KnowledgeNodeRecord))).scalars().all()
        edges = (await db.execute(select(KnowledgeEdgeRecord))).scalars().all()
        node_by_id = {n.id: n for n in nodes}
        nodes_by_mem: Dict[str, List[KnowledgeNodeRecord]] = {}
        for n in nodes:
            if n.memory_id:
                nodes_by_mem.setdefault(n.memory_id, []).append(n)

        for _, rec in top_hits:
            linked_labels: List[str] = []
            for n in nodes_by_mem.get(rec.id, []):
                for e in edges:
                    if e.source_node_id == n.id and e.target_node_id in node_by_id:
                        linked_labels.append(
                            f"{n.label} -[{e.relation}]-> {node_by_id[e.target_node_id].label}"
                        )
                    elif e.target_node_id == n.id and e.source_node_id in node_by_id:
                        linked_labels.append(
                            f"{node_by_id[e.source_node_id].label} -[{e.relation}]-> {n.label}"
                        )
            neighbor_map[rec.id] = list(dict.fromkeys(linked_labels))[:6]

    return [
        MemorySearchResult(
            memory=_memory_to_out(rec),
            score=score,
            graph_neighbors=neighbor_map.get(rec.id, []),
        )
        for score, rec in top_hits
    ]


async def get_knowledge_graph(db: AsyncSession, limit: int = 120) -> KnowledgeGraphOut:
    nodes = (
        await db.execute(select(KnowledgeNodeRecord).order_by(KnowledgeNodeRecord.created_at.desc()).limit(limit))
    ).scalars().all()
    node_ids = {n.id for n in nodes}
    edges = (await db.execute(select(KnowledgeEdgeRecord))).scalars().all()
    filtered_edges = [
        e for e in edges if e.source_node_id in node_ids and e.target_node_id in node_ids
    ]
    return KnowledgeGraphOut(
        nodes=[
            KnowledgeNodeOut(
                id=n.id,
                label=n.label,
                node_type=n.node_type,
                memory_id=n.memory_id,
            )
            for n in nodes
        ],
        edges=[
            KnowledgeEdgeOut(
                id=e.id,
                source_node_id=e.source_node_id,
                target_node_id=e.target_node_id,
                relation=e.relation,
                weight=e.weight,
            )
            for e in filtered_edges
        ],
    )


async def export_memories_markdown(db: AsyncSession) -> str:
    memories = await list_memories(db, limit=1000)
    lines = ["# NovaDroid Personal Memory Export", ""]
    for mem in memories:
        lines.append(f"## {mem.title} ({mem.layer} / {mem.category})")
        lines.append(f"- **Importance**: {mem.importance:.2f} | **Pinned**: {mem.pinned}")
        if mem.tags:
            lines.append(f"- **Tags**: {', '.join(mem.tags)}")
        lines.append("")
        lines.append(mem.content)
        lines.append("")
    return "\n".join(lines)


async def delete_all_local_data(db: AsyncSession) -> Dict[str, int]:
    """Privacy wipe: delete all user memories, chats, graph, screen analyses, projects, and logs."""
    counts = {}
    for name, model in [
        ("chat_messages", ChatMessageRecord),
        ("conversations", ConversationRecord),
        ("knowledge_edges", KnowledgeEdgeRecord),
        ("knowledge_nodes", KnowledgeNodeRecord),
        ("screen_analyses", ScreenAnalysisRecord),
        ("memories", MemoryRecord),
        ("project_tasks", ProjectTaskRecord),
        ("projects", ProjectRecord),
        ("automation_audit_logs", AutomationAuditRecord),
        ("usage_telemetry", UsageTelemetryRecord),
    ]:
        res = await db.execute(delete(model))
        counts[name] = res.rowcount or 0
    await db.commit()
    return counts
