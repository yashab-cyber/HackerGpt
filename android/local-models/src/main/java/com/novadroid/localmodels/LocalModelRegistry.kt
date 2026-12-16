package com.novadroid.localmodels

import com.novadroid.core.model.AiModelSpec
import com.novadroid.database.LocalModelEntity
import com.novadroid.database.ModelRegistryDao
import com.novadroid.database.NovaPreferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.io.File
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class LocalModelRegistry @Inject constructor(
    private val dao: ModelRegistryDao,
    private val preferences: NovaPreferencesDataStore,
    private val json: Json
) {
    val models: Flow<List<AiModelSpec>> = dao.observeModels().map { list ->
        list.map { it.toDomain() }
    }

    suspend fun ensureSeeded() {
        val existing = dao.getAll().associateBy { it.id }
        val defaults = defaultCatalog()
        val toInsert = defaults.filter { it.id !in existing }
        if (toInsert.isNotEmpty()) {
            dao.upsertAll(toInsert)
        }
    }

    suspend fun switchActiveModel(modelId: String) {
        val target = dao.getById(modelId) ?: return
        dao.setActiveForKind(modelId, target.isLocal)
        if (target.isLocal) {
            preferences.setActiveLocalModel(modelId)
        } else {
            preferences.setActiveCloudModel(modelId)
        }
    }

    suspend fun markDownloaded(modelId: String, filePath: String) {
        val target = dao.getById(modelId) ?: return
        dao.upsert(target.copy(isDownloaded = true, localFilePath = filePath))
    }

    suspend fun removeDownloadedModel(modelId: String) {
        val target = dao.getById(modelId) ?: return
        if (target.localFilePath.isNotBlank()) {
            runCatching { File(target.localFilePath).delete() }
        }
        dao.upsert(target.copy(isDownloaded = false, localFilePath = "", isActive = false))
        if (target.isActive && target.isLocal) {
            switchActiveModel("nova-core-offline")
        }
    }

    private fun LocalModelEntity.toDomain(): AiModelSpec = AiModelSpec(
        id = id,
        displayName = displayName,
        provider = provider,
        isLocal = isLocal,
        parameterSize = parameterSize,
        quantization = quantization,
        sizeMb = sizeMb,
        capabilities = runCatching { json.decodeFromString<List<String>>(capabilitiesJson) }.getOrDefault(emptyList()),
        downloadUrl = downloadUrl,
        expectedSha256 = expectedSha256,
        localFilePath = localFilePath,
        isDownloaded = isDownloaded,
        isActive = isActive
    )

    private fun defaultCatalog(): List<LocalModelEntity> = listOf(
        LocalModelEntity(
            id = "nova-core-offline",
            displayName = "NovaCore On-Device (Built-in)",
            provider = "novadroid-local",
            isLocal = true,
            parameterSize = "Embedded",
            quantization = "Native",
            sizeMb = 12,
            capabilitiesJson = json.encodeToString(listOf("offline", "rag", "intent-routing", "summarization")),
            downloadUrl = "",
            expectedSha256 = "",
            localFilePath = "builtin://nova-core",
            isDownloaded = true,
            isActive = true
        ),
        LocalModelEntity(
            id = "qwen2.5-1.5b-instruct-q4",
            displayName = "Qwen 2.5 1.5B Instruct (GGUF)",
            provider = "llama.cpp / ollama",
            isLocal = true,
            parameterSize = "1.5B",
            quantization = "Q4_K_M",
            sizeMb = 986,
            capabilitiesJson = json.encodeToString(listOf("offline", "chat", "tool-calling")),
            downloadUrl = "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
            expectedSha256 = "",
            localFilePath = "",
            isDownloaded = false,
            isActive = false
        ),
        LocalModelEntity(
            id = "llama-3.2-3b-instruct-q4",
            displayName = "Llama 3.2 3B Instruct (GGUF)",
            provider = "llama.cpp / ollama",
            isLocal = true,
            parameterSize = "3B",
            quantization = "Q4_K_M",
            sizeMb = 2019,
            capabilitiesJson = json.encodeToString(listOf("offline", "chat", "reasoning")),
            downloadUrl = "https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf",
            expectedSha256 = "",
            localFilePath = "",
            isDownloaded = false,
            isActive = false
        ),
        LocalModelEntity(
            id = "gemma-2-2b-it-q4",
            displayName = "Gemma 2 2B Instruct (GGUF)",
            provider = "llama.cpp / mediapipe",
            isLocal = true,
            parameterSize = "2B",
            quantization = "Q4_K_M",
            sizeMb = 1620,
            capabilitiesJson = json.encodeToString(listOf("offline", "chat", "screen-summary")),
            downloadUrl = "https://huggingface.co/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q4_K_M.gguf",
            expectedSha256 = "",
            localFilePath = "",
            isDownloaded = false,
            isActive = false
        ),
        LocalModelEntity(
            id = "gpt-4o-mini",
            displayName = "OpenAI GPT-4o Mini",
            provider = "openai",
            isLocal = false,
            parameterSize = "Cloud",
            quantization = "FP16",
            sizeMb = 0,
            capabilitiesJson = json.encodeToString(listOf("reasoning", "vision", "rag")),
            downloadUrl = "",
            expectedSha256 = "",
            localFilePath = "",
            isDownloaded = true,
            isActive = true
        ),
        LocalModelEntity(
            id = "claude-3-5-haiku-latest",
            displayName = "Anthropic Claude 3.5 Haiku",
            provider = "anthropic",
            isLocal = false,
            parameterSize = "Cloud",
            quantization = "FP16",
            sizeMb = 0,
            capabilitiesJson = json.encodeToString(listOf("reasoning", "coding", "long-context")),
            downloadUrl = "",
            expectedSha256 = "",
            localFilePath = "",
            isDownloaded = true,
            isActive = false
        ),
        LocalModelEntity(
            id = "gemini-2.0-flash",
            displayName = "Google Gemini 2.0 Flash",
            provider = "gemini",
            isLocal = false,
            parameterSize = "Cloud",
            quantization = "FP16",
            sizeMb = 0,
            capabilitiesJson = json.encodeToString(listOf("reasoning", "multimodal", "fast")),
            downloadUrl = "",
            expectedSha256 = "",
            localFilePath = "",
            isDownloaded = true,
            isActive = false
        )
    )
}
