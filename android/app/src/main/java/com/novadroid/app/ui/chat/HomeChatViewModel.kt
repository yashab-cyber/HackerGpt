package com.novadroid.app.ui.chat

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.aiengine.HybridAiRouter
import com.novadroid.automation.AutomationEngine
import com.novadroid.core.common.AppResult
import com.novadroid.core.model.ChatMessage
import com.novadroid.core.model.ChatMessageRole
import com.novadroid.core.model.ProposedAction
import com.novadroid.core.model.RouteTarget
import com.novadroid.core.model.RoutingMode
import com.novadroid.database.ChatDao
import com.novadroid.database.NovaPreferencesDataStore
import com.novadroid.database.NovaUserPreferences
import com.novadroid.networking.ConnectivityMonitor
import com.novadroid.voice.SttState
import com.novadroid.voice.VoiceConversationController
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.serialization.json.Json
import javax.inject.Inject

data class HomeChatUiState(
    val messages: List<ChatMessage> = emptyList(),
    val isThinking: Boolean = false,
    val isOnline: Boolean = true,
    val prefs: NovaUserPreferences = NovaUserPreferences(),
    val sttState: SttState = SttState.Idle,
    val isSpeaking: Boolean = false,
    val privacySensitiveMode: Boolean = false,
    val pendingConfirmation: ProposedAction? = null,
    val statusBanner: String? = null
)

@HiltViewModel
class HomeChatViewModel @Inject constructor(
    private val router: HybridAiRouter,
    private val chatDao: ChatDao,
    private val automationEngine: AutomationEngine,
    private val voiceController: VoiceConversationController,
    private val preferencesDataStore: NovaPreferencesDataStore,
    connectivityMonitor: ConnectivityMonitor,
    private val json: Json
) : ViewModel() {

    private val conversationId = "default_session"
    private val isThinking = MutableStateFlow(false)
    private val privacyMode = MutableStateFlow(false)
    private val pendingAction = MutableStateFlow<ProposedAction?>(null)
    private val banner = MutableStateFlow<String?>(null)

    init {
        voiceController.initializeVoice()
    }

    val uiState: StateFlow<HomeChatUiState> = combine(
        chatDao.observeMessages(conversationId),
        isThinking,
        connectivityMonitor.isOnline,
        preferencesDataStore.preferences,
        voiceController.sttState,
        voiceController.isSpeaking,
        privacyMode,
        pendingAction,
        banner
    ) { arr ->
        @Suppress("UNCHECKED_CAST")
        val entities = arr[0] as List<com.novadroid.database.ChatMessageEntity>
        val thinking = arr[1] as Boolean
        val online = arr[2] as Boolean
        val prefs = arr[3] as NovaUserPreferences
        val stt = arr[4] as SttState
        val speaking = arr[5] as Boolean
        val priv = arr[6] as Boolean
        val pending = arr[7] as ProposedAction?
        val status = arr[8] as String?

        val domainMsgs = entities.map { e ->
            ChatMessage(
                id = e.id,
                conversationId = e.conversationId,
                role = runCatching { ChatMessageRole.valueOf(e.role) }.getOrDefault(ChatMessageRole.USER),
                content = e.content,
                modelUsed = e.modelUsed,
                routeTarget = runCatching { RouteTarget.valueOf(e.routeTarget) }.getOrDefault(RouteTarget.LOCAL),
                routeReason = e.routeReason,
                memoryCitations = runCatching { json.decodeFromString<List<String>>(e.memoryCitationsJson) }.getOrDefault(emptyList()),
                knowledgeLinks = runCatching { json.decodeFromString<List<String>>(e.knowledgeLinksJson) }.getOrDefault(emptyList()),
                proposedActions = runCatching { json.decodeFromString<List<ProposedAction>>(e.proposedActionsJson) }.getOrDefault(emptyList()),
                latencyMs = e.latencyMs,
                tokensUsed = e.tokensUsed,
                timestamp = e.timestamp
            )
        }

        HomeChatUiState(
            messages = domainMsgs,
            isThinking = thinking,
            isOnline = online,
            prefs = prefs,
            sttState = stt,
            isSpeaking = speaking,
            privacySensitiveMode = priv,
            pendingConfirmation = pending,
            statusBanner = status
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), HomeChatUiState())

    fun sendQuery(text: String) {
        val trimmed = text.trim()
        if (trimmed.isEmpty() || isThinking.value) return
        viewModelScope.launch {
            isThinking.value = true
            banner.value = null
            try {
                val reply = router.sendMessage(
                    conversationId = conversationId,
                    userMessage = trimmed,
                    privacySensitive = privacyMode.value
                )
                voiceController.speakReplyIfEnabled(reply.content)
            } catch (t: Throwable) {
                banner.value = t.message ?: "Unable to process message"
            } finally {
                isThinking.value = false
            }
        }
    }

    fun togglePrivacyMode() {
        privacyMode.value = !privacyMode.value
    }

    fun toggleOfflineMode() {
        viewModelScope.launch {
            val next = !uiState.value.prefs.offlineMode
            preferencesDataStore.setOfflineMode(next)
            if (next) preferencesDataStore.setRoutingMode(RoutingMode.OFFLINE)
            else preferencesDataStore.setRoutingMode(RoutingMode.AUTO)
        }
    }

    fun startOrStopVoiceInput() {
        val current = voiceController.sttState.value
        if (current is SttState.Listening || current is SttState.Partial) {
            voiceController.stopListening()
            return
        }
        viewModelScope.launch {
            voiceController.startVoiceTurn { transcript ->
                if (transcript.isNotBlank()) {
                    sendQuery(transcript)
                }
            }
        }
    }

    fun interruptVoicePlayback() {
        voiceController.interruptPlayback()
    }

    fun speakMessage(text: String) {
        viewModelScope.launch {
            voiceController.speakReplyIfEnabled(text, forceSpeak = true)
        }
    }

    fun requestActionConfirmation(action: ProposedAction) {
        pendingAction.value = action
    }

    fun dismissActionConfirmation() {
        pendingAction.value = null
    }

    fun confirmAndExecuteAction() {
        val action = pendingAction.value ?: return
        pendingAction.value = null
        viewModelScope.launch {
            when (val res = automationEngine.executeAction(action, confirmedByUser = true)) {
                is AppResult.Success -> banner.value = res.data
                is AppResult.Error -> banner.value = res.message
            }
        }
    }

    fun clearConversation() {
        viewModelScope.launch {
            chatDao.deleteConversation(conversationId)
            banner.value = "Started a fresh conversation context"
        }
    }
}
