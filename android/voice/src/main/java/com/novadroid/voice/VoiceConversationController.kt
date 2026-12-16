package com.novadroid.voice

import com.novadroid.core.model.VoiceConfig
import com.novadroid.database.NovaPreferencesDataStore
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.first
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Coordinates Speech-to-Text, Text-to-Speech, conversation interruption (barge-in),
 * and explicit foreground wake-phrase matching (never covert background recording).
 */
@Singleton
class VoiceConversationController @Inject constructor(
    private val sttManager: SpeechToTextManager,
    private val ttsManager: TextToSpeechManager,
    private val preferencesDataStore: NovaPreferencesDataStore
) {
    val sttState: StateFlow<SttState> = sttManager.state
    val isSpeaking: StateFlow<Boolean> = ttsManager.isSpeaking

    fun initializeVoice() {
        ttsManager.initialize()
    }

    suspend fun startVoiceTurn(onTranscript: (String) -> Unit) {
        // Conversation interruption: immediately halt active TTS playback on mic tap
        if (ttsManager.isSpeaking.value) {
            ttsManager.interrupt()
        }
        val config = preferencesDataStore.preferences.first().voiceConfig
        sttManager.startListening(config.languageTag) { rawTranscript ->
            val stripped = stripWakePhraseIfEnabled(rawTranscript, config)
            onTranscript(stripped)
        }
    }

    fun interruptPlayback() {
        ttsManager.interrupt()
    }

    fun stopListening() {
        sttManager.stopListening()
    }

    suspend fun speakReplyIfEnabled(replyText: String, forceSpeak: Boolean = false) {
        val config = preferencesDataStore.preferences.first().voiceConfig
        if (forceSpeak || config.autoSpeakReplies) {
            ttsManager.speak(replyText, config)
        }
    }

    fun stripWakePhraseIfEnabled(transcript: String, config: VoiceConfig): String {
        if (!config.wakePhraseEnabled) return transcript
        val phrase = config.wakePhrase.trim()
        if (phrase.isBlank()) return transcript
        return if (transcript.startsWith(phrase, ignoreCase = true)) {
            transcript.drop(phrase.length).trim(' ', ',', ':')
        } else {
            transcript
        }
    }
}
