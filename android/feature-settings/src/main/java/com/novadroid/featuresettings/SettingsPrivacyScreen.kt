package com.novadroid.featuresettings

import android.Manifest
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.DeleteForever
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.core.model.AppThemeMode
import com.novadroid.core.model.CloudProviderKind
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.StatusPill

@Composable
fun SettingsPrivacyScreen(
    viewModel: SettingsPrivacyViewModel = hiltViewModel()
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val context = LocalContext.current

    var openAiInput by remember { mutableStateOf("") }
    var anthropicInput by remember { mutableStateOf("") }
    var geminiInput by remember { mutableStateOf("") }
    var backendUrlInput by remember(state.prefs.backendBaseUrl) { mutableStateOf(state.prefs.backendBaseUrl) }
    var backendTokenInput by remember { mutableStateOf("") }
    var excludedAppsInput by remember(state.prefs.excludedPackages) {
        mutableStateOf(state.prefs.excludedPackages.joinToString(", "))
    }
    var showWipeDialog by remember { mutableStateOf(false) }

    val runtimePermLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) {
        viewModel.refreshPermissions()
    }

    LaunchedEffect(Unit) {
        viewModel.refreshPermissions()
    }

    if (showWipeDialog) {
        AlertDialog(
            onDismissRequest = { showWipeDialog = false },
            icon = { Icon(Icons.Outlined.DeleteForever, contentDescription = null, tint = MaterialTheme.colorScheme.error) },
            title = { Text("Delete All Local Data?") },
            text = {
                Text("This permanently erases all local memories, Knowledge Graph links, chat logs, screen captures, projects, downloaded models, and encrypted API keys.")
            },
            confirmButton = {
                Button(
                    colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error),
                    onClick = {
                        viewModel.deleteAllLocalData()
                        showWipeDialog = false
                    }
                ) {
                    Text("Wipe Everything")
                }
            },
            dismissButton = {
                OutlinedButton(onClick = { showWipeDialog = false }) { Text("Cancel") }
            }
        )
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            Text("Settings & Privacy", style = MaterialTheme.typography.headlineLarge)
            Text(
                text = "Encrypted credentials, transparent permissions, voice tuning & privacy controls",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        state.statusMessage?.let { msg ->
            item {
                GlassCard(highlighted = true) {
                    Text(msg, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }

        // Theme selection
        item {
            GlassCard {
                Text("Appearance Theme", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    AppThemeMode.entries.forEach { mode ->
                        FilterChip(
                            selected = state.prefs.themeMode == mode,
                            onClick = { viewModel.setThemeMode(mode) },
                            label = { Text(mode.name) }
                        )
                    }
                }
            }
        }

        // Permission Dashboard
        item {
            GlassCard {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Application Permission Dashboard", style = MaterialTheme.typography.titleMedium)
                    OutlinedButton(onClick = {
                        val perms = mutableListOf(Manifest.permission.RECORD_AUDIO)
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                            perms += Manifest.permission.POST_NOTIFICATIONS
                        }
                        runtimePermLauncher.launch(perms.toTypedArray())
                    }) {
                        Text("Request Core")
                    }
                }
                Spacer(Modifier.height(8.dp))
                state.permissions.forEach { perm ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 6.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(Modifier.weight(1f)) {
                            Text(perm.title, style = MaterialTheme.typography.bodyMedium)
                            Text(
                                text = perm.description,
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                        Column(horizontalAlignment = Alignment.End) {
                            StatusPill(
                                label = if (perm.granted) "GRANTED" else "OFF",
                                color = if (perm.granted) MaterialTheme.colorScheme.tertiary else MaterialTheme.colorScheme.onSurfaceVariant
                            )
                            if (!perm.granted) {
                                OutlinedButton(
                                    onClick = {
                                        val intent = when (perm.key) {
                                            "accessibility" -> Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)
                                            "notification_listener" -> Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)
                                            "exact_alarm" -> if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                                                Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM)
                                            } else Intent(Settings.ACTION_SETTINGS)
                                            else -> Intent(
                                                Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                                Uri.fromParts("package", context.packageName, null)
                                            )
                                        }.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                        runCatching { context.startActivity(intent) }
                                    },
                                    modifier = Modifier.padding(top = 4.dp)
                                ) {
                                    Text("Open")
                                }
                            }
                        }
                    }
                }
            }
        }

        // Encrypted API Keys
        item {
            GlassCard {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Icon(Icons.Outlined.Lock, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                    Text("Encrypted Cloud API Keys (AES-256)", style = MaterialTheme.typography.titleMedium)
                }
                Spacer(Modifier.height(10.dp))

                ApiKeyRow(
                    title = "OpenAI Key (${state.maskedKeys[CloudProviderKind.OPENAI] ?: "Not set"})",
                    value = openAiInput,
                    onValueChange = { openAiInput = it },
                    onSave = {
                        viewModel.saveApiKey(CloudProviderKind.OPENAI, openAiInput)
                        openAiInput = ""
                    }
                )
                Spacer(Modifier.height(8.dp))
                ApiKeyRow(
                    title = "Anthropic Key (${state.maskedKeys[CloudProviderKind.ANTHROPIC] ?: "Not set"})",
                    value = anthropicInput,
                    onValueChange = { anthropicInput = it },
                    onSave = {
                        viewModel.saveApiKey(CloudProviderKind.ANTHROPIC, anthropicInput)
                        anthropicInput = ""
                    }
                )
                Spacer(Modifier.height(8.dp))
                ApiKeyRow(
                    title = "Gemini Key (${state.maskedKeys[CloudProviderKind.GEMINI] ?: "Not set"})",
                    value = geminiInput,
                    onValueChange = { geminiInput = it },
                    onSave = {
                        viewModel.saveApiKey(CloudProviderKind.GEMINI, geminiInput)
                        geminiInput = ""
                    }
                )
            }
        }

        // Voice settings
        item {
            val vc = state.prefs.voiceConfig
            GlassCard {
                Text("Voice Intelligence Settings", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                Text("TTS Speech Rate: ${"%.2f".format(vc.speechRate)}x", style = MaterialTheme.typography.labelMedium)
                Slider(
                    value = vc.speechRate,
                    onValueChange = { viewModel.updateVoiceConfig(vc.copy(speechRate = it)) },
                    valueRange = 0.6f..1.6f
                )
                Text("TTS Pitch: ${"%.2f".format(vc.pitch)}x", style = MaterialTheme.typography.labelMedium)
                Slider(
                    value = vc.pitch,
                    onValueChange = { viewModel.updateVoiceConfig(vc.copy(pitch = it)) },
                    valueRange = 0.6f..1.5f
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Auto-Speak Assistant Replies")
                    Switch(
                        checked = vc.autoSpeakReplies,
                        onCheckedChange = { viewModel.updateVoiceConfig(vc.copy(autoSpeakReplies = it)) }
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("Foreground Wake-Phrase Strip ('${vc.wakePhrase}')")
                        Text(
                            "Opt-in only while voice session is open; never records covertly",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    Switch(
                        checked = vc.wakePhraseEnabled,
                        onCheckedChange = { viewModel.updateVoiceConfig(vc.copy(wakePhraseEnabled = it)) }
                    )
                }
            }
        }

        // Screen Privacy & Backend Sync
        item {
            GlassCard {
                Text("Screen Privacy & Backend Sync", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("Allow Cloud Screen Analysis")
                        Text(
                            "Disabled by default: keeps OCR screen text strictly on-device",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    Switch(
                        checked = state.prefs.allowCloudScreenUpload,
                        onCheckedChange = viewModel::setAllowCloudScreenUpload
                    )
                }
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = excludedAppsInput,
                    onValueChange = { excludedAppsInput = it },
                    label = { Text("Excluded App Packages (comma-separated)") },
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(6.dp))
                OutlinedButton(onClick = { viewModel.updateExcludedPackages(excludedAppsInput) }) {
                    Text("Update Excluded Apps")
                }

                Spacer(Modifier.height(12.dp))
                OutlinedTextField(
                    value = backendUrlInput,
                    onValueChange = { backendUrlInput = it },
                    label = { Text("FastAPI Backend URL") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(6.dp))
                OutlinedTextField(
                    value = backendTokenInput,
                    onValueChange = { backendTokenInput = it },
                    label = { Text("Backend Bearer Token (${state.maskedBackendToken})") },
                    visualTransformation = PasswordVisualTransformation(),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(
                        onClick = {
                            viewModel.saveBackendConfig(
                                backendUrlInput,
                                backendTokenInput,
                                !state.prefs.backendSyncEnabled
                            )
                            backendTokenInput = ""
                        }
                    ) {
                        Text(if (state.prefs.backendSyncEnabled) "Reconnect / Toggle Off" else "Connect & Sync")
                    }
                    StatusPill(
                        label = if (state.wsConnected) "WS LIVE" else "LOCAL ONLY",
                        color = if (state.wsConnected) MaterialTheme.colorScheme.tertiary else MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }
        }

        // Danger Zone: Delete all data
        item {
            GlassCard {
                Text("Data Sovereignty & Erase", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(6.dp))
                Text(
                    text = "Permanently wipe all memories, chats, knowledge graphs, credentials, and downloaded models stored on this device.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(Modifier.height(10.dp))
                Button(
                    colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error),
                    onClick = { showWipeDialog = true }
                ) {
                    Icon(Icons.Outlined.DeleteForever, contentDescription = null)
                    Spacer(Modifier.padding(4.dp))
                    Text("Delete All Local Data")
                }
            }
        }
    }
}

@Composable
private fun ApiKeyRow(
    title: String,
    value: String,
    onValueChange: (String) -> Unit,
    onSave: () -> Unit
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        OutlinedTextField(
            value = value,
            onValueChange = onValueChange,
            label = { Text(title) },
            visualTransformation = PasswordVisualTransformation(),
            singleLine = true,
            modifier = Modifier.weight(1f)
        )
        Button(onClick = onSave) {
            Text("Save")
        }
    }
}
