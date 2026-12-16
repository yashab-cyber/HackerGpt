package com.novadroid.security

import android.Manifest
import android.app.AlarmManager
import android.content.ComponentName
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.provider.Settings
import androidx.core.content.ContextCompat
import com.novadroid.core.model.PermissionStatusItem
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class PermissionAuditor @Inject constructor(
    @ApplicationContext private val context: Context
) {
    fun inspectPermissions(mediaProjectionReady: Boolean = false): List<PermissionStatusItem> {
        val micGranted = hasRuntimePermission(Manifest.permission.RECORD_AUDIO)
        val notifGranted = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            hasRuntimePermission(Manifest.permission.POST_NOTIFICATIONS)
        } else {
            true
        }
        val exactAlarmGranted = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val am = context.getSystemService(Context.ALARM_SERVICE) as? AlarmManager
            am?.canScheduleExactAlarms() == true
        } else {
            true
        }
        val accessibilityGranted = isAccessibilityServiceEnabled()
        val notifListenerGranted = isNotificationListenerEnabled()

        return listOf(
            PermissionStatusItem(
                key = "microphone",
                title = "Microphone (Voice Intelligence)",
                description = "Used only when you tap Voice Chat or enable foreground wake listening.",
                granted = micGranted,
                requiredFor = "Speech-to-Text & Voice Commands"
            ),
            PermissionStatusItem(
                key = "notifications",
                title = "Notifications & Reminders",
                description = "Posts scheduled task reminders and foreground capture transparency notice.",
                granted = notifGranted,
                requiredFor = "Reminders & Foreground Services"
            ),
            PermissionStatusItem(
                key = "accessibility",
                title = "Accessibility Context Reader",
                description = "Optional permission to inspect on-screen UI elements when you request analysis.",
                granted = accessibilityGranted,
                requiredFor = "Screen UI Element Understanding"
            ),
            PermissionStatusItem(
                key = "media_projection",
                title = "Screen Capture Consent (MediaProjection)",
                description = "Per-session Android OS dialog authorizing explicit screenshot OCR.",
                granted = mediaProjectionReady,
                requiredFor = "On-Demand Screen Screenshot OCR"
            ),
            PermissionStatusItem(
                key = "notification_listener",
                title = "Notification Access",
                description = "Optional access to summarize and organize active notifications.",
                granted = notifListenerGranted,
                requiredFor = "Notification Management"
            ),
            PermissionStatusItem(
                key = "exact_alarm",
                title = "Exact Reminders Schedule",
                description = "Allows precise local reminder triggers for tasks and routines.",
                granted = exactAlarmGranted,
                requiredFor = "Project & Task Reminders"
            )
        )
    }

    private fun hasRuntimePermission(permission: String): Boolean =
        ContextCompat.checkSelfPermission(context, permission) == PackageManager.PERMISSION_GRANTED

    private fun isAccessibilityServiceEnabled(): Boolean {
        val enabledServices = Settings.Secure.getString(
            context.contentResolver,
            Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
        ).orEmpty()
        return enabledServices.contains(context.packageName, ignoreCase = true)
    }

    private fun isNotificationListenerEnabled(): Boolean {
        val flat = Settings.Secure.getString(
            context.contentResolver,
            "enabled_notification_listeners"
        ).orEmpty()
        return flat.split(":").any {
            ComponentName.unflattenFromString(it)?.packageName == context.packageName
        }
    }
}
