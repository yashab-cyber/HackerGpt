package com.novadroid.core.model

import kotlinx.serialization.Serializable

@Serializable
enum class RoutingMode {
    AUTO,
    LOCAL_ONLY,
    CLOUD_PREFERRED,
    OFFLINE
}

@Serializable
enum class RouteTarget {
    LOCAL,
    CLOUD
}

@Serializable
enum class CloudProviderKind {
    OPENAI,
    ANTHROPIC,
    GEMINI,
    BACKEND_PROXY
}

@Serializable
enum class MemoryLayer {
    SHORT_TERM,
    LONG_TERM
}

@Serializable
enum class ActionRiskLevel {
    LOW,
    MEDIUM,
    HIGH,
    SENSITIVE
}

@Serializable
enum class ActionType {
    OPEN_APP,
    OPEN_SETTINGS,
    CREATE_REMINDER,
    MANAGE_NOTIFICATIONS,
    LAUNCH_WEBSITE,
    COPY_TEXT,
    SHARE_INFO,
    DRAFT_MESSAGE,
    MULTI_STEP_WORKFLOW
}

@Serializable
enum class PriorityLevel {
    LOW,
    MEDIUM,
    HIGH,
    CRITICAL
}

@Serializable
enum class AppThemeMode {
    SYSTEM,
    DARK,
    LIGHT
}

@Serializable
data class ProposedAction(
    val id: String,
    val actionType: ActionType,
    val label: String,
    val target: String = "",
    val params: Map<String, String> = emptyMap(),
    val riskLevel: ActionRiskLevel = ActionRiskLevel.LOW,
    val requiresConfirmation: Boolean = true
)

@Serializable
data class MemoryItem(
    val id: String,
    val layer: MemoryLayer,
    val category: String,
    val title: String,
    val content: String,
    val summary: String = "",
    val sourceType: String = "manual",
    val importance: Float = 0.6f,
    val pinned: Boolean = false,
    val encrypted: Boolean = false,
    val consentVerified: Boolean = true,
    val tags: List<String> = emptyList(),
    val embedding: List<Float> = emptyList(),
    val createdAt: Long = System.currentTimeMillis(),
    val updatedAt: Long = System.currentTimeMillis(),
    val expiresAt: Long? = null
)

@Serializable
data class KnowledgeNode(
    val id: String,
    val label: String,
    val nodeType: String,
    val memoryId: String? = null
)

@Serializable
data class KnowledgeEdge(
    val id: String,
    val sourceNodeId: String,
    val targetNodeId: String,
    val relation: String,
    val weight: Float = 1.0f
)

@Serializable
data class KnowledgeGraph(
    val nodes: List<KnowledgeNode> = emptyList(),
    val edges: List<KnowledgeEdge> = emptyList()
)

@Serializable
data class MemorySearchHit(
    val memory: MemoryItem,
    val score: Float,
    val graphLinks: List<String> = emptyList()
)

@Serializable
enum class ChatMessageRole {
    USER,
    ASSISTANT,
    SYSTEM
}

@Serializable
data class ChatMessage(
    val id: String,
    val conversationId: String,
    val role: ChatMessageRole,
    val content: String,
    val modelUsed: String = "nova-core-offline",
    val routeTarget: RouteTarget = RouteTarget.LOCAL,
    val routeReason: String = "",
    val memoryCitations: List<String> = emptyList(),
    val knowledgeLinks: List<String> = emptyList(),
    val proposedActions: List<ProposedAction> = emptyList(),
    val latencyMs: Long = 0L,
    val tokensUsed: Int = 0,
    val timestamp: Long = System.currentTimeMillis()
)

@Serializable
data class UiElementNode(
    val className: String = "",
    val text: String = "",
    val contentDescription: String = "",
    val clickable: Boolean = false,
    val bounds: String = ""
)

@Serializable
data class ScreenCaptureResult(
    val id: String,
    val appPackage: String,
    val appLabel: String,
    val screenType: String,
    val extractedText: String,
    val uiElements: List<UiElementNode> = emptyList(),
    val summary: String,
    val importantItems: List<String> = emptyList(),
    val suggestedActions: List<ProposedAction> = emptyList(),
    val savedMemoryId: String? = null,
    val consentVerified: Boolean = true,
    val capturedAt: Long = System.currentTimeMillis()
)

@Serializable
data class AiModelSpec(
    val id: String,
    val displayName: String,
    val provider: String,
    val isLocal: Boolean,
    val parameterSize: String,
    val quantization: String,
    val sizeMb: Int,
    val capabilities: List<String> = emptyList(),
    val downloadUrl: String = "",
    val expectedSha256: String = "",
    val localFilePath: String = "",
    val isDownloaded: Boolean = false,
    val isActive: Boolean = false
)

@Serializable
data class ProjectItem(
    val id: String,
    val name: String,
    val description: String = "",
    val status: String = "active",
    val priority: PriorityLevel = PriorityLevel.MEDIUM,
    val createdAt: Long = System.currentTimeMillis()
)

@Serializable
data class ProjectTaskItem(
    val id: String,
    val projectId: String,
    val title: String,
    val notes: String = "",
    val completed: Boolean = false,
    val priority: PriorityLevel = PriorityLevel.MEDIUM,
    val dueAt: Long? = null,
    val reminderEnabled: Boolean = false,
    val createdAt: Long = System.currentTimeMillis()
)

@Serializable
data class AuditLogEntry(
    val id: String,
    val category: String,
    val actionType: String,
    val target: String,
    val riskLevel: ActionRiskLevel = ActionRiskLevel.LOW,
    val confirmedByUser: Boolean = false,
    val status: String,
    val details: String,
    val timestamp: Long = System.currentTimeMillis()
)

@Serializable
data class UsageMetricEntry(
    val id: String,
    val provider: String,
    val modelId: String,
    val routeTarget: RouteTarget,
    val promptTokens: Int,
    val completionTokens: Int,
    val latencyMs: Long,
    val offlineFallback: Boolean = false,
    val timestamp: Long = System.currentTimeMillis()
)

@Serializable
data class VoiceConfig(
    val speechRate: Float = 1.0f,
    val pitch: Float = 1.0f,
    val autoSpeakReplies: Boolean = false,
    val wakePhraseEnabled: Boolean = false,
    val wakePhrase: String = "hey nova",
    val languageTag: String = "en-US"
)

data class PermissionStatusItem(
    val key: String,
    val title: String,
    val description: String,
    val granted: Boolean,
    val requiredFor: String
)

data class WorkflowStep(
    val id: String,
    val action: ProposedAction,
    val status: String = "pending"
)

data class WorkflowPlan(
    val id: String,
    val name: String,
    val steps: List<WorkflowStep>,
    val createdAt: Long = System.currentTimeMillis()
)
