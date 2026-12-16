package com.novadroid.aiengine

import com.novadroid.core.common.TextUtils
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import com.novadroid.core.model.ProposedAction
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class IntentActionParser @Inject constructor() {

    private val openPattern = Regex("""\bopen\s+([a-zA-Z0-9 ._-]{2,32})""", RegexOption.IGNORE_CASE)
    private val remindPattern = Regex("""\bremind(?:\s+me)?\s+(?:to\s+)?(.+)""", RegexOption.IGNORE_CASE)
    private val domainPattern = Regex("""\b(?:launch|visit|browse|go to)\s+([a-z0-9.-]+\.[a-z]{2,})""", RegexOption.IGNORE_CASE)

    fun extractActions(userMessage: String): List<ProposedAction> {
        val actions = mutableListOf<ProposedAction>()
        val lower = userMessage.lowercase()

        openPattern.find(userMessage)?.let { match ->
            val targetName = match.groupValues[1].trim(' ', '.', '!', '?')
            if (targetName.contains("setting", ignoreCase = true)) {
                actions += ProposedAction(
                    id = UUID.randomUUID().toString(),
                    actionType = ActionType.OPEN_SETTINGS,
                    label = "Open Android Settings ($targetName)",
                    target = targetName,
                    params = mapOf("section" to targetName),
                    riskLevel = ActionRiskLevel.MEDIUM,
                    requiresConfirmation = true
                )
            } else {
                actions += ProposedAction(
                    id = UUID.randomUUID().toString(),
                    actionType = ActionType.OPEN_APP,
                    label = "Open $targetName",
                    target = targetName,
                    params = mapOf("app_name" to targetName),
                    riskLevel = ActionRiskLevel.LOW,
                    requiresConfirmation = true
                )
            }
        }

        val url = TextUtils.extractUrls(userMessage).firstOrNull()
            ?: domainPattern.find(userMessage)?.let { "https://${it.groupValues[1]}" }
        if (url != null) {
            actions += ProposedAction(
                id = UUID.randomUUID().toString(),
                actionType = ActionType.LAUNCH_WEBSITE,
                label = "Launch Website",
                target = url,
                params = mapOf("url" to url),
                riskLevel = ActionRiskLevel.LOW,
                requiresConfirmation = true
            )
        }

        remindPattern.find(userMessage)?.let { match ->
            val title = match.groupValues[1].trim(' ', '.', '!', '?')
            actions += ProposedAction(
                id = UUID.randomUUID().toString(),
                actionType = ActionType.CREATE_REMINDER,
                label = "Create Reminder: ${title.take(40)}",
                target = title,
                params = mapOf("title" to title, "delay_minutes" to "30"),
                riskLevel = ActionRiskLevel.LOW,
                requiresConfirmation = true
            )
        }

        if (listOf("send message", "text ", "sms ", "whatsapp ").any { it in lower }) {
            actions += ProposedAction(
                id = UUID.randomUUID().toString(),
                actionType = ActionType.DRAFT_MESSAGE,
                label = "Draft Message (Opens Messaging App)",
                target = "messaging_draft",
                params = mapOf("body" to userMessage),
                riskLevel = ActionRiskLevel.SENSITIVE,
                requiresConfirmation = true
            )
        }

        if ("share " in lower) {
            actions += ProposedAction(
                id = UUID.randomUUID().toString(),
                actionType = ActionType.SHARE_INFO,
                label = "Share Information",
                target = "share_sheet",
                params = mapOf("text" to userMessage),
                riskLevel = ActionRiskLevel.MEDIUM,
                requiresConfirmation = true
            )
        }

        if ("notification" in lower) {
            actions += ProposedAction(
                id = UUID.randomUUID().toString(),
                actionType = ActionType.MANAGE_NOTIFICATIONS,
                label = "Inspect Active Notifications",
                target = "notifications",
                riskLevel = ActionRiskLevel.HIGH,
                requiresConfirmation = true
            )
        }

        return actions.distinctBy { it.actionType to it.target }
    }
}
