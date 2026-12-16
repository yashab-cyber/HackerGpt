package com.novadroid.aiengine

import com.novadroid.cloudai.CloudAiOrchestrator
import com.novadroid.core.common.AppResult
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ChatMessage
import com.novadroid.core.model.ChatMessageRole
import com.novadroid.core.model.MemoryLayer
import com.novadroid.core.model.MemorySearchHit
import com.novadroid.core.model.RouteTarget
import com.novadroid.core.model.RoutingMode
import com.novadroid.database.AuditDao
import com.novadroid.database.AuditLogEntity
import com.novadroid.database.ChatDao
import com.novadroid.database.ChatMessageEntity
import com.novadroid.database.NovaPreferencesDataStore
import com.novadroid.database.NovaUserPreferences
import com.novadroid.database.UsageMetricDao
import com.novadroid.database.UsageMetricEntity
import com.novadroid.localmodels.LocalInferenceEngine
import com.novadroid.memory.MemoryRepository
import com.novadroid.networking.ConnectivityMonitor
import com.novadroid.networking.LlmNetworkResponse
import kotlinx.coroutines.flow.first
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

data class RoutingDecision(
    val target: RouteTarget,
    val reason: String
)

@Singleton
class HybridAiRouter @Inject constructor(
    private val preferencesDataStore: NovaPreferencesDataStore,
    private val connectivityMonitor: ConnectivityMonitor,
    private val memoryRepository: MemoryRepository,
    private val localInferenceEngine: LocalInferenceEngine,
    private val cloudAiOrchestrator: CloudAiOrchestrator,
    private val intentActionParser: IntentActionParser,
    private val chatDao: ChatDao,
    private val usageMetricDao: UsageMetricDao,
    private val auditDao: AuditDao,
    private val json: Json
) {
    private val complexIndicators = listOf(
        "analyze", "compare", "architect", "explain", "strategy", "plan", "write code", "reason", "debug"
    )

    fun decideRoute(
        userMessage: String,
        prefs: NovaUserPreferences,
        isOnline: Boolean,
        hasCloudAuth: Boolean,
        privacySensitive: Boolean
    ): RoutingDecision {
        if (prefs.offlineMode || prefs.routingMode == RoutingMode.OFFLINE) {
            return RoutingDecision(RouteTarget.LOCAL, "Offline mode active")
        }
        if (prefs.routingMode == RoutingMode.LOCAL_ONLY) {
            return RoutingDecision(RouteTarget.LOCAL, "Routing policy locked to Local Only")
        }
        if (privacySensitive) {
            return RoutingDecision(RouteTarget.LOCAL, "Privacy-sensitive context kept strictly on-device")
        }
        if (!isOnline) {
            return RoutingDecision(RouteTarget.LOCAL, "No internet connectivity; using offline AI")
        }
        if (!hasCloudAuth) {
            return RoutingDecision(RouteTarget.LOCAL, "No cloud provider configured; using local AI")
        }
        if (prefs.routingMode == RoutingMode.CLOUD_PREFERRED) {
            return RoutingDecision(RouteTarget.CLOUD, "Routing policy prefers Cloud AI")
        }

        val lower = userMessage.lowercase()
        val words = userMessage.trim().split(Regex("\\s+")).size
        return if (words > 18 || complexIndicators.any { it in lower }) {
            RoutingDecision(RouteTarget.CLOUD, "Complex reasoning routed to authorized cloud provider")
        } else {
            RoutingDecision(RouteTarget.LOCAL, "Fast query handled locally for low latency & privacy")
        }
    }

    suspend fun sendMessage(
        conversationId: String,
        userMessage: String,
        privacySensitive: Boolean = false
    ): ChatMessage {
        val started = System.currentTimeMillis()
        val prefs = preferencesDataStore.preferences.first()
        val isOnline = connectivityMonitor.checkCurrentConnectivity()
        val hasCloudAuth = cloudAiOrchestrator.hasAnyAuthorizedCloudProvider(prefs.backendSyncEnabled)

        // 1. Save user message to short-term chat history
        val userMsgEntity = ChatMessageEntity(
            id = UUID.randomUUID().toString(),
            conversationId = conversationId,
            role = ChatMessageRole.USER.name,
            content = userMessage,
            modelUsed = "user",
            routeTarget = RouteTarget.LOCAL.name,
            routeReason = "",
            memoryCitationsJson = "[]",
            knowledgeLinksJson = "[]",
            proposedActionsJson = "[]",
            latencyMs = 0L,
            tokensUsed = 0,
            timestamp = started
        )
        chatDao.insert(userMsgEntity)

        // 2. Retrieve relevant memories & knowledge graph connections (RAG)
        val memoryHits = memoryRepository.search(userMessage, limit = 5)
        val citations = memoryHits.map { "${it.memory.title} (${(it.score * 100).toInt()}%)" }
        val graphLinks = memoryHits.flatMap { it.graphLinks }.distinct().take(6)

        // 3. Parse actionable intents
        val proposedActions = intentActionParser.extractActions(userMessage)

        // 4. Route between local and cloud
        var decision = decideRoute(userMessage, prefs, isOnline, hasCloudAuth, privacySensitive)
        val recentHistory = chatDao.getRecentMessages(8)
            .reversed()
            .filter { it.role == ChatMessageRole.USER.name || it.role == ChatMessageRole.ASSISTANT.name }
            .map { (if (it.role == ChatMessageRole.ASSISTANT.name) "assistant" else "user") to it.content }

        val systemPrompt = buildSystemPrompt(memoryHits, graphLinks)

        var offlineFallback = false
        val llmReply: LlmNetworkResponse = if (decision.target == RouteTarget.CLOUD) {
            when (
                val cloudRes = cloudAiOrchestrator.generateCloudReply(
                    provider = prefs.preferredCloudProvider,
                    modelId = prefs.activeCloudModelId,
                    systemPrompt = systemPrompt,
                    history = recentHistory,
                    userMessage = userMessage,
                    backendBaseUrl = prefs.backendBaseUrl,
                    routingModeWire = prefs.routingMode.name.lowercase(),
                    privacySensitive = privacySensitive
                )
            ) {
                is AppResult.Success -> cloudRes.data
                is AppResult.Error -> {
                    offlineFallback = true
                    decision = RoutingDecision(
                        RouteTarget.LOCAL,
                        "Cloud fallback (${cloudRes.message.take(60)}); answered locally"
                    )
                    localInferenceEngine.generateLocalReply(
                        userMessage = userMessage,
                        systemPrompt = systemPrompt,
                        history = recentHistory,
                        retrievedMemories = memoryHits,
                        proposedActions = proposedActions,
                        activeLocalModelId = prefs.activeLocalModelId,
                        localEndpointUrl = prefs.localEndpointUrl,
                        allowLocalDaemonNetwork = !prefs.offlineMode
                    )
                }
            }
        } else {
            localInferenceEngine.generateLocalReply(
                userMessage = userMessage,
                systemPrompt = systemPrompt,
                history = recentHistory,
                retrievedMemories = memoryHits,
                proposedActions = proposedActions,
                activeLocalModelId = prefs.activeLocalModelId,
                localEndpointUrl = prefs.localEndpointUrl,
                allowLocalDaemonNetwork = !prefs.offlineMode && prefs.routingMode != RoutingMode.OFFLINE
            )
        }

        // Persist user-explicit "remember ..." statements as long-term memory
        if (userMessage.contains("remember", ignoreCase = true) && userMessage.split(Regex("\\s+")).size >= 5) {
            memoryRepository.createMemory(
                title = userMessage.take(56),
                content = userMessage,
                layer = MemoryLayer.LONG_TERM,
                category = "user_note",
                sourceType = "chat",
                importance = 0.8f,
                tags = listOf("chat", "remembered")
            )
        } else {
            memoryRepository.createMemory(
                title = "Chat: ${userMessage.take(48)}",
                content = "User: $userMessage\nNovaDroid: ${llmReply.content.take(300)}",
                layer = MemoryLayer.SHORT_TERM,
                category = "context",
                sourceType = "conversation",
                importance = 0.4f,
                tags = listOf("short-term")
            )
        }

        val finished = System.currentTimeMillis()
        val latencyMs = maxOf(1L, finished - started)
        val totalTokens = llmReply.promptTokens + llmReply.completionTokens

        val assistantDomain = ChatMessage(
            id = UUID.randomUUID().toString(),
            conversationId = conversationId,
            role = ChatMessageRole.ASSISTANT,
            content = llmReply.content,
            modelUsed = llmReply.modelUsed,
            routeTarget = decision.target,
            routeReason = decision.reason,
            memoryCitations = citations,
            knowledgeLinks = graphLinks,
            proposedActions = proposedActions,
            latencyMs = latencyMs,
            tokensUsed = totalTokens,
            timestamp = finished
        )

        chatDao.insert(
            ChatMessageEntity(
                id = assistantDomain.id,
                conversationId = conversationId,
                role = assistantDomain.role.name,
                content = assistantDomain.content,
                modelUsed = assistantDomain.modelUsed,
                routeTarget = assistantDomain.routeTarget.name,
                routeReason = assistantDomain.routeReason,
                memoryCitationsJson = json.encodeToString(citations),
                knowledgeLinksJson = json.encodeToString(graphLinks),
                proposedActionsJson = json.encodeToString(proposedActions),
                latencyMs = latencyMs,
                tokensUsed = totalTokens,
                timestamp = finished
            )
        )

        usageMetricDao.insert(
            UsageMetricEntity(
                id = UUID.randomUUID().toString(),
                provider = llmReply.providerUsed,
                modelId = llmReply.modelUsed,
                routeTarget = decision.target.name,
                promptTokens = llmReply.promptTokens,
                completionTokens = llmReply.completionTokens,
                latencyMs = latencyMs,
                offlineFallback = offlineFallback || llmReply.modelUsed == "nova-core-offline",
                timestamp = finished
            )
        )

        auditDao.insert(
            AuditLogEntity(
                id = UUID.randomUUID().toString(),
                category = "ai_routing",
                actionType = "chat_inference",
                target = "${decision.target.name}:${llmReply.modelUsed}",
                riskLevel = ActionRiskLevel.LOW.name,
                confirmedByUser = true,
                status = "completed",
                details = "${decision.reason} | ${memoryHits.size} memories used | $totalTokens tokens",
                timestamp = finished
            )
        )

        return assistantDomain
    }

    private fun buildSystemPrompt(
        memories: List<MemorySearchHit>,
        graphLinks: List<String>
    ): String = buildString {
        appendLine("You are NovaDroid, a privacy-first context-aware Android AI operating companion.")
        appendLine("Use retrieved memories accurately when answering and never claim an action was run without user confirmation.")
        if (memories.isNotEmpty()) {
            appendLine("\nPersonal Memory Context:")
            memories.forEach { hit ->
                appendLine("- [${hit.memory.layer}/${hit.memory.category}] ${hit.memory.title}: ${hit.memory.summary}")
            }
        }
        if (graphLinks.isNotEmpty()) {
            appendLine("\nKnowledge Graph Relations:")
            graphLinks.forEach { appendLine("- $it") }
        }
    }
}
