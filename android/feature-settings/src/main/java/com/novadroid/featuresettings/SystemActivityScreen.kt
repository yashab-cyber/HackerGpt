package com.novadroid.featuresettings

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.NovaColors
import com.novadroid.uicomponents.StatusPill
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@Composable
fun SystemActivityScreen(
    viewModel: SystemActivityViewModel = hiltViewModel()
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val formatter = SimpleDateFormat("MMM dd HH:mm:ss", Locale.getDefault())

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Text("System Activity Dashboard", style = MaterialTheme.typography.headlineLarge)
            Text(
                text = "Auditable history of AI routing, screen consent, and Android automation",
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
                    StatusPill(
                        label = if (state.isOnline) "NETWORK ONLINE" else "OFFLINE MODE",
                        color = if (state.isOnline) MaterialTheme.colorScheme.tertiary else NovaColors.AmberWarn
                    )
                    StatusPill(
                        label = if (state.wsConnected) "BACKEND WS LIVE" else "ON-DEVICE CORE",
                        color = MaterialTheme.colorScheme.primary
                    )
                }
                Spacer(Modifier.height(12.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    DashStat("Memories", "${state.memoryCount}")
                    DashStat("Screens", "${state.screenCount}")
                    DashStat("Projects", "${state.projectCount}")
                    DashStat("AI Runs", "${state.aiRequestCount}")
                    DashStat("Tokens", "${state.totalTokens}")
                }
            }
        }

        item {
            Text("Auditable Action Log", style = MaterialTheme.typography.titleMedium)
        }

        if (state.auditLogs.isEmpty()) {
            item {
                GlassCard {
                    Text(
                        text = "No activity recorded yet. Every AI route, screen OCR session, and automation action appears here.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }
        }

        items(state.auditLogs, key = { it.id }) { entry ->
            val riskColor = when (entry.riskLevel) {
                ActionRiskLevel.LOW -> MaterialTheme.colorScheme.tertiary
                ActionRiskLevel.MEDIUM -> NovaColors.AmberWarn
                ActionRiskLevel.HIGH, ActionRiskLevel.SENSITIVE -> MaterialTheme.colorScheme.error
            }
            GlassCard {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "${entry.category.uppercase()} • ${entry.actionType}",
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.Bold
                    )
                    StatusPill(entry.status.uppercase(), riskColor)
                }
                Spacer(Modifier.height(4.dp))
                if (entry.target.isNotBlank()) {
                    Text("Target: ${entry.target}", style = MaterialTheme.typography.bodyMedium)
                }
                Text(
                    text = entry.details,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(Modifier.height(4.dp))
                Text(
                    text = "${formatter.format(Date(entry.timestamp))} • Confirmed: ${entry.confirmedByUser}",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }
    }
}

@Composable
private fun DashStat(label: String, value: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        Text(label, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}
