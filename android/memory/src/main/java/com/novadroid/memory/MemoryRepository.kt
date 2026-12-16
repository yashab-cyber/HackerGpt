package com.novadroid.memory

import com.novadroid.core.model.MemoryItem
import com.novadroid.core.model.MemoryLayer
import com.novadroid.core.model.MemorySearchHit
import com.novadroid.database.MemoryDao
import com.novadroid.database.MemoryEntity
import com.novadroid.security.CryptoManager
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class MemoryRepository @Inject constructor(
    private val memoryDao: MemoryDao,
    private val embeddingEngine: EmbeddingEngine,
    private val knowledgeGraph: KnowledgeGraphEngine,
    private val cryptoManager: CryptoManager,
    private val json: Json
) {
    val memories: Flow<List<MemoryItem>> = memoryDao.observeAll().map { list ->
        list.map { it.toDomain() }
    }

    suspend fun createMemory(
        title: String,
        content: String,
        layer: MemoryLayer = MemoryLayer.LONG_TERM,
        category: String = "fact",
        sourceType: String = "manual",
        importance: Float = 0.7f,
        pinned: Boolean = false,
        encryptSensitiveContent: Boolean = false,
        tags: List<String> = emptyList()
    ): MemoryItem {
        val now = System.currentTimeMillis()
        val cleanTitle = title.trim().ifEmpty { "Saved Note" }
        val cleanContent = content.trim()
        val summary = cleanContent.lineSequence().firstOrNull()?.take(180) ?: cleanContent.take(180)
        val embedding = embeddingEngine.embed("$cleanTitle\n$cleanContent\n${tags.joinToString(" ")}")
        val storedContent = if (encryptSensitiveContent) cryptoManager.encryptToBase64(cleanContent) else cleanContent
        val expiresAt = if (layer == MemoryLayer.SHORT_TERM) now + 24L * 60L * 60L * 1000L else null

        val entity = MemoryEntity(
            id = UUID.randomUUID().toString(),
            layer = layer.name,
            category = category,
            title = cleanTitle,
            content = storedContent,
            summary = summary,
            sourceType = sourceType,
            importance = importance.coerceIn(0f, 1f),
            pinned = pinned,
            encrypted = encryptSensitiveContent,
            consentVerified = true,
            tagsJson = json.encodeToString(tags),
            embeddingJson = json.encodeToString(embedding),
            createdAt = now,
            updatedAt = now,
            expiresAt = expiresAt
        )
        memoryDao.upsert(entity)
        val domain = entity.toDomain().copy(content = cleanContent)
        knowledgeGraph.indexMemoryEntities(domain)
        return domain
    }

    suspend fun updateMemory(
        id: String,
        title: String,
        content: String,
        layer: MemoryLayer,
        category: String,
        importance: Float,
        pinned: Boolean,
        tags: List<String>
    ): MemoryItem? {
        val existing = memoryDao.getById(id) ?: return null
        val now = System.currentTimeMillis()
        val cleanContent = content.trim()
        val storedContent = if (existing.encrypted) cryptoManager.encryptToBase64(cleanContent) else cleanContent
        val embedding = embeddingEngine.embed("$title\n$cleanContent\n${tags.joinToString(" ")}")
        val updated = existing.copy(
            title = title.trim(),
            content = storedContent,
            summary = cleanContent.lineSequence().firstOrNull()?.take(180) ?: cleanContent.take(180),
            layer = layer.name,
            category = category,
            importance = importance.coerceIn(0f, 1f),
            pinned = pinned,
            tagsJson = json.encodeToString(tags),
            embeddingJson = json.encodeToString(embedding),
            updatedAt = now,
            expiresAt = if (layer == MemoryLayer.SHORT_TERM) now + 24L * 60L * 60L * 1000L else null
        )
        memoryDao.upsert(updated)
        val domain = updated.toDomain()
        knowledgeGraph.indexMemoryEntities(domain)
        return domain
    }

    suspend fun togglePin(id: String) {
        val existing = memoryDao.getById(id) ?: return
        memoryDao.upsert(existing.copy(pinned = !existing.pinned, updatedAt = System.currentTimeMillis()))
    }

    suspend fun deleteMemory(id: String) {
        memoryDao.deleteById(id)
    }

    suspend fun pruneExpiredShortTerm() {
        memoryDao.pruneExpiredShortTerm(System.currentTimeMillis())
    }

    suspend fun search(
        query: String,
        layerFilter: MemoryLayer? = null,
        limit: Int = 6
    ): List<MemorySearchHit> {
        pruneExpiredShortTerm()
        val all = memoryDao.getAll()
            .filter { layerFilter == null || it.layer == layerFilter.name }
        if (all.isEmpty() || query.isBlank()) return emptyList()

        val qEmbedding = embeddingEngine.embed(query)
        val qTokens = embeddingEngine.tokenize(query)

        val scored = all.mapNotNull { entity ->
            val domain = entity.toDomain()
            val vecSim = embeddingEngine.cosineSimilarity(qEmbedding, domain.embedding)
            val lexSim = embeddingEngine.lexicalOverlap(
                qTokens,
                "${domain.title} ${domain.content} ${domain.tags.joinToString(" ")}"
            )
            val layerBoost = if (domain.layer == MemoryLayer.LONG_TERM) 0.05f else 0.02f
            val pinBoost = if (domain.pinned) 0.08f else 0f
            val score = (0.55f * vecSim + 0.35f * lexSim + 0.10f * domain.importance + layerBoost + pinBoost)
                .coerceIn(0f, 1f)
            if (vecSim > 0.08f || lexSim > 0f || domain.pinned) {
                score to domain
            } else {
                null
            }
        }.sortedByDescending { it.first }.take(limit)

        return scored.map { (score, item) ->
            MemorySearchHit(
                memory = item,
                score = score,
                graphLinks = knowledgeGraph.neighborsForMemory(item.id)
            )
        }
    }

    suspend fun exportAsMarkdown(): String {
        val items = memoryDao.getAll().map { it.toDomain() }
        return buildString {
            appendLine("# NovaDroid Personal Memory Export")
            appendLine()
            items.forEach { item ->
                appendLine("## ${item.title} (${item.layer.name} / ${item.category})")
                appendLine("- Importance: ${"%.2f".format(item.importance)} | Pinned: ${item.pinned}")
                if (item.tags.isNotEmpty()) appendLine("- Tags: ${item.tags.joinToString(", ")}")
                appendLine()
                appendLine(item.content)
                appendLine()
            }
        }
    }

    suspend fun exportAsJson(): String {
        val items = memoryDao.getAll().map { it.toDomain().copy(embedding = emptyList()) }
        return json.encodeToString(items)
    }

    private fun MemoryEntity.toDomain(): MemoryItem {
        val decryptedContent = if (encrypted) {
            runCatching { cryptoManager.decryptFromBase64(content) }.getOrDefault("[Encrypted payload]")
        } else {
            content
        }
        return MemoryItem(
            id = id,
            layer = runCatching { MemoryLayer.valueOf(layer) }.getOrDefault(MemoryLayer.LONG_TERM),
            category = category,
            title = title,
            content = decryptedContent,
            summary = summary,
            sourceType = sourceType,
            importance = importance,
            pinned = pinned,
            encrypted = encrypted,
            consentVerified = consentVerified,
            tags = runCatching { json.decodeFromString<List<String>>(tagsJson) }.getOrDefault(emptyList()),
            embedding = runCatching { json.decodeFromString<List<Float>>(embeddingJson) }.getOrDefault(emptyList()),
            createdAt = createdAt,
            updatedAt = updatedAt,
            expiresAt = expiresAt
        )
    }
}
