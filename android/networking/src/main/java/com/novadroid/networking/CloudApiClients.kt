package com.novadroid.networking

import com.novadroid.core.common.DispatcherProvider
import com.novadroid.core.common.TextUtils
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import javax.inject.Inject
import javax.inject.Singleton

data class LlmNetworkResponse(
    val content: String,
    val modelUsed: String,
    val providerUsed: String,
    val promptTokens: Int,
    val completionTokens: Int
)

@Singleton
class CloudApiClients @Inject constructor(
    private val httpClient: OkHttpClient,
    private val dispatchers: DispatcherProvider,
    private val json: Json
) {
    private val jsonMediaType = "application/json; charset=utf-8".toMediaType()

    suspend fun callOpenAiCompatible(
        baseUrl: String,
        apiKey: String,
        model: String,
        systemPrompt: String,
        history: List<Pair<String, String>>,
        userMessage: String,
        providerTag: String = "openai"
    ): LlmNetworkResponse = withContext(dispatchers.io) {
        val messages = buildJsonArray {
            add(buildJsonObject {
                put("role", "system")
                put("content", systemPrompt)
            })
            history.forEach { (role, text) ->
                add(buildJsonObject {
                    put("role", role)
                    put("content", text)
                })
            }
            add(buildJsonObject {
                put("role", "user")
                put("content", userMessage)
            })
        }
        val bodyObj = buildJsonObject {
            put("model", model)
            put("messages", messages)
            put("temperature", 0.4)
        }
        val reqBuilder = Request.Builder()
            .url("${baseUrl.trimEnd('/')}/chat/completions")
            .post(bodyObj.toString().toRequestBody(jsonMediaType))
            .header("Content-Type", "application/json")
        if (apiKey.isNotBlank()) {
            reqBuilder.header("Authorization", "Bearer $apiKey")
        }

        httpClient.newCall(reqBuilder.build()).execute().use { resp ->
            val raw = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) {
                throw IllegalStateException("$providerTag HTTP ${resp.code}: ${raw.take(200)}")
            }
            val parsed = json.parseToJsonElement(raw).jsonObject
            val text = parsed["choices"]?.jsonArray
                ?.firstOrNull()?.jsonObject
                ?.get("message")?.jsonObject
                ?.get("content")?.jsonPrimitive?.content.orEmpty()
            val usage = parsed["usage"] as? JsonObject
            LlmNetworkResponse(
                content = text,
                modelUsed = model,
                providerUsed = providerTag,
                promptTokens = usage?.get("prompt_tokens")?.jsonPrimitive?.intOrNull
                    ?: TextUtils.estimateTokens(systemPrompt + userMessage),
                completionTokens = usage?.get("completion_tokens")?.jsonPrimitive?.intOrNull
                    ?: TextUtils.estimateTokens(text)
            )
        }
    }

    suspend fun callAnthropic(
        apiKey: String,
        model: String,
        systemPrompt: String,
        history: List<Pair<String, String>>,
        userMessage: String
    ): LlmNetworkResponse = withContext(dispatchers.io) {
        val msgs = buildJsonArray {
            history.forEach { (role, text) ->
                add(buildJsonObject {
                    put("role", if (role == "assistant") "assistant" else "user")
                    put("content", text)
                })
            }
            add(buildJsonObject {
                put("role", "user")
                put("content", userMessage)
            })
        }
        val bodyObj = buildJsonObject {
            put("model", model)
            put("max_tokens", 1024)
            put("system", systemPrompt)
            put("messages", msgs)
        }
        val req = Request.Builder()
            .url("https://api.anthropic.com/v1/messages")
            .post(bodyObj.toString().toRequestBody(jsonMediaType))
            .header("x-api-key", apiKey)
            .header("anthropic-version", "2023-06-01")
            .header("content-type", "application/json")
            .build()

        httpClient.newCall(req).execute().use { resp ->
            val raw = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) {
                throw IllegalStateException("Anthropic HTTP ${resp.code}: ${raw.take(200)}")
            }
            val parsed = json.parseToJsonElement(raw).jsonObject
            val blocks = parsed["content"] as? JsonArray
            val text = blocks?.mapNotNull { el ->
                val obj = el.jsonObject
                if (obj["type"]?.jsonPrimitive?.content == "text") obj["text"]?.jsonPrimitive?.content else null
            }?.joinToString("").orEmpty()
            val usage = parsed["usage"] as? JsonObject
            LlmNetworkResponse(
                content = text,
                modelUsed = model,
                providerUsed = "anthropic",
                promptTokens = usage?.get("input_tokens")?.jsonPrimitive?.intOrNull
                    ?: TextUtils.estimateTokens(systemPrompt + userMessage),
                completionTokens = usage?.get("output_tokens")?.jsonPrimitive?.intOrNull
                    ?: TextUtils.estimateTokens(text)
            )
        }
    }

    suspend fun callGemini(
        apiKey: String,
        model: String,
        systemPrompt: String,
        userMessage: String
    ): LlmNetworkResponse = withContext(dispatchers.io) {
        val bodyObj = buildJsonObject {
            put("systemInstruction", buildJsonObject {
                put("parts", buildJsonArray {
                    add(buildJsonObject { put("text", systemPrompt) })
                })
            })
            put("contents", buildJsonArray {
                add(buildJsonObject {
                    put("role", "user")
                    put("parts", buildJsonArray {
                        add(buildJsonObject { put("text", userMessage) })
                    })
                })
            })
        }
        val url = "https://generativelanguage.googleapis.com/v1beta/models/$model:generateContent?key=$apiKey"
        val req = Request.Builder()
            .url(url)
            .post(bodyObj.toString().toRequestBody(jsonMediaType))
            .header("Content-Type", "application/json")
            .build()

        httpClient.newCall(req).execute().use { resp ->
            val raw = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) {
                throw IllegalStateException("Gemini HTTP ${resp.code}: ${raw.take(200)}")
            }
            val parsed = json.parseToJsonElement(raw).jsonObject
            val parts = parsed["candidates"]?.jsonArray
                ?.firstOrNull()?.jsonObject
                ?.get("content")?.jsonObject
                ?.get("parts")?.jsonArray
            val text = parts?.mapNotNull { it.jsonObject["text"]?.jsonPrimitive?.content }
                ?.joinToString("").orEmpty()
            val meta = parsed["usageMetadata"] as? JsonObject
            LlmNetworkResponse(
                content = text,
                modelUsed = model,
                providerUsed = "gemini",
                promptTokens = meta?.get("promptTokenCount")?.jsonPrimitive?.intOrNull
                    ?: TextUtils.estimateTokens(systemPrompt + userMessage),
                completionTokens = meta?.get("candidatesTokenCount")?.jsonPrimitive?.intOrNull
                    ?: TextUtils.estimateTokens(text)
            )
        }
    }

    suspend fun callOllamaLocal(
        baseUrl: String,
        model: String,
        systemPrompt: String,
        history: List<Pair<String, String>>,
        userMessage: String
    ): LlmNetworkResponse? = withContext(dispatchers.io) {
        runCatching {
            val msgs = buildJsonArray {
                add(buildJsonObject {
                    put("role", "system")
                    put("content", systemPrompt)
                })
                history.forEach { (role, text) ->
                    add(buildJsonObject {
                        put("role", role)
                        put("content", text)
                    })
                }
                add(buildJsonObject {
                    put("role", "user")
                    put("content", userMessage)
                })
            }
            val bodyObj = buildJsonObject {
                put("model", model)
                put("messages", msgs)
                put("stream", false)
            }
            val req = Request.Builder()
                .url("${baseUrl.trimEnd('/')}/api/chat")
                .post(bodyObj.toString().toRequestBody(jsonMediaType))
                .build()
            httpClient.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) return@use null
                val raw = resp.body?.string().orEmpty()
                val parsed = json.parseToJsonElement(raw).jsonObject
                val content = parsed["message"]?.jsonObject?.get("content")?.jsonPrimitive?.content.orEmpty()
                if (content.isBlank()) return@use null
                LlmNetworkResponse(
                    content = content,
                    modelUsed = model,
                    providerUsed = "ollama-local",
                    promptTokens = parsed["prompt_eval_count"]?.jsonPrimitive?.intOrNull
                        ?: TextUtils.estimateTokens(systemPrompt + userMessage),
                    completionTokens = parsed["eval_count"]?.jsonPrimitive?.intOrNull
                        ?: TextUtils.estimateTokens(content)
                )
            }
        }.getOrNull()
    }
}
