package com.novadroid.localmodels

import com.novadroid.core.common.TextUtils
import com.novadroid.core.model.MemorySearchHit
import com.novadroid.core.model.ProposedAction
import com.novadroid.networking.CloudApiClients
import com.novadroid.networking.LlmNetworkResponse
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class LocalInferenceEngine @Inject constructor(
    private val cloudApiClients: CloudApiClients
) {
    /**
     * Attempts local inference via configured Ollama / llama.cpp HTTP server if reachable and not forced offline-only;
     * otherwise runs the deterministic on-device NovaCore engine grounded in retrieved memories and parsed actions.
     */
    suspend fun generateLocalReply(
        userMessage: String,
        systemPrompt: String,
        history: List<Pair<String, String>>,
        retrievedMemories: List<MemorySearchHit>,
        proposedActions: List<ProposedAction>,
        activeLocalModelId: String,
        localEndpointUrl: String,
        allowLocalDaemonNetwork: Boolean
    ): LlmNetworkResponse {
        if (allowLocalDaemonNetwork && localEndpointUrl.isNotBlank() && activeLocalModelId != "nova-core-offline") {
            val ollamaModelName = when (activeLocalModelId) {
                "qwen2.5-1.5b-instruct-q4" -> "qwen2.5:1.5b"
                "llama-3.2-3b-instruct-q4" -> "llama3.2:3b"
                "gemma-2-2b-it-q4" -> "gemma2:2b"
                else -> activeLocalModelId
            }
            val externalReply = cloudApiClients.callOllamaLocal(
                baseUrl = localEndpointUrl,
                model = ollamaModelName,
                systemPrompt = systemPrompt,
                history = history,
                userMessage = userMessage
            )
            if (externalReply != null) return externalReply
        }

        return runNovaCoreOffline(userMessage, retrievedMemories, proposedActions)
    }

    fun runNovaCoreOffline(
        userMessage: String,
        retrievedMemories: List<MemorySearchHit>,
        proposedActions: List<ProposedAction>
    ): LlmNetworkResponse {
        val sections = mutableListOf<String>()
        val lower = userMessage.lowercase()

        if (retrievedMemories.isNotEmpty()) {
            val top = retrievedMemories.first()
            val summary = top.memory.summary.ifBlank { top.memory.content.take(220) }
            sections += "From your personal memory **${top.memory.title}** (${(top.score * 100).toInt()}% match): $summary"
            if (retrievedMemories.size > 1) {
                val extra = retrievedMemories.drop(1).take(2).joinToString("; ") {
                    "${it.memory.title}: ${it.memory.summary.ifBlank { it.memory.content.take(100) }}"
                }
                sections += "Related memories: $extra"
            }
            val links = retrievedMemories.flatMap { it.graphLinks }.distinct().take(4)
            if (links.isNotEmpty()) {
                sections += "Knowledge Graph links: ${links.joinToString(" | ")}"
            }
        } else if ("summarize" in lower || "summary" in lower) {
            val cleaned = userMessage.replace(Regex("^.*?(summarize|summary)\\s*:?\\s*", RegexOption.IGNORE_CASE), "").trim()
            val sentences = cleaned.split(Regex("(?<=[.!?])\\s+")).filter { it.isNotBlank() }
            val summary = if (sentences.isNotEmpty()) sentences.take(3).joinToString(" ") else cleaned.take(240)
            sections += "On-device summary: $summary"
        } else {
            sections += "NovaCore On-Device processed your request privately offline."
        }

        if (proposedActions.isNotEmpty()) {
            val actionLabels = proposedActions.joinToString(", ") { it.label }
            sections += "Action(s) ready for your confirmation: $actionLabels"
        }

        if (retrievedMemories.isEmpty() && proposedActions.isEmpty()) {
            sections += "No matching memories found yet. You can save context in Memory Center, capture screen text, or connect an external local/cloud LLM in AI Model Manager."
        }

        val replyText = sections.joinToString("\n\n")
        return LlmNetworkResponse(
            content = replyText,
            modelUsed = "nova-core-offline",
            providerUsed = "novadroid-local",
            promptTokens = TextUtils.estimateTokens(userMessage),
            completionTokens = TextUtils.estimateTokens(replyText)
        )
    }
}
