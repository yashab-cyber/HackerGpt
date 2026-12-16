package com.novadroid.app.ui.automation

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.automation.AutomationEngine
import com.novadroid.automation.NovaNotificationListenerService
import com.novadroid.automation.NotificationDigestItem
import com.novadroid.core.common.AppResult
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import com.novadroid.core.model.AuditLogEntry
import com.novadroid.core.model.ProposedAction
import com.novadroid.core.model.WorkflowPlan
import com.novadroid.core.model.WorkflowStep
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.util.UUID
import javax.inject.Inject

data class AutomationCenterUiState(
    val pendingAction: ProposedAction? = null,
    val pendingWorkflow: WorkflowPlan? = null,
    val workflowSteps: List<WorkflowStep> = emptyList(),
    val notifications: List<NotificationDigestItem> = emptyList(),
    val auditHistory: List<AuditLogEntry> = emptyList(),
    val statusMessage: String? = null
)

@HiltViewModel
class AutomationCenterViewModel @Inject constructor(
    private val automationEngine: AutomationEngine
) : ViewModel() {

    private val pendingAction = MutableStateFlow<ProposedAction?>(null)
    private val pendingWorkflow = MutableStateFlow<WorkflowPlan?>(null)
    private val workflowSteps = MutableStateFlow<List<WorkflowStep>>(emptyList())
    private val statusMessage = MutableStateFlow<String?>(null)

    val uiState: StateFlow<AutomationCenterUiState> = combine(
        pendingAction,
        pendingWorkflow,
        workflowSteps,
        NovaNotificationListenerService.activeNotificationsFlow,
        automationEngine.auditHistory,
        statusMessage
    ) { arr ->
        @Suppress("UNCHECKED_CAST")
        AutomationCenterUiState(
            pendingAction = arr[0] as ProposedAction?,
            pendingWorkflow = arr[1] as WorkflowPlan?,
            workflowSteps = arr[2] as List<WorkflowStep>,
            notifications = arr[3] as List<NotificationDigestItem>,
            auditHistory = arr[4] as List<AuditLogEntry>,
            statusMessage = arr[5] as String?
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), AutomationCenterUiState())

    fun queueActionForConfirmation(action: ProposedAction) {
        pendingAction.value = action
    }

    fun dismissPending() {
        pendingAction.value = null
        pendingWorkflow.value = null
    }

    fun confirmPendingAction() {
        val action = pendingAction.value ?: return
        pendingAction.value = null
        viewModelScope.launch {
            when (val res = automationEngine.executeAction(action, confirmedByUser = true)) {
                is AppResult.Success -> statusMessage.value = res.data
                is AppResult.Error -> statusMessage.value = res.message
            }
        }
    }

    fun addWorkflowStep(action: ProposedAction) {
        workflowSteps.value = workflowSteps.value + WorkflowStep(
            id = UUID.randomUUID().toString(),
            action = action,
            status = "pending"
        )
    }

    fun clearWorkflow() {
        workflowSteps.value = emptyList()
    }

    fun requestRunWorkflow(name: String) {
        val steps = workflowSteps.value
        if (steps.isEmpty()) return
        val plan = WorkflowPlan(
            id = UUID.randomUUID().toString(),
            name = name.ifBlank { "Custom Workflow" },
            steps = steps
        )
        pendingWorkflow.value = plan
    }

    fun confirmAndRunWorkflow() {
        val plan = pendingWorkflow.value ?: return
        pendingWorkflow.value = null
        viewModelScope.launch {
            when (
                val res = automationEngine.executeWorkflow(
                    plan = plan,
                    confirmedByUser = true,
                    onStepUpdate = { updated -> workflowSteps.value = updated }
                )
            ) {
                is AppResult.Success -> statusMessage.value = res.data
                is AppResult.Error -> statusMessage.value = res.message
            }
        }
    }

    fun buildQuickAction(
        type: ActionType,
        label: String,
        target: String,
        params: Map<String, String>,
        risk: ActionRiskLevel
    ): ProposedAction = ProposedAction(
        id = UUID.randomUUID().toString(),
        actionType = type,
        label = label,
        target = target,
        params = params,
        riskLevel = risk,
        requiresConfirmation = true
    )
}
