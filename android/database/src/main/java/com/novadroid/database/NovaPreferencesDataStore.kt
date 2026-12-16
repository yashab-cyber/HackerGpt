package com.novadroid.database

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.floatPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.core.stringSetPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.novadroid.core.model.AppThemeMode
import com.novadroid.core.model.CloudProviderKind
import com.novadroid.core.model.RoutingMode
import com.novadroid.core.model.VoiceConfig
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import javax.inject.Inject
import javax.inject.Singleton

private val Context.novaDataStore: DataStore<Preferences> by preferencesDataStore(name = "novadroid_prefs")

data class NovaUserPreferences(
    val onboardingCompleted: Boolean = false,
    val themeMode: AppThemeMode = AppThemeMode.DARK,
    val routingMode: RoutingMode = RoutingMode.AUTO,
    val offlineMode: Boolean = false,
    val preferredCloudProvider: CloudProviderKind = CloudProviderKind.OPENAI,
    val activeLocalModelId: String = "nova-core-offline",
    val activeCloudModelId: String = "gpt-4o-mini",
    val localEndpointUrl: String = "http://127.0.0.1:11434",
    val backendBaseUrl: String = "http://10.0.2.2:8000",
    val backendSyncEnabled: Boolean = false,
    val allowCloudScreenUpload: Boolean = false,
    val excludedPackages: Set<String> = emptySet(),
    val voiceConfig: VoiceConfig = VoiceConfig()
)

