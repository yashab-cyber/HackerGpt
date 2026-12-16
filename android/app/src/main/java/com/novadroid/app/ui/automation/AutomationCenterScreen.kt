package com.novadroid.app.ui.automation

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
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.PlayArrow
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import com.novadroid.uicomponents.ActionConfirmationDialog
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.StatusPill

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun AutomationCenterScreen(
    viewModel: AutomationCenterViewModel = hiltViewModel()
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()

    var selectedType by remember { mutableStateOf(ActionType.OPEN_APP) }
    var targetInput by remember { mutableStateOf("") }
    var extraParamInput by remember { mutableStateOf("") }

    state.pendingAction?.let { action ->
        ActionConfirmationDialog(
            action = action,
            onConfirm = viewModel::confirmPendingAction,
            onDismiss = viewModel::dismissPending
        )
    }

    state.pendingWorkflow?.let { plan ->
        val summaryAction = viewModel.buildQuickAction(
            type = ActionType.MULTI_STEP_WORKFLOW,
            label = "Run Workflow '${plan.name}' (${plan.steps.size} steps)",
            target = plan.steps.joinToString(" -> ") { it.action.label },
            params = mapOf("steps" to plan.steps.size.toString()),
            risk = ActionRiskLevel.SENSITIVE
        )
        ActionConfirmationDialog(
            action = summaryAction,
            onConfirm = viewModel::confirmAndRunWorkflow,
            onDismiss = viewModel::dismissPending
        )
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            Text("Automation Center", style = MaterialTheme.typography.headlineLarge)
            Text(
                text = "Confirmation-gated Android actions, multi-step workflows & notification control",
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

        // Action builder
        item {
            GlassCard(highlighted = true) {
                Text("Execute or Queue Action", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    listOf(
                        ActionType.OPEN_APP,
                        ActionType.OPEN_SETTINGS,
                        ActionType.CREATE_REMINDER,
                        ActionType.LAUNCH_WEBSITE,
                        ActionType.COPY_TEXT,
                        ActionType.SHARE_INFO,
                        ActionType.DRAFT_MESSAGE,
                        ActionType.MANAGE_NOTIFICATIONS
                    ).forEach { type ->
                        FilterChip(
                            selected = selectedType == type,
                            onClick = { selectedType = type },
                            label = { Text(type.name.replace('_', ' ')) }
                        )
                    }
                }
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = targetInput,
                    onValueChange = { targetInput = it },
                    label = {
                        Text(
                            when (selectedType) {
                                ActionType.OPEN_APP -> "App name or package (e.g., Chrome, Settings)"
                                ActionType.OPEN_SETTINGS -> "Settings section (wifi, bluetooth, accessibility)"
                                ActionType.CREATE_REMINDER -> "Reminder title"
                                ActionType.LAUNCH_WEBSITE -> "Website URL (https://...)"
                                ActionType.COPY_TEXT -> "Text to copy"
                                ActionType.SHARE_INFO -> "Text to share"
                                ActionType.DRAFT_MESSAGE -> "Recipient phone (optional)"
                                ActionType.MANAGE_NOTIFICATIONS -> "Leave blank to inspect active notifications"
                                else -> "Target"
                            }
                        )
                    },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                if (selectedType == ActionType.DRAFT_MESSAGE || selectedType == ActionType.CREATE_REMINDER) {
                    Spacer(Modifier.height(6.dp))
                    OutlinedTextField(
                        value = extraParamInput,
                        onValueChange = { extraParamInput = it },
                        label = {
                            Text(
                                if (selectedType == ActionType.DRAFT_MESSAGE) "Message draft body"
                                else "Delay in minutes (default 30)"
                            )
                        },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                }

                Spacer(Modifier.height(10.dp))
                val risk = when (selectedType) {
                    ActionType.DRAFT_MESSAGE -> ActionRiskLevel.SENSITIVE
                    ActionType.MANAGE_NOTIFICATIONS -> ActionRiskLevel.HIGH
                    ActionType.OPEN_SETTINGS, ActionType.SHARE_INFO -> ActionRiskLevel.MEDIUM
                    else -> ActionRiskLevel.LOW
                }
                val params = when (selectedType) {
                    ActionType.OPEN_APP -> mapOf("app_name" to targetInput)
                    ActionType.OPEN_SETTINGS -> mapOf("section" to targetInput)
                    ActionType.CREATE_REMINDER -> mapOf(
                        "title" to targetInput,
                        "delay_minutes" to (extraParamInput.toIntOrNull()?.toString() ?: "30")
                    )
                    ActionType.LAUNCH_WEBSITE -> mapOf("url" to targetInput)
                    ActionType.COPY_TEXT -> mapOf("text" to targetInput)
                    ActionType.SHARE_INFO -> mapOf("text" to targetInput)
                    ActionType.DRAFT_MESSAGE -> mapOf("recipient" to targetInput, "body" to extraParamInput)
                    else -> emptyMap()
                }
                val builtAction = viewModel.buildQuickAction(
                    type = selectedType,
                    label = "${selectedType.name.replace('_', ' ')}: ${targetInput.ifBlank { "default" }}",
                    target = targetInput,
                    params = params,
                    risk = risk
                )

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { viewModel.queueActionForConfirmation(builtAction) }) {
                        Icon(Icons.Outlined.PlayArrow, contentDescription = null)
                        Spacer(Modifier.padding(2.dp))
                        Text("Run Action")
                    }
                    OutlinedButton(onClick = { viewModel.addWorkflowStep(builtAction) }) {
                        Icon(Icons.Outlined.Add, contentDescription = null)
                        Spacer(Modifier.padding(2.dp))
                        Text("Add to Workflow")
                    }
                }
            }
        }

        // Multi-step workflow builder
        if (state.workflowSteps.isNotEmpty()) {
            item {
                GlassCard {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Multi-Step Workflow (${state.workflowSteps.size} steps)", style = MaterialTheme.typography.titleMedium)
                        OutlinedButton(onClick = viewModel::clearWorkflow) { Text("Clear") }
                    }
                    Spacer(Modifier.height(8.dp))
                    state.workflowSteps.forEachIndexed { idx, step ->
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(vertical = 4.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("${idx + 1}. ${step.action.label}", modifier = Modifier.weight(1f))
                            StatusPill(step.status.uppercase())
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                    Button(onClick = { viewModel.requestRunWorkflow("NovaDroid Routine") }) {
                        Text("Confirm & Execute Workflow")
                    }
                }
            }
        }

        // Active Notifications
        item {
            GlassCard {
                Text("Notification Assistant (${state.notifications.size} active)", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(4.dp))
                if (state.notifications.isEmpty()) {
                    Text(
                        text = "No active notifications visible (enable Notification Access in Settings & Privacy to inspect or dismiss).",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                } else {
                    state.notifications.take(6).forEach { notif ->
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(vertical = 4.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text(notif.title.ifBlank { notif.packageName }, style = MaterialTheme.typography.bodyMedium)
                                Text(
                                    notif.text.take(90),
                                    style = MaterialTheme.typography.labelMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            OutlinedButton(onClick = {
                                viewModel.queueActionForConfirmation(
                                    viewModel.buildQuickAction(
                                        ActionType.MANAGE_NOTIFICATIONS,
                                        "Dismiss notification from ${notif.packageName}",
                                        notif.packageName,
                                        mapOf("dismiss_key" to notif.key),
                                        ActionRiskLevel.HIGH
                                    )
                                )
                            }) {
                                Text("Dismiss")
                            }
                        }
                    }
                }
            }
        }

        if (state.auditHistory.isNotEmpty()) {
            item { Text("Recent Execution History", style = MaterialTheme.typography.titleMedium) }
            items(state.auditHistory.take(8), key = { it.id }) { log ->
                GlassCard {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(log.actionType, style = MaterialTheme.typography.labelMedium)
                        StatusPill(log.status.uppercase())
                    }
                    Text(log.details, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }
    }
}
