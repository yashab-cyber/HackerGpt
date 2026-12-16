package com.novadroid.featuresettings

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
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material.icons.outlined.Delete
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.core.model.CloudProviderKind
import com.novadroid.core.model.RoutingMode
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.NovaColors
import com.novadroid.uicomponents.StatusPill

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ModelManagerScreen(
    viewModel: ModelManagerViewModel = hiltViewModel()
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    var localEndpointDraft by remember(state.prefs.localEndpointUrl) {
        mutableStateOf(state.prefs.localEndpointUrl)
    }

    val localModels = state.models.filter { it.isLocal }
    val cloudModels = state.models.filter { !it.isLocal }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            Text(
                text = "AI Model Manager",
                style = MaterialTheme.typography.headlineLarge
            )
            Text(
                text = "Hybrid routing, on-device GGUF models, cloud providers & token telemetry",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        item {
            GlassCard(highlighted = true) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("Offline Mode", style = MaterialTheme.typography.titleMedium)
                        Text(
                            text = if (state.prefs.offlineMode) "Strict local-only execution enabled" else "Hybrid Local + Cloud routing active",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    Switch(
                        checked = state.prefs.offlineMode,
                        onCheckedChange = viewModel::setOfflineMode
                    )
                }

                Spacer(Modifier.height(12.dp))
                Text("Hybrid Routing Strategy", style = MaterialTheme.typography.labelMedium)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    RoutingMode.entries.forEach { mode ->
                        FilterChip(
                            selected = state.prefs.routingMode == mode,
                            onClick = { viewModel.setRoutingMode(mode) },
                            label = { Text(mode.name.replace('_', ' ')) }
                        )
                    }
                }

                Spacer(Modifier.height(12.dp))
                Text("Preferred Cloud Provider", style = MaterialTheme.typography.labelMedium)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    CloudProviderKind.entries.forEach { provider ->
                        FilterChip(
                            selected = state.prefs.preferredCloudProvider == provider,
                            onClick = { viewModel.setCloudProvider(provider) },
                            label = { Text(provider.name.replace('_', ' ')) }
                        )
                    }
                }
            }
        }

        item {
            GlassCard {
                Text("Token & Usage Telemetry", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    MetricBlock("Requests", "${state.usage.totalRequests}")
                    MetricBlock("Local", "${state.usage.localRequests}")
                    MetricBlock("Cloud", "${state.usage.cloudRequests}")
                    MetricBlock("Tokens", "${state.usage.totalTokens}")
                    MetricBlock("Avg ms", "${state.usage.avgLatencyMs}")
                }
            }
        }

        item {
            GlassCard {
                Text("Local Inference Runtime (Ollama / llama.cpp)", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    OutlinedTextField(
                        value = localEndpointDraft,
                        onValueChange = { localEndpointDraft = it },
                        label = { Text("Local Server Endpoint") },
                        singleLine = true,
                        modifier = Modifier.weight(1f)
                    )
                    Button(onClick = { viewModel.setLocalEndpointUrl(localEndpointDraft) }) {
                        Text("Save")
                    }
                }
            }
        }

        item {
            Text("Local On-Device Models", style = MaterialTheme.typography.titleMedium)
        }

        items(localModels, key = { it.id }) { model ->
            val dl = state.downloads[model.id]
            GlassCard(highlighted = model.isActive) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text(model.displayName, style = MaterialTheme.typography.titleMedium)
                        Text(
                            text = "${model.parameterSize} • ${model.quantization} • ${model.sizeMb} MB",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    if (model.isActive) {
                        StatusPill("ACTIVE", MaterialTheme.colorScheme.tertiary)
                    }
                }

                if (dl?.isDownloading == true) {
                    Spacer(Modifier.height(8.dp))
                    LinearProgressIndicator(
                        progress = { dl.progress },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("${(dl.progress * 100).toInt()}% downloaded", style = MaterialTheme.typography.labelMedium)
                        IconButton(onClick = { viewModel.cancelDownload(model.id) }) {
                            Icon(Icons.Outlined.Close, contentDescription = "Cancel Download")
                        }
                    }
                } else if (!dl?.errorMessage.isNullOrBlank()) {
                    Spacer(Modifier.height(6.dp))
                    Text(
                        text = dl?.errorMessage.orEmpty(),
                        color = MaterialTheme.colorScheme.error,
                        style = MaterialTheme.typography.labelMedium
                    )
                }

                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (model.isDownloaded) {
                        Button(
                            onClick = { viewModel.activateModel(model.id) },
                            enabled = !model.isActive
                        ) {
                            Icon(Icons.Outlined.CheckCircle, contentDescription = null)
                            Spacer(Modifier.padding(4.dp))
                            Text(if (model.isActive) "Selected" else "Use Model")
                        }
                        if (model.downloadUrl.isNotBlank()) {
                            OutlinedButton(onClick = { viewModel.deleteDownloadedModel(model.id) }) {
                                Icon(Icons.Outlined.Delete, contentDescription = null)
                                Spacer(Modifier.padding(4.dp))
                                Text("Delete")
                            }
                        }
                    } else if (model.downloadUrl.isNotBlank()) {
                        OutlinedButton(onClick = { viewModel.downloadModel(model) }) {
                            Icon(Icons.Outlined.Download, contentDescription = null)
                            Spacer(Modifier.padding(4.dp))
                            Text("Download GGUF")
                        }
                    }
                }
            }
        }

        item {
            Text("Cloud AI Models", style = MaterialTheme.typography.titleMedium)
        }

        items(cloudModels, key = { it.id }) { model ->
            GlassCard(highlighted = model.isActive) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text(model.displayName, style = MaterialTheme.typography.titleMedium)
                        Text(
                            text = "Provider: ${model.provider.uppercase()} • ${model.capabilities.joinToString(", ")}",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    if (model.isActive) {
                        StatusPill("ACTIVE", NovaColors.CyanNeural)
                    } else {
                        OutlinedButton(onClick = { viewModel.activateModel(model.id) }) {
                            Text("Select")
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun MetricBlock(label: String, value: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        Text(label, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}
