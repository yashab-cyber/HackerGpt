package com.novadroid.automation

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.work.Data
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import com.novadroid.core.common.AppResult
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import com.novadroid.core.model.AuditLogEntry
import com.novadroid.core.model.ProposedAction
import com.novadroid.core.model.WorkflowPlan
import com.novadroid.core.model.WorkflowStep
import com.novadroid.database.AuditDao
import com.novadroid.database.AuditLogEntity
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.util.UUID
import java.util.concurrent.TimeUnit
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class AutomationEngine @Inject constructor(
    @ApplicationContext private val context: Context,
    private val auditDao: AuditDao
) {
    val auditHistory: Flow<List<AuditLogEntry>> = auditDao.observeLogs().map { rows ->
        rows.map {
            AuditLogEntry(
                id = it.id,
                category = it.category,
                actionType = it.actionType,
                target = it.target,
                riskLevel = runCatching { ActionRiskLevel.valueOf(it.riskLevel) }.getOrDefault(ActionRiskLevel.LOW),
                confirmedByUser = it.confirmedByUser,
                status = it.status,
                details = it.details,
                timestamp = it.timestamp
            )
        }
    }

    fun requiresExplicitConfirmation(action: ProposedAction): Boolean =
        action.requiresConfirmation || action.riskLevel != ActionRiskLevel.LOW

    suspend fun executeAction(
        action: ProposedAction,
        confirmedByUser: Boolean
    ): AppResult<String> {
        if (requiresExplicitConfirmation(action) && !confirmedByUser) {
            recordAudit(action, confirmed = false, status = "blocked_confirmation_required", details = "User confirmation required.")
            return AppResult.Error("Confirmation required before executing ${action.label}")
        }

        val result = when (action.actionType) {
            ActionType.OPEN_APP -> openApplication(action.params["app_name"] ?: action.target)
            ActionType.OPEN_SETTINGS -> openAndroidSettings(action.params["section"] ?: action.target)
            ActionType.CREATE_REMINDER -> scheduleReminder(
                title = action.params["title"] ?: action.target,
                delayMinutes = action.params["delay_minutes"]?.toLongOrNull() ?: 30L
            )
            ActionType.LAUNCH_WEBSITE -> launchWebsite(action.params["url"] ?: action.target)
            ActionType.COPY_TEXT -> copyToClipboard(action.params["text"] ?: action.target)
            ActionType.SHARE_INFO -> shareText(action.params["text"] ?: action.target)
            ActionType.DRAFT_MESSAGE -> openMessagingDraft(
                recipient = action.params["recipient"].orEmpty(),
                body = action.params["body"] ?: action.target
            )
            ActionType.MANAGE_NOTIFICATIONS -> inspectOrDismissNotifications(action.params["dismiss_key"])
            ActionType.MULTI_STEP_WORKFLOW -> AppResult.Success("Workflow wrapper verified.")
        }

        when (result) {
            is AppResult.Success -> recordAudit(action, confirmedByUser, "executed", result.data)
            is AppResult.Error -> recordAudit(action, confirmedByUser, "failed", result.message)
        }
        return result
    }

    suspend fun executeWorkflow(
        plan: WorkflowPlan,
        confirmedByUser: Boolean,
        onStepUpdate: (List<WorkflowStep>) -> Unit
    ): AppResult<String> {
        if (!confirmedByUser) {
            return AppResult.Error("Multi-step workflow execution requires explicit user confirmation.")
        }
        val currentSteps = plan.steps.toMutableList()
        for (i in currentSteps.indices) {
            val step = currentSteps[i]
            currentSteps[i] = step.copy(status = "running")
            onStepUpdate(currentSteps.toList())

            when (val res = executeAction(step.action, confirmedByUser = true)) {
                is AppResult.Success -> {
                    currentSteps[i] = step.copy(status = "done")
                    onStepUpdate(currentSteps.toList())
                }
                is AppResult.Error -> {
                    currentSteps[i] = step.copy(status = "failed")
                    onStepUpdate(currentSteps.toList())
                    return AppResult.Error("Workflow stopped at step '${step.action.label}': ${res.message}")
                }
            }
        }
        return AppResult.Success("Completed workflow '${plan.name}' (${currentSteps.size} steps).")
    }

    private fun openApplication(queryName: String): AppResult<String> {
        val pm = context.packageManager
        val directIntent = pm.getLaunchIntentForPackage(queryName.trim())
        if (directIntent != null) {
            directIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            context.startActivity(directIntent)
            return AppResult.Success("Launched package $queryName")
        }

        val apps = pm.getInstalledApplications(PackageManager.GET_META_DATA)
        val matched = apps.firstOrNull { app ->
            val label = pm.getApplicationLabel(app).toString()
            label.contains(queryName.trim(), ignoreCase = true) ||
                app.packageName.contains(queryName.trim(), ignoreCase = true)
        } ?: return AppResult.Error("Application '$queryName' not found or not launchable.")

        val launchIntent = pm.getLaunchIntentForPackage(matched.packageName)
            ?: return AppResult.Error("No launchable activity for ${matched.packageName}")
        launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(launchIntent)
        return AppResult.Success("Opened ${pm.getApplicationLabel(matched)}")
    }

    private fun openAndroidSettings(section: String): AppResult<String> {
        val lower = section.lowercase()
        val action = when {
            "wifi" in lower || "wi-fi" in lower || "network" in lower -> Settings.ACTION_WIFI_SETTINGS
            "bluetooth" in lower -> Settings.ACTION_BLUETOOTH_SETTINGS
            "accessibility" in lower -> Settings.ACTION_ACCESSIBILITY_SETTINGS
            "notification" in lower -> Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS
            "display" in lower -> Settings.ACTION_DISPLAY_SETTINGS
            "battery" in lower -> Settings.ACTION_BATTERY_SAVER_SETTINGS
            "privacy" in lower || "security" in lower -> Settings.ACTION_SECURITY_SETTINGS
            else -> Settings.ACTION_SETTINGS
        }
        val intent = Intent(action).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        return runCatching {
            context.startActivity(intent)
            AppResult.Success("Opened Android settings ($action)")
        }.getOrElse {
            AppResult.Error("Unable to open settings: ${it.message}")
        }
    }

    private fun scheduleReminder(title: String, delayMinutes: Long): AppResult<String> {
        val cleanTitle = title.trim().ifEmpty { "NovaDroid Reminder" }
        val delay = delayMinutes.coerceAtLeast(0L)
        val data = Data.Builder()
            .putString(ReminderWorker.KEY_TITLE, cleanTitle)
            .putString(ReminderWorker.KEY_BODY, "Reminder triggered by NovaDroid")
            .build()
        val request = OneTimeWorkRequestBuilder<ReminderWorker>()
            .setInitialDelay(delay, TimeUnit.MINUTES)
            .setInputData(data)
            .build()
        WorkManager.getInstance(context).enqueue(request)
        return AppResult.Success("Scheduled reminder '$cleanTitle' in $delay minute(s)")
    }

    private fun launchWebsite(rawUrl: String): AppResult<String> {
        val normalized = if (rawUrl.startsWith("http://") || rawUrl.startsWith("https://")) {
            rawUrl.trim()
        } else {
            "https://${rawUrl.trim()}"
        }
        val uri = Uri.parse(normalized)
        if (uri.scheme !in setOf("http", "https") || uri.host.isNullOrBlank()) {
            return AppResult.Error("Invalid website URL: $rawUrl")
        }
        val intent = Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        return runCatching {
            context.startActivity(intent)
            AppResult.Success("Launched browser for $normalized")
        }.getOrElse {
            AppResult.Error("No browser available to open $normalized")
        }
    }

    private fun copyToClipboard(text: String): AppResult<String> {
        val cb = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        cb.setPrimaryClip(ClipData.newPlainText("NovaDroid", text))
        return AppResult.Success("Copied ${text.length} character(s) to clipboard")
    }

    private fun shareText(text: String): AppResult<String> {
        val sendIntent = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            putExtra(Intent.EXTRA_TEXT, text)
        }
        val chooser = Intent.createChooser(sendIntent, "Share via NovaDroid")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        return runCatching {
            context.startActivity(chooser)
            AppResult.Success("Opened Android share sheet")
        }.getOrElse {
            AppResult.Error("Unable to open share sheet: ${it.message}")
        }
    }

    private fun openMessagingDraft(recipient: String, body: String): AppResult<String> {
        val uri = Uri.parse("smsto:${Uri.encode(recipient)}")
        val intent = Intent(Intent.ACTION_SENDTO, uri).apply {
            putExtra("sms_body", body)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        return runCatching {
            context.startActivity(intent)
            AppResult.Success("Opened messaging draft for user review (not sent automatically)")
        }.getOrElse {
            AppResult.Error("No messaging app available: ${it.message}")
        }
    }

    private fun inspectOrDismissNotifications(dismissKey: String?): AppResult<String> {
        val svc = NovaNotificationListenerService.instance
            ?: return AppResult.Error("Notification Access is not enabled in Android Settings.")
        if (!dismissKey.isNullOrBlank()) {
            return if (svc.dismissByKey(dismissKey)) {
                AppResult.Success("Dismissed notification")
            } else {
                AppResult.Error("Failed to dismiss notification")
            }
        }
        svc.refreshNotifications()
        val count = NovaNotificationListenerService.activeNotificationsFlow.value.size
        return AppResult.Success("Inspected $count active notification(s)")
    }

    private suspend fun recordAudit(
        action: ProposedAction,
        confirmed: Boolean,
        status: String,
        details: String
    ) {
        auditDao.insert(
            AuditLogEntity(
                id = UUID.randomUUID().toString(),
                category = "automation",
                actionType = action.actionType.name,
                target = action.target,
                riskLevel = action.riskLevel.name,
                confirmedByUser = confirmed,
                status = status,
                details = details,
                timestamp = System.currentTimeMillis()
            )
        )
    }
}
