package com.novadroid.app.ui.chat

import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.Send
import androidx.compose.material.icons.automirrored.outlined.VolumeUp
import androidx.compose.material.icons.outlined.Bolt
import androidx.compose.material.icons.outlined.DeleteSweep
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material.icons.outlined.Mic
import androidx.compose.material.icons.outlined.MicOff
import androidx.compose.material.icons.outlined.ScreenshotMonitor
import androidx.compose.material.icons.outlined.StopCircle
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.core.model.ChatMessage
import com.novadroid.core.model.ChatMessageRole
import com.novadroid.core.model.RouteTarget
import com.novadroid.uicomponents.ActionConfirmationDialog
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.NeuralPulseOrb
import com.novadroid.uicomponents.NovaColors
import com.novadroid.uicomponents.StatusPill
import com.novadroid.voice.SttState

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun HomeChatScreen(
    onOpenScreenIntel: () -> Unit,
    viewModel: HomeChatViewModel = hiltViewModel()
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    var inputText by remember { mutableStateOf("") }
    val listState = rememberLazyListState()

    val micPermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) viewModel.startOrStopVoiceInput()
    }

    LaunchedEffect(state.messages.size) {
        if (state.messages.isNotEmpty()) {
            listState.animateScrollToItem(state.messages.lastIndex)
        }
    }

    state.pendingConfirmation?.let { action ->
        ActionConfirmationDialog(
            action = action,
            onConfirm = viewModel::confirmAndExecuteAction,
            onDismiss = viewModel::dismissActionConfirmation
        )
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 14.dp, vertical = 10.dp)
    ) {
        // Header bar
        GlassCard(highlighted = true) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    NeuralPulseOrb(
                        active = state.isThinking || state.sttState is SttState.Listening || state.isSpeaking,
                        isOffline = state.prefs.offlineMode || !state.isOnline
                    )
                    Column {
                        Text("NovaDroid AI", style = MaterialTheme.typography.titleMedium)
                        Text(
                            text = if (state.prefs.offlineMode || !state.isOnline) {
                                "Offline • ${state.prefs.activeLocalModelId}"
                            } else {
                                "${state.prefs.routingMode.name} • Hybrid Core"
                            },
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = onOpenScreenIntel) {
                        Icon(Icons.Outlined.ScreenshotMonitor, contentDescription = "Screen Intelligence")
                    }
                    if (state.isSpeaking) {
                        IconButton(onClick = viewModel::interruptVoicePlayback) {
                            Icon(
                                Icons.Outlined.StopCircle,
                                contentDescription = "Interrupt Speech",
                                tint = MaterialTheme.colorScheme.error
                            )
                        }
                    }
                    IconButton(onClick = viewModel::clearConversation) {
                        Icon(Icons.Outlined.DeleteSweep, contentDescription = "New Chat")
                    }
                }
            }
            Spacer(Modifier.height(6.dp))
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(
                    selected = state.privacySensitiveMode,
                    onClick = viewModel::togglePrivacyMode,
                    leadingIcon = { Icon(Icons.Outlined.Lock, contentDescription = null) },
                    label = { Text(if (state.privacySensitiveMode) "Strict Local Turn" else "Standard Hybrid") }
                )
                FilterChip(
                    selected = state.prefs.offlineMode,
                    onClick = viewModel::toggleOfflineMode,
                    label = { Text(if (state.prefs.offlineMode) "Offline ON" else "Offline OFF") }
                )
            }
        }

        if (state.isThinking) {
            Spacer(Modifier.height(6.dp))
            LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
        }

        state.statusBanner?.let { msg ->
            Spacer(Modifier.height(6.dp))
            Surface(
                shape = RoundedCornerShape(12.dp),
                color = MaterialTheme.colorScheme.primaryContainer,
                modifier = Modifier.fillMaxWidth()
            ) {
                Text(
                    text = msg,
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                    modifier = Modifier.padding(10.dp)
                )
            }
        }

        Spacer(Modifier.height(8.dp))

        // Message list
        LazyColumn(
            state = listState,
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            if (state.messages.isEmpty()) {
                item {
                    GlassCard {
                        Text("Ready to assist", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            text = "Ask about saved memories, summarize your screen, schedule reminders, or trigger Android actions safely.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                        Spacer(Modifier.height(10.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            listOf(
                                "Remember my passport expires on 2029-05-12",
                                "Remind me to review project notes",
                                "Open Android Wi-Fi settings"
                            ).forEach { prompt ->
                                AssistChip(
                                    onClick = { viewModel.sendQuery(prompt) },
                                    label = { Text(prompt) }
                                )
                            }
                        }
                    }
                }
            }

            items(state.messages, key = { it.id }) { msg ->
                ChatMessageBubble(
                    message = msg,
                    onSpeak = { viewModel.speakMessage(msg.content) },
                    onActionClick = viewModel::requestActionConfirmation
                )
            }
        }

        // Live STT banner
        when (val stt = state.sttState) {
            is SttState.Listening -> {
                Text("Listening...", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
            }
            is SttState.Partial -> {
                Text("Heard: ${stt.text}", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
            }
            is SttState.PermissionRequired -> {
                OutlinedButton(
                    onClick = { micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO) },
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Grant Microphone Permission for Voice Chat")
                }
            }
            is SttState.Error -> {
                Text(stt.message, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.error)
            }
            else -> Unit
        }

        Spacer(Modifier.height(6.dp))

        // Input bar
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            IconButton(
                onClick = {
                    if (state.sttState is SttState.PermissionRequired) {
                        micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                    } else {
                        viewModel.startOrStopVoiceInput()
                    }
                }
            ) {
                val listening = state.sttState is SttState.Listening || state.sttState is SttState.Partial
                Icon(
                    imageVector = if (listening) Icons.Outlined.MicOff else Icons.Outlined.Mic,
                    contentDescription = "Voice Input",
                    tint = if (listening) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary
                )
            }

            OutlinedTextField(
                value = inputText,
                onValueChange = { inputText = it },
                placeholder = { Text("Ask NovaDroid or give an instruction...") },
                maxLines = 4,
                modifier = Modifier.weight(1f)
            )

            Button(
                onClick = {
                    val toSend = inputText
                    inputText = ""
                    viewModel.sendQuery(toSend)
                },
                enabled = inputText.isNotBlank() && !state.isThinking
            ) {
                Icon(Icons.AutoMirrored.Outlined.Send, contentDescription = "Send")
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ChatMessageBubble(
    message: ChatMessage,
    onSpeak: () -> Unit,
    onActionClick: (com.novadroid.core.model.ProposedAction) -> Unit
) {
    val isUser = message.role == ChatMessageRole.USER
    GlassCard(highlighted = !isUser) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = if (isUser) "You" else "NovaDroid",
                style = MaterialTheme.typography.labelMedium,
                color = if (isUser) MaterialTheme.colorScheme.secondary else MaterialTheme.colorScheme.primary
            )
            if (!isUser) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    StatusPill(
                        label = "${message.routeTarget.name} • ${message.modelUsed}",
                        color = if (message.routeTarget == RouteTarget.LOCAL) {
                            MaterialTheme.colorScheme.tertiary
                        } else {
                            NovaColors.CyanNeural
                        }
                    )
                    IconButton(onClick = onSpeak) {
                        Icon(Icons.AutoMirrored.Outlined.VolumeUp, contentDescription = "Read aloud")
                    }
                }
            }
        }

        Spacer(Modifier.height(4.dp))
        Text(text = message.content, style = MaterialTheme.typography.bodyMedium)

        if (!isUser && message.memoryCitations.isNotEmpty()) {
            Spacer(Modifier.height(8.dp))
            Text("Memory Citations:", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                message.memoryCitations.forEach { cite ->
                    StatusPill(label = cite, color = MaterialTheme.colorScheme.secondary)
                }
            }
        }

        if (!isUser && message.proposedActions.isNotEmpty()) {
            Spacer(Modifier.height(8.dp))
            Text("Suggested Device Actions:", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                message.proposedActions.forEach { action ->
                    OutlinedButton(onClick = { onActionClick(action) }) {
                        Icon(Icons.Outlined.Bolt, contentDescription = null)
                        Spacer(Modifier.padding(2.dp))
                        Text(action.label)
                    }
                }
            }
        }

        if (!isUser && message.latencyMs > 0) {
            Spacer(Modifier.height(6.dp))
            Text(
                text = "${message.routeReason} • ${message.latencyMs}ms • ${message.tokensUsed} tok",
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    }
}
