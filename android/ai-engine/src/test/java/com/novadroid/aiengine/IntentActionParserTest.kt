package com.novadroid.aiengine

import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class IntentActionParserTest {
    private val parser = IntentActionParser()

    @Test
    fun parsesMultipleAndroidIntentsWithConfirmationFlags() {
        val actions = parser.extractActions("Open Chrome, visit https://developer.android.com and remind me to read docs")
        assertTrue(actions.any { it.actionType == ActionType.OPEN_APP && it.target.equals("Chrome", ignoreCase = true) })
        assertTrue(actions.any { it.actionType == ActionType.LAUNCH_WEBSITE && it.target == "https://developer.android.com" })
        assertTrue(actions.any { it.actionType == ActionType.CREATE_REMINDER })
        assertTrue(actions.all { it.requiresConfirmation })

        val msgActions = parser.extractActions("Send message to Alex about tonight")
        assertEquals(ActionRiskLevel.SENSITIVE, msgActions.first().riskLevel)
    }
}