@Singleton
class NovaPreferencesDataStore @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private object Keys {
        val ONBOARDING_COMPLETED = booleanPreferencesKey("onboarding_completed")
        val THEME_MODE = stringPreferencesKey("theme_mode")
        val ROUTING_MODE = stringPreferencesKey("routing_mode")
        val OFFLINE_MODE = booleanPreferencesKey("offline_mode")
        val CLOUD_PROVIDER = stringPreferencesKey("cloud_provider")
        val ACTIVE_LOCAL_MODEL = stringPreferencesKey("active_local_model")
        val ACTIVE_CLOUD_MODEL = stringPreferencesKey("active_cloud_model")
        val LOCAL_ENDPOINT_URL = stringPreferencesKey("local_endpoint_url")
        val BACKEND_BASE_URL = stringPreferencesKey("backend_base_url")
        val BACKEND_SYNC = booleanPreferencesKey("backend_sync")
        val ALLOW_CLOUD_SCREEN = booleanPreferencesKey("allow_cloud_screen")
        val EXCLUDED_PACKAGES = stringSetPreferencesKey("excluded_packages")
        val VOICE_RATE = floatPreferencesKey("voice_rate")
        val VOICE_PITCH = floatPreferencesKey("voice_pitch")
        val VOICE_AUTO_SPEAK = booleanPreferencesKey("voice_auto_speak")
        val VOICE_WAKE_ENABLED = booleanPreferencesKey("voice_wake_enabled")
        val VOICE_WAKE_PHRASE = stringPreferencesKey("voice_wake_phrase")
    }

    val preferences: Flow<NovaUserPreferences> = context.novaDataStore.data.map { prefs ->
        NovaUserPreferences(
            onboardingCompleted = prefs[Keys.ONBOARDING_COMPLETED] ?: false,
            themeMode = runCatching {
                AppThemeMode.valueOf(prefs[Keys.THEME_MODE] ?: AppThemeMode.DARK.name)
            }.getOrDefault(AppThemeMode.DARK),
            routingMode = runCatching {
                RoutingMode.valueOf(prefs[Keys.ROUTING_MODE] ?: RoutingMode.AUTO.name)
            }.getOrDefault(RoutingMode.AUTO),
            offlineMode = prefs[Keys.OFFLINE_MODE] ?: false,
            preferredCloudProvider = runCatching {
                CloudProviderKind.valueOf(prefs[Keys.CLOUD_PROVIDER] ?: CloudProviderKind.OPENAI.name)
            }.getOrDefault(CloudProviderKind.OPENAI),
            activeLocalModelId = prefs[Keys.ACTIVE_LOCAL_MODEL] ?: "nova-core-offline",
            activeCloudModelId = prefs[Keys.ACTIVE_CLOUD_MODEL] ?: "gpt-4o-mini",
            localEndpointUrl = prefs[Keys.LOCAL_ENDPOINT_URL] ?: "http://127.0.0.1:11434",
            backendBaseUrl = prefs[Keys.BACKEND_BASE_URL] ?: "http://10.0.2.2:8000",
            backendSyncEnabled = prefs[Keys.BACKEND_SYNC] ?: false,
            allowCloudScreenUpload = prefs[Keys.ALLOW_CLOUD_SCREEN] ?: false,
            excludedPackages = prefs[Keys.EXCLUDED_PACKAGES] ?: emptySet(),
            voiceConfig = VoiceConfig(
                speechRate = prefs[Keys.VOICE_RATE] ?: 1.0f,
                pitch = prefs[Keys.VOICE_PITCH] ?: 1.0f,
                autoSpeakReplies = prefs[Keys.VOICE_AUTO_SPEAK] ?: false,
                wakePhraseEnabled = prefs[Keys.VOICE_WAKE_ENABLED] ?: false,
                wakePhrase = prefs[Keys.VOICE_WAKE_PHRASE] ?: "hey nova"
            )
        )
    }

    suspend fun setOnboardingCompleted(completed: Boolean) = update { it[Keys.ONBOARDING_COMPLETED] = completed }
    suspend fun setThemeMode(mode: AppThemeMode) = update { it[Keys.THEME_MODE] = mode.name }
    suspend fun setRoutingMode(mode: RoutingMode) = update { it[Keys.ROUTING_MODE] = mode.name }
    suspend fun setOfflineMode(offline: Boolean) = update { it[Keys.OFFLINE_MODE] = offline }
    suspend fun setCloudProvider(provider: CloudProviderKind) = update { it[Keys.CLOUD_PROVIDER] = provider.name }
    suspend fun setActiveLocalModel(modelId: String) = update { it[Keys.ACTIVE_LOCAL_MODEL] = modelId }
    suspend fun setActiveCloudModel(modelId: String) = update { it[Keys.ACTIVE_CLOUD_MODEL] = modelId }
    suspend fun setLocalEndpointUrl(url: String) = update { it[Keys.LOCAL_ENDPOINT_URL] = url.trim() }
    suspend fun setBackendBaseUrl(url: String) = update { it[Keys.BACKEND_BASE_URL] = url.trim() }
    suspend fun setBackendSyncEnabled(enabled: Boolean) = update { it[Keys.BACKEND_SYNC] = enabled }
    suspend fun setAllowCloudScreenUpload(allow: Boolean) = update { it[Keys.ALLOW_CLOUD_SCREEN] = allow }
    suspend fun setExcludedPackages(packages: Set<String>) = update { it[Keys.EXCLUDED_PACKAGES] = packages }

    suspend fun updateVoiceConfig(config: VoiceConfig) = update {
        it[Keys.VOICE_RATE] = config.speechRate.coerceIn(0.5f, 2.0f)
        it[Keys.VOICE_PITCH] = config.pitch.coerceIn(0.5f, 2.0f)
        it[Keys.VOICE_AUTO_SPEAK] = config.autoSpeakReplies
        it[Keys.VOICE_WAKE_ENABLED] = config.wakePhraseEnabled
        it[Keys.VOICE_WAKE_PHRASE] = config.wakePhrase.trim().ifEmpty { "hey nova" }
    }

    suspend fun clearAll() {
        context.novaDataStore.edit { it.clear() }
    }

    private suspend inline fun update(crossinline block: (androidx.datastore.preferences.core.MutablePreferences) -> Unit) {
        context.novaDataStore.edit { block(it) }
    }
}
