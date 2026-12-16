package com.novadroid.app.ui.screenintel

import android.graphics.Bitmap
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.automation.AutomationEngine
import com.novadroid.core.common.AppResult
import com.novadroid.core.model.ProposedAction
import com.novadroid.core.model.ScreenCaptureResult
import com.novadroid.screenintel.EphemeralUiSnapshot
import com.novadroid.screenintel.NovaAccessibilityService
import com.novadroid.screenintel.ScreenCaptureService
import com.novadroid.screenintel.ScreenIntelligenceEngine
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ScreenIntelUiState(
    val latestCapture: ScreenCaptureResult? = null,
    val history: List<ScreenCaptureResult> = emptyList(),
    val accessibilityRunning: Boolean = false,
    val inspectionArmed: Boolean = false,
    val uiSnapshot: EphemeralUiSnapshot = EphemeralUiSnapshot(),
    val isAnalyzing: Boolean = false,
    val pendingConfirmation: ProposedAction? = null,
    val statusMessage: String? = null
)

@HiltViewModel
class ScreenIntelligenceViewModel @Inject constructor(
    private val engine: ScreenIntelligenceEngine,
    private val automationEngine: AutomationEngine
) : ViewModel() {

    private val latestCapture = MutableStateFlow<ScreenCaptureResult?>(null)
    private val isAnalyzing = MutableStateFlow(false)
    private val pendingAction = MutableStateFlow<ProposedAction?>(null)
    private val statusMsg = MutableStateFlow<String?>(null)

    init {
        viewModelScope.launch {
            ScreenCaptureService.captureState.collect { capState ->
                when (capState) {
                    is ScreenCaptureService.CaptureState.Captured -> {
                        analyzeBitmap(capState.bitmap, appLabel = "MediaProjection Screen")
                        ScreenCaptureService.resetState()
                    }
                    is ScreenCaptureService.CaptureState.Error -> {
                        statusMsg.value = capState.message
                        ScreenCaptureService.resetState()
                    }
                    ScreenCaptureService.CaptureState.Idle -> Unit
                }
            }
        }
    }

    val uiState: StateFlow<ScreenIntelUiState> = combine(
        latestCapture,
        engine.history,
        NovaAccessibilityService.serviceRunning,
        NovaAccessibilityService.inspectionArmed,
        NovaAccessibilityService.latestSnapshot,
        isAnalyzing,
        pendingAction,
        statusMsg
    ) { arr ->
        @Suppress("UNCHECKED_CAST")
        ScreenIntelUiState(
            latestCapture = arr[0] as ScreenCaptureResult?,
            history = arr[1] as List<ScreenCaptureResult>,
            accessibilityRunning = arr[2] as Boolean,
            inspectionArmed = arr[3] as Boolean,
            uiSnapshot = arr[4] as EphemeralUiSnapshot,
            isAnalyzing = arr[5] as Boolean,
            pendingConfirmation = arr[6] as ProposedAction?,
            statusMessage = arr[7] as String?
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), ScreenIntelUiState())

    fun analyzeBitmap(bitmap: Bitmap, appLabel: String = "Selected Screenshot") {
        viewModelScope.launch {
            isAnalyzing.value = true
            statusMsg.value = null
            when (val res = engine.analyzeBitmap(bitmap, consentGranted = true, appLabel = appLabel)) {
                is AppResult.Success -> {
                    latestCapture.value = res.data
                    statusMsg.value = "OCR extracted ${res.data.extractedText.length} characters."
                }
                is AppResult.Error -> statusMsg.value = res.message
            }
            isAnalyzing.value = false
        }
    }

    fun analyzePastedOrUiContent(appPackage: String, appLabel: String, text: String) {
        viewModelScope.launch {
            isAnalyzing.value = true
            statusMsg.value = null
            val snapshot = NovaAccessibilityService.latestSnapshot.value
            val uiNodes = if (snapshot.packageName == appPackage) snapshot.elements else emptyList()
            when (
                val res = engine.analyzeTextAndUi(
                    consentGranted = true,
                    appPackage = appPackage.ifBlank { "manual.input" },
                    appLabel = appLabel.ifBlank { "Screen Text" },
                    rawText = text,
                    uiElements = uiNodes
                )
            ) {
                is AppResult.Success -> {
                    latestCapture.value = res.data
                    statusMsg.value = "Analyzed ${res.data.screenType} successfully."
                }
                is AppResult.Error -> statusMsg.value = res.message
            }
            isAnalyzing.value = false
        }
    }

    fun inspectCurrentAccessibilitySnapshot() {
        val snap = NovaAccessibilityService.latestSnapshot.value
        if (snap.elements.isEmpty()) {
            statusMsg.value = "No UI nodes buffered. Enable Accessibility Service and toggle Armed Inspection."
            return
        }
        viewModelScope.launch {
            isAnalyzing.value = true
            when (
                val res = engine.analyzeTextAndUi(
                    consentGranted = true,
                    appPackage = snap.packageName,
                    appLabel = snap.packageName.substringAfterLast('.'),
                    rawText = "",
                    uiElements = snap.elements
                )
            ) {
                is AppResult.Success -> {
                    latestCapture.value = res.data
                    statusMsg.value = "Analyzed ${snap.elements.size} UI elements from ${snap.packageName}."
                }
                is AppResult.Error -> statusMsg.value = res.message
            }
            isAnalyzing.value = false
        }
    }

    fun toggleInspectionArmed(armed: Boolean) {
        NovaAccessibilityService.setInspectionArmed(armed)
    }

    fun saveSelectedToMemory(capture: ScreenCaptureResult, selectedItems: List<String>, title: String) {
        viewModelScope.launch {
            val saved = engine.saveCaptureToMemory(capture, selectedItems, title)
            latestCapture.value = capture.copy(savedMemoryId = saved.id)
            statusMsg.value = "Saved '${saved.title}' to Long-Term Memory."
        }
    }

    fun selectHistoryItem(item: ScreenCaptureResult) {
        latestCapture.value = item
    }

    fun requestAction(action: ProposedAction) {
        pendingAction.value = action
    }

    fun dismissAction() {
        pendingAction.value = null
    }

    fun confirmAction() {
        val act = pendingAction.value ?: return
        pendingAction.value = null
        viewModelScope.launch {
            when (val res = automationEngine.executeAction(act, confirmedByUser = true)) {
                is AppResult.Success -> statusMsg.value = res.data
                is AppResult.Error -> statusMsg.value = res.message
            }
        }
    }
}
