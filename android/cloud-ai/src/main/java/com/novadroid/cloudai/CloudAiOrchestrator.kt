package com.novadroid.cloudai

import com.novadroid.core.common.AppResult
import com.novadroid.core.model.CloudProviderKind
import com.novadroid.networking.CloudApiClients
import com.novadroid.networking.LlmNetworkResponse
import com.novadroid.networking.NovaBackendClient
import com.novadroid.security.SecureCredentialStore
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class CloudAiOrchestrator @Inject constructor(
    private val credentialStore: SecureCredentialStore,
    private val cloudApiClients: CloudApiClients,
    private val backendClient: NovaBackendClient
) {
    fun hasAnyAuthorizedCloudProvider(backendSyncEnabled: Boolean): Boolean {
        if (backendSyncEnabled) return true
        return CloudProviderKind.entries.any {
            it != CloudProviderKind.BACKEND_PROXY && credentialStore.getApiKey(it).isNotBlank()
        }
    }

    suspend fun generateCloudReply(
        provider: CloudProviderKind,
        modelId: String,
        systemPrompt: String,
        history: List<Pair<String, String>>,
        userMessage: String,
        backendBaseUrl: String,
        routingModeWire: String,
        privacySensitive: Boolean
    ): AppResult<LlmNetworkResponse> {
        return try {
            val reply = when (provider) {
                CloudProviderKind.OPENAI -> {
                    val key = credentialStore.getApiKey(CloudProviderKind.OPENAI)
                    require(key.isNotBlank()) { "OpenAI API key is not configured." }
                    cloudApiClients.callOpenAiCompatible(
                        baseUrl = "https://api.openai.com/v1",
                        apiKey = key,
                        model = modelId.ifBlank { "gpt-4o-mini" },
                        systemPrompt = systemPrompt,
                        history = history,
                        userMessage = userMessage
                    )
                }

                CloudProviderKind.ANTHROPIC -> {
                    val key = credentialStore.getApiKey(CloudProviderKind.ANTHROPIC)
                    require(key.isNotBlank()) { "Anthropic API key is not configured." }
                    cloudApiClients.callAnthropic(
                        apiKey = key,
                        model = modelId.ifBlank { "claude-3-5-haiku-latest" },
                        systemPrompt = systemPrompt,
                        history = history,
                        userMessage = userMessage
                    )
                }

                CloudProviderKind.GEMINI -> {
                    val key = credentialStore.getApiKey(CloudProviderKind.GEMINI)
                    require(key.isNotBlank()) { "Gemini API key is not configured." }
                    cloudApiClients.callGemini(
                        apiKey = key,
                        model = modelId.ifBlank { "gemini-2.0-flash" },
                        systemPrompt = systemPrompt,
                        userMessage = userMessage
                    )
                }

                CloudProviderKind.BACKEND_PROXY -> {
                    backendClient.chatViaBackend(
                        baseUrl = backendBaseUrl,
                        message = userMessage,
                        routingMode = routingModeWire,
                        offlineMode = false,
                        privacySensitive = privacySensitive
                    ) ?: throw IllegalStateException("NovaDroid Backend unavailable at $backendBaseUrl")
                }
            }
            AppResult.Success(reply)
        } catch (t: Throwable) {
            AppResult.Error(t.message ?: "Cloud AI request failed", t)
        }
    }
}
