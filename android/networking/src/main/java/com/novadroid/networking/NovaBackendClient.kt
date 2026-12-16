package com.novadroid.networking

import com.novadroid.core.common.DispatcherProvider
import com.novadroid.security.SecureCredentialStore
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class NovaBackendClient @Inject constructor(
    private val httpClient: OkHttpClient,
    private val dispatchers: DispatcherProvider,
    private val credentialStore: SecureCredentialStore,
    private val json: Json
) {
    private val jsonMediaType = "application/json; charset=utf-8".toMediaType()
    private var activeSocket: WebSocket? = null

    private val _wsConnected = MutableStateFlow(false)
    val wsConnected: StateFlow<Boolean> = _wsConnected.asStateFlow()

    private val _lastBackendEvent = MutableStateFlow<String?>(null)
    val lastBackendEvent: StateFlow<String?> = _lastBackendEvent.asStateFlow()

    suspend fun checkHealth(baseUrl: String): Boolean = withContext(dispatchers.io) {
        runCatching {
            val req = Request.Builder().url("${baseUrl.trimEnd('/')}/health").get().build()
            httpClient.newCall(req).execute().use { it.isSuccessful }
        }.getOrDefault(false)
    }

    suspend fun chatViaBackend(
        baseUrl: String,
        message: String,
        routingMode: String,
        offlineMode: Boolean,
        privacySensitive: Boolean
    ): LlmNetworkResponse? = withContext(dispatchers.io) {
        runCatching {
            val payload = buildJsonObject {
                put("message", message)
                put("routing_mode", routingMode)
                put("offline_mode", offlineMode)
                put("privacy_sensitive", privacySensitive)
                put("use_memory_rag", true)
            }
            val reqBuilder = Request.Builder()
                .url("${baseUrl.trimEnd('/')}/api/v1/chat")
                .post(payload.toString().toRequestBody(jsonMediaType))
            val token = credentialStore.getBackendToken()
            if (token.isNotBlank()) {
                reqBuilder.header("Authorization", "Bearer $token")
            }
            httpClient.newCall(reqBuilder.build()).execute().use { resp ->
                if (!resp.isSuccessful) return@use null
                val body = resp.body?.string().orEmpty()
                val obj = json.parseToJsonElement(body).jsonObject
                LlmNetworkResponse(
                    content = obj["reply"]?.jsonPrimitive?.content.orEmpty(),
                    modelUsed = obj["model_used"]?.jsonPrimitive?.content ?: "backend",
                    providerUsed = obj["provider_used"]?.jsonPrimitive?.content ?: "novadroid-backend",
                    promptTokens = 0,
                    completionTokens = obj["tokens_used"]?.jsonPrimitive?.content?.toIntOrNull() ?: 0
                )
            }
        }.getOrNull()
    }

    fun connectWebSocket(baseUrl: String) {
        disconnectWebSocket()
        val wsUrl = baseUrl.trimEnd('/')
            .replaceFirst("https://", "wss://")
            .replaceFirst("http://", "ws://") + "/ws/assistant"
        val token = credentialStore.getBackendToken()
        val finalUrl = if (token.isNotBlank()) "$wsUrl?token=$token" else wsUrl
        val request = Request.Builder().url(finalUrl).build()
        activeSocket = httpClient.newWebSocket(
            request,
            object : WebSocketListener() {
                override fun onOpen(webSocket: WebSocket, response: Response) {
                    _wsConnected.value = true
                }

                override fun onMessage(webSocket: WebSocket, text: String) {
                    _lastBackendEvent.value = text
                }

                override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                    _wsConnected.value = false
                }

                override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                    _wsConnected.value = false
                }
            }
        )
    }

    fun disconnectWebSocket() {
        activeSocket?.close(1000, "User disconnected")
        activeSocket = null
        _wsConnected.value = false
    }
}
