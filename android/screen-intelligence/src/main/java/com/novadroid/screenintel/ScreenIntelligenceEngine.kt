package com.novadroid.screenintel

import android.graphics.Bitmap
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import com.novadroid.core.common.AppResult
import com.novadroid.core.common.TextUtils
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import com.novadroid.core.model.MemoryItem
import com.novadroid.core.model.MemoryLayer
import com.novadroid.core.model.ProposedAction
import com.novadroid.core.model.ScreenCaptureResult
import com.novadroid.core.model.UiElementNode
import com.novadroid.database.AuditDao
import com.novadroid.database.AuditLogEntity
import com.novadroid.database.NovaPreferencesDataStore
import com.novadroid.database.ScreenSnapshotDao
import com.novadroid.database.ScreenSnapshotEntity
import com.novadroid.memory.MemoryRepository
import com.novadroid.security.PrivacyPolicyGuard
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

@Singleton
class ScreenIntelligenceEngine @Inject constructor(
    private val privacyPolicyGuard: PrivacyPolicyGuard,
    private val preferencesDataStore: NovaPreferencesDataStore,
    private val memoryRepository: MemoryRepository,
    private val snapshotDao: ScreenSnapshotDao,
    private val auditDao: AuditDao,
    private val json: Json
) {
    val history: Flow<List<ScreenCaptureResult>> = snapshotDao.observeAll().map { list ->
        list.map { it.toDomain() }
    }

    suspend fun extractTextWithMlKit(bitmap: Bitmap): String = suspendCancellableCoroutine { cont ->
        val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
        val image = InputImage.fromBitmap(bitmap, 0)
        recognizer.process(image)
            .addOnSuccessListener { result ->
                recognizer.close()
                if (cont.isActive) cont.resume(result.text.trim())
            }
            .addOnFailureListener { exc ->
                recognizer.close()
                if (cont.isActive) cont.resumeWithException(exc)
            }
    }

    suspend fun analyzeBitmap(
        bitmap: Bitmap,
        consentGranted: Boolean,
        appPackage: String = "screen.capture",
        appLabel: String = "Captured Screen"
    ): AppResult<ScreenCaptureResult> {
        return try {
            val extracted = extractTextWithMlKit(bitmap)
            analyzeTextAndUi(
                consentGranted = consentGranted,
                appPackage = appPackage,
                appLabel = appLabel,
                rawText = extracted,
                uiElements = emptyList()
            )
        } catch (t: Throwable) {
            AppResult.Error(t.message ?: "OCR recognition failed", t)
        }
    }

    suspend fun analyzeTextAndUi(
        consentGranted: Boolean,
        appPackage: String,
        appLabel: String,
        rawText: String,
        uiElements: List<UiElementNode>
    ): AppResult<ScreenCaptureResult> {
        val prefs = preferencesDataStore.preferences.first()
        if (!privacyPolicyGuard.canProcessScreenContent(consentGranted, appPackage, prefs.excludedPackages)) {
            return AppResult.Error(
                "Screen analysis blocked: explicit consent is required and excluded/sensitive apps are protected."
            )
        }

        val uiTextLines = uiElements.mapNotNull { node ->
            node.text.ifBlank { node.contentDescription }.takeIf { it.isNotBlank() }
        }
        val mergedText = rawText.trim().ifBlank { uiTextLines.joinToString("\n") }
        if (mergedText.isBlank()) {
            return AppResult.Error("No readable text or UI elements found on screen.")
        }

        val screenType = classifyScreen(appPackage, mergedText)
        val sentences = mergedText
            .split(Regex("(?<=[.!?])\\s+|\\n+"))
            .map { it.trim() }
            .filter { it.length > 10 }
        val summary = if (sentences.isNotEmpty()) {
            "[$appLabel • $screenType] " + sentences.take(3).joinToString(" ").take(360)
        } else {
            "[$appLabel • $screenType] ${mergedText.take(260)}"
        }

        val important = mutableListOf<String>()
        val actions = mutableListOf<ProposedAction>()

        TextUtils.extractUrls(mergedText).take(3).forEach { url ->
            important += "URL: $url"
            actions += ProposedAction(
                id = UUID.randomUUID().toString(),
                actionType = ActionType.LAUNCH_WEBSITE,
                label = "Open link",
                target = url,
                params = mapOf("url" to url),
                riskLevel = ActionRiskLevel.LOW,
                requiresConfirmation = true
            )
        }
        TextUtils.extractEmails(mergedText).take(3).forEach { email ->
            important += "Email: $email"
        }
        TextUtils.extractDates(mergedText).take(3).forEach { date ->
            important += "Date: $date"
            actions += ProposedAction(
                id = UUID.randomUUID().toString(),
                actionType = ActionType.CREATE_REMINDER,
                label = "Set reminder ($date)",
                target = "$appLabel on $date",
                params = mapOf("title" to "Follow up: $appLabel ($date)"),
                riskLevel = ActionRiskLevel.LOW,
                requiresConfirmation = true
            )
        }
        TextUtils.extractAmounts(mergedText).take(3).forEach { amt ->
            important += "Amount: $amt"
        }
        if (important.isEmpty()) {
            important.addAll(sentences.take(3).map { it.take(120) })
        }
        actions += ProposedAction(
            id = UUID.randomUUID().toString(),
            actionType = ActionType.COPY_TEXT,
            label = "Copy summary",
            target = "clipboard",
            params = mapOf("text" to summary),
            riskLevel = ActionRiskLevel.LOW,
            requiresConfirmation = true
        )

        val now = System.currentTimeMillis()
        val result = ScreenCaptureResult(
            id = UUID.randomUUID().toString(),
            appPackage = appPackage,
            appLabel = appLabel,
            screenType = screenType,
            extractedText = mergedText,
            uiElements = uiElements,
            summary = summary,
            importantItems = important.distinct().take(8),
            suggestedActions = actions.take(5),
            savedMemoryId = null,
            consentVerified = true,
            capturedAt = now
        )

        snapshotDao.insert(result.toEntity())
        auditDao.insert(
            AuditLogEntity(
                id = UUID.randomUUID().toString(),
                category = "screen_intelligence",
                actionType = "screen_analyzed",
                target = appPackage,
                riskLevel = ActionRiskLevel.LOW.name,
                confirmedByUser = true,
                status = "completed",
                details = "Analyzed $screenType (${mergedText.length} chars) locally with user consent",
                timestamp = now
            )
        )
        return AppResult.Success(result)
    }

    suspend fun saveCaptureToMemory(
        capture: ScreenCaptureResult,
        selectedItems: List<String>,
        customTitle: String? = null
    ): MemoryItem {
        val body = buildString {
            appendLine(capture.summary)
            if (selectedItems.isNotEmpty()) {
                appendLine("\nSelected Highlights:")
                selectedItems.forEach { appendLine("- $it") }
            }
            appendLine("\nFull OCR Text:")
            append(capture.extractedText.take(2000))
        }
        val saved = memoryRepository.createMemory(
            title = customTitle?.takeIf { it.isNotBlank() } ?: "Screen: ${capture.appLabel}",
            content = body,
            layer = MemoryLayer.LONG_TERM,
            category = "screen_capture",
            sourceType = "screen_intelligence",
            importance = 0.78f,
            tags = listOf("screen", capture.screenType, capture.appPackage)
        )
        snapshotDao.insert(capture.copy(savedMemoryId = saved.id).toEntity())
        return saved
    }

    private fun classifyScreen(packageName: String, text: String): String {
        val pkg = packageName.lowercase()
        val lower = text.lowercase()
        return when {
            pkg.contains("chrome") || pkg.contains("browser") || pkg.contains("firefox") -> "webpage"
            pkg.contains("whatsapp") || pkg.contains("messaging") || pkg.contains("gmail") || pkg.contains("slack") -> "messages"
            pkg.contains("docs") || pkg.contains("pdf") || pkg.contains("reader") || pkg.contains("notion") -> "document"
            pkg.contains("settings") || ("wi-fi" in lower && "bluetooth" in lower) -> "settings"
            text.split(Regex("\\s+")).size > 55 -> "article"
            else -> "app_screen"
        }
    }

    private fun ScreenCaptureResult.toEntity() = ScreenSnapshotEntity(
        id = id,
        appPackage = appPackage,
        appLabel = appLabel,
        screenType = screenType,
        extractedText = extractedText,
        uiElementsJson = json.encodeToString(uiElements),
        summary = summary,
        importantItemsJson = json.encodeToString(importantItems),
        suggestedActionsJson = json.encodeToString(suggestedActions),
        savedMemoryId = savedMemoryId,
        consentVerified = consentVerified,
        capturedAt = capturedAt
    )

    private fun ScreenSnapshotEntity.toDomain() = ScreenCaptureResult(
        id = id,
        appPackage = appPackage,
        appLabel = appLabel,
        screenType = screenType,
        extractedText = extractedText,
        uiElements = runCatching { json.decodeFromString<List<UiElementNode>>(uiElementsJson) }.getOrDefault(emptyList()),
        summary = summary,
        importantItems = runCatching { json.decodeFromString<List<String>>(importantItemsJson) }.getOrDefault(emptyList()),
        suggestedActions = runCatching { json.decodeFromString<List<ProposedAction>>(suggestedActionsJson) }.getOrDefault(emptyList()),
        savedMemoryId = savedMemoryId,
        consentVerified = consentVerified,
        capturedAt = capturedAt
    )
}
