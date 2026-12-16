package com.novadroid.localmodels

import android.content.Context
import com.novadroid.core.common.DispatcherProvider
import com.novadroid.core.model.AiModelSpec
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import java.io.File
import java.io.FileOutputStream
import java.security.MessageDigest
import javax.inject.Inject
import javax.inject.Singleton

data class ModelDownloadProgress(
    val modelId: String,
    val progress: Float = 0f,
    val downloadedBytes: Long = 0L,
    val totalBytes: Long = 0L,
    val isDownloading: Boolean = false,
    val errorMessage: String? = null
)

@Singleton
class ModelDownloadManager @Inject constructor(
    @ApplicationContext private val context: Context,
    private val httpClient: OkHttpClient,
    private val dispatchers: DispatcherProvider,
    private val registry: LocalModelRegistry
) {
    private val scope = CoroutineScope(SupervisorJob() + dispatchers.io)
    private val activeJobs = mutableMapOf<String, Job>()

    private val _downloads = MutableStateFlow<Map<String, ModelDownloadProgress>>(emptyMap())
    val downloads: StateFlow<Map<String, ModelDownloadProgress>> = _downloads.asStateFlow()

    fun startDownload(model: AiModelSpec) {
        if (model.downloadUrl.isBlank() || activeJobs[model.id]?.isActive == true) return
        val modelsDir = File(context.filesDir, "models").apply { mkdirs() }
        val targetFile = File(modelsDir, "${model.id}.gguf")
        val tempFile = File(modelsDir, "${model.id}.gguf.part")

        val job = scope.launch {
            updateState(model.id, ModelDownloadProgress(model.id, isDownloading = true))
            try {
                val request = Request.Builder().url(model.downloadUrl).get().build()
                httpClient.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) {
                        throw IllegalStateException("Download failed: HTTP ${response.code}")
                    }
                    val body = response.body ?: throw IllegalStateException("Empty download body")
                    val total = body.contentLength()
                    val digest = MessageDigest.getInstance("SHA-256")

                    body.byteStream().use { input ->
                        FileOutputStream(tempFile).use { output ->
                            val buffer = ByteArray(16 * 1024)
                            var copied = 0L
                            while (isActive) {
                                val read = input.read(buffer)
                                if (read == -1) break
                                output.write(buffer, 0, read)
                                digest.update(buffer, 0, read)
                                copied += read
                                val pct = if (total > 0) (copied.toFloat() / total.toFloat()).coerceIn(0f, 1f) else 0f
                                updateState(
                                    model.id,
                                    ModelDownloadProgress(
                                        modelId = model.id,
                                        progress = pct,
                                        downloadedBytes = copied,
                                        totalBytes = total,
                                        isDownloading = true
                                    )
                                )
                            }
                        }
                    }

                    if (!isActive) throw CancellationException("Cancelled by user")

                    if (model.expectedSha256.isNotBlank()) {
                        val actual = digest.digest().joinToString("") { "%02x".format(it) }
                        if (!actual.equals(model.expectedSha256, ignoreCase = true)) {
                            tempFile.delete()
                            throw SecurityException("SHA-256 checksum mismatch for ${model.displayName}")
                        }
                    }

                    if (targetFile.exists()) targetFile.delete()
                    if (!tempFile.renameTo(targetFile)) {
                        tempFile.copyTo(targetFile, overwrite = true)
                        tempFile.delete()
                    }
                    registry.markDownloaded(model.id, targetFile.absolutePath)
                    updateState(
                        model.id,
                        ModelDownloadProgress(model.id, progress = 1f, isDownloading = false)
                    )
                }
            } catch (ce: CancellationException) {
                tempFile.delete()
                updateState(model.id, ModelDownloadProgress(model.id, isDownloading = false))
                throw ce
            } catch (t: Throwable) {
                tempFile.delete()
                updateState(
                    model.id,
                    ModelDownloadProgress(
                        modelId = model.id,
                        isDownloading = false,
                        errorMessage = t.message ?: "Download error"
                    )
                )
            } finally {
                activeJobs.remove(model.id)
            }
        }
        activeJobs[model.id] = job
    }

    fun cancelDownload(modelId: String) {
        activeJobs[modelId]?.cancel()
        activeJobs.remove(modelId)
    }

    private fun updateState(modelId: String, state: ModelDownloadProgress) {
        _downloads.update { it + (modelId to state) }
    }
}
