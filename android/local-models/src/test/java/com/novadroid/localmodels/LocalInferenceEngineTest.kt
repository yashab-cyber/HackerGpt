package com.novadroid.localmodels

import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import com.novadroid.core.model.MemoryItem
import com.novadroid.core.model.MemoryLayer
import com.novadroid.core.model.MemorySearchHit
import com.novadroid.core.model.ProposedAction
import com.novadroid.networking.CloudApiClients
import kotlinx.serialization.json.Json
import okhttp3.OkHttpClient
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class LocalInferenceEngineTest {
    @Test
    fun offlineEngineSynthesizesMemoriesAndActions() {
        val dummyClients = CloudApiClients(
            httpClient = OkHttpClient(),
            dispatchers = com.novadroid.core.common.DefaultDispatcherProvider(),
            json = Json { ignoreUnknownKeys = true }
        )
        val engine = LocalInferenceEngine(dummyClients)
        val mem = MemoryItem(
            id = "m1",
            layer = MemoryLayer.LONG_TERM,
            category = "project",
            title = "Project Atlas",
            content = "Deploy on Friday",
            summary = "Deploy on Friday"
        )
        val action = ProposedAction(
            id = "a1",
            actionType = ActionType.CREATE_REMINDER,
            label = "Create Reminder",
            target = "Deploy Atlas",
            riskLevel = ActionRiskLevel.LOW
        )

        val reply = engine.runNovaCoreOffline(
            userMessage = "What about Project Atlas?",
            retrievedMemories = listOf(MemorySearchHit(mem, 0.92f, listOf("Project Atlas -> Friday"))),
            proposedActions = listOf(action)
        )
        assertEquals("nova-core-offline", reply.modelUsed)
        assertTrue(reply.content.contains("Project Atlas"))
        assertTrue(reply.content.contains("Create Reminder"))
    }
}
