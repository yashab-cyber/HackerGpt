package com.novadroid.memory

import com.novadroid.core.model.KnowledgeEdge
import com.novadroid.core.model.KnowledgeGraph
import com.novadroid.core.model.KnowledgeNode
import com.novadroid.core.model.MemoryItem
import com.novadroid.database.KnowledgeEdgeEntity
import com.novadroid.database.KnowledgeGraphDao
import com.novadroid.database.KnowledgeNodeEntity
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.combine
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class KnowledgeGraphEngine @Inject constructor(
    private val dao: KnowledgeGraphDao
) {
    private val personPattern = Regex("""\b(?:meet(?:ing)? with|call|email|from|with)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b""")
    private val projectPattern = Regex("""\b(?:project|app|workspace|repo)\s+([A-Z][A-Za-z0-9_-]{2,})\b""")

    val graph: Flow<KnowledgeGraph> = combine(dao.observeNodes(), dao.observeEdges()) { nodes, edges ->
        KnowledgeGraph(
            nodes = nodes.map { KnowledgeNode(it.id, it.label, it.nodeType, it.memoryId) },
            edges = edges.map { KnowledgeEdge(it.id, it.sourceNodeId, it.targetNodeId, it.relation, it.weight) }
        )
    }

    suspend fun indexMemoryEntities(memory: MemoryItem) {
        val entities = extractEntities(memory)
        if (entities.isEmpty()) return

        val nodeEntities = entities.map { (label, type) ->
            val existing = dao.findNode(label, type)
            if (existing != null) {
                existing
            } else {
                val created = KnowledgeNodeEntity(
                    id = UUID.randomUUID().toString(),
                    label = label,
                    nodeType = type,
                    memoryId = memory.id
                )
                dao.upsertNode(created)
                created
            }
        }

        val anchor = nodeEntities.first()
        for (other in nodeEntities.drop(1)) {
            val relation = when (other.nodeType) {
                "person" -> "involves"
                "project" -> "part_of"
                else -> "related_to"
            }
            dao.upsertEdge(
                KnowledgeEdgeEntity(
                    id = "${anchor.id}_${other.id}_$relation",
                    sourceNodeId = anchor.id,
                    targetNodeId = other.id,
                    relation = relation,
                    weight = memory.importance.coerceIn(0.4f, 1.0f)
                )
            )
        }
    }

    suspend fun neighborsForMemory(memoryId: String): List<String> {
        val nodes = dao.getAllNodes()
        val edges = dao.getAllEdges()
        val byId = nodes.associateBy { it.id }
        val memNodes = nodes.filter { it.memoryId == memoryId }
        val links = mutableListOf<String>()
        for (n in memNodes) {
            for (e in edges) {
                if (e.sourceNodeId == n.id) {
                    byId[e.targetNodeId]?.let { target ->
                        links += "${n.label} [${e.relation}] -> ${target.label}"
                    }
                } else if (e.targetNodeId == n.id) {
                    byId[e.sourceNodeId]?.let { src ->
                        links += "${src.label} [${e.relation}] -> ${n.label}"
                    }
                }
            }
        }
        return links.distinct().take(6)
    }

    private fun extractEntities(memory: MemoryItem): List<Pair<String, String>> {
        val list = mutableListOf<Pair<String, String>>()
        val seen = mutableSetOf<String>()
        fun add(label: String, type: String) {
            val clean = label.trim(' ', '.', ',', ':', ';', '!', '?', '"', '\'')
            val key = "${clean.lowercase()}|$type"
            if (clean.length >= 2 && seen.add(key)) {
                list += clean.take(64) to type
            }
        }

        val primaryType = if (memory.category.equals("project", ignoreCase = true)) "project" else "topic"
        add(memory.title, primaryType)
        memory.tags.forEach { add(it, "topic") }

        val full = "${memory.title}. ${memory.content}"
        personPattern.findAll(full).forEach { m -> add(m.groupValues[1], "person") }
        projectPattern.findAll(full).forEach { m -> add(m.groupValues[1], "project") }
        return list.take(10)
    }
}
