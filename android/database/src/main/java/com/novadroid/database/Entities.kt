package com.novadroid.database

import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.Index
import androidx.room.PrimaryKey

@Entity(tableName = "memories")
data class MemoryEntity(
    @PrimaryKey val id: String,
    val layer: String,
    val category: String,
    val title: String,
    val content: String,
    val summary: String,
    val sourceType: String,
    val importance: Float,
    val pinned: Boolean,
    val encrypted: Boolean,
    val consentVerified: Boolean,
    val tagsJson: String,
    val embeddingJson: String,
    val createdAt: Long,
    val updatedAt: Long,
    val expiresAt: Long?
)

@Entity(
    tableName = "knowledge_nodes",
    indices = [Index(value = ["label", "nodeType"], unique = true)]
)
data class KnowledgeNodeEntity(
    @PrimaryKey val id: String,
    val label: String,
    val nodeType: String,
    val memoryId: String?
)

@Entity(
    tableName = "knowledge_edges",
    foreignKeys = [
        ForeignKey(
            entity = KnowledgeNodeEntity::class,
            parentColumns = ["id"],
            childColumns = ["sourceNodeId"],
            onDelete = ForeignKey.CASCADE
        ),
        ForeignKey(
            entity = KnowledgeNodeEntity::class,
            parentColumns = ["id"],
            childColumns = ["targetNodeId"],
            onDelete = ForeignKey.CASCADE
        )
    ],
    indices = [Index("sourceNodeId"), Index("targetNodeId")]
)
data class KnowledgeEdgeEntity(
    @PrimaryKey val id: String,
    val sourceNodeId: String,
    val targetNodeId: String,
    val relation: String,
    val weight: Float
)

@Entity(tableName = "chat_messages", indices = [Index("conversationId")])
data class ChatMessageEntity(
    @PrimaryKey val id: String,
    val conversationId: String,
    val role: String,
    val content: String,
    val modelUsed: String,
    val routeTarget: String,
    val routeReason: String,
    val memoryCitationsJson: String,
    val knowledgeLinksJson: String,
    val proposedActionsJson: String,
    val latencyMs: Long,
    val tokensUsed: Int,
    val timestamp: Long
)

@Entity(tableName = "screen_snapshots")
data class ScreenSnapshotEntity(
    @PrimaryKey val id: String,
    val appPackage: String,
    val appLabel: String,
    val screenType: String,
    val extractedText: String,
    val uiElementsJson: String,
    val summary: String,
    val importantItemsJson: String,
    val suggestedActionsJson: String,
    val savedMemoryId: String?,
    val consentVerified: Boolean,
    val capturedAt: Long
)

@Entity(tableName = "projects")
data class ProjectEntity(
    @PrimaryKey val id: String,
    val name: String,
    val description: String,
    val status: String,
    val priority: String,
    val createdAt: Long
)

@Entity(
    tableName = "project_tasks",
    foreignKeys = [
        ForeignKey(
            entity = ProjectEntity::class,
            parentColumns = ["id"],
            childColumns = ["projectId"],
            onDelete = ForeignKey.CASCADE
        )
    ],
    indices = [Index("projectId")]
)
data class ProjectTaskEntity(
    @PrimaryKey val id: String,
    val projectId: String,
    val title: String,
    val notes: String,
    val completed: Boolean,
    val priority: String,
    val dueAt: Long?,
    val reminderEnabled: Boolean,
    val createdAt: Long
)

@Entity(tableName = "audit_logs")
data class AuditLogEntity(
    @PrimaryKey val id: String,
    val category: String,
    val actionType: String,
    val target: String,
    val riskLevel: String,
    val confirmedByUser: Boolean,
    val status: String,
    val details: String,
    val timestamp: Long
)

@Entity(tableName = "usage_metrics")
data class UsageMetricEntity(
    @PrimaryKey val id: String,
    val provider: String,
    val modelId: String,
    val routeTarget: String,
    val promptTokens: Int,
    val completionTokens: Int,
    val latencyMs: Long,
    val offlineFallback: Boolean,
    val timestamp: Long
)

@Entity(tableName = "local_models")
data class LocalModelEntity(
    @PrimaryKey val id: String,
    val displayName: String,
    val provider: String,
    val isLocal: Boolean,
    val parameterSize: String,
    val quantization: String,
    val sizeMb: Int,
    val capabilitiesJson: String,
    val downloadUrl: String,
    val expectedSha256: String,
    val localFilePath: String,
    val isDownloaded: Boolean,
    val isActive: Boolean
)
